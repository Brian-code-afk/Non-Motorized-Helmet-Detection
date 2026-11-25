# -*- coding: utf-8 -*-
"""一键训练：电动车/摩托车头盔检测（YOLOv8）

流程：
  1. 扫描图片目录，自动识别标注格式
       (a) 同目录同名 .txt（YOLO 格式）
       (b) 同级 labels/<split>/xxx.txt
       (c) 同级 ../Annotations/*.xml（VOC 格式，自动转 YOLO）
  2. 若无任何标注 -> 直接报错退出（检测训练必须有框标注）
  3. 构建标准 YOLO 目录（硬链接，不额外占空间）
  4. 生成 data.yaml，调用 ultralytics 在 GPU 上训练全量数据

用法（PyCharm 里直接右键 Run，或命令行）：
    python training/train_all_images.py
    python training/train_all_images.py --epochs 100 --batch 16 --device 0
    python training/train_all_images.py --images 你的图片根目录 --model yolov8s.pt

  也可用环境变量：HELMET_IMAGES 对应 --images，HELMET_DATA 对应 --out。
  正式的、走 configs/paths.py 的训练入口是 training/train.py；本脚本是「一键扫描+构建」的便利入口。
"""
import argparse
import glob
import os
import sys
import xml.etree.ElementTree as ET

import yaml

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SPLITS = ("train", "valid", "test")
# VOC 里的原始类别名 -> 目标类别（2 类）
VOC_NAMES = {"helmet": 0, "without_helmet": 1, "no_helmet": 1}
CLASS_NAMES = ["helmet", "no_helmet"]
COLORS = {0: (0, 200, 90), 1: (230, 50, 50)}


# ---------------------------------------------------------------- 标签探测
def list_images(d):
    if not os.path.isdir(d):
        return []
    return sorted(os.path.join(d, n) for n in os.listdir(d)
                  if os.path.splitext(n)[1].lower() in IMG_EXTS
                  and os.path.isfile(os.path.join(d, n)))


def detect_label_mode(root):
    """返回 ('txt'|'labels_dir'|'voc'|None, 统计信息)"""
    stats = {}
    any_txt = any_lbl_dir = any_voc = False

    for sp in SPLITS:
        sd = os.path.join(root, sp)
        imgs = list_images(sd)
        n_txt = sum(1 for p in imgs if os.path.exists(os.path.splitext(p)[0] + ".txt"))
        n_lbl = sum(1 for p in imgs
                    if os.path.exists(os.path.join(root, "labels", sp,
                                                   os.path.splitext(os.path.basename(p))[0] + ".txt")))
        stats[sp] = {"images": len(imgs), "same_dir_txt": n_txt, "labels_dir_txt": n_lbl}
        any_txt = any_txt or n_txt > 0
        any_lbl_dir = any_lbl_dir or n_lbl > 0

    # VOC：找 root 的上级/同级 Annotations
    for cand in (os.path.join(os.path.dirname(root), "Annotations"),
                 os.path.join(root, "Annotations"),
                 os.path.join(os.path.dirname(root), "annotations")):
        if os.path.isdir(cand) and glob.glob(os.path.join(cand, "*.xml")):
            any_voc = True
            stats["voc_dir"] = cand
            break

    if any_txt:
        return "txt", stats
    if any_lbl_dir:
        return "labels_dir", stats
    if any_voc:
        return "voc", stats
    return None, stats


# ---------------------------------------------------------------- VOC 解析
def parse_voc(xml_path, W, H):
    """返回 [(cls, cx, cy, bw, bh)]（已归一化，已裁剪越界）"""
    out = []
    try:
        root = ET.parse(xml_path).getroot()
    except Exception:
        return out
    for obj in root.iter("object"):
        nm = obj.find("name")
        bb = obj.find("bndbox")
        if nm is None or bb is None:
            continue
        name = (nm.text or "").strip()
        if name not in VOC_NAMES:
            continue
        try:
            x1 = float(bb.find("xmin").text)
            y1 = float(bb.find("ymin").text)
            x2 = float(bb.find("xmax").text)
            y2 = float(bb.find("ymax").text)
        except Exception:
            continue
        x1, y1 = max(0.0, x1), max(0.0, y1)
        x2, y2 = min(W, x2), min(H, y2)
        if x2 - x1 < 2 or y2 - y1 < 2:
            continue
        out.append((VOC_NAMES[name],
                    (x1 + x2) / 2 / W, (y1 + y2) / 2 / H,
                    (x2 - x1) / W, (y2 - y1) / H))
    return out


