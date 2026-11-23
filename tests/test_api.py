# -*- coding: utf-8 -*-
"""API 与数据处理脚本的基础测试（成员D）

运行:
  pytest tests/ -v
"""
import io
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def test_health_endpoint():
    from fastapi.testclient import TestClient
    from api.main import app

    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "weights" in data


def test_index_page():
    from fastapi.testclient import TestClient
    from api.main import app

    client = TestClient(app)
    r = client.get("/")
    assert r.status_code == 200
    assert "头盔" in r.text


def test_prepare_yolo_class_mapping():
    """2 类映射应把 without_helmet 统一成 no_helmet"""
    from data.scripts.prepare_yolo import SRC_TO_TARGET_2, SRC_TO_TARGET_3, NAMES_2

    assert SRC_TO_TARGET_2["helmet"] == 0
    assert SRC_TO_TARGET_2["without_helmet"] == 1
    assert NAMES_2 == ["helmet", "no_helmet"]
    assert SRC_TO_TARGET_3["two_wheeler"] == 2


def test_detect_rejects_empty_file():
    from fastapi.testclient import TestClient
    from api.main import app

    client = TestClient(app)
    r = client.post("/detect", files={"file": ("empty.jpg", b"", "image/jpeg")})
    assert r.status_code == 400
