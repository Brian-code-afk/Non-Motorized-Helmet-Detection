# -*- coding: utf-8 -*-
"""VOC 标注 -> YOLO 数据集（含清洗）

功能:
  1. 图片可读性校验、XML 解析校验
  2. MD5 去重
  3. 越界框裁剪、退化框（<2px）剔除
  4. 类别映射（支持 2 类 / 3 类两种目标）
  5. train/valid/test 按比例随机划分
  6. 生成 data.yaml、统计报告、样本预览图

用法:
  python data/scripts/prepare_yolo.py \
      --src D:/helmet_yolo/raw/helmetdataset \
      --out D:/helmet_yolo/dataset_2cls \
      --classes 2 --hardlink

类别约定:
  2 类（默认，符合项目目标）: 0=helmet, 1=no_helmet   （two_wheeler 丢弃）
  3 类（更完整的检测）:        0=helmet, 1=no_helmet, 2=two_wheeler
"""
import argparse
import glob
import hashlib
import io
import os
import random
import shutil
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

SRC_TO_TARGET_2 = {"helmet": 0, "without_helmet": 1, "no_helmet": 1}
SRC_TO_TARGET_3 = {"helmet": 0, "without_helmet": 1, "two_wheeler": 2}
NAMES_2 = ["helmet", "no_helmet"]
NAMES_3 = ["helmet", "no_helmet", "two_wheeler"]
IMG_EXTS = (".jpg", ".jpeg", ".png", ".bmp")
CLASS_COLORS = {0: (0, 200, 90), 1: (230, 50, 50), 2: (50, 120, 240)}


def md5_of(path, limit=4 * 1024 * 1024):
    h = hashlib.md5()
    with open(path, "rb") as f:
        h.update(f.read(limit))
    return h.hexdigest()


def parse_voc(xml_path, mapping, width, height):
    """解析单个 VOC XML，返回 [(cls, x1, y1, x2, y2)] 及修正计数"""
    boxes, clamped, dropped = [], 0, 0
    root = ET.parse(xml_path).getroot()
    for obj in root.iter("object"):
        name_el = obj.find("name")
        bb = obj.find("bndbox")
        if name_el is None or bb is None:
            continue
        name = (name_el.text or "").strip()
        if name not in mapping:
            continue
        try:
            coords = {k: int(float(bb.find(k).text)) for k in ("xmin", "ymin", "xmax", "ymax")}
        except Exception:
            dropped += 1
            continue
        x1, y1 = coords["xmin"], coords["ymin"]
        x2, y2 = coords["xmax"], coords["ymax"]
        cx1, cy1 = max(0, x1), max(0, y1)
        cx2, cy2 = min(width, x2), min(height, y2)
        if (cx1, cy1, cx2, cy2) != (x1, y1, x2, y2):
            clamped += 1
        if cx2 - cx1 < 2 or cy2 - cy1 < 2:
            dropped += 1
            continue
        boxes.append((mapping[name], cx1, cy1, cx2, cy2))
    return boxes, clamped, dropped


