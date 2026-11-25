# -*- coding: utf-8 -*-
"""FastAPI 模型应用展示服务（成员D）。

启动:
  python -m uvicorn api.main:app --host 0.0.0.0 --port %PORT%
  或  python api/main.py
端口读 PORT 环境变量，默认 8000；权重路径可用 HELMET_WEIGHTS 覆盖。

端点:
  GET  /                     演示页面（Vue3 构建产物，同源托管）
  GET  /health               健康检查（不依赖模型文件）
  GET  /api/model/info       模型信息：类别、参数量、加载状态、耗时
  GET  /api/model/classes    类别清单（含中文标签与色调）
  POST /api/detect           检测：返回结构化结果 + 统计 + 标注图
  GET  /api/detect/history   最近检测摘要（内存，最多 20 条）
  POST /detect               兼容旧接口：filename/count/detections/image_base64
"""
from __future__ import annotations

import asyncio
import base64
import logging
import os
import sys
import time
import uuid
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from api.domain import (  # noqa: E402  —— 路径注入后才能导入
    CLASS_LABELS,
    DEFAULT_CONF,
    DEFAULT_IMGSZ,
    EMPTY_TEXT,
    class_stats,
    count_by_class,
    evaluate_state,
    fps_from_latency,
    format_confidence,
    format_latency,
    normalize_conf,
    normalize_imgsz,
    state_label,
    validate_upload_size,
)

STATIC_DIR = Path(__file__).resolve().parent / "static"
DEFAULT_WEIGHTS = ROOT / "models" / "helmet_best.pt"
PORT = int(os.getenv("PORT", "8000"))
HISTORY_LIMIT = 20

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("helmet.api")

app = FastAPI(title="非机动车头盔检测 API", version="1.1.0")

# ── 应用装配区：静态挂载必须在任何业务路由与 SPA 回退之前 ──
# 顺序错了不会报错，只会让 /static/assets/* 被回退成 index.html（页面开、样式全丢）。
if not STATIC_DIR.is_dir():
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

_model: Any = None
_model_path: Optional[str] = None
_load_ms: Optional[float] = None
_history: deque = deque(maxlen=HISTORY_LIMIT)


# ── 前后端契约：字段显式声明，避免未声明字段被静默丢弃 ──
class ClassInfo(BaseModel):
    class_name: str
    label: str
    tone: str


class ClassStat(ClassInfo):
    count: int


class DetectionItem(BaseModel):
    class_id: int
    class_name: str
    label: str
    confidence: float
    confidence_text: str
    xyxy: list


class ModelInfo(BaseModel):
    name: str
    weights_file: str
    classes: List[ClassInfo]
    input_size: int
    parameters: Optional[int]
    loaded: bool
    load_time_ms: Optional[float]
    device: str
    framework: str


class DetectResult(BaseModel):
    request_id: str
    filename: str
    created_at: str
    count: Dict[str, int]
    classes: List[ClassStat]
    detections: List[DetectionItem]
    annotated_image: str
    latency_ms: float
    fps: Optional[float]
    state: str
    state_text: str
    conf: float
    imgsz: int


class DetectSummary(BaseModel):
    request_id: str
    filename: str
    created_at: str
    total: int
    count: Dict[str, int]
    latency_ms: float
    state: str
    state_text: str


class ApiError(BaseModel):
    error: str


def _weight_path() -> Path:
    """权重路径优先读环境变量，否则用模块位置推导的项目内默认路径。"""
    return Path(os.getenv("HELMET_WEIGHTS", str(DEFAULT_WEIGHTS)))


def get_model():
    """懒加载模型，避免启动即占内存；加载耗时与设备档位一并记录。"""
    global _model, _model_path, _load_ms
    if _model is not None:
        return _model
    path = _weight_path()
    if not path.is_file():
        raise FileNotFoundError("模型权重不存在: %s（先训练或设置 HELMET_WEIGHTS）" % path)
    started = time.perf_counter()
    from ultralytics import YOLO

    logger.info("加载模型权重: %s", path)
    _model = YOLO(str(path))
    _model_path = str(path)
    _load_ms = round((time.perf_counter() - started) * 1000, 1)
    logger.info("模型加载完成，耗时 %s ms", _load_ms)
    return _model


