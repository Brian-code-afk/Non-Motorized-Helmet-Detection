# -*- coding: utf-8 -*-
"""统一的路径解析入口（成员A维护）

为什么有这一层：
  数据集与训练权重都被 .gitignore 排除，不进仓库；而且各成员的数据放在不同盘符
  （C: / D: / U 盘 E:），任何写死的绝对路径换一台机器就失效。
  所以「数据集配置」和「权重」只允许从下面三个来源取，代码里不出现任何本机路径。

优先级（各脚本一致）：
  1. 命令行参数           --data / --weights
  2. 环境变量             HELMET_DATA / HELMET_WEIGHTS / HELMET_PRETRAINED
  3. 仓库内约定位置       data.yaml 模板（只用于报错提示）、models/helmet_best.pt

环境变量约定：
  HELMET_DATA        预处理生成的 data.yaml 的绝对路径；也可以直接给数据集目录（自动补 data.yaml）
  HELMET_WEIGHTS     推理/验证用的权重文件，默认 <仓库>/models/helmet_best.pt
  HELMET_PRETRAINED  COCO 预训练起点，默认 yolov8n.pt（ultralytics 会自动下载）
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_DATA_YAML = os.path.join(ROOT, "data.yaml")
DEFAULT_WEIGHTS = os.path.join(ROOT, "models", "helmet_best.pt")
DEFAULT_PRETRAINED = "yolov8n.pt"

# 模板文件里必须存在的标记，用来识别「这份 yaml 还没配置真实路径」
TEMPLATE_MARK = "[[TEMPLATE]]"

DATA_HINT = """没有可用的数据集配置。请先做一次数据预处理，再用 HELMET_DATA 指向它：

  1) 预处理（VOC -> YOLO，<...> 换成你自己的目录）
     python data/scripts/prepare_yolo.py --src <VOC数据集根目录> --out <YOLO数据集目录> --classes 2 --hardlink

  2) 指向脚本生成的 data.yaml（注意是 --out 目录里的那一份，不是仓库根的模板）
     PowerShell:  $env:HELMET_DATA = "<YOLO数据集目录>\\data.yaml"
     bash:        export HELMET_DATA="<YOLO数据集目录>/data.yaml"

  3) 也可以临时用命令行参数：--data <YOLO数据集目录>/data.yaml"""


def _as_data_yaml(candidate):
    """允许传数据集目录，统一收敛成 data.yaml 路径。"""
    path = os.path.abspath(os.path.expanduser(str(candidate)))
    if os.path.isdir(path):
        path = os.path.join(path, "data.yaml")
    return path


def _is_template(path):
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as f:
            return TEMPLATE_MARK in f.read()
    except OSError:
        return False


def data_yaml(cli_value=None):
    """返回可用的 data.yaml 绝对路径；拿不到就抛 RuntimeError（带操作提示）。"""
    candidate = cli_value or os.getenv("HELMET_DATA")
    if not candidate:
        raise RuntimeError(DATA_HINT)
    path = _as_data_yaml(candidate)
    if not os.path.isfile(path):
        raise RuntimeError("数据集配置不存在: %s\n\n%s" % (path, DATA_HINT))
    if _is_template(path):
        raise RuntimeError(
            "这份 data.yaml 还是未配置的模板（path 为占位符），不能直接训练: %s\n\n%s"
            % (path, DATA_HINT))
    return path


def dataset_root(cli_value=None):
    """数据集根目录（data.yaml 里 path 字段所指的目录），按目录取图的脚本用。"""
    import yaml

    path = data_yaml(cli_value)
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    root = cfg.get("path") or os.path.dirname(path)
    root = str(root)
    if not os.path.isabs(root):
        root = os.path.join(os.path.dirname(path), root)
    root = os.path.abspath(root)
    if not os.path.isdir(root):
        raise RuntimeError(
            "data.yaml 里的 path 指向的目录不存在: %s\n  配置文件: %s\n  请重新跑一次预处理，"
            "或修正该 data.yaml 后再试。" % (root, path))
    return root


def split_dirs(data_path, split):
    """返回 (图片目录, 标签目录)；目录存在性由调用方自行判断。

    注意：data.yaml 里的 split 值常写成 ``images/train``（正斜杠），
    从 YAML 拼出来的 Windows 路径会变成 ``...\\images/train`` 这种混合分隔符，
    所以这里先 normpath 统一，再按路径段把最后一个 ``images`` 换成 ``labels``，
    不能用字符串 ``replace("\\\\images\\\\")``——那样在混合分隔符下匹配不到。
    """
    import yaml

    with open(data_path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    base = str(cfg.get("path") or os.path.dirname(data_path))
    if not os.path.isabs(base):
        base = os.path.dirname(data_path)
    rel = cfg.get(split)
    if rel is None and split in ("valid", "val"):
        rel = cfg.get("val") if split == "valid" else cfg.get("valid")
    if rel is None:
        rel = os.path.join("images", split)
    img_dir = os.path.normpath(
        str(rel) if os.path.isabs(str(rel)) else os.path.join(os.path.abspath(base), str(rel)))

    parts = img_dir.split(os.sep)
    for i in range(len(parts) - 1, -1, -1):
        if parts[i].lower() == "images":
            parts[i] = "labels"
            break
    lbl_dir = os.sep.join(parts)
    return img_dir, lbl_dir


def weights(cli_value=None):
    """推理/验证权重：命令行 > HELMET_WEIGHTS > models/helmet_best.pt。"""
    candidate = cli_value or os.getenv("HELMET_WEIGHTS") or DEFAULT_WEIGHTS
    path = os.path.abspath(os.path.expanduser(str(candidate)))
    if not os.path.isfile(path):
        raise RuntimeError(
            "找不到权重文件: %s\n\n先训练一次（training/train.py 会把 best.pt 归档到 "
            "models/helmet_best.pt），或用 HELMET_WEIGHTS / --weights 指向现有权重。" % path)
    return path


def pretrained_model(cli_value=None):
    """COCO 预训练起点：可以只写文件名（ultralytics 自动下载），也可以是本地文件。"""
    value = str(cli_value or os.getenv("HELMET_PRETRAINED") or DEFAULT_PRETRAINED)
    looks_local = os.path.isabs(value) or os.sep in value or "/" in value
    if looks_local and not os.path.isfile(os.path.abspath(os.path.expanduser(value))):
        raise RuntimeError(
            "找不到预训练权重: %s\n只写文件名（如 yolov8n.pt）会由 ultralytics 自动下载；"
            "本地文件请用 HELMET_PRETRAINED 或 --model 指定。" % value)
    return value
