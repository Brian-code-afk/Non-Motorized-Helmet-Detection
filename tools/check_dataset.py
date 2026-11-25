# -*- coding: utf-8 -*-
"""数据集自检：统计图片与标注的配对情况。

用法（--images 必须显式传入，或设置环境变量 HELMET_IMAGES）:
    python tools/check_dataset.py --images <图片根目录>      # 子目录 train/valid/test
    $env:HELMET_IMAGES = "<图片根目录>"; python tools/check_dataset.py

输出每个 split 的：
    - 图片数量
    - 同名 .txt 标签数量（YOLO 格式）
    - 空标签文件数量
    - 缺失标签的图片数量
"""
import argparse
import os
from collections import Counter

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def scan(split_dir):
    imgs, txts, empties, missing = [], [], 0, []
    if not os.path.isdir(split_dir):
        return None
    for name in sorted(os.listdir(split_dir)):
        p = os.path.join(split_dir, name)
        if not os.path.isfile(p):
            continue
        ext = os.path.splitext(name)[1].lower()
        if ext in IMG_EXT:
            imgs.append(p)
    for p in imgs:
        stem = os.path.splitext(p)[0]
        lb = stem + ".txt"
        if os.path.exists(lb):
            txts.append(lb)
            if os.path.getsize(lb) == 0:
                empties += 1
        else:
            missing.append(p)
    return {
        "images": len(imgs),
        "labels": len(txts),
        "empty_labels": empties,
        "missing": len(missing),
        "missing_sample": missing[:5],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", default=os.getenv("HELMET_IMAGES"),
                    help="图片根目录（含 train/valid/test）；也可用环境变量 HELMET_IMAGES")
    args = ap.parse_args()
    if not args.images:
        ap.error("缺少 --images：请传入图片根目录，或设置环境变量 HELMET_IMAGES")

    print("数据集根目录:", args.images)
    total_img = total_lb = 0
    for split in ("train", "valid", "val", "test"):
        d = os.path.join(args.images, split)
        if not os.path.isdir(d):
            continue
        st = scan(d)
        total_img += st["images"]
        total_lb += st["labels"]
        print("\n[%s]" % split)
        print("  图片        : %d" % st["images"])
        print("  YOLO 标签   : %d" % st["labels"])
        print("  空标签文件  : %d" % st["empty_labels"])
        print("  缺标签图片  : %d" % st["missing"])
        if st["missing_sample"]:
            print("  示例:", ", ".join(os.path.basename(x) for x in st["missing_sample"]))

    print("\n===== 汇总 =====")
    print("图片总数: %d, 标签总数: %d" % (total_img, total_lb))
    if total_img == 0:
        print("结论: 没有找到图片，请检查 --images 路径")
    elif total_lb == 0:
        print("结论: 【缺少标注】没有任何 YOLO 格式 .txt 标签，无法进行监督式目标检测训练")
    elif total_lb < total_img:
        print("结论: 标注不完整，有 %d 张图缺标签（ultralytics 会跳过这些图）" % (total_img - total_lb))
    else:
        print("结论: 标注齐全，可以开始训练")


if __name__ == "__main__":
    main()