def _model_names() -> list[str]:
    """未加载时也给出类别清单——来自 domain 常量，与 data.yaml 的 2 类一致。"""
    if _model is not None:
        names = getattr(_model, "names", None)
        if isinstance(names, dict) and names:
            return [str(names[i]) for i in sorted(names)]
    return list(CLASS_LABELS.keys())


class PredictError(Exception):
    """可映射到 HTTP 状态码的预测错误，避免各处散落 JSONResponse。"""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message = message
        self.status = status


def _predict(raw: bytes, conf: float, imgsz: int) -> dict:
    """解码 → 推理 → 标注图编码。纯后端逻辑，供两个 detect 端点共用。"""
    import cv2
    import numpy as np

    try:
        validate_upload_size(len(raw))
    except ValueError as exc:
        raise PredictError(str(exc), 400) from exc
    arr = np.frombuffer(raw, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise PredictError("无法解码图片", 400)
    try:
        model = get_model()
    except FileNotFoundError as exc:
        raise PredictError(str(exc), 503) from exc
    except ImportError as exc:
        raise PredictError("推理依赖未安装：ultralytics", 503) from exc

    # 显式指定 imgsz：权重里记录的训练分辨率会作为默认值，直接用会掉召回。
    started = time.perf_counter()
    results = model.predict(source=img, conf=conf, imgsz=imgsz, verbose=False)
    latency_ms = round((time.perf_counter() - started) * 1000, 2)
    r = results[0]
    names = getattr(model, "names", {}) or {}

    detections = []
    for box in r.boxes:
        cls_id = int(box.cls.item())
        name = str(names.get(cls_id, cls_id))
        confidence = round(float(box.conf.item()), 4)
        detections.append({
            "class_id": cls_id,
            "class_name": name,
            "label": CLASS_LABELS.get(name, name),
            "confidence": confidence,
            "confidence_text": format_confidence(confidence),
            "xyxy": [round(float(v), 1) for v in box.xyxy[0].tolist()],
        })

    ok, buf = cv2.imencode(".jpg", r.plot())
    if not ok:
        raise PredictError("标注图编码失败", 500)
    return {
        "detections": detections,
        "count": dict(count_by_class(detections)),
        "image_base64": base64.b64encode(buf.tobytes()).decode("ascii"),
        "latency_ms": latency_ms,
        "height": int(img.shape[0]),
        "width": int(img.shape[1]),
    }


def _remember(result: DetectResult) -> None:
    """只把摘要放进内存历史：不存图片，避免界面状态膨胀。"""
    _history.appendleft({
        "request_id": result.request_id,
        "filename": result.filename,
        "created_at": result.created_at,
        "total": sum(result.count.values()),
        "count": result.count,
        "latency_ms": result.latency_ms,
        "state": result.state,
        "state_text": result.state_text,
    })


def _index_response() -> FileResponse:
    """入口 HTML 强制 no-store；带 hash 的 /static/assets 可长缓存。"""
    return FileResponse(
        str(STATIC_DIR / "index.html"),
        media_type="text/html",
        headers={"Cache-Control": "no-store"},
    )


# ── 业务路由 ──
@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def index():
    page = STATIC_DIR / "index.html"
    if page.is_file():
        return _index_response()
    return "<h1>头盔检测 API</h1><p>POST /api/detect 上传图片</p>"


@app.get("/health")
def health():
    """健康检查不碰模型文件、不触发加载，云端探活可独立使用。"""
    return {
        "status": "ok",
        "weights": str(_weight_path()),
        "loaded": _model is not None,
        "history_size": len(_history),
    }


@app.get("/api/model/info", response_model=ModelInfo)
def model_info():
    """模型展示信息：参数量与设备只有加载后才有，未加载时返回空占位。"""
    parameters: Optional[int] = None
    device = EMPTY_TEXT
    if _model is not None:
        try:
            torch_model = _model.model
            parameters = sum(p.numel() for p in torch_model.parameters())
            device = str(next(torch_model.parameters()).device)
        except (AttributeError, StopIteration, TypeError) as exc:
            logger.warning("读取模型参数量失败: %s", exc)
    return {
        "name": "非机动车头盔检测（YOLOv8 迁移学习）",
        "weights_file": _weight_path().name,
        "classes": [
            {"class_name": name, "label": CLASS_LABELS.get(name, name),
             "tone": "success" if name == "helmet" else "danger"}
            for name in _model_names()
        ],
        "input_size": DEFAULT_IMGSZ,
        "parameters": parameters,
        "loaded": _model is not None,
        "load_time_ms": _load_ms,
        "device": device,
        "framework": "Ultralytics YOLOv8 / PyTorch",
    }


@app.get("/api/model/classes", response_model=list[ClassInfo])
def model_classes():
    return [
        {"class_name": name, "label": CLASS_LABELS.get(name, name),
         "tone": "success" if name == "helmet" else "danger"}
        for name in _model_names()
    ]


@app.post("/api/detect", response_model=DetectResult, responses={400: {"model": ApiError}, 503: {"model": ApiError}})
async def detect_api(
    file: UploadFile = File(...),
    conf: float = DEFAULT_CONF,
    imgsz: int = DEFAULT_IMGSZ,
):
    """上传图片检测，返回结构化结果、类别统计、标注图与推理耗时。"""
    try:
        conf = normalize_conf(conf)
        imgsz = normalize_imgsz(imgsz)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    raw = await file.read()
    try:
        # 同步 YOLO 推理放进线程池，避免阻塞事件循环——推理期间 /health 等轻量端点仍可响应。
        out = await asyncio.to_thread(_predict, raw, conf, imgsz)
    except PredictError as exc:
        logger.warning("检测失败: %s", exc.message)
        return JSONResponse({"error": exc.message}, status_code=exc.status)

    count = out["count"]
    state = evaluate_state(count)
    result = DetectResult(
        request_id=uuid.uuid4().hex[:8],
        filename=file.filename or "upload",
        created_at=datetime.now().isoformat(timespec="seconds"),
        count=count,
        classes=class_stats(count, _model_names()),
        detections=out["detections"],
        annotated_image=out["image_base64"],
        latency_ms=out["latency_ms"],
        fps=fps_from_latency(out["latency_ms"]),
        state=state,
        state_text=state_label(state),
        conf=conf,
        imgsz=imgsz,
    )
    _remember(result)
    logger.info("检测完成 id=%s 目标=%d 耗时=%sms", result.request_id, sum(count.values()), result.latency_ms)
    return result


@app.get("/api/detect/history", response_model=list[DetectSummary])
def detect_history():
    """最近检测摘要（内存，重启即清空），用于演示页历次记录。"""
    return list(_history)


@app.post("/detect", responses={400: {"model": ApiError}, 503: {"model": ApiError}})
async def detect_legacy(
    file: UploadFile = File(...),
    conf: float = DEFAULT_CONF,
    imgsz: int = DEFAULT_IMGSZ,
):
    """旧接口兼容层：字段与改造前逐字一致，已有调用方无需修改。"""
    try:
        conf = normalize_conf(conf)
        imgsz = normalize_imgsz(imgsz)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    raw = await file.read()
    try:
        out = await asyncio.to_thread(_predict, raw, conf, imgsz)
    except PredictError as exc:
        return JSONResponse({"error": exc.message}, status_code=exc.status)
    return {
        "filename": file.filename or "upload",
        "count": out["count"],
        "detections": [
            {"class": item["class_name"], "conf": item["confidence"], "xyxy": item["xyxy"]}
            for item in out["detections"]
        ],
        "image_base64": out["image_base64"],
    }


# ── SPA 回退：所有未知 GET 返回入口页；API 与静态资源不回退 ──
@app.get("/{full_path:path}", include_in_schema=False)
def spa_fallback(full_path: str):
    if full_path.startswith(("api/", "static/")):
        return JSONResponse({"error": "Not Found"}, status_code=404)
    if not (STATIC_DIR / "index.html").is_file():
        return JSONResponse({"error": "前端尚未构建"}, status_code=404)
    return _index_response()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=PORT)
