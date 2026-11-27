# -*- coding: utf-8 -*-
"""展示口径单测（成员D）。

可直接 python api/tests/test_domain.py 运行；也可被 pytest 收集。
无第三方依赖，便于在未装齐环境时先锁住判定逻辑。
"""
import os
import sys
from sys import stderr

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from api.domain import (  # noqa: E402
    EMPTY_TEXT,
    MAX_UPLOAD_BYTES,
    class_stats,
    count_by_class,
    evaluate_state,
    fps_from_latency,
    format_confidence,
    normalize_conf,
    normalize_imgsz,
    validate_upload_size,
)


def test_normalize_conf_rejects_out_of_range():
    assert normalize_conf("0.3") == 0.3
    for bad in (0.01, 1.2, "abc", None):
        try:
            normalize_conf(bad)
        except ValueError:
            continue
        raise AssertionError("非法置信度未被拒绝: %r" % (bad,))


def test_normalize_imgsz_rejects_out_of_range():
    assert normalize_imgsz("640") == 640
    for bad in (100, 2000, "abc"):
        try:
            normalize_imgsz(bad)
        except ValueError:
            continue
        raise AssertionError("非法尺寸未被拒绝: %r" % (bad,))


def test_count_keeps_first_seen_order():
    rows = [{"class_name": "no_helmet"}, {"class_name": "helmet"}, {"class_name": "no_helmet"}]
    count = count_by_class(rows)
    assert list(count.keys()) == ["no_helmet", "helmet"]
    assert count["no_helmet"] == 2


def test_class_stats_keeps_zero_rows():
    stats = class_stats({"helmet": 2}, ["helmet", "no_helmet"])
    assert [row["count"] for row in stats] == [2, 0]
    assert stats[1]["label"] == "未佩戴头盔"


def test_state_priority_and_empty():
    assert evaluate_state({}) == "empty"
    assert evaluate_state({"helmet": 3}) == "safe"
    assert evaluate_state({"helmet": 3, "no_helmet": 1}) == "alert"


def test_two_wheeler_is_auxiliary_only():
    """third class 只在统计里显示，不参与头盔佩戴判定。"""
    from api.domain import CLASS_LABELS, CLASS_TONES

    assert CLASS_LABELS["two_wheeler"] == "非机动车"
    assert CLASS_TONES["two_wheeler"] == "neutral"
    assert evaluate_state({"two_wheeler": 2}) == "empty"
    assert evaluate_state({"two_wheeler": 2, "helmet": 1}) == "safe"
    assert evaluate_state({"two_wheeler": 2, "no_helmet": 1}) == "alert"
    rows = class_stats({"two_wheeler": 2}, ["helmet", "no_helmet", "two_wheeler"])
    assert rows[-1]["label"] == "非机动车"
    assert rows[-1]["tone"] == "neutral"
    assert rows[-1]["count"] == 2


def test_upload_size_accepts_valid_and_rejects_over_limit():
    assert validate_upload_size(1024) == 1024
    assert validate_upload_size(MAX_UPLOAD_BYTES) == MAX_UPLOAD_BYTES
    for bad in (0, -1, MAX_UPLOAD_BYTES + 1, "abc", None):
        try:
            validate_upload_size(bad)
        except ValueError:
            continue
        raise AssertionError("非法上传体积未被拒绝: %r" % (bad,))


def test_formatters_use_placeholder_for_none():
    assert format_confidence(0.876) == "88%"
    assert format_confidence(None) == EMPTY_TEXT
    assert fps_from_latency(0) is None
    assert fps_from_latency(100) == 10.0


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            stderr.write("PASS %s\n" % name)
