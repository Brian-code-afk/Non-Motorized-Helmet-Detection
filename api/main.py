# -*- coding: utf-8 -*-
"""FastAPI 推理服务（成员D）

启动:
  python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
  或  python api/main.py

接口:
  GET  /            演示页面（上传图片看结果）
  GET  /health      健康检查
  POST /detect      上传图片，返回 JSON 检测结果 + 标注图 base64
"""
import base64
import io
import os
import sys

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

DEFAULT_WEIGHTS = os.path.join(ROOT, "models", "helmet_best.pt")
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

app = FastAPI(title="非机动车头盔检测 API", version="1.0.0")
_model = None
_model_path = None


class DetectResponse(BaseModel):
    filename: str
    count: dict
    detections: list
    image_base64: str


def get_model():
    """懒加载模型，避免启动即占用内存"""
    global _model, _model_path
    path = os.environ.get("HELMET_WEIGHTS", DEFAULT_WEIGHTS)
    if _model is None:
        if not os.path.exists(path):
            raise FileNotFoundError("模型权重不存在: %s（先训练或设置 HELMET_WEIGHTS）" % path)
        from ultralytics import YOLO
        _model = YOLO(path)
        _model_path = path
    return _model


@app.get("/", response_class=HTMLResponse)
def index():
    page = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(page):
        with open(page, "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>头盔检测 API</h1><p>POST /detect 上传图片</p>"


@app.get("/health")
def health():
    return {"status": "ok", "weights": os.environ.get("HELMET_WEIGHTS", DEFAULT_WEIGHTS),
            "loaded": _model is not None}


@app.post("/detect")
async def detect(file: UploadFile = File(...), conf: float = 0.25, imgsz: int = 640):
    import cv2
    import numpy as np
    from PIL import Image

    raw = await file.read()
    if not raw:
        return JSONResponse({"error": "空文件"}, status_code=400)

    arr = np.frombuffer(raw, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        return JSONResponse({"error": "无法解码图片"}, status_code=400)

    try:
        model = get_model()
    except FileNotFoundError as e:
        return JSONResponse({"error": str(e)}, status_code=503)

    # 显式指定 imgsz：权重里记录的训练分辨率（如 416）会作为默认值，直接用会掉召回
    results = model.predict(source=img, conf=conf, imgsz=imgsz, verbose=False)
    r = results[0]
    names = model.names
    detections, count = [], {}
    for b in r.boxes:
        cls_id = int(b.cls.item())
        name = names.get(cls_id, str(cls_id))
        item = {"class": name, "conf": round(float(b.conf.item()), 4),
                "xyxy": [round(float(v), 1) for v in b.xyxy[0].tolist()]}
        detections.append(item)
        count[name] = count.get(name, 0) + 1

    annotated = r.plot()  # BGR ndarray
    ok, buf = cv2.imencode(".jpg", annotated)
    b64 = base64.b64encode(buf.tobytes()).decode() if ok else ""

    return {"filename": file.filename, "count": count,
            "detections": detections, "image_base64": b64}


if os.path.isdir(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
