# -*- coding: utf-8 -*-
"""展示口径的纯函数集合（成员D）。

这里只做判定与格式化：不读文件、不发请求、不碰框架对象。
前端 src/lib/contract.js 持有同名同义常量，scripts/verify-contract.mjs 锁住两边一致性。
"""
from __future__ import annotations

from collections import OrderedDict
from typing import Any, Iterable, Mapping

# ── 与前端共享的展示常量（改动必须两处同改，见 verify-contract） ──
CLASS_LABELS = {
    "helmet": "佩戴头盔",
    "no_helmet": "未佩戴头盔",
    "two_wheeler": "非机动车",
}
CLASS_TONES = {
    "helmet": "success",
    "no_helmet": "danger",
    "two_wheeler": "neutral",
}
EMPTY_TEXT = "--"
NO_DETECTION_TEXT = "未检测到目标"
STATE_LABELS = {
    "idle": "等待上传",
    "safe": "全部佩戴",
    "alert": "发现未佩戴",
    "empty": "未检测到目标",
    "error": "检测失败",
}
DEFAULT_CONF = 0.25
DEFAULT_IMGSZ = 640
MAX_UPLOAD_BYTES = 10485760  # 10MB，与前端 contract.js 逐字对应

CONF_MIN = 0.05
CONF_MAX = 0.95
IMGSZ_MIN = 320
IMGSZ_MAX = 1280


def validate_upload_size(size: Any) -> int:
    """校验上传体积；空文件或超过 10MB 直接拒绝，非法值不静默放过。"""
    try:
        value = int(size)
    except (TypeError, ValueError) as exc:
        raise ValueError("无法读取上传文件大小") from exc
    if value <= 0:
        raise ValueError("空文件")
    if value > MAX_UPLOAD_BYTES:
        raise ValueError("图片不能超过 10MB")
    return value


def normalize_conf(value: Any) -> float:
    """把置信度阈值收敛到合法区间；非法值直接拒绝，不静默夹取。"""
    try:
        conf = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("置信度必须是数字") from exc
    if not CONF_MIN <= conf <= CONF_MAX:
        raise ValueError("置信度需在 %.2f ~ %.2f 之间" % (CONF_MIN, CONF_MAX))
    return round(conf, 2)


def normalize_imgsz(value: Any) -> int:
    """把推理尺寸收敛到合法区间；非法值直接拒绝。"""
    try:
        imgsz = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("推理尺寸必须是整数") from exc
    if not IMGSZ_MIN <= imgsz <= IMGSZ_MAX:
        raise ValueError("推理尺寸需在 %d ~ %d 之间" % (IMGSZ_MIN, IMGSZ_MAX))
    return imgsz


def count_by_class(detections: Iterable[Mapping[str, Any]]) -> "OrderedDict[str, int]":
    """按类别计数，保持首次出现顺序——前端图表顺序不能随线程漂移。"""
    result: "OrderedDict[str, int]" = OrderedDict()
    for item in detections:
        name = str(item.get("class_name", item.get("class", "unknown")))
        result[name] = result.get(name, 0) + 1
    return result


def class_stats(count: Mapping[str, int], names: Iterable[str]) -> list[dict]:
    """把计数装配成带中文标签与色调的展示行；未出现的类别也保留，计数为 0。"""
    rows = []
    for name in names:
        rows.append({
            "class_name": name,
            "label": CLASS_LABELS.get(name, name),
            "tone": CLASS_TONES.get(name, "neutral"),
            "count": int(count.get(name, 0)),
        })
    for name, value in count.items():
        if name not in [row["class_name"] for row in rows]:
            rows.append({
                "class_name": name,
                "label": CLASS_LABELS.get(name, name),
                "tone": CLASS_TONES.get(name, "neutral"),
                "count": int(value),
            })
    return rows


def evaluate_state(count: Mapping[str, int]) -> str:
    """展示状态判定：有未佩戴 → alert；有佩戴 → safe；只有 non-helmet 类 → empty。

    two_wheeler 是辅助检测类，不参与头盔佩戴状态判定——只在类别统计里显示。
    """
    if not count:
        return "empty"
    if int(count.get("no_helmet", 0)) > 0:
        return "alert"
    if int(count.get("helmet", 0)) > 0:
        return "safe"
    return "empty"


def state_label(state: str) -> str:
    """状态到展示文案；未知状态回落到占位符，不暴露内部枚举。"""
    return STATE_LABELS.get(state, EMPTY_TEXT)


def format_confidence(value: float) -> str:
    """置信度百分比文案；空值显示占位符而不是 0%。"""
    if value is None:
        return EMPTY_TEXT
    return "%.0f%%" % (float(value) * 100)


def format_latency(ms: float) -> str:
    """耗时文案；空值显示占位符。"""
    if ms is None:
        return EMPTY_TEXT
    return "%.0f ms" % float(ms)


def fps_from_latency(ms: float) -> float | None:
    """由单张耗时推算帧率；耗时非法时返回 None（前端显示占位符）。"""
    if ms is None or float(ms) <= 0:
        return None
    return round(1000.0 / float(ms), 2)
