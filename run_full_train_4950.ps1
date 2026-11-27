# 一键：全量 4950 数据集（实际 3999/500/501）训练 + 测试集评估
# 用法：PowerShell 里执行  .\run_full_train_4950.ps1
# 训练日志写到 logs\train_full_4950_<时间>.log，中断后重跑本脚本即可从上次断点续训（加 --resume 见文件末尾说明）

$ErrorActionPreference = "Continue"
$ROOT = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ROOT

# 1) 指向本机数据集配置（data.yaml 的 path 已修正为 C:\Users\wangy\Desktop\helmet_yolov8）
$env:HELMET_DATA = "C:\Users\wangy\Desktop\helmet_yolov8\data.yaml"
$env:PYTHONIOENCODING = "utf-8"

$PY = Join-Path $ROOT ".venv\Scripts\python.exe"
$STAMP = Get-Date -Format "yyyyMMdd_HHmmss"
$LOGDIR = Join-Path $ROOT "logs"
New-Item -ItemType Directory -Path $LOGDIR -Force | Out-Null
$LOG = Join-Path $LOGDIR ("train_full_4950_" + $STAMP + ".log")

"=========== 开始 " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " ===========" | Tee-Object -FilePath $LOG

# 2) 训练：yolov8n 迁移学习，640px，batch 16，80 轮，早停 patience=20
& $PY "training\train.py" `
    --data $env:HELMET_DATA `
    --model yolov8n.pt `
    --epochs 80 `
    --imgsz 640 `
    --batch 16 `
    --device 0 `
    --workers 8 `
    --name helmet_full_4950 `
    2>&1 | Tee-Object -FilePath $LOG -Append

# 3) 训练结束自动在测试集上评估（best.pt 已被 train.py 归档到 models\helmet_best.pt）
"=========== 训练结束，开始测试集评估 ===========" | Tee-Object -FilePath $LOG -Append
& $PY "training\val.py" --split test --imgsz 640 --batch 16 --device 0 `
    2>&1 | Tee-Object -FilePath $LOG -Append

"=========== 全部完成 " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " ===========" | Tee-Object -FilePath $LOG -Append

# 说明：若训练中途断电/关闭，重新跑
#   python training/train.py --data <同上> --epochs 80 --imgsz 640 --batch 16 --device 0 --workers 8 --name helmet_full_4950 --resume
# 会从 runs\helmet_full_4950\weights\last.pt 继续。
