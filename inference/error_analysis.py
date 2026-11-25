# -*- coding: utf-8 -*-
"""错误分析脚本（成员C，基于 FiftyOne）

把验证集预测结果导入 FiftyOne，按「误检 / 漏检 / 小目标」筛选，定位模型弱点。
依赖: pip install fiftyone（体积较大，可选装）

用法:
  python inference/error_analysis.py --weights models/helmet_best.pt --data D:/helmet_yolo/dataset_2cls
  python inference/error_analysis.py --launch     # 打开 FiftyOne App 可视化
"""
import argparse
import glob
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser(description="头盔检测错误分析")
    ap.add_argument("--weights", default=os.path.join(ROOT, "models", "helmet_best.pt"))
    ap.add_argument("--data", default="D:/helmet_yolo/dataset_2cls", help="数据集根目录")
    ap.add_argument("--split", default="valid")
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--dataset-name", default="helmet_valid")
    ap.add_argument("--launch", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(args.weights):
        sys.exit("找不到权重: %s" % args.weights)

    try:
        import fiftyone as fo
    except ImportError:
        sys.exit("未安装 fiftyone：pip install fiftyone（体积较大，按需安装）")

    from ultralytics import YOLO

    img_dir = os.path.join(args.data, "images", args.split)
    lbl_dir = os.path.join(args.data, "labels", args.split)
    imgs = sorted(glob.glob(os.path.join(img_dir, "*")))
    if not imgs:
        sys.exit("未找到图片: %s" % img_dir)

    model = YOLO(args.weights)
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
    print("已导入 %d 张图片" % len(samples))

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
    # 供下方 sort_by("eval_fp", ...) 筛选误检样本使用。
    # 注意口径差异：FiftyOne 的 mAP 默认在 IoU=0.50:0.95（步长0.05）上求平均，与
    # training/val.py 报告的 mAP50 数值不同、但量级应一致；对不上时先核对 IoU 口径。
    eval_res = dataset.evaluate_detections(
        "predictions", gt_field="ground_truth", eval_key="eval", compute_mAP=True)
    print("mAP(IoU 0.50:0.95): %.4f" % eval_res.mAP())

    view = dataset.sort_by("eval_fp", reverse=True).limit(50)
    print("误检最多的样本已生成视图（eval_fp 降序前 50）")

    if args.launch:
        session = fo.launch_app(dataset, remote=False)
        session.wait()


if __name__ == "__main__":
    main()
