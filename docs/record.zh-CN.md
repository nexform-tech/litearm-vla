[English](record.md) | 简体中文

本指南使用 LeRobot 0.4.4 录制 LiteArm 示教数据，面向在已配置工位上操作
机械臂的工程师。

# 采集

## 前置条件

- 已按[环境安装](setup.zh-CN.md)准备好环境。
- 机械臂、夹爪和相机已连接并检查。
- 工位文件已存在：`stations/bench-a/station.env`。
- 遥操作 GUI 和录制桥正在运行。启动方法见插件仓库
  `../lerobot_robot_litearm/docs/teleop-record-bridge.md`。配方假设桥在
  `127.0.0.1:17449` 发布数据。

录制期间，遥操作 GUI 独占从臂 USB CDC 和夹爪 CAN 总线。录制桥订阅 GUI 的
状态流，LeRobot 录制器从桥读取数据。不要让其他进程打开同一设备。

## 1. 配置工位

每台主机复制一次模板并填写设备路径：

```bash
cd /home/yd/wl/VLA/litearm-vla
cp stations/bench-a/station.env.example stations/bench-a/station.env
$EDITOR stations/bench-a/station.env
```

模板包含：

| 变量 | 含义 |
| --- | --- |
| `ARM_ID` | 与遥操作桥共享的机械臂逻辑标识 |
| `LITEARM_PORT` | 从臂 USB CDC 的 by-id 路径 |
| `LITEGRIP_CALIBRATION` | 本机夹爪的标定 JSON |
| `CAPTURE_ROOT` | 本地数据集根目录，通常为 `data` |
| `TELEOP_RECORD_HOST` | 桥主机，通常为 `127.0.0.1` |
| `TELEOP_RECORD_PORT` | 桥录制端口，通常为 `17449` |
| `TELEOP_TOPIC_PREFIX` | Zenoh 主题前缀，通常为 `litearm/record_bridge/v1` |
| `REQUIRE_GRIPPER` | 8 维臂加夹爪数据用 `true`，7 维用 `false` |

不要提交 `station.env`。它包含本机设备路径和单机标定路径。

## 2. 录制

设置运行标识并执行配方。标识要保持稳定：它是数据集目录名，也是遥操作会话
标识。

```bash
cd /home/yd/wl/VLA/litearm-vla
RUN_ID=20261207_op07_pick_red_cup_01 \
TASK='pick the red cup and place it in the box' \
recipes/record_bridge.sh
```

配方调用 `lerobot-record`，主要参数为：

- `--robot.type=litearm_teleop_mirror`
- `--teleop.type=litearm_teleop_action`
- `--dataset.repo_id=local/<RUN_ID>`
- `--dataset.root=<CAPTURE_ROOT>/<RUN_ID>`
- `--dataset.push_to_hub=false`
- `--dataset.video=true`
- `--dataset.vcodec=h264`
- `--dataset.fps=30`

它会把桥会话、主机、端口、主题前缀和夹爪标志同时传给两个适配器。适配器
在录制前会核对双方看到的是同一个发布会话。

## 3. 操作 episode

LeRobot 录制器使用键盘：

| 按键 | 动作 |
| --- | --- |
| `Right` 或 `n` | 保存当前 episode 并继续 |
| `Left` 或 `r` | 丢弃当前 episode 并重试 |
| `Esc` 或 `q` | 停止、完成视频编码并退出 |

先录一条，检查通过后再批量录制。

## 4. 检查数据集

数据集是 LeRobotDataset v3.0 目录：

```bash
python3 - <<'PY'
import json
from pathlib import Path

root = Path("data/20261207_op07_pick_red_cup_01")
info = json.loads((root / "meta/info.json").read_text())
print("robot_type:", info["robot_type"])
print("episodes:", info["total_episodes"])
print("fps:", info["fps"])
print("features:", sorted(info["features"]))
PY
```

预期结果：

- `robot_type` 为 `litearm_teleop_mirror`（桥录制）。
- `REQUIRE_GRIPPER=true` 时 state 和 action 为 8 维。
- 配置两路相机时存在 `observation.images.wrist` 和
  `observation.images.front`。
- `fps` 为 30。

`robot_type`、特征名或维度与部署适配器不一致的数据集，不要用于训练。

## 5. 批量录制

单条检查通过后，调高配方中的 `--dataset.num_episodes`，或通过 `NUM_EPISODES`
传入。同一批数据要保持相同的工位、任务指令、相机布局和夹爪模式。

任务指令和成功判据以 `tasks/` 下的任务卡为准。换指令就是换数据集。

## 不要

- 遥操作 GUI 占用从臂设备时，不要运行 `litearm_grip_camera` 这类直接硬件
  适配器。桥配方使用只读镜像适配器。
- 不要把评测 rollout 混进训练数据集。评测运行使用以 `eval_` 开头的数据集名。
- 不要在两次录制之间改相机名或关节顺序。策略学到的就是你录下的契约。
- 本地数据集检查通过前不要开启 Hub 上传。LeRobot 0.4.4 的
  `--dataset.push_to_hub` 默认是 `true`，配方显式传了 `false`。
