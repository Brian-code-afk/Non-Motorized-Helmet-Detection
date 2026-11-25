# 正式训练指南（GPU / Colab / Kaggle）

对应 P0-3：**当前 `models/helmet_best.pt` 是演示级权重（1000 张 / 12 轮 / 416px，mAP50 ≈ 0.414），
`configs/train_config.yml` 里的正式配置（全量 4950 张 / 80 轮 / 640px）尚未执行。**
本文档给出在没有独显的机器上把正式训练跑完的最省事路径，以及验收口径。

---

## 1. 先判断算力

| 方案 | 适用 | 说明 |
|---|---|---|
| 本机 CPU | 只适合冒烟 3 轮 | 全量 640 在 CPU 上要十几小时以上，不要硬跑 |
| Colab 免费 T4 | 推荐，零成本 | 单次会话有时长限制，配合 `save_period` + 断点续训 |
| Kaggle 免费 GPU | 推荐，额度更宽松 | 每周 30 小时左右，适合一次跑完 80 轮 |
| 队友的游戏本 | 有独显就用 | 本地跑最省心，注意把数据和权重放同盘 |

> 不要在本机把 `epochs` 直接改成 80 就开跑——CPU 上大概率跑到一半被中断。

---

## 2. Colab / Kaggle 跑通流程

1. **打包数据**：把预处理后的 YOLO 数据集目录（`images/` + `labels/` + `data.yaml`）压成 zip。
   `data.yaml` 里的 `path` 是原来那台机器的绝对路径，上传后必须改成本机路径（或直接删掉 `path` 行，
   ultralytics 会按 `data.yaml` 所在目录解析相对路径）。
2. **上传**：Colab 挂 Google Drive / Kaggle 用 Datasets 挂载，解压到 `/content/dataset_2cls` 之类的位置。
3. **装依赖**：`pip install -q ultralytics`（Colab 与 Kaggle 都自带 torch + CUDA）。
4. **拉代码**：`git clone` 本仓库，或只上传 `training/`、`configs/`、`inference/` 三个目录。
5. **改配置**（二选一）：
   - 环境变量：`export HELMET_DATA=/content/dataset_2cls/data.yaml`
   - 命令行：`python training/train.py --data /content/dataset_2cls/data.yaml --device 0 --batch 32`
6. **开跑**：

   ```bash
   python training/train.py --device 0 --batch 32 --epochs 80 --imgsz 640 --name helmet_formal
   ```

   Colab 单次可能跑不完 80 轮，把 `save_period` 设为 10（默认已是 10），产物留在 `runs/`；
   中断后加 `--resume` 从 `last.pt` 继续。
7. **取回产物**：下载 `runs/helmet_formal/weights/best.pt` 和整个 `runs/helmet_formal/` 目录
   （里面 `confusion_matrix.png`、`PR_curve.png`、`results.png`、`val_batch*_pred.jpg` 就是论文要的图）。
8. **归档权重**：把 `best.pt` 放回本地 `models/helmet_best.pt`（这个文件不入库）。

---

## 3. 跑完立刻做这三件事

```bash
# 1) 在测试集上出正式指标（会写 runs/val_metrics.json）
python training/val.py --split test --imgsz 640

# 2) 错误分析（可选，FiftyOne 出误检/漏检案例图）
python inference/error_analysis.py --split test --launch

# 3) 出一批预测效果图
python inference/predict.py --source <测试图片目录> --conf 0.25 --save-json
```

指标文件里只记文件名、不记绝对路径，可以直接贴进报告。

---

## 4. 验收标准（P0-3）

- `runs/val_metrics.json` 中 **mAP50 ≥ 0.5**；
- `no_helmet` 的 AP50 **明显高于演示级的 0.306**（目标 0.45+，具体看实际结果）；
- `docs/report.md` 第 6 章有「演示训练 vs 正式训练」前后对比表，两列都写清楚 epochs / 图片数 / imgsz；
- 论文里不得把 0.414 当成正式结果；若最终仍达不到 0.5，必须在第 6 章如实写差距与原因。

---

## 5. no_helmet 偏弱的两条常见原因

1. **样本失衡**：先数 `labels/*/*.txt` 里 0/1 两个类别的框数量（`notebooks/data_exploration.ipynb` 里有模板）。
   若 `no_helmet` 明显偏少，考虑过采样该类别图片或复制困难样本。
2. **小目标 + 遮挡**：未戴头盔的头部常被遮挡或很小，640px 比 416px 提升明显；
   再不行就换 `yolov8s`（`--model yolov8s.pt`），代价是推理慢一点。

把这两条的实测结论写进第 6 章讨论，比只报一个 mAP 数字有说服力。