def link_or_copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst):
        return
    try:
        os.link(src, dst)          # 同盘硬链接，不额外占空间
    except OSError:
        shutil.copyfile(src, dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="VOC 数据集根目录（含 Annotations/ 与 JPEGImages/）")
    ap.add_argument("--out", required=True, help="输出 YOLO 数据集目录")
    ap.add_argument("--classes", type=int, default=2, choices=[2, 3])
    ap.add_argument("--train", type=float, default=0.8)
    ap.add_argument("--val", type=float, default=0.1)
    ap.add_argument("--test", type=float, default=0.1)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--hardlink", action="store_true", help="图片用硬链接而非复制（同盘省空间）")
    ap.add_argument("--limit", type=int, default=0, help="只处理前 N 张，用于快速验证")
    args = ap.parse_args()

    mapping = SRC_TO_TARGET_2 if args.classes == 2 else SRC_TO_TARGET_3
    names = NAMES_2 if args.classes == 2 else NAMES_3
    random.seed(args.seed)

    img_dir = os.path.join(args.src, "JPEGImages")
    ann_dir = os.path.join(args.src, "Annotations")
    if not os.path.isdir(img_dir):
        # 兼容 src 直接就是图片目录
        img_dir = args.src
    xml_index = {os.path.splitext(os.path.basename(p))[0]: p
                 for p in glob.glob(os.path.join(ann_dir, "*.xml"))}

    for sp in ("train", "valid", "test"):
        os.makedirs(os.path.join(args.out, "images", sp), exist_ok=True)
        os.makedirs(os.path.join(args.out, "labels", sp), exist_ok=True)

    stat = {"dup": 0, "broken": 0, "bad_xml": 0, "no_pair": 0, "no_box": 0,
            "clamped": 0, "dropped": 0, "kept": 0, "boxes": 0}
    per_class = {n: 0 for n in names}
    seen, samples = {}, []

    imgs = sorted(p for p in glob.glob(os.path.join(img_dir, "*"))
                  if os.path.splitext(p)[1].lower() in IMG_EXTS)
    if args.limit:
        random.shuffle(imgs)
        imgs = imgs[:args.limit]

    for ip in imgs:
        stem = os.path.splitext(os.path.basename(ip))[0]
        xp = xml_index.get(stem)
        if xp is None:
            stat["no_pair"] += 1
            continue
        digest = md5_of(ip)
        if digest in seen:
            stat["dup"] += 1
            continue
        seen[digest] = stem
        try:
            with Image.open(ip) as im:
                im.verify()
            with Image.open(ip) as im:
                W, H = im.size
        except Exception:
            stat["broken"] += 1
            continue
        try:
            boxes, clamped, dropped = parse_voc(xp, mapping, W, H)
        except Exception:
            stat["bad_xml"] += 1
            continue
        stat["clamped"] += clamped
        stat["dropped"] += dropped
        if not boxes:
            stat["no_box"] += 1
            continue
        samples.append((ip, stem, W, H, boxes))
        stat["kept"] += 1
        stat["boxes"] += len(boxes)
        for b in boxes:
            per_class[names[b[0]]] += 1

    random.shuffle(samples)
    n = len(samples)
    n_tr = int(n * args.train)
    n_va = int(n * args.val)
    splits = {"train": samples[:n_tr],
              "valid": samples[n_tr:n_tr + n_va],
              "test": samples[n_tr + n_va:]}

    for sp, items in splits.items():
        for ip, stem, W, H, boxes in items:
            ext = os.path.splitext(ip)[1].lower()
            dst_img = os.path.join(args.out, "images", sp, stem + ext)
            if args.hardlink:
                link_or_copy(ip, dst_img)
            else:
                shutil.copyfile(ip, dst_img)
            lines = []
            for cls, x1, y1, x2, y2 in boxes:
                cx, cy = (x1 + x2) / 2 / W, (y1 + y2) / 2 / H
                bw, bh = (x2 - x1) / W, (y2 - y1) / H
                lines.append("%d %.6f %.6f %.6f %.6f" % (cls, cx, cy, bw, bh))
            io.open(os.path.join(args.out, "labels", sp, stem + ".txt"), "w",
                    encoding="utf-8").write("\n".join(lines))

    yaml_path = os.path.join(args.out, "data.yaml")
    io.open(yaml_path, "w", encoding="utf-8").write(
        "path: %s\ntrain: images/train\nval: images/valid\ntest: images/test\n"
        "nc: %d\nnames: %s\n" % (args.out.replace("\\", "/"), len(names), names))

    print("=" * 50)
    print("保留图片: %d  标注框: %d" % (stat["kept"], stat["boxes"]))
    print("去重: %d  损坏: %d  XML错误: %d  无标注: %d  无有效框: %d" %
          (stat["dup"], stat["broken"], stat["bad_xml"], stat["no_pair"], stat["no_box"]))
    print("越界裁剪: %d  退化框剔除: %d" % (stat["clamped"], stat["dropped"]))
    print("类别分布: %s" % per_class)
    print("划分: %s" % {k: len(v) for k, v in splits.items()})
    print("data.yaml: %s" % yaml_path)

    # 样本预览
    picks = [s for s in samples if len(s[4]) >= 2][:6] or samples[:6]
    if picks:
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 20)
        except Exception:
            font = ImageFont.load_default()
        tiles = []
        for ip, stem, W, H, boxes in picks:
            img = Image.open(ip).convert("RGB").resize((512, 512))
            dr = ImageDraw.Draw(img)
            sx, sy = 512 / W, 512 / H
            for cls, x1, y1, x2, y2 in boxes[:15]:
                col = CLASS_COLORS.get(cls, (255, 255, 0))
                dr.rectangle([x1 * sx, y1 * sy, x2 * sx, y2 * sy], outline=col, width=4)
                dr.text((x1 * sx + 2, max(0, y1 * sy - 22)), names[cls], fill=col, font=font)
            tiles.append(img)
        canvas = Image.new("RGB", (512 * 3, 512 * 2), (255, 255, 255))
        for i, t in enumerate(tiles[:6]):
            canvas.paste(t, ((i % 3) * 512, (i // 3) * 512))
        prev = os.path.join(args.out, "preview.jpg")
        canvas.save(prev, quality=88)
        print("样本预览: %s" % prev)


if __name__ == "__main__":
    main()
