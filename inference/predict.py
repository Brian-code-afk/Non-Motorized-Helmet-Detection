# -*- coding: utf-8 -*-
"""推理预测脚本（成员C）

用法:
  # 前置：权重放 models/helmet_best.pt，或用环境变量 HELMET_WEIGHTS 指定
  # 单张图片
  python inference/predict.py --source demo.jpg

  # 整个文件夹
  python inference/predict.py --source <图片目录> --conf 0.35

  # 视频
  python inference/predict.py --source road.mp4 --save-video

  # 只保留头盔违规（不戴头盔）目标
  python inference/predict.py --source demo.jpg --only no_helmet
"""
import argparse
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from configs import paths  # noqa: E402  —— 注入 ROOT 后才能导入

IMG_EXTS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")


def main():
    ap = argparse.ArgumentParser(description="YOLOv8 头盔检测推理")
    ap.add_argument("--weights", default=None,
                    help="为空则读 HELMET_WEIGHTS，再回退 models/helmet_best.pt")
    ap.add_argument("--source", required=True, help="图片/文件夹/视频路径")
    ap.add_argument("--out", default=os.path.join(ROOT, "runs", "predict"))
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--iou", type=float, default=0.45)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--only", default=None, help="只保留指定类别，如 no_helmet")
    ap.add_argument("--save-txt", action="store_true", help="同时保存 YOLO 格式结果")
    ap.add_argument("--save-json", action="store_true", help="保存检测明细 JSON")
    args = ap.parse_args()

    try:
        weights = paths.weights(args.weights)
    except RuntimeError as exc:
        sys.exit(str(exc))
    if not os.path.exists(args.source):
        sys.exit("找不到输入: %s" % args.source)

    from ultralytics import YOLO

    model = YOLO(weights)
    names = model.names
    keep_ids = None
    if args.only:
        want = {s.strip() for s in args.only.split(",")}
        keep_ids = [i for i, n in names.items() if n in want]
        if not keep_ids:
            sys.exit("类别名不存在: %s（可选: %s）" % (args.only, list(names.values())))
        print("[predict] 只保留类别: %s" % [names[i] for i in keep_ids])

    # 收集输入
    if os.path.isdir(args.source):
        files = sorted(p for p in glob.glob(os.path.join(args.source, "*"))
                       if os.path.splitext(p)[1].lower() in IMG_EXTS)
    else:
        files = [args.source]
    print("[predict] 待处理文件: %d" % len(files))

    os.makedirs(args.out, exist_ok=True)
    summary, details = [], []
    is_video = files and os.path.splitext(files[0])[1].lower() in (".mp4", ".avi", ".mov", ".mkv")

    results = model.predict(
        source=args.source if (is_video or os.path.isdir(args.source)) else files,
        conf=args.conf, iou=args.iou, imgsz=args.imgsz, device=args.device,
        classes=keep_ids, save=True, save_txt=args.save_txt, save_conf=args.save_txt,
        project=os.path.abspath(args.out), name="exp", exist_ok=True, verbose=False,
    )

    for r in results:
        path = os.path.basename(getattr(r, "path", "unknown"))
        boxes = []
        if r.boxes is not None and len(r.boxes) > 0:
            for b in r.boxes:
                cls_id = int(b.cls.item())
                boxes.append({
                    "class": names.get(cls_id, str(cls_id)),
                    "conf": round(float(b.conf.item()), 4),
                    "xyxy": [round(float(v), 1) for v in b.xyxy[0].tolist()],
                })
        cnt = {}
        for b in boxes:
            cnt[b["class"]] = cnt.get(b["class"], 0) + 1
        summary.append({"file": path, "objects": len(boxes), "count": cnt})
        details.append({"file": path, "detections": boxes})
        print("  %-40s 目标 %2d 个  %s" % (path[:40], len(boxes), cnt))

    saved_dir = str(results[0].save_dir) if results else args.out
    print("[predict] 可视化结果目录: %s" % saved_dir)

    if args.save_json:
        p = os.path.join(args.out, "detections.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"summary": summary, "details": details}, f, ensure_ascii=False, indent=2)
        print("[predict] 检测明细: %s" % p)

    total = sum(s["objects"] for s in summary)
    print("[predict] 合计 %d 张图 / %d 个目标" % (len(summary), total))


if __name__ == "__main__":
    main()
