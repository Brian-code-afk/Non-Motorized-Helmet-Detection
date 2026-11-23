# Non-Motorized Helmet Detection

计算机视觉课外作业：基于 YOLOv8 迁移学习的**道路上非机动车驾驶员头盔检测系统**。

本项目参考了工业级 ML Pipeline 的设计，涵盖了从**数据集准备、模型训练、错误分析到 FastAPI 推理部署**的完整工作流。

## 📌 项目核心特性
- **任务**：检测非机动车驾驶员是否佩戴头盔（2 分类：`helmet` / `no_helmet`）。
- **方法**：基于 COCO 预训练的 YOLOv8 模型进行迁移学习（Transfer Learning）。
- **技术栈**：Python, PyTorch, Ultralytics YOLOv8, FiftyOne, FastAPI, OpenCV。

## 📂 项目目录结构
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