# 非机动车驾驶员头盔检测系统 —— 实验报告

> 状态：**骨架**（2026-11 建立）。章节标题与负责人已定，正文待各成员按分工填写。
> 写作约定：每写完一节就把「素材」栏里的图/表放进去，不要留到最后一周。
> 引用文献统一放 `docs/references/`，正文用编号引用。

---

## 摘要（Abstract）

> 负责人：成员 A ｜ 最后写：等第 6 章数据定稿后再提炼，300 字左右。
> 要点：问题（非机动车驾驶员不戴头盔）、方法（YOLOv8n 迁移学习 + FastAPI 部署）、
> 结果（mAP50 与 no_helmet 的 AP50）、意义（可用于路口卡口初筛/宣传教育）。

**待填**

---

## 第 1 章　引言（Introduction）

> 负责人：成员 A ｜ 辅助：成员 C（提供背景痛点）

**一句话要点**：非机动车事故中头部伤害占比高、头盔佩戴执法靠人力，用视觉检测替代人工巡查。

- 背景数据：非机动车/电动车事故与头部致死率（引用 2-3 篇权威统计或论文）
- 现有痛点：路口监控人工回看效率低；人工执法覆盖不足
- 本文工作（3 条）：① 构建 2 类（helmet / no_helmet）检测数据集；② 基于 YOLOv8n 迁移学习训练；
  ③ 提供可上传图片的 Web 演示系统

**待填**

---

## 第 2 章　相关工作（Related Work）

> 负责人：成员 A

**一句话要点**：从通用目标检测（Faster R-CNN / YOLO 系列）到头盔佩戴检测的专用研究。

- 两阶段 vs 单阶段检测器演进（简述，不必展开公式）
- 已有的头盔检测工作：用了什么数据集、什么骨干、报到什么指标
- 本文与之的差异：数据集口径（2 类、VOC→YOLO 清洗流程）、轻量模型 + 可部署

**待填**

---

## 第 3 章　方法论（Methodology）

> 负责人：成员 B ｜ 辅助：成员 D（网络结构图）

**一句话要点**：COCO 预训练 YOLOv8n 做迁移学习，只改检测头类别数为 2。

- YOLOv8 结构：Backbone(C2f) / Neck(PAN-FPN) / Head(解耦 + anchor-free)
- 为什么迁移学习：数据量 4950 张，从零训练易过拟合；COCO 特征可复用
- 损失：分类 BCE + 回归 CIoU/DFL（按需简述）
- 关键超参：`configs/train_config.yml`（epochs 80 / imgsz 640 / batch 16 / lr0 0.01 / mosaic 1.0）

**配图**：网络结构图 → `docs/images/model_structure.png`（成员 D 画）

**待填**

---

## 第 4 章　数据集与预处理（Dataset）

> 负责人：成员 A ｜ 辅助：成员 B（提供统计结果）

**一句话要点**：飞桨 VOC 格式 5448 张 → 清洗去重后 4950 张 / 23183 框，按 8:1:1 划分。

- 数据来源与采集场景（行车记录仪视角为主）
- 类别定义：`helmet`(0) / `no_helmet`(1)，原始 `without_helmet` 归并到 `no_helmet`，`two_wheeler` 丢弃
- 清洗流程（脚本 `data/scripts/prepare_yolo.py`）：可读性校验 → XML 解析 → MD5 去重 →
  越界框裁剪 → 退化框(<2px)剔除 → 无标注图剔除
- 划分结果：团队全量口径 train 3960 / valid 495 / test 495（4950 张 / 23183 框）

**本次复现实际使用的子集（本机可得标注）**：362 张有标注样本，按 8:1:1 重新划分后
train 288 张 / 1282 框、valid 36 张 / 177 框、test 36 张 / 194 框。
类别分布不均：helmet 与 no_helmet 的框数约为 2:1（train 869 : 413），
这是第 6.4 节中 no_helmet 指标偏弱的直接原因之一。

