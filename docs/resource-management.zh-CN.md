[English](resource-management.md) | 简体中文

本指南定义工作区如何命名、存放和登记 LiteArm 的数据集、checkpoint、标定和
评测运行。

# 资源管理

## 命名

| 资源 | 约定 | 示例 |
| --- | --- | --- |
| 数据集 | `litearm_<task>_<station>_<contract>_v<N>` | `litearm_pick_red_cup_bench-a_c1_v1` |
| 策略 | `<policy>_<task>_<dataset>_v<N>` | `act_pick_red_cup_v1` |
| 标定 | `<arm_serial>_<date>.json` | `ARM-0007_2026-12-07.json` |
| 运行 | `<date>_<operator>_<task>_<n>` | `20261207_op07_pick_red_cup_01` |

数据集和策略版本发布后不可变。要变更时增加新版本，不要覆盖目录或 Hub
revision。

## 派生的数据集

保留源数据集，每个裁剪版本写到新目录，并追加描述处理方式的固定后缀：

| 输出 | 后缀 | 用途 |
| --- | --- | --- |
| 无损裁剪 | `-trimmed` | 对比或后续重编码 |
| 重编码裁剪 | `-trimmed-compact` | 训练和存储 |

派生数据集要作为独立条目登记，并记录自己的 episode 数和帧数。详见
[数据集裁剪](dataset-trimming.zh-CN.md)。

## 本地布局

```text
litearm-vla/
├── data/
│   ├── litearm-pick-place-v10/
│   └── eval_20261207_eval_act_01/
├── outputs/
│   └── train/
│       └── act_pick_place_v10/
│           └── checkpoints/last/pretrained_model/
├── assets/
│   ├── calibration/
│   ├── camera_intrinsics/
│   └── urdf/
└── registry/
    ├── datasets.yaml
    ├── policies.yaml
    ├── calibrations.yaml
    └── evals.yaml
```

`data/` 和 `outputs/` 已被 Git 忽略。`assets/` 存放应当进入 Git LFS 的小
文件：URDF、相机内参和标定 JSON。不要把视频、数据集或 checkpoint 权重放进
Git。

## 资源清单

清单只存指针和元数据，不存大文件。每个发布的数据集、策略、标定和评测都要有
一条记录。

`registry/datasets.yaml`：

```yaml
datasets:
  - id: litearm-pick-place-v10
    robot_type: litearm_kinesthetic
    camera_keys: [observation.images.wrist]
    state_dim: 8
    action_dim: 8
    episodes: 34
    frames: 12001
    fps: 30
    codebase_version: v3.0
    storage: local
    root: data/litearm-pick-place-v10
    status: recorded
```

`registry/policies.yaml`：

```yaml
policies:
  - id: act_pick_place_v10
    base: act
    dataset: litearm-pick-place-v10
    checkpoint: outputs/train/act_pick_place_v10/checkpoints/last/pretrained_model
    lerobot: 0.4.4
    status: trained
```

`registry/calibrations.yaml`：

```yaml
calibrations:
  - arm_serial: ARM-0007
    file: assets/calibration/ARM-0007_2026-12-07.json
    sha256: replace-with-the-file-hash
    status: active
```

`registry/evals.yaml`：

```yaml
evals:
  - id: 20261207_eval_act_01
    policy: act_pick_place_v10
    dataset: eval_20261207_eval_act_01
    episodes: 1
    success: 0
    status: pilot
```

`status` 取值：

| 资源 | 状态 |
| --- | --- |
| 数据集 | `recorded`、`ready`、`deprecated` |
| 策略 | `trained`、`evaluated`、`pilot`、`production`、`retired` |
| 标定 | `active`、`superseded` |
| 评测 | `pilot`、`accepted`、`rejected` |

## 先本地，后 Hub

工作区使用本地 `storage` 和 `root` 路径。公司迁移到私有 Hugging Face 仓库
后，保留相同的 `id`，并增加：

```yaml
storage: hub
repo_id: internal/litearm_pick_red_cup_bench-a_c1_v1
revision: main@<commit>
```

采集和训练命令随后增加：

```bash
--dataset.push_to_hub=true --dataset.private=true
--policy.push_to_hub=true --policy.repo_id=internal/<policy_id>
```

数据负责人批准存储位置和访问名单之前，不要上传相机录像。相机画面可能包含
人员和产线信息。

## 生命周期

1. 在 `data/<run_id>` 下录制。
2. 检查 `meta/info.json`，添加数据集清单。
3. 在 `outputs/train/<run_id>` 下训练。
4. 用 `tools/check_policy.py` 做 checkpoint preflight。
5. 运行有人监督的试点，添加评测清单。
6. 验收评审通过后，才把策略标为 `production`。

有清单无文件，或有运行无清单，都是缺陷。下一次运行前修复。
