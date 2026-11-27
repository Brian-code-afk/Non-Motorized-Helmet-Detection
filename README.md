# Non-Motorized Helmet Detection

计算机视觉课外作业：基于 YOLOv8 迁移学习的**道路上非机动车驾驶员头盔检测系统**。

本项目参考了工业级 ML Pipeline 的设计，涵盖了从**数据集准备、模型训练、错误分析到 FastAPI 推理部署**的完整工作流。

## 📌 项目核心特性
- **任务**：检测非机动车驾驶员是否佩戴头盔（2 分类：`helmet` / `no_helmet`）。
- **方法**：基于 COCO 预训练的 YOLOv8 模型进行迁移学习（Transfer Learning）。
- **技术栈**：Python, PyTorch, Ultralytics YOLOv8, FiftyOne, FastAPI, OpenCV；前端 Vue3 + Vite + Tailwind CSS v4。

## 📂 项目目录结构

### 简单介绍与分工

```text
├── api/            # FastAPI 推理服务 (成员 D)
├── configs/        # 路径解析 + 训练超参数配置 (成员 A/B)
├── data/           # 数据处理脚本 (成员 A)
├── docs/           # 项目文档与最终报告 (全员)
├── inference/      # 推理预测与错误分析脚本 (成员 C)
├── models/         # 训练好的模型权重 (本地存放，不入库)
├── tests/          # 接口与代码单元测试 (成员 D)
├── tools/          # 数据集自检 / 分析 / 一键构建 (辅助脚本)
├── training/       # 模型训练与验证脚本 (成员 B)
├── data.yaml       # 数据集配置【模板】，真实路径由预处理脚本生成
├── requirements.txt# 环境依赖
└── README.md
```

### 参考架构详细描述

```txt
Non-Motorized-Helmet-Detection/  (你的仓库根目录)
│
├── README.md                 # 项目说明文档（必填：安装、运行、团队分工）
├── requirements.txt          # 环境依赖（ultralytics, fastapi, opencv-python 等）
├── .gitignore                # 忽略文件（忽略数据集、模型权重、虚拟环境等）
├── data.yaml                 # 模板：类别定义 + 目录结构说明（path 是占位符，勿直接训练）
│
├── configs/
│   ├── paths.py              # 统一路径解析：HELMET_DATA / HELMET_WEIGHTS / HELMET_PRETRAINED
│   └── train_config.yml      # 训练超参数（epochs, batch_size, 图像尺寸等）
│
├── data/scripts/
│   └── prepare_yolo.py       # VOC -> YOLO 清洗与转换，并在 --out 内生成 data.yaml
│
├── training/
│   ├── train.py              # 训练启动脚本（路径全部走 configs.paths）
│   ├── val.py                # 验证与评估脚本（输出 runs/val_metrics.json）
│   └── train_all_images.py   # 一键扫描标注 + 构建 + 训练（便利入口）
│
├── inference/
│   ├── predict.py            # 图片/文件夹/视频推理
│   └── error_analysis.py     # FiftyOne 错误分析（误检/漏检筛选）
│
├── api/                      # Web服务（已实现：FastAPI 后端 + Vue3 演示界面）
│   ├── main.py               # FastAPI 启动代码（权重懒加载，HELMET_WEIGHTS 可换模型）
│   ├── domain.py             # 展示口径纯函数（阈值判定/格式化）
│   ├── static/               # 前端构建产物（由 api/frontend 构建生成，单端口托管）
│   └── frontend/             # Vue3 + Vite + Tailwind v4 前端源码
│       ├── DESIGN.md         # 设计锚：暗色值守台方向的配色/字体/布局唯一事实来源
│       └── ...               # npm run dev / npm run verify（构建闸门）
│
├── tools/
│   ├── check_dataset.py      # 图片与标注配对自检
│   ├── build_from_labels.py  # 按已有 labels 重建标准 YOLO 数据集
│   └── analyze_dataset.py    # 类别分布/框尺度统计，生成报告第 4 章配图
│
│
├── models/                   # 权重目录（.gitignore 忽略）
│   └── helmet_best.pt        # train.py 自动归档的 best.pt（不入库）
│
├── notebooks/
│   └── data_exploration.ipynb# 类别失衡与框尺度分布（对应报告 6.4 节）
│
├── tests/
│   └── test_api.py           # API 接口测试
│
└── docs/
    ├── report.md             # 最终报告（8 章，第 4/5/6 章已填实测数据，7/8 章含待补项）
    ├── 使用说明.md            # 快速开始 / 换机器 6 步自检清单
    ├── training_gpu.md       # 无独显时用 Colab / Kaggle 跑正式训练
    ├── 问题与解决方案清单.md  # 待办分派与验收标准（P0/P1 已交付，P2 已完成）
    ├── 分工方案.md            # 章节与模块分工
    └── images/               # 报告配图（混淆矩阵、PR 曲线、预测效果图等，均已生成）
```

## 🚀 快速开始（换一台机器也能跑）

仓库里**不存**数据集与权重（`.gitignore` 已排除），所有路径由环境变量或命令行参数传入，
代码里没有写死任何一个盘符。三步把路径配好：