**配图**（均由 `tools/analyze_dataset.py` 生成，命令见第 5 章）：

![数据集样例标注](images/dataset_preview.jpg)

![类别与尺度分布](images/class_distribution.png)

> 说明：左侧柱状图为各类框数量，右侧为归一化框面积分布（面积/图像面积，%）。
> no_helmet 框数明显少于 helmet，且两类都集中在 10%–40% 的中小面积区间。


---

## 第 5 章　实验设置（Experimental Setup）

> 负责人：成员 B ｜ 辅助：成员 D（硬件环境说明）

**一句话要点**：说清楚在什么机器、什么版本、什么超参下训的，别人才能复现。

| 项目 | 内容 |
|---|---|
| 硬件 | 训练：NVIDIA GeForce RTX 4060 Laptop GPU（8 GB 显存，80 W）；推理：同一台笔记本即可（CPU 亦可跑通） |
| 系统 / Python | Windows 11 / Python 3.12.10（项目 `.venv`） |
| 框架 | PyTorch 2.9.1+cu128、Ultralytics 8.4.218、OpenCV 4.x |
| 训练超参 | epochs 100（patience 20，实际早停于第 90 轮，最佳权重取第 70 轮）/ imgsz 640 / batch 16 / optimizer auto / mosaic 1.0（最后 10 轮关闭）/ fliplr 0.5 |
| 评估口径 | IoU 0.6、conf 0.001、split=test |

复现命令（路径均由环境变量给出，不写死盘符）：

```powershell
$env:HELMET_DATA = "<数据集目录>\data.yaml"
python tools/analyze_dataset.py                 # 生成第 4 章的统计图
python training/train.py --epochs 100 --imgsz 640 --batch 16 --device 0 --name helmet_formal
python training/val.py --split test --imgsz 640  # 写 runs/val_metrics.json
python inference/predict.py --source <测试图片目录> --conf 0.25 --imgsz 640 --save-json
```

> 路径与复现命令见 `docs/使用说明.md`；无 GPU 机器上跑正式训练的替代方案见 `docs/training_gpu.md`。


---

## 第 6 章　结果与分析（Results & Analysis）

> 负责人：成员 B（数据表）+ 成员 C（漏检/误检案例）

**一句话要点**：先给整体指标，再拆到每类，最后用案例解释「为什么漏」。

### 6.1 演示训练 vs 本次正式档（对比表）

| 配置 | 图片数 train/val/test | epochs | imgsz | 评估集 | mAP50 | mAP50-95 | helmet AP50 | no_helmet AP50 |
|---|---|---|---|---|---|---|---|---|
| 演示级（旧的演示权重） | 约 1000 / — / — | 12 | 416 | test 495 | 0.414 | 0.154 | 0.521 | 0.306 |
| **本次正式档（本机子集）** | **288 / 36 / 36** | 90（早停，best@70） | **640** | **test 36** | **0.610** | **0.261** | **0.694** | **0.526** |
| 团队全量（待执行） | 3960 / 495 / 495 | 80 | 640 | test 495 | 待补 | 待补 | 待补 | 待补 |

结论：

1. 同一评估口径（conf 0.001、IoU 0.6、test 集）下，mAP50 由 **0.414 → 0.610**（+0.196），
   mAP50-95 由 0.154 → 0.261；`no_helmet` 的 AP50 由 **0.306 → 0.526**（+0.220），
   提升幅度最大，直接缓解「漏检未戴头盔」。
2. 提升主要来自 **更高输入分辨率（416 → 640）与训练轮次（12 → 70+）**，
   而不是数据量——本次训练集反而只有 288 张。这说明原演示档受分辨率与欠训练限制。
3. 但本次样本量（362 张标注）显著小于团队全量（4950 张），
   因此 **0.610 不能直接当作团队最终结果**；全量 4950 张按同一命令重跑后应重填本表第三行。
