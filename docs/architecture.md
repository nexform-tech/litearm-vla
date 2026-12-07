English | [简体中文](architecture.zh-CN.md)

This document describes the architecture of the LiteArm LeRobot 0.4.4
workspace for engineers who add stations, data, or policies.

# Architecture

## Context

The workspace supports one arm, an optional LiteGrip, and up to two cameras.
It covers record, train, and deploy. It does not implement a training loop, a
data pipeline service, or a QA system. LeRobot 0.4.4 provides those commands.

The main constraints are hardware safety, a stable observation/action contract,
and a fast-moving upstream. The design keeps company code in the hardware
plugin and keeps this repository replaceable.

## Components

| Component | Responsibility | Depends on |
| --- | --- | --- |
| LeRobot 0.4.4 | Record, train, eval, dataset format, policies | PyTorch, `datasets` |
| `lerobot_robot_litearm` | Robot, teleop, camera, calibration, safety, bridge | LiteArm SDK, LeRobot |
| Workspace | Docs, station config, recipes, registry, environment lock | LeRobot, plugin |
| Local assets | Datasets, checkpoints, calibration, URDF | Filesystem |

## Data flow

```text
teleop GUI + record bridge
        |
        v
lerobot-record  ->  LeRobotDataset v3.0  ->  data/<run_id>/
        |
        v
lerobot-train   ->  checkpoint  ->  outputs/train/<run_id>/
        |
        v
lerobot-record --policy.path  ->  eval dataset  ->  data/eval_<run_id>/
```

The dataset is the interface between record and train. A training host does not
need the hardware plugin, the SDK, CAN tools, or the cameras.

## Boundaries

- This repository holds documentation, station configuration, command recipes,
  environment pins, and asset manifests.
- The plugin holds all device code, calibration, limits, watchdogs, and
  preflight checks.
- Upstream LeRobot holds the record, train, eval, and policy implementations.
- Datasets and checkpoints are local for now. The registry stores pointers and
  metadata, not blobs.
- No orchestration service. A recipe is a command with variables, not an API.

## Decisions

**Pin LeRobot 0.4.4.** The current plugin is qualified on 0.4.4. Newer releases
need Python 3.12 and revalidate the recording path. The upgrade is a separate
project with its own acceptance run.

**Do not fork LeRobot.** The plugin mechanism is supported upstream. A fork
would add a second upgrade path for every policy and CLI change.

**Use 8-D as the target contract.** New manipulation data records seven joint
positions plus `gripper.pos`. The 7-D adapters remain for older datasets.

**Keep training independent of hardware.** The training environment installs
LeRobot only. This lets training move to a GPU server or cloud without
reproducing the station.

**Local storage first.** `data/` and `outputs/` are ignored by Git. The
registry is ready for a later switch to private Hugging Face repositories.
