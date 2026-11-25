# -*- coding: utf-8 -*-
"""验证与评估脚本（成员B）

用法:
  python training/val.py                                  # 用默认权重和数据集
  python training/val.py --weights models/helmet_best.pt --split test

写出的 runs/val_metrics.json 附带 seed/imgsz/epochs 等元信息（P1-5），
保证每个指标能追溯到具体训练配置。
"""
import argparse
import json
import os
import sys
from datetime import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CFG = os.path.join(ROOT, "configs", "train_config.yml")


def load_train_config(path=DEFAULT_CFG):
    """读取训练配置，为 seed/epochs/imgsz 等元信息提供默认值。"""
    try:
        import yaml
        with open(path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}


def count_split_images(data_yaml, split):
    """从 data.yaml 找到该 split 的图片目录并统计图片数。"""
    import yaml
    try:
        with open(data_yaml, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f) or {}
        base = cfg.get("path") or os.path.dirname(os.path.abspath(data_yaml))
        rel = cfg.get(split) or cfg.get("val")
        if not rel:
            return 0
        d = rel if os.path.isabs(rel) else os.path.join(base, rel)
        exts = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
        return len([p for p in os.listdir(d) if p.lower().endswith(exts)])
    except Exception:
        return 0


def main():
    ap = argparse.ArgumentParser(description="YOLOv8 头盔检测验证")
    ap.add_argument("--weights", default=os.path.join(ROOT, "models", "helmet_best.pt"))
    ap.add_argument("--data", default=os.path.join(ROOT, "data.yaml"))
    ap.add_argument("--split", default="val", choices=["val", "test", "train"])
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--conf", type=float, default=0.001)
    ap.add_argument("--iou", type=float, default=0.6)
    ap.add_argument("--out", default=os.path.join(ROOT, "runs", "val_metrics.json"))
    ap.add_argument("--seed", type=int, default=None, help="留空则读 configs/train_config.yml")
    ap.add_argument("--epochs", type=int, default=None, help="训练该权重用的轮数，留空则读配置")
    args = ap.parse_args()

    tcfg = load_train_config()

    if not os.path.exists(args.weights):
        sys.exit("找不到权重文件: %s（请先训练或指定 --weights）" % args.weights)

    from ultralytics import YOLO

    model = YOLO(args.weights)
    metrics = model.val(data=args.data, split=args.split, imgsz=args.imgsz,
                        batch=args.batch, device=args.device, conf=args.conf, iou=args.iou,
                        project=os.path.join(ROOT, "runs"), name="val_%s" % args.split,
                        exist_ok=True)

    names = model.names
    nt = getattr(metrics, "nt_per_image", None)
    n_img = count_split_images(args.data, args.split) or (len(nt) if nt is not None else 0)
    print("=" * 56)
    print("验证集: %s   图片数: %d" % (args.split, n_img))
    print("%-14s %8s %8s %8s %8s" % ("类别", "P", "R", "mAP50", "mAP50-95"))
    for i, n in names.items():
        p, r = metrics.box.p[i], metrics.box.r[i]
        ap50, ap = metrics.box.ap50[i], metrics.box.ap[i]
        print("%-14s %8.4f %8.4f %8.4f %8.4f" % (n, p, r, ap50, ap))
    print("-" * 56)
    print("%-14s %8.4f %8.4f %8.4f %8.4f" %
          ("all", metrics.box.mp, metrics.box.mr, metrics.box.map50, metrics.box.map))

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    payload = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "weights": args.weights,
        "data": args.data,
        "split": args.split,
        # 元信息：训练时的种子/轮数/分辨率，用于复现与追溯（P1-5）
        "meta": {
            "seed": args.seed if args.seed is not None else tcfg.get("seed", 42),
            "epochs": args.epochs if args.epochs is not None else tcfg.get("epochs"),
            "imgsz": args.imgsz,
            "conf": args.conf,
            "iou": args.iou,
            "device": args.device,
        },
        "classes": {str(k): {
            "precision": float(metrics.box.p[i]),
            "recall": float(metrics.box.r[i]),
            "mAP50": float(metrics.box.ap50[i]),
            "mAP50-95": float(metrics.box.ap[i]),
        } for i, k in enumerate(names)},
        "overall": {
            "precision": float(metrics.box.mp),
            "recall": float(metrics.box.mr),
            "mAP50": float(metrics.box.map50),
            "mAP50-95": float(metrics.box.map),
        },
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print("指标已保存: %s" % args.out)


if __name__ == "__main__":
    main()
