[English](README.md) | 简体中文

litearm-vla 是 LiteArm 机械臂的 LeRobot 0.4.4 工作区。它把环境安装、示教采集、
策略训练和真机部署集中到一处，供工程师按步骤操作。本仓库只存放文档、工位配置、
命令配方和资源清单；硬件适配仍由 `lerobot_robot_litearm` 提供。

# litearm-vla

## 状态

| 项目 | 值 |
| --- | --- |
| LeRobot | 0.4.4，固定版本 |
| Python | 3.10 |
| 硬件插件 | `lerobot_robot_litearm` |
| 数据格式 | LeRobotDataset v3.0 |
| 存储 | 暂时使用本地 `data/` 和 `outputs/`，后续迁移到 Hugging Face Hub |
| 范围 | 采集、训练、部署。暂不含 QA 流水线，也不做编排服务。 |

## 安装

在仓库根目录执行：

```bash
test -d ../lerobot_robot_litearm || \
  git clone https://github.com/nexform-tech/lerobot_robot_litearm.git ../lerobot_robot_litearm
uv sync --project envs/lerobot-0.4.4
uv pip install --python envs/lerobot-0.4.4/.venv/bin/python -e ../lerobot_robot_litearm "lerobot==0.4.4"
```

## 使用

在 `bench-a` 工位、遥操作桥运行状态下录制一条 episode：

```bash
cp stations/bench-a/station.env.example stations/bench-a/station.env
$EDITOR stations/bench-a/station.env
RUN_ID=20261207_op07_pick_red_cup_01 \
TASK='pick the red cup and place it in the box' \
recipes/record_bridge.sh
```

用本地数据集训练 ACT 策略：

```bash
DATASET_ROOT=data/litearm-pick-place-v10 \
DATASET_ID=local/litearm-pick-place-v10 \
RUN_ID=act_pick_place_v10 \
recipes/train_act.sh
```

部署 checkpoint：

```bash
POLICY_PATH=outputs/train/act_pick_place_v10/checkpoints/last/pretrained_model \
RUN_ID=20261207_eval_act_01 \
TASK='pick the red cup and place it in the box' \
recipes/deploy.sh
```

## 文档

- [文档索引](docs/index.zh-CN.md)
- [环境安装](docs/setup.zh-CN.md)
- [架构](docs/architecture.zh-CN.md)
- [采集](docs/record.zh-CN.md)
- [数据集裁剪](docs/dataset-trimming.zh-CN.md)
- [训练](docs/train.zh-CN.md)
- [部署](docs/deploy.zh-CN.md)
- [资源管理](docs/resource-management.zh-CN.md)
- [故障排查](docs/troubleshooting.zh-CN.md)

## 仓库布局

| 路径 | 作用 |
| --- | --- |
| `docs/` | 安装、采集、数据集裁剪、训练、部署和资源管理的中英文文档 |
| `stations/` | 各工位的设备路径和相机配置 |
| `tasks/` | 任务卡：指令、初始场景和成功判据 |
| `recipes/` | 直接调用 LeRobot CLI 的命令配方 |
| `registry/` | 数据集、策略、标定和评测的 YAML 清单 |
| `envs/` | LeRobot 0.4.4 的固定 Python 环境 |
| `docker/` | 采集和训练容器模板 |
| `compat/` | 版本兼容矩阵 |
| `assets/` | URDF、相机内参和标定文件 |
| `adr/` | 架构决策记录 |

## 相关仓库

| 仓库 | 作用 |
| --- | --- |
| [lerobot_robot_litearm](https://github.com/nexform-tech/lerobot_robot_litearm) | LeRobot 硬件插件 |
| [litearm-python](https://github.com/nexform-tech/litearm-python) | Python SDK |
| [litearm-cpp](https://github.com/nexform-tech/litearm-cpp) | C++ SDK |
| [litearm-docs](https://github.com/nexform-tech/litearm-docs) | 产品文档 |
| [litearm-ros2](https://github.com/nexform-tech/litearm-ros2) | ROS 2 驱动 |

## 许可证

Copyright © 2026 NEXFORM ROBOTICS。基于
[Apache License 2.0](LICENSE) 授权。