4. 数据来源：`runs/val_metrics.json`（test 集）、训练期验证指标来自 `runs/helmet_formal/results.csv`。

### 6.2 每类指标表（test 集，36 张 / 194 框）

| 类别 | P | R | mAP50 | mAP50-95 |
|---|---|---|---|---|
| helmet | 0.699 | 0.664 | 0.694 | 0.316 |
| no_helmet | 0.630 | 0.508 | 0.526 | 0.206 |
| all | 0.665 | 0.586 | 0.610 | 0.261 |

对照验证集（36 张 / 177 框）：all 的 mAP50 = 0.626、helmet 0.669、no_helmet 0.583，
两套划分上指标一致，说明结果不是单次验证的偶然波动。

**配图**：

![混淆矩阵](images/confusion_matrix.png)

![训练过程 mAP / loss 曲线](images/mAP_curve.png)

![验证集预测效果（左真值右预测）](images/prediction_samples.jpg)

![PR 曲线](images/PR_curve.png)

> 混淆矩阵中 `no_helmet` 被判成背景（漏检）的占比仍明显高于 `helmet`，
> 与 6.2 表中该类召回率仅 0.508 一致。


### 6.3 错误分析（成员 C）

- 误检（FP）典型场景：<待填，FiftyOne `eval_fp` 排序取前 N>（`python inference/error_analysis.py --split test --launch`）
- 漏检（FN）典型场景：远距离小目标、逆光/夜间、遮挡
- 每类给 2-3 张案例图，图注写清楚「模型判成了什么、真实是什么」

已可先用的量化线索（无需 FiftyOne）：

- 测试集真值 194 框，`predict.py --conf 0.25` 只检出 169 个目标，整体偏保守；
- 混淆矩阵中 `no_helmet` → background 的比例明显高于 `helmet` → background，即漏检集中在「未戴头盔」。

**配图**：案例图 → `docs/images/error_cases.png`（待补）

### 6.4 讨论：no_helmet 为什么弱

- **样本数量失衡**：本机训练集 1282 框中 `helmet` 869、`no_helmet` 413，约 2.1:1；
  验证集 124:53、测试集 131:63，同样失衡（见 `images/class_distribution.png`）。
  该类样本少，分类边界学不充分，是召回只有 0.508 的首要原因。
- **目标尺度偏小**：归一化框面积集中在 10%–40%，未戴头盔的头部常更小，
  640px 相比 416px 的提升正说明分辨率对该类更敏感。
- **视角单一**：数据以行车记录仪视角为主，若实际场景是固定卡口/高位监控，需补充同视角数据。
- **结论与改进方向**：在保持 640px 的前提下，① 对 `no_helmet` 过采样或按类别加权；
  ② 换 `yolov8s` 提升小目标特征；③ 补充困难样本（逆光、遮挡）；④ 推理端把 conf 降到 0.15
  并配合时序跟踪，减少「闪烁式漏检」。

> 本次提升（no_helmet AP50 0.306 → 0.526）已经证明提高分辨率与训练轮次是有效手段；
> 剩余差距主要靠数据侧（类别均衡 + 困难样本）解决，而不是继续堆训练轮次。


---

## 第 7 章　系统部署（System Deployment）

> 负责人：成员 D ｜ 辅助：成员 B（提供最优模型）

**一句话要点**：FastAPI 单端口同时托管 API 与 Vue3 页面，权重懒加载，可一键换模型。

- 架构：浏览器（Vue3） → FastAPI（`api/main.py`） → Ultralytics 推理 → 返回标注图 base64
- 接口清单：`GET /health`、`GET /api/model/info`、`GET /api/model/classes`、
  `POST /api/detect`、`GET /api/detect/history`、兼容层 `POST /detect`
- 工程细节：权重懒加载、`HELMET_WEIGHTS` 可换模型、`imgsz` 必须显式 640（否则掉召回）、
  静态资源挂载顺序、SPA 回退
