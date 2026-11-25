# -*- coding: utf-8 -*-
"""YOLOv8 训练脚本（成员B）

用法:
  # 前置：把 HELMET_DATA 指向预处理生成的 data.yaml（见 README 快速开始）
  python training/train.py

  # 快速冒烟测试（小数据、少轮次）
  python training/train.py --epochs 3 --imgsz 320 --batch 8 --name smoke

  # 命令行覆盖任意配置项
  python training/train.py --model yolov8s.pt --epochs 100 --device 0

路径规则（详见 configs/paths.py）:
  --model  为空时读 HELMET_PRETRAINED，再回退 yolov8n.pt（自动下载）
  --data   为空时读 HELMET_DATA；两者都没有会直接报错并提示先跑预处理
"""
import argparse
import os
import shutil
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from configs import paths  # noqa: E402  —— 注入 ROOT 后才能导入

DEFAULT_CFG = os.path.join(ROOT, "configs", "train_config.yml")
MODELS_DIR = os.path.join(ROOT, "models")


def load_config(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def main():
    ap = argparse.ArgumentParser(description="YOLOv8 头盔检测训练")
    ap.add_argument("--config", default=DEFAULT_CFG)
    ap.add_argument("--model", default=None, help="预训练权重；只写文件名会自动下载")
    ap.add_argument("--data", default=None, help="data.yaml 路径；为空则读 HELMET_DATA")
    ap.add_argument("--epochs", type=int, default=None)
    ap.add_argument("--imgsz", type=int, default=None)
    ap.add_argument("--batch", type=int, default=None)
    ap.add_argument("--device", default=None)
    ap.add_argument("--workers", type=int, default=None)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--name", default=None)
    ap.add_argument("--project", default=None)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()

    cfg = load_config(args.config)
    for key in ("model", "data", "epochs", "imgsz", "batch", "device", "workers", "seed", "name", "project"):
        val = getattr(args, key)
        if val is not None:
            cfg[key] = val

    try:
        model_path = paths.pretrained_model(cfg.get("model"))
        data_path = paths.data_yaml(cfg.get("data"))
    except RuntimeError as exc:
        sys.exit(str(exc))

    try:
        from ultralytics import YOLO
    except ImportError:
        sys.exit("缺少 ultralytics，请先 pip install ultralytics")

    print("[train] model=%s" % model_path)
    print("[train] data=%s" % data_path)
    print("[train] epochs=%s imgsz=%s batch=%s device=%s" %
          (cfg.get("epochs"), cfg.get("imgsz"), cfg.get("batch"), cfg.get("device")))

    model = YOLO(model_path)
    results = model.train(
        data=data_path,
        epochs=cfg.get("epochs", 80),
        imgsz=cfg.get("imgsz", 640),
        batch=cfg.get("batch", 16),
        device=cfg.get("device", "cpu"),
        workers=cfg.get("workers", 4),
        seed=cfg.get("seed", 42),          # 固定种子保证可复现（P1-5）
        deterministic=True,
        optimizer=cfg.get("optimizer", "auto"),
        lr0=cfg.get("lr0", 0.01),
        lrf=cfg.get("lrf", 0.01),
        momentum=cfg.get("momentum", 0.937),
        weight_decay=cfg.get("weight_decay", 0.0005),
        warmup_epochs=cfg.get("warmup_epochs", 3.0),
        hsv_h=cfg.get("hsv_h", 0.015),
        hsv_s=cfg.get("hsv_s", 0.5),
        hsv_v=cfg.get("hsv_v", 0.4),
        degrees=cfg.get("degrees", 0.0),
        translate=cfg.get("translate", 0.1),
        scale=cfg.get("scale", 0.4),
        fliplr=cfg.get("fliplr", 0.5),
        mosaic=cfg.get("mosaic", 1.0),
        close_mosaic=cfg.get("close_mosaic", 10),
        patience=cfg.get("patience", 20),
        save_period=cfg.get("save_period", 10),
        project=os.path.join(ROOT, cfg.get("project", "runs")),
        name=cfg.get("name", "helmet_yolov8n"),
        exist_ok=True,
        val=cfg.get("val", True),
        plots=cfg.get("plots", True),
        resume=args.resume,
    )

    # 冒烟/短轮次训练只用于验证流程，不覆盖正式权重
    archive = cfg.get("epochs", 80) >= 10 and "smoke" not in str(cfg.get("name", ""))
    save_dir = getattr(model.trainer, "save_dir", None)
    if save_dir and archive:
        best = os.path.join(str(save_dir), "weights", "best.pt")
        if os.path.exists(best):
            os.makedirs(MODELS_DIR, exist_ok=True)
            dst = os.path.join(MODELS_DIR, "helmet_best.pt")
            shutil.copyfile(best, dst)
            print("[train] 最佳权重已归档: %s" % dst)
    elif save_dir:
        print("[train] 冒烟模式：权重保留在 %s，不覆盖 models/helmet_best.pt" %
              os.path.join(str(save_dir), "weights", "best.pt"))

    metrics = getattr(results, "results_dict", None) or {}
    if metrics:
        print("[train] 最终指标:")
        for k, v in metrics.items():
            print("   %-22s %.4f" % (k, v) if isinstance(v, float) else "   %s %s" % (k, v))


if __name__ == "__main__":
    main()