def img_size(p):
    from PIL import Image
    with Image.open(p) as im:
        return im.size


# ---------------------------------------------------------------- 数据集构建
def link_or_copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst):
        return "skip"
    try:
        os.link(src, dst)   # 同盘硬链接：不复制、不占额外空间
        return "hardlink"
    except OSError:
        import shutil
        shutil.copyfile(src, dst)
        return "copy"


def build_dataset(root, out_root, mode):
    """把 root/<split>/*.jpg 组装成 out_root/images|labels/<split>"""
    for sp in SPLITS:
        os.makedirs(os.path.join(out_root, "images", sp), exist_ok=True)
        os.makedirs(os.path.join(out_root, "labels", sp), exist_ok=True)

    report = {"kept": 0, "no_label": 0, "no_box": 0, "boxes": 0, "hardlink": 0, "copy": 0}
    for sp in SPLITS:
        for ip in list_images(os.path.join(root, sp)):
            stem = os.path.splitext(os.path.basename(ip))[0]
            ext = os.path.splitext(ip)[1].lower()

            # ---- 取标签 ----
            if mode == "txt":
                lp = os.path.splitext(ip)[0] + ".txt"
            elif mode == "labels_dir":
                lp = os.path.join(root, "labels", sp, stem + ".txt")
            else:  # voc
                lp = os.path.join(root, "Annotations", stem + ".xml")

            if not os.path.exists(lp):
                if mode == "voc":
                    voc_dir = detect_label_mode(root)[1].get("voc_dir")
                    if voc_dir:
                        lp = os.path.join(voc_dir, stem + ".xml")
                if not os.path.exists(lp):
                    report["no_label"] += 1
                    continue

            # ---- 统一成 YOLO 行 ----
            lines = []
            if mode == "voc":
                W, H = img_size(ip)
                lines = ["%d %.6f %.6f %.6f %.6f" % b for b in parse_voc(lp, W, H)]
            else:
                with open(lp, "r", encoding="utf-8", errors="ignore") as f:
                    lines = [ln.strip() for ln in f if ln.strip()]
            if not lines:
                report["no_box"] += 1
                continue

            dst_img = os.path.join(out_root, "images", sp, stem + ext)
            mode_link = link_or_copy(ip, dst_img)
            if mode_link in report:
                report[mode_link] += 1

            with open(os.path.join(out_root, "labels", sp, stem + ".txt"),
                      "w", encoding="utf-8") as f:
                f.write("\n".join(lines))

            report["kept"] += 1
            report["boxes"] += len(lines)

    return report


def write_data_yaml(out_root):
    p = os.path.join(out_root, "data.yaml")
    cfg = {
        "path": out_root.replace("\\", "/"),
        "train": "images/train",
        "val": "images/valid",
        "test": "images/test",
        "nc": len(CLASS_NAMES),
        "names": CLASS_NAMES,
    }
    with open(p, "w", encoding="utf-8") as f:
        yaml.safe_dump(cfg, f, allow_unicode=True, sort_keys=False)
    return p


