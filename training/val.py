# -*- coding: utf-8 -*-
"""验证与评估脚本（成员B）

用法:
  python training/val.py                                  # 用默认权重和数据集
  python training/val.py --weights models/helmet_best.pt --split test
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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
    args = ap.parse_args()

    if not os.path.exists(args.weights):
        sys.exit("找不到权重文件: %s（请先训练或指定 --weights）" % args.weights)

    from ultralytics import YOLO

    model = YOLO(args.weights)
    metrics = model.val(data=args.data, split=args.split, imgsz=args.imgsz,
                        batch=args.batch, device=args.device, conf=args.conf, iou=args.iou)

    names = model.names
    print("=" * 56)
    print("验证集: %s   图片数: %d" % (args.split, len(metrics.speed) and getattr(metrics, "seen", 0)))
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
        "weights": args.weights,
        "split": args.split,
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
