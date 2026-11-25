# -*- coding: utf-8 -*-
"""按已有 labels 重建 YOLO 数据集（忽略原有 split 目录归属，按 stem 全局配对）

输入：
  images/{train,valid,test}/*.jpg   5001 张
  labels/{train,valid}/*.txt        360 个
输出：
  <out>/images/{train,valid,test}   硬链接，不占额外空间
  <out>/labels/{train,valid,test}
  <out>/data.yaml

用法（路径必须显式传入，或设置 HELMET_IMAGES / HELMET_DATA）:
  python tools/build_from_labels.py --desk <含 images/ 与 labels/ 的上级目录> --out <输出数据集目录> --ratio 0.8 0.1 0.1
"""
import argparse
import os
import random
import shutil

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp"}
SPLITS = ("train", "valid", "test")
CLASS_NAMES = ["helmet", "no_helmet"]


def link(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst):
        try:
            os.link(src, dst)
            return "hardlink"
        except OSError:
            shutil.copyfile(src, dst)
            return "copy"
    return "exists"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--desk", default=os.getenv("HELMET_IMAGES"),
                    help="含 images/ 与 labels/ 的上级目录；也可用环境变量 HELMET_IMAGES")
    ap.add_argument("--out", default=os.getenv("HELMET_DATA"),
                    help="输出数据集目录；也可用环境变量 HELMET_DATA（脚本会在其中生成 data.yaml）")
    ap.add_argument("--ratio", nargs=3, type=float, default=[0.8, 0.1, 0.1])
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    if not args.desk:
        ap.error("缺少 --desk：请传入含 images/ 与 labels/ 的上级目录，或设置 HELMET_IMAGES")
    if not args.out:
        ap.error("缺少 --out：请传入输出数据集目录，或设置 HELMET_DATA")

    img_root = os.path.join(args.desk, "images")
    lbl_root = os.path.join(args.desk, "labels")

    # 1. 图片索引：stem -> path
    idx = {}
    for sp in SPLITS:
        d = os.path.join(img_root, sp)
        if not os.path.isdir(d):
            continue
        for n in os.listdir(d):
            if os.path.splitext(n)[1].lower() in IMG_EXTS:
                idx.setdefault(os.path.splitext(n)[0], os.path.join(d, n))
    print("图片总数:", len(idx))

    # 2. 收集所有标签
    items = []
    for sp in ("train", "valid", "test"):
        ld = os.path.join(lbl_root, sp)
        if not os.path.isdir(ld):
            continue
        for n in os.listdir(ld):
            if not n.lower().endswith(".txt"):
                continue
            stem = os.path.splitext(n)[0]
            if stem not in idx:
                continue
            lp = os.path.join(ld, n)
            if os.path.getsize(lp) == 0:
                continue
            items.append((stem, idx[stem], lp))
    print("可用标注样本:", len(items))
    if not items:
        raise SystemExit("没有可配对的标注样本")

    # 3. 重新划分
    random.seed(args.seed)
    random.shuffle(items)
    n = len(items)
    n_tr = int(n * args.ratio[0])
    n_va = int(n * args.ratio[1])
    buckets = {
        "train": items[:n_tr],
        "valid": items[n_tr:n_tr + n_va],
        "test": items[n_tr + n_va:],
    }

    # 4. 写出
    stat = {"hardlink": 0, "copy": 0, "images": 0, "boxes": 0}
    for sp, its in buckets.items():
        os.makedirs(os.path.join(args.out, "images", sp), exist_ok=True)
        os.makedirs(os.path.join(args.out, "labels", sp), exist_ok=True)
        for stem, ip, lp in its:
            ext = os.path.splitext(ip)[1].lower()
            m = link(ip, os.path.join(args.out, "images", sp, stem + ext))
            if m in stat:
                stat[m] += 1
            shutil.copyfile(lp, os.path.join(args.out, "labels", sp, stem + ".txt"))
            stat["images"] += 1
            with open(lp, encoding="utf-8") as f:
                stat["boxes"] += sum(1 for ln in f if ln.strip())

    yaml_p = os.path.join(args.out, "data.yaml")
    with open(yaml_p, "w", encoding="utf-8") as f:
        f.write("# 由 tools/build_from_labels.py 生成\n")
        f.write("path: %s\ntrain: images/train\nval: images/valid\ntest: images/test\n" %
                args.out.replace("\\", "/"))
        f.write("nc: %d\nnames: %s\n" % (len(CLASS_NAMES), CLASS_NAMES))

    print("\n输出:", args.out)
    for sp, its in buckets.items():
        print("  %-5s %3d 张" % (sp, len(its)))
    print("  总计 %d 张 / %d 框 | 硬链接 %d 复制 %d"
          % (stat["images"], stat["boxes"], stat["hardlink"], stat["copy"]))
    print("  data.yaml:", yaml_p)


if __name__ == "__main__":
    main()
