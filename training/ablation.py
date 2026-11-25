# -*- coding: utf-8 -*-
"""消融实验脚本（P1-6，成员C策划、B执行）

统一跑「从零训练 vs 迁移学习」「imgsz=416 vs 640」等对比组，
结果落盘 runs/ablation/<实验名>/val_metrics.json，并汇总 docs/images/ablation.csv。

用法（每组都是一次完整训练，建议 GPU 或挂夜跑）:
  python training/ablation.py                 # 跑全部 4 组
  python training/ablation.py --group scratch_pretrained
  python training/ablation.py --group imgsz --epochs 20   # 快速近似对比
"""
import argparse
import csv
import json
import os
import subprocess
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRAIN = os.path.join(ROOT, "training", "train.py")
VAL = os.path.join(ROOT, "training", "val.py")
OUT_ROOT = os.path.join(ROOT, "runs", "ablation")
CSV_OUT = os.path.join(ROOT, "docs", "images", "ablation.csv")

PRETRAINED = "yolov8n.pt"   # COCO 预训练（迁移学习）
SCRATCH = "yolov8n.yaml"    # 从零训练

# 实验矩阵：(组名, 实验名, 覆盖参数)
GROUPS = {
    "scratch_pretrained": [
        ("from_scratch", {"model": SCRATCH}),
        ("pretrained", {"model": PRETRAINED}),
    ],
    "imgsz": [
        ("imgsz416", {"model": PRETRAINED, "imgsz": 416}),
        ("imgsz640", {"model": PRETRAINED, "imgsz": 640}),
    ],
}


def run_one(exp, overrides, base_args):
    name = exp
    exp_dir = os.path.join(OUT_ROOT, name)
    os.makedirs(exp_dir, exist_ok=True)
    train_args = [sys.executable, TRAIN,
                  "--name", name, "--project", os.path.join("runs", "ablation", name)] + base_args
    for k, v in overrides.items():
        train_args += ["--%s" % k, str(v)]
    print("[ablation] 训练:", " ".join(train_args), flush=True)
    subprocess.run(train_args, check=True)

    weights = os.path.join(exp_dir, "helmet_yolov8n", "weights", "best.pt")
    if not os.path.exists(weights):
        weights = os.path.join(exp_dir, "weights", "best.pt")
    metrics_out = os.path.join(exp_dir, "val_metrics.json")
    subprocess.run([sys.executable, VAL, "--weights", weights,
                    "--split", "test", "--out", metrics_out], check=True)
    return metrics_out


def main():
    ap = argparse.ArgumentParser(description="头盔检测消融实验")
    ap.add_argument("--group", default=None, choices=sorted(GROUPS) + [None])
    ap.add_argument("--data", default=None)
    ap.add_argument("--epochs", type=int, default=None)
    ap.add_argument("--batch", type=int, default=None)
    ap.add_argument("--device", default=None)
    ap.add_argument("--workers", type=int, default=None)
    args = ap.parse_args()

    base_args = []
    for k in ("data", "epochs", "batch", "device", "workers"):
        v = getattr(args, k)
        if v is not None:
            base_args += ["--%s" % k, str(v)]

    todo = GROUPS.items() if args.group is None else [(args.group, GROUPS[args.group])]
    rows = []
    for gname, exps in todo:
        for exp, overrides in exps:
            out = run_one(exp, overrides, base_args)
            with open(out, encoding="utf-8") as f:
                m = json.load(f)
            rows.append({
                "group": gname, "experiment": exp,
                "mAP50": m["overall"]["mAP50"], "mAP50-95": m["overall"]["mAP50-95"],
                "precision": m["overall"]["precision"], "recall": m["overall"]["recall"],
            })

    os.makedirs(os.path.dirname(CSV_OUT), exist_ok=True)
    with open(CSV_OUT, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("[ablation] 汇总已写入: %s" % CSV_OUT)
    for r in rows:
        print("  %(group)s/%(experiment)s  mAP50=%(mAP50).4f  mAP50-95=%(mAP50-95).4f" % r)


if __name__ == "__main__":
    main()
