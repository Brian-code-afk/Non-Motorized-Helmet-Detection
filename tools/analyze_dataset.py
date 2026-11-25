# -*- coding: utf-8 -*-
"""数据集统计分析：类别分布 + 框尺度分布 + 样例预览图

对应 `docs/report.md` 第 4 章与第 6.4 节需要的配图：
  docs/images/class_distribution.png   类别框数 / 归一化框面积分布
  docs/images/dataset_preview.jpg      真值标注样例（3x2）

数据来源与训练脚本一致：只读 HELMET_DATA 指向的 data.yaml（或 --data 显式传入），
不依赖任何本机固定路径；图片按 data.yaml 的 split 目录解析。

用法:
  $env:HELMET_DATA = "<数据集目录>\\data.yaml"
  python tools/analyze_dataset.py
  python tools/analyze_dataset.py --data <data.yaml> --split train
"""
import argparse
import glob
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from configs import paths  # noqa: E402  —— 注入 ROOT 后才能导入

IMG_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
OUT_DIR = os.path.join(ROOT, "docs", "images")


def read_yaml_names(data_path):
    import yaml
    with open(data_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    names = cfg.get("names") or []
    if isinstance(names, dict):
        names = [names[i] for i in sorted(names)]
    return list(names)


def collect(data_path, split):
    """返回 (图片路径列表, 每个框的 (cls, area_norm))"""
    img_dir, lbl_dir = paths.split_dirs(data_path, split)
    imgs = sorted(p for p in glob.glob(os.path.join(img_dir, "*"))
                  if os.path.splitext(p)[1].lower() in IMG_EXTS)
    boxes = []
    paired = []
    for ip in imgs:
        lp = os.path.join(lbl_dir, os.path.splitext(os.path.basename(ip))[0] + ".txt")
        if not os.path.exists(lp):
            continue
        paired.append(ip)
        with open(lp, encoding="utf-8", errors="ignore") as f:
            for line in f:
                parts = line.split()
                if len(parts) < 5:
                    continue
                try:
                    cls = int(float(parts[0]))
                    w, h = float(parts[3]), float(parts[4])
                except ValueError:
                    continue
                boxes.append((cls, w * h))
    return imgs, paired, boxes


def plot_distribution(counts, areas, names, out_png):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))

    labels = [names[i] if i < len(names) else str(i) for i in range(len(names))]
    vals = [counts.get(i, 0) for i in range(len(names))]
    bars = axes[0].bar(labels, vals, color=["#2fb56b", "#e05252", "#3b7ddd"][:len(labels)])
    axes[0].set_title("Box count per class")
    axes[0].set_ylabel("boxes")
    for b, v in zip(bars, vals):
        axes[0].text(b.get_x() + b.get_width() / 2, v, str(v), ha="center", va="bottom", fontsize=9)

    colors = ["#2fb56b", "#e05252", "#3b7ddd"]
    for i, name in enumerate(labels):
        sub = [a * 100 for c, a in areas if c == i]
        if sub:
            axes[1].hist(sub, bins=20, range=(0, 100), alpha=0.55,
                         label="%s (n=%d)" % (name, len(sub)),
                         color=colors[i % 3])
    axes[1].set_title("Box area distribution (normalized, %)")
    axes[1].set_xlabel("box area / image area (%)")
    axes[1].set_ylabel("boxes")
    axes[1].legend(fontsize=8)

    fig.tight_layout()
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    fig.savefig(out_png, dpi=150)
    plt.close(fig)
    print("已生成:", out_png)


def plot_preview(paired, data_path, names, out_jpg, n=6, seed=0):
    from PIL import Image, ImageDraw, ImageFont

    if not paired:
        print("[warn] 没有可用的图文配对样本，跳过样例预览图")
        return
    random.seed(seed)
    picks = random.sample(paired, min(n, len(paired)))
    _, lbl_dir = paths.split_dirs(data_path, "train")

    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 18)
    except Exception:
        try:
            font = ImageFont.truetype("arialbd.ttf", 18)
        except Exception:
            font = ImageFont.load_default()

    colors = {0: (0, 200, 90), 1: (230, 50, 50), 2: (50, 120, 240)}
    tiles = []
    for ip in picks:
        with Image.open(ip) as im:
            W, H = im.size
            img = im.convert("RGB").resize((512, 512))
        dr = ImageDraw.Draw(img)
        lp = os.path.join(lbl_dir, os.path.splitext(os.path.basename(ip))[0] + ".txt")
        if os.path.exists(lp):
            for line in open(lp, encoding="utf-8", errors="ignore"):
                p = line.split()
                if len(p) < 5:
                    continue
                c = int(float(p[0]))
                cx, cy, w, h = (float(v) for v in p[1:5])
                x1, y1 = (cx - w / 2) * 512, (cy - h / 2) * 512
                x2, y2 = (cx + w / 2) * 512, (cy + h / 2) * 512
                col = colors.get(c, (255, 255, 0))
                dr.rectangle([x1, y1, x2, y2], outline=col, width=3)
                label = names[c] if c < len(names) else str(c)
                dr.text((x1 + 2, max(0, y1 - 20)), label, fill=col, font=font)
        tiles.append(img)

    canvas = Image.new("RGB", (512 * 3, 512 * 2), (255, 255, 255))
    for i, t in enumerate(tiles[:6]):
        canvas.paste(t, ((i % 3) * 512, (i // 3) * 512))
    os.makedirs(os.path.dirname(out_jpg), exist_ok=True)
    canvas.save(out_jpg, quality=90)
    print("已生成:", out_jpg)


def main():
    ap = argparse.ArgumentParser(description="头盔数据集统计分析")
    ap.add_argument("--data", default=None, help="data.yaml 路径；为空则读 HELMET_DATA")
    ap.add_argument("--split", default="train", choices=["train", "val", "valid", "test"])
    ap.add_argument("--out", default=OUT_DIR)
    ap.add_argument("--preview-n", type=int, default=6)
    args = ap.parse_args()

    try:
        data_path = paths.data_yaml(args.data)
    except RuntimeError as exc:
        sys.exit(str(exc))

    names = read_yaml_names(data_path)
    print("data.yaml:", data_path)
    print("类别:", names)

    all_counts = {}
    all_areas = []
    for sp in ("train", "valid", "test"):
        try:
            imgs, paired, boxes = collect(data_path, sp)
        except RuntimeError as exc:
            print("[skip] %s: %s" % (sp, exc))
            continue
        cnt = {}
        for c, a in boxes:
            cnt[c] = cnt.get(c, 0) + 1
        all_areas += [(c, a) for c, a in boxes] if sp == args.split else []
        for c, v in cnt.items():
            all_counts[c] = all_counts.get(c, 0) + v
        print("%-6s 图片 %5d / 有标注 %5d / 框 %6d  %s" %
              (sp, len(imgs), len(paired), len(boxes),
               {names[c] if c < len(names) else c: cnt[c] for c in cnt}))

    if not all_areas:
        _, _, boxes = collect(data_path, args.split)
        all_areas = boxes

    plot_distribution(all_counts, all_areas, names,
                      os.path.join(args.out, "class_distribution.png"))

    _, paired, _ = collect(data_path, "train")
    plot_preview(paired, data_path, names,
                 os.path.join(args.out, "dataset_preview.jpg"), n=args.preview_n)


if __name__ == "__main__":
    main()
