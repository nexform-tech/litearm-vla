English | [简体中文](README.zh-CN.md)

litearm-vla is the LeRobot 0.4.4 workspace for the LiteArm arm. It gives
engineers one place to install the stack, record demonstrations, train
policies, and deploy checkpoints on the real arm. The workspace holds
documentation, station configuration, command recipes, and asset manifests; the
hardware adapter remains in `lerobot_robot_litearm`.

# litearm-vla

## Status

| Item | Value |
| --- | --- |
| LeRobot | 0.4.4, pinned |
| Python | 3.10 |
| Hardware plugin | `lerobot_robot_litearm` |
| Dataset format | LeRobotDataset v3.0 |
| Storage | Local `data/` and `outputs/`; Hugging Face Hub later |
| Scope | Record, train, deploy. No QA pipeline and no orchestration service. |

## Install

From the repository root:

```bash
test -d ../lerobot_robot_litearm || \
  git clone https://github.com/nexform-tech/lerobot_robot_litearm.git ../lerobot_robot_litearm
uv sync --project envs/lerobot-0.4.4
uv pip install --python envs/lerobot-0.4.4/.venv/bin/python -e ../lerobot_robot_litearm "lerobot==0.4.4"
```

## Usage

Record one episode at the `bench-a` station with the teleop bridge running:

```bash
cp stations/bench-a/station.env.example stations/bench-a/station.env
$EDITOR stations/bench-a/station.env
RUN_ID=20261207_op07_pick_red_cup_01 \
TASK='pick the red cup and place it in the box' \
recipes/record_bridge.sh
```

Train an ACT policy on a local dataset:

```bash
DATASET_ROOT=data/litearm-pick-place-v10 \
DATASET_ID=local/litearm-pick-place-v10 \
RUN_ID=act_pick_place_v10 \
recipes/train_act.sh
```

Deploy a checkpoint:

```bash
POLICY_PATH=outputs/train/act_pick_place_v10/checkpoints/last/pretrained_model \
RUN_ID=20261207_eval_act_01 \
TASK='pick the red cup and place it in the box' \
recipes/deploy.sh
```

## Documentation

- [Documentation index](docs/index.md)
- [Setup](docs/setup.md)
- [Architecture](docs/architecture.md)
- [Record](docs/record.md)
- [Dataset trimming](docs/dataset-trimming.md)
- [Train](docs/train.md)
- [Deploy](docs/deploy.md)
- [Resource management](docs/resource-management.md)
- [Troubleshooting](docs/troubleshooting.md)

## Repository layout

| Path | Purpose |
| --- | --- |
| `docs/` | Bilingual guides for setup, record, dataset trimming, train, deploy, and resources |
| `stations/` | Per-station device paths and camera configuration |
| `tasks/` | Task cards with instructions and success criteria |
| `recipes/` | Copy-paste commands that call LeRobot CLIs |
| `registry/` | YAML manifests for datasets, policies, calibrations, and evals |
| `envs/` | Pinned Python environment for LeRobot 0.4.4 |
| `docker/` | Container templates for recording and training |
| `compat/` | Version compatibility matrix |
| `assets/` | URDF, camera intrinsics, and calibration files |
| `adr/` | Architecture decision records |

## Related repositories

| Repository | Role |
| --- | --- |
| [lerobot_robot_litearm](https://github.com/nexform-tech/lerobot_robot_litearm) | LeRobot hardware plugin |
| [litearm-python](https://github.com/nexform-tech/litearm-python) | Python SDK |
| [litearm-cpp](https://github.com/nexform-tech/litearm-cpp) | C++ SDK |
| [litearm-docs](https://github.com/nexform-tech/litearm-docs) | Product documentation |
| [litearm-ros2](https://github.com/nexform-tech/litearm-ros2) | ROS 2 driver |

## License

Copyright © 2026 NEXFORM ROBOTICS. Licensed under the
[Apache License 2.0](LICENSE).
