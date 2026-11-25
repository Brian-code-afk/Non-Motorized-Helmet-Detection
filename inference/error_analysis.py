# -*- coding: utf-8 -*-
"""错误分析脚本（成员C，基于 FiftyOne）

把验证集预测结果导入 FiftyOne，按「误检 / 漏检 / 小目标」筛选，定位模型弱点。
依赖: pip install fiftyone（体积较大，可选装）

用法:
  # 前置：HELMET_DATA 指向预处理生成的 data.yaml（脚本从中读数据集根目录）
  python inference/error_analysis.py
  python inference/error_analysis.py --split test
  python inference/error_analysis.py --launch            # 打开 FiftyOne App 可视化

路径规则（详见 configs/paths.py）:
  --weights 为空时读 HELMET_WEIGHTS，再回退 models/helmet_best.pt
  --data    为空时读 HELMET_DATA（可以给 data.yaml，也可以直接给数据集目录）
"""
import argparse
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from configs import paths  # noqa: E402  —— 注入 ROOT 后才能导入


def main():
    ap = argparse.ArgumentParser(description="头盔检测错误分析")
    ap.add_argument("--weights", default=None, help="为空则读 HELMET_WEIGHTS，再回退 models/helmet_best.pt")
    ap.add_argument("--data", default=None, help="data.yaml 或数据集根目录；为空则读 HELMET_DATA")
    ap.add_argument("--split", default="valid")
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--dataset-name", default="helmet_valid")
    ap.add_argument("--launch", action="store_true")
    args = ap.parse_args()

    try:
        weights = paths.weights(args.weights)
        data_root = paths.dataset_root(args.data)
    except RuntimeError as exc:
        sys.exit(str(exc))

    try:
        import fiftyone as fo
    except ImportError:
        sys.exit("未安装 fiftyone：pip install fiftyone（体积较大，按需安装）")

    from ultralytics import YOLO

    img_dir = os.path.join(data_root, "images", args.split)
    lbl_dir = os.path.join(data_root, "labels", args.split)
    imgs = sorted(p for p in glob.glob(os.path.join(img_dir, "*"))
                  if os.path.splitext(p)[1].lower() in (".jpg", ".jpeg", ".png", ".bmp", ".webp"))
    if not imgs:
        sys.exit("未找到图片: %s\n  数据集根目录: %s\n  请确认 --split 与目录结构（images/<split>）。"
                 % (img_dir, data_root))

    model = YOLO(weights)
    names = model.names

    samples = []
    for p in imgs:
        sample = fo.Sample(filepath=p)
        # 真值
        lp = os.path.join(lbl_dir, os.path.splitext(os.path.basename(p))[0] + ".txt")
        gt = []
        if os.path.exists(lp):
            for line in open(lp, encoding="utf-8"):
                parts = line.split()
                if len(parts) < 5:
                    continue
                c = int(float(parts[0]))
                cx, cy, w, h = map(float, parts[1:5])
                gt.append(fo.Detection(
                    label=names.get(c, str(c)),
                    bounding_box=[cx - w / 2, cy - h / 2, w, h],
                ))
        sample["ground_truth"] = fo.Detections(detections=gt)
        samples.append(sample)

    dataset = fo.Dataset(args.dataset_name, overwrite=True)
    dataset.add_samples(samples)
    print("已导入 %d 张图片（%s）" % (len(samples), img_dir))

    # 批量预测
    results = model.predict(source=imgs, conf=args.conf, verbose=False)
    for sample, r in zip(samples, results):
        dets = []
        if r.boxes is not None:
            h, w = r.orig_shape
            for b in r.boxes:
                c = int(b.cls.item())
                x1, y1, x2, y2 = b.xyxy[0].tolist()
                dets.append(fo.Detection(
                    label=names.get(c, str(c)),
                    bounding_box=[x1 / w, y1 / h, (x2 - x1) / w, (y2 - y1) / h],
                    confidence=float(b.conf.item()),
                ))
        sample["predictions"] = fo.Detections(detections=dets)
        sample.save()

    # 只评估一次；eval_key 统一用 "eval"，评估后 FiftyOne 会生成 eval_tp/eval_fp/eval_fn 字段，
    # 供下方 sort_by("eval_fp", ...) 筛选误检样本使用。（重复评估会生成多余的 eval key，还白算一遍 mAP）
    # 注意口径差异：FiftyOne 的 mAP 默认在 IoU=0.50:0.95（步长0.05）上求平均，与
    # training/val.py 报告的 mAP50 数值不同、但量级应一致；对不上时先核对 IoU 口径。
    eval_res = dataset.evaluate_detections(
        "predictions", gt_field="ground_truth", eval_key="eval", compute_mAP=True)
    print("mAP(IoU 0.50:0.95): %.4f" % eval_res.mAP())

    view = dataset
    try:
        view = dataset.sort_by("eval_fp", reverse=True).limit(50)
        print("误检最多的样本已生成视图（eval_fp 降序前 50）")
    except Exception as exc:  # 不同 FiftyOne 版本的字段名可能不同，退化到全量视图
        print("[warn] 按 eval_fp 排序失败（%s），改用全量视图" % exc)

    if args.launch:
        session = fo.launch_app(view, remote=False)
        session.wait()


if __name__ == "__main__":
    main()
