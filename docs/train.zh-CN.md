[English](train.md) | 简体中文

本指南在本地 LiteArm 数据集上训练 LeRobot 0.4.4 策略，面向准备部署
checkpoint 的工程师。

# 训练

## 前置条件

- 数据集是位于 `data/` 下的 LeRobotDataset v3.0 目录。
- 已按[环境安装](setup.zh-CN.md)准备好环境。
- 有可用的 CUDA GPU。参考笔记本是 8 GB 的 RTX 4060，足以在小数据集上训练
  ACT 和做推理。Pi0.5 及更大的 VLA 微调需要 24 GB 以上显存。

训练前先检查数据集 schema：

```bash
cd /home/yd/wl/VLA/litearm-vla
envs/lerobot-0.4.4/.venv/bin/python - <<'PY'
import json
from pathlib import Path

root = Path("data/litearm-pick-place-v10")
info = json.loads((root / "meta/info.json").read_text())
print("robot_type:", info["robot_type"])
print("episodes:", info["total_episodes"])
print("fps:", info["fps"])
for key in sorted(info["features"]):
    if key.startswith("observation") or key == "action":
        print(key, info["features"][key]["shape"])
PY
```

采集数据常在开头和结尾留下较长的静止段。长时间训练前先裁剪；见
[数据集裁剪](dataset-trimming.zh-CN.md)。

state 和 action 维度必须与计划部署的适配器一致。8 维数据集使用
`litearm_grip_camera`，它要求固定的 `wrist` 和 `front` 两路相机。当前插件
没有单相机 8 维适配器；单相机采集在部署前需要匹配的适配器。7 维数据集使用
`litearm_camera` 或 `litearm`。

清单中的 `litearm-pick-place-v10` 只有一路 `wrist` 相机。在出现匹配的单相机
部署适配器之前，把它当作训练数据；或者用 `wrist` 和 `front` 重新采集。

## 1. 训练 ACT

ACT 是推荐的第一条策略。它从零训练，算力需求低于 VLA，能快速暴露数据或
契约问题。

```bash
cd /home/yd/wl/VLA/litearm-vla
DATASET_ROOT=data/litearm-pick-place-v10 \
DATASET_ID=local/litearm-pick-place-v10 \
RUN_ID=act_pick_place_v10 \
recipes/train_act.sh
```

配方调用：

```bash
lerobot-train \
  --dataset.repo_id=local/litearm-pick-place-v10 \
  --dataset.root=data/litearm-pick-place-v10 \
  --policy.type=act \
  --output_dir=outputs/train/act_pick_place_v10 \
  --job_name=act_pick_place_v10 \
  --policy.device=cuda \
  --steps=20000 \
  --batch_size=8 \
  --save_freq=5000
```

配方暴露了 `BATCH_SIZE`、`STEPS`、`SAVE_FREQ` 和 `DEVICE` 时，可用环境变量
调整。首次运行保持默认值。

## 2. 找到 checkpoint

LeRobot 把 checkpoint 写在运行目录下：

```text
outputs/train/act_pick_place_v10/
└── checkpoints/
    ├── 005000/pretrained_model/
    ├── 010000/pretrained_model/
    ├── 015000/pretrained_model/
    ├── 020000/pretrained_model/
    └── last -> 020000
```

策略路径使用 `checkpoints/last/pretrained_model`。目录中包含
`config.json`、`model.safetensors`、`train_config.json` 和 processor 状态。

## 3. 微调策略

从 checkpoint 继续训练时，用 `--policy.path` 代替 `--policy.type`。LeRobot
会从 checkpoint 读取策略类和配置：

```bash
cd /home/yd/wl/VLA/litearm-vla
env -u PYTHONPATH -u LD_LIBRARY_PATH \
  envs/lerobot-0.4.4/.venv/bin/lerobot-train \
  --dataset.repo_id=local/litearm-pick-place-v10 \
  --dataset.root=data/litearm-pick-place-v10 \
  --policy.path=outputs/train/act_pick_place_v10/checkpoints/last/pretrained_model \
  --output_dir=outputs/train/act_pick_place_v10_ft \
  --job_name=act_pick_place_v10_ft \
  --policy.device=cuda \
  --steps=10000 \
  --batch_size=8
```

微调 VLA 时，使用与模型匹配的 checkpoint 和策略类型。查看模型卡确认所需的
LeRobot 版本和显存。不要假设用 LeRobot 0.7.x 训练的 checkpoint 能在 0.4.4
中加载。

## 4. 评测

离线 loss 不是部署指标。用真机评测：

```bash
POLICY_PATH=outputs/train/act_pick_place_v10/checkpoints/last/pretrained_model \
RUN_ID=20261207_eval_act_01 \
recipes/deploy.sh
```

LeRobot 的 LIBERO、Meta-World 等仿真 benchmark 使用不同本体。它们只用于
算法 sanity check，不能替代 LiteArm 真机验收。

## 不要

- 不要在评测数据集上训练。评测运行使用以 `eval_` 开头的名字，必须排除在
  训练集之外。
- 不要在一个训练 run 中混用 7 维和 8 维数据集，除非策略配置和动作空间明确
  支持。
- 不要通过修改 `meta/stats.json` 来改变归一化统计。应当修采集。
- 在一次短训练产出可加载的 checkpoint 并通过策略 preflight 之前，不要启动
  长时间训练。