```powershell
# 1) 预处理：VOC -> YOLO。脚本会在 --out 目录里生成 data.yaml（写本机绝对路径，不入库）
python data/scripts/prepare_yolo.py --src <VOC数据集根目录> --out <YOLO数据集目录> --classes 2 --hardlink

# 2) 指向它（新开的终端窗口要重设一次）
$env:HELMET_DATA = "<YOLO数据集目录>\data.yaml"

# 3) 先冒烟 3 轮验证链路，再上正式训练
python training/train.py --epochs 3 --imgsz 320 --batch 8 --name smoke
python training/train.py --epochs 100 --imgsz 640 --batch 16 --device 0 --name helmet_formal

# 4) 测试集验证 + 推理
python training/val.py --split test --imgsz 640
python inference/predict.py --source <测试图片目录> --conf 0.25 --imgsz 640 --save-json
```

三个环境变量（都可用命令行参数临时覆盖）：

| 变量 | 作用 | 默认 |
|---|---|---|
| `HELMET_DATA` | 预处理生成的 `data.yaml`（也可直接给数据集目录） | 无，未设置时脚本报错并给出上面三步 |
| `HELMET_WEIGHTS` | 验证 / 推理 / API 用的权重 | `models/helmet_best.pt` |
| `HELMET_PRETRAINED` | COCO 预训练起点 | `yolov8n.pt`（ultralytics 自动下载） |

完整说明见 [`docs/使用说明.md`](docs/使用说明.md)；没有独立显卡时见 [`docs/training_gpu.md`](docs/training_gpu.md)。

## 📈 当前结果（2026-11，RTX 4060 Laptop / 640px）

| 配置 | train/val/test | epochs | imgsz | test mAP50 | helmet AP50 | no_helmet AP50 |
|---|---|---|---|---|---|---|
| 演示档（旧） | ~1000 / — / — | 12 | 416 | 0.414 | 0.521 | 0.306 |
| 本次正式档（本机可得标注子集） | 288 / 36 / 36 | 90（早停，best@70） | 640 | **0.610** | 0.694 | **0.526** |

- `no_helmet` 的 AP50 从 0.306 提升到 0.526，直接缓解「漏检未戴头盔」。
- 提升主要来自 640px 分辨率与更多训练轮次；本机标注只有 362 张，
  **团队全量 4950 张的最终训练仍待执行**，命令见 `docs/training_gpu.md`。
- 详细对比与配图见 [`docs/report.md`](docs/report.md) 第 6 章，指标原始文件在 `runs/val_metrics.json`。

## 🌐 Web 演示（FastAPI + Vue3，单端口托管）

界面为**暗色值守台**方向（2026-11-27 定稿）：深色画布 + 青绿（正常）/ 琥珀（未佩戴）双色状态灯，
大图视口配 272px 窄状态栏，数字与标签走等宽字体。设计约束见 [`api/frontend/DESIGN.md`](api/frontend/DESIGN.md)。

```bash
# 启动 Web 演示：单端口同时托管 API 与 Vue3 前端（端口可用环境变量 PORT 改）
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
```

前端开发与构建（详见 [`api/README.md`](api/README.md)）：

```bash
cd api/frontend && npm install
npm run dev       # 开发态，独立端口，/api 代理到后端
npm run verify    # 构建 + 契约/令牌/组件闸门校验，产物输出到 api/static/
```

> `api/static/` 里的 JS/CSS 是构建产物，需随源码一起提交；线上不跑 `npm`。
> `api/frontend/node_modules/` 已忽略，靠 `package-lock.json` 还原。

## 🔌 API 接口一览

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/health` | 健康探活（不加载模型） |
| GET | `/` | Vue3 演示页面（单端口托管） |
| GET | `/api/model/info` | 模型元信息（权重、加载状态） |
| GET | `/api/model/classes` | 类别列表 |
| POST | `/api/detect` | 上传图片检测（推荐，含耗时/历史统计） |
| GET | `/api/detect/history` | 最近检测记录 |
| POST | `/detect` | 旧版检测接口（兼容已有调用方） |

> Web 服务端口可用环境变量 `PORT` 覆盖（默认 `8000`）。
> 上传单张图片上限 10MB，超限/空文件/无法解码统一返回 400；推理放进线程池，检测期间探活接口仍可响应。
> 首次点击会加载权重（约 9 秒），但接口返回的 `latency_ms` **只统计 `model.predict()`，不含加载时间**——
> 详情见 [`api/README.md`](api/README.md) 的「上传与并发约定」。

## ✅ 验证状态

- **接口测试**：`pytest tests/ api/tests/ -q` → 11 passed（`api/tests/test_domain.py` 7 项展示口径单测 + `tests/test_api.py` 4 项接口用例）。
- **前端闸门**：`cd api/frontend && npm run verify` → 令牌 / 组件收敛层 / 12 项前后端契约校验 + Vite 构建全绿。
- **后端闸门**（`general-fast-vue` 技能提供）：挂载顺序、比例列、追加写、无裸 `print`、可移植性五项全绿。
- **端到端**：真实模型 `helmet_best.pt` 加载与 `/api/detect` 推理已实测通过；桌面与窄屏页面截图复核无布局错乱。
