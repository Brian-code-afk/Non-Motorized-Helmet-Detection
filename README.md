# Non-Motorized Helmet Detection

计算机视觉课外作业：基于 YOLOv8 迁移学习的**道路上非机动车驾驶员头盔检测系统**。

本项目参考了工业级 ML Pipeline 的设计，涵盖了从**数据集准备、模型训练、错误分析到 FastAPI 推理部署**的完整工作流。

## 📌 项目核心特性
- **任务**：检测非机动车驾驶员是否佩戴头盔（2 分类：`helmet` / `no_helmet`）。
- **方法**：基于 COCO 预训练的 YOLOv8 模型进行迁移学习（Transfer Learning）。
- **技术栈**：Python, PyTorch, Ultralytics YOLOv8, FiftyOne, FastAPI, OpenCV。

## 📂 项目目录结构

### 简单介绍与分工

```text
├── api/            # FastAPI 推理服务 (成员 D)
├── configs/        # 训练超参数配置文件 (成员 B)
├── data/           # 数据集存放与处理脚本 (成员 A)
├── docs/           # 项目文档与最终报告 (全员)
├── inference/      # 推理预测与错误分析脚本 (成员 C)
├── models/         # 存放训练好的模型权重 (本地存放，不入库)
├── tests/          # 接口与代码单元测试 (成员 D)
├── training/       # 模型训练与验证脚本 (成员 B)
├── data.yaml       # 数据集路径与类别定义 (成员 A)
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
├── data.yaml                 # 核心配置：告诉模型去哪找训练/验证集，以及类别名(helmet, no_helmet)
│
├── data/                     # 数据处理与存放（不要上传原图！）
│   ├── raw/                  # 原始数据（在.gitignore中忽略）
│   ├── processed/            # 转换成YOLO格式的标签和图片
│   └── scripts/              # 数据预处理脚本（比如把VOC/COCO格式转成YOLO格式的Python脚本）
│
├── configs/                  # 配置文件
│   └── train_config.yml      # 训练超参数（epochs, batch_size, 图像尺寸等）
│
├── training/                 # 训练核心模块
│   ├── train.py              # 训练启动脚本（调用YOLOv8并加载预训练权重）
│   └── val.py                # 验证与评估脚本
│
├── inference/                # 推理与错误分析
│   ├── predict.py            # 单张图片/视频推理脚本
│   └── error_analysis.py     # 使用FiftyOne进行错误分析的脚本
│
├── api/                      # Web服务（已实现：FastAPI 后端 + Vue3 演示界面）
│   ├── main.py               # FastAPI 启动代码
│   ├── domain.py             # 展示口径纯函数（阈值判定/格式化）
│   ├── static/               # 前端构建产物（由 api/frontend 构建生成，单端口托管）
│   └── frontend/             # Vue3 + Tailwind 前端源码（npm run dev / npm run verify）
│
├── models/                   # 存放训练好的模型权重
│   └── best.pt               # 训练出的最优权重（文件较大，建议在.gitignore中忽略，或使用Git LFS）
│
├── notebooks/                # Jupyter笔记本（用于探索性数据分析 EDA）
│   └── data_exploration.ipynb
│
├── tests/                    # 单元测试
│   └── test_api.py           # 测试 API 接口是否正常的代码
│
└── docs/                     # 文档存放处
    ├── report.md             # 最终交作业的报告草稿
    └── images/               # 报告里要用的图表（如混淆矩阵、PR曲线、预测效果图）
```

## 🚀 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 数据预处理（VOC → YOLO），生成数据集 data.yaml
python data/scripts/prepare_yolo.py --src <原始数据目录> --out <输出目录> --classes 2

# 3. 训练（冒烟示例；正式训练改 configs/train_config.yml）
python training/train.py --epochs 3 --imgsz 320 --name smoke

# 4. 验证（结果写 runs/val_metrics.json，含 seed/imgsz/epochs 元信息）
python training/val.py --split test

# 5. 推理
python inference/predict.py --source <图片或目录> --out runs/predict

# 6. 启动 Web 演示（单端口托管 API 与 Vue3 前端）
python -m uvicorn api.main:app --host 0.0.0.0 --port 8000
```

环境变量（换机器/换权重不用改代码）：

| 变量 | 作用 | 默认 |
|---|---|---|
| `HELMET_WEIGHTS` | 推理权重路径 | `models/helmet_best.pt` |
| `PORT` | 服务端口 | `8000` |

前端开发与构建（详见 `api/README.md`）：

```bash
cd api/frontend && npm install
npm run dev       # 开发态，独立端口，/api 代理到后端
npm run verify    # 构建 + 契约/样式闸门校验，产物输出到 api/static/
```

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

> 上传单张图片上限 10MB；首次检测含模型加载约 9 秒，属正常现象。详细约束见 `api/README.md`。