# ---------------------------------------------------------------- 主流程
def main():
    ap = argparse.ArgumentParser(description="头盔检测 YOLOv8 一键训练")
    ap.add_argument("--images", default=os.getenv("HELMET_IMAGES"),
                    help="图片根目录，子目录为 train/valid/test")
    ap.add_argument("--out", default=os.getenv("HELMET_DATA"),
                    help="构建出的 YOLO 数据集目录（建议与图片同盘，可用硬链接）")
    ap.add_argument("--model", default="yolov8n.pt", help="预训练权重，正式训练可用 yolov8s.pt")
    ap.add_argument("--epochs", type=int, default=100)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--device", default="0", help="GPU 编号，0 表示第一块 GPU；'cpu' 表示用 CPU")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--name", default="helmet_gpu")
    ap.add_argument("--check-only", action="store_true", help="只检查标注，不训练")
    args = ap.parse_args()

    print("=" * 60)
    if not args.images:
        ap.error("缺少 --images：请传入图片根目录（含 train/valid/test），或设置环境变量 HELMET_IMAGES")
    if not args.out:
        ap.error("缺少 --out：请传入输出数据集目录，或设置环境变量 HELMET_DATA")
    print("图片目录:", args.images)
    if not os.path.isdir(args.images):
        sys.exit("目录不存在: %s" % args.images)

    mode, stats = detect_label_mode(args.images)
    print("\n[标注探测]")
    for sp in SPLITS:
        s = stats.get(sp, {})
        print("  %-5s 图片 %5d | 同目录txt %5d | labels目录txt %5d" %
              (sp, s.get("images", 0), s.get("same_dir_txt", 0), s.get("labels_dir_txt", 0)))
    if "voc_dir" in stats:
        print("  VOC Annotations:", stats["voc_dir"])

    if mode is None:
        print("\n" + "!" * 60)
        print("【问题】没有找到任何标注文件，无法进行目标检测训练。")
        print("需要以下任意一种标注：")
        print("  1) 每张图同名 .txt（YOLO 格式，行内容: 类别 cx cy w h，均为 0~1）")
        print("  2) labels/train|valid|test/ 下的同名 .txt")
        print("  3) VOC 格式的 Annotations/*.xml（本项目可自动转换）")
        print("\n请把原始数据集的标注文件夹放到以下任一位置（相对 --images 所在目录）:")
        print("  <图片根目录的上一级>/Annotations   或   <图片根目录>/Annotations")
        print("或者把 --images 换成含 labels/ 的完整 YOLO 数据集目录，然后重跑本脚本。")
        print("!" * 60)
        sys.exit(1)

    print("\n[标注格式]", mode)

    print("\n[构建数据集] ->", args.out)
    rep = build_dataset(args.images, args.out, mode)
    print("  保留 %d 张 / %d 个框 | 跳过(无标注) %d | 跳过(空标注) %d | 硬链接 %d 复制 %d"
          % (rep["kept"], rep["boxes"], rep["no_label"], rep["no_box"],
             rep["hardlink"], rep["copy"]))

    if rep["kept"] == 0:
        sys.exit("没有可用的标注样本，无法训练")

    data_yaml = write_data_yaml(args.out)
    print("  data.yaml:", data_yaml)

    if args.check_only:
        print("\n--check-only：已停止，不启动训练。")
        return

    # ---- 训练 ----
    try:
        from ultralytics import YOLO
    except ImportError:
        sys.exit("缺少 ultralytics，请先: pip install ultralytics")

    import torch
    if args.device != "cpu" and not torch.cuda.is_available():
        print("[警告] CUDA 不可用，自动回退 CPU（会很慢）")
        args.device = "cpu"
    else:
        print("[GPU]", torch.cuda.get_device_name(0))

    print("\n[开始训练] model=%s epochs=%d imgsz=%d batch=%d device=%s"
          % (args.model, args.epochs, args.imgsz, args.batch, args.device))

    model = YOLO(args.model)
    model.train(
        data=data_yaml,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        device=args.device,
        workers=args.workers,
        optimizer="auto",
        lr0=0.01,
        lrf=0.01,
        patience=30,
        cache=False,
        plots=True,
        project=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "runs"),
        name=args.name,
        exist_ok=True,
    )

    save_dir = getattr(model.trainer, "save_dir", None)
    best = os.path.join(str(save_dir), "weights", "best.pt") if save_dir else None
    print("\n[完成] 训练产物:", save_dir)
    if best and os.path.exists(best):
        print("[完成] 最佳权重:", best)


if __name__ == "__main__":
    main()