- 性能：单张推理延迟约 29 ms（GPU，640px，含预处理/后处理），对应约 34 FPS；CPU 上约为 GPU 的 5–8 倍耗时

**配图**：系统架构图 → `docs/images/system_architecture.png`

![系统架构](images/system_architecture.png)

**演示视频**：1-2 分钟（上传 B 站或作为附件，链接：<待填>）

**待填**（部署实测截图/接口返回示例）


---

## 第 8 章　结论与展望（Conclusion）

> 负责人：成员 C ｜ 全员补充

**一句话要点**：方法有效但受算力/数据限制，后续可从模型、数据、部署三方面改进。

1. **构建 2 类数据集**：完成 VOC→YOLO 清洗流程（可读性校验、MD5 去重、越界裁剪、退化框剔除），
   团队全量口径 5448 张 → 4950 张 / 23183 框；本次复现可用 362 张标注子集。
2. **YOLOv8n 迁移学习**：640px、90 轮（早停，best@70），test 集 mAP50 **0.610**、
   `no_helmet` AP50 **0.526**，相对原演示档（0.414 / 0.306）分别提升 0.196 / 0.220。
3. **可上传图片的 Web 演示系统**：FastAPI 单端口托管 API 与 Vue3 页面已跑通，
   支持模型信息、类别查询、图片检测与历史记录。

- **局限**：本机可得的标注仅 362 张，未完成团队全量 4950 张的 80 轮训练，因此 6.1 表第三行仍待填；
  `no_helmet` 召回 0.508、AP50-95 仅 0.206，说明小目标与类别失衡问题未完全解决；
  数据集为单一来源、行车记录仪视角为主。
- **展望**：边缘端轻量部署（ONNX/TensorRT）、连续帧时序判定违规（避免单帧闪烁）、
  扩充多类别（载人、逆行、闯红灯）与多视角数据。

> 如实说明：本次训练的样本量小于团队全量，0.610 属于「本机子集上的正式档」结果，
> 不能替代全量 4950 张的最终指标。


---

## 参考文献

> 负责人：成员 A。PDF 放 `docs/references/`，正文用 [1][2] 编号。

1. <待填>
2. <待填>

---

## 附：图表清单与验收（P0-2）

`docs/images/` 下至少要有这 4 张，缺一张就算没做完：

| 文件名 | 内容 | 产出方式 | 状态 |
|---|---|---|---|
| `system_architecture.png` | 系统架构图 | 已随仓库生成 | ✅ 已建 |
| `confusion_matrix.png` | 混淆矩阵 | `runs/helmet_formal/confusion_matrix.png` | ✅ 已建 |
| `confusion_matrix_normalized.png` | 归一化混淆矩阵 | 同上 | ✅ 已建 |
| `mAP_curve.png` | mAP / loss 曲线 | `runs/helmet_formal/results.png` | ✅ 已建 |
| `PR_curve.png` | 每类 PR 曲线 | `runs/helmet_formal/BoxPR_curve.png` | ✅ 已建 |
| `prediction_samples.jpg` | 预测效果图（左真值/右预测） | `runs/helmet_formal/val_batch0_pred.jpg` | ✅ 已建 |
| `dataset_preview.jpg` | 真值标注样例 3×2 | `tools/analyze_dataset.py` | ✅ 已建 |
| `class_distribution.png` | 类别与框面积分布 | `tools/analyze_dataset.py` | ✅ 已建 |
| `model_structure.png` | 网络结构图 | 第 3 章，成员 D 画 | ⬜ 待补 |
| `error_cases.png` | 误检/漏检案例 | FiftyOne 错误分析 | ⬜ 待补 |

补齐后在各自章节引用：`![系统架构](images/system_architecture.png)`。
全部图表可由 `python tools/analyze_dataset.py` + 一次训练/验证/推理重生成，不依赖任何本机硬编码路径。

