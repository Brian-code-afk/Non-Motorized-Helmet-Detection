# -*- coding: utf-8 -*-
"""验证与评估脚本（成员B）

用法:
  # 前置：HELMET_DATA 指向预处理生成的 data.yaml
  python training/val.py                                  # 默认权重 models/helmet_best.pt
  python training/val.py --split test                     # 在测试集上算
  python training/val.py --weights runs/helmet_yolov8n/weights/best.pt --split test

路径规则（详见 configs/paths.py）:
  --weights 为空时读 HELMET_WEIGHTS，再回退 models/helmet_best.pt
  --data    为空时读 HELMET_DATA
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from configs import paths  # noqa: E402  —— 注入 ROOT 后才能导入

IMG_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")


def count_split_images(data_path, split):
    """统计该 split 的图片数，用于把指标和样本量一起打印出来。"""
    try:
        img_dir, _ = paths.split_dirs(data_path, split)
        if not os.path.isdir(img_dir):
            return 0
        return len([p for p in os.listdir(img_dir) if p.lower().endswith(IMG_EXTS)])
    except Exception:
        return 0


def main():
    ap = argparse.ArgumentParser(description="YOLOv8 头盔检测验证")
    ap.add_argument("--weights", default=None, help="为空则读 HELMET_WEIGHTS，再回退 models/helmet_best.pt")
    ap.add_argument("--data", default=None, help="data.yaml 路径；为空则读 HELMET_DATA")
    ap.add_argument("--split", default="val", choices=["val", "test", "train"])
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--conf", type=float, default=0.001)
    ap.add_argument("--iou", type=float, default=0.6)
    ap.add_argument("--out", default=os.path.join(ROOT, "runs", "val_metrics.json"))
    args = ap.parse_args()

    try:
        weights = paths.weights(args.weights)
        data_path = paths.data_yaml(args.data)
    except RuntimeError as exc:
        sys.exit(str(exc))

    from ultralytics import YOLO

    model = YOLO(weights)
    metrics = model.val(data=data_path, split=args.split, imgsz=args.imgsz,
                        batch=args.batch, device=args.device, conf=args.conf, iou=args.iou,
                        project=os.path.join(ROOT, "runs"), name="val_%s" % args.split,
                        exist_ok=True)

    names = model.names
    nt = getattr(metrics, "nt_per_image", None)
    n_img = count_split_images(data_path, args.split) or (len(nt) if nt is not None else 0)
    print("=" * 56)
    print("权重: %s" % weights)
    print("数据集: %s" % data_path)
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
        "weights": weights,
        # 只记录文件名，避免把某台机器的绝对路径写进指标文件
        "data_yaml": os.path.basename(data_path),
        "split": args.split,
        "images": n_img,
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
