[English](deploy.md) | 简体中文

本指南使用 LeRobot 0.4.4 在 LiteArm 上运行训练好的 checkpoint，面向执行
有人监督的真机 rollout 的工程师。

# 部署

## 状态

插件仓库中已验证的部署路径是 LeRobot 0.4.4 加
`lerobot-record --policy.path`。物理验收尚未完成：安全门、夹爪语义和硬件
试点仍跟踪在插件仓库的 issue 中。在这些检查关闭前，只做有人监督的低速试验。

LeRobot 0.7.x 使用 `lerobot-rollout`。0.4.4 环境没有这个命令。不要把两个
版本装进同一个环境。

## 安全检查

首次 rollout 前逐项确认：

- 急停可达且已测试。
- 机械臂行程无遮挡，工作区无人。
- 当前用户对从臂 CDC 设备有读写权限。
- `can0` 已按 1 Mbit/s 拉起，且与 CDC 属于同一台臂。
- 夹爪标定与当前安装的夹爪一致。
- 相机标识与训练数据集一致。
- 遥操作桥和 GUI 已停止。部署进程必须独占从臂 CDC 和夹爪 CAN。
- 策略 preflight 通过。
- 首次试验使用保守的速度和加速度，不要提高默认值。

## 1. 离线检查策略

插件提供离线检查工具。它加载策略配置，在不打开设备的情况下构建机器人
特征契约，并比较输入输出形状：

```bash
cd /home/yd/wl/VLA/litearm-vla
env -u PYTHONPATH -u LD_LIBRARY_PATH \
  envs/lerobot-0.4.4/.venv/bin/python \
  ../lerobot_robot_litearm/tools/check_policy.py \
  --policy "$POLICY_PATH" \
  --robot-type litearm_grip_camera
```

退出码必须为 `0`。不匹配说明 checkpoint 是在不同的特征契约上训练的，不能
在这台臂上运行。

## 2. 运行一条 episode

设置策略路径和运行标识。提供策略时数据集名必须以 `eval_` 开头，LeRobot
0.4.4 会强制执行这条规则。

```bash
cd /home/yd/wl/VLA/litearm-vla
POLICY_PATH=outputs/train/act_pick_place_v10/checkpoints/last/pretrained_model \
RUN_ID=20261207_eval_act_01 \
TASK='pick the red cup and place it in the box' \
recipes/deploy.sh
```

配方调用 `lerobot-record`，主要参数为：

- `--robot.type=litearm_grip_camera`
- `--policy.path=<POLICY_PATH>`
- `--dataset.repo_id=local/eval_<RUN_ID>`
- `--dataset.root=<CAPTURE_ROOT>/eval_<RUN_ID>`
- `--dataset.num_episodes=1`
- `--dataset.episode_time_s=10`
- `--dataset.reset_time_s=5`
- `--dataset.push_to_hub=false`

它同时使能机械臂和夹爪，并传入本机夹爪标定文件。插件会把策略动作限制在
固件软限位内，并在伺服循环中应用配置的 slew limit。

## 3. 停止与回滚

`Ctrl-C` 停止循环。LeRobot 会完成已保存 episode 的收尾，并调用
`robot.disconnect()`。插件以零运动的 `movej` 把机械臂交还给当前测量位姿。

如果机械臂没有停止，使用物理急停。不要依赖终端。

保留部署日志和 `data/eval_<RUN_ID>` 下的评测数据集。它们是验收评审的证据。

## 4. 检查 rollout

```bash
python3 - <<'PY'
import json
from pathlib import Path

root = Path("data/eval_20261207_eval_act_01")
info = json.loads((root / "meta/info.json").read_text())
print("robot_type:", info["robot_type"])
print("episodes:", info["total_episodes"])
print("features:", sorted(info["features"]))
PY
```

评测数据集不能加入训练集。按名字和目录把评测数据与训练数据分开。

## 限制

- `target_timeout_s=2.0`：首次动作之后，如果策略循环连续两秒不产生新动作，
  插件认为循环卡住并交还机械臂。只有当推理确实慢于 0.5 Hz 时才调高。
- 夹爪动作是以弧度表示的标定开度。默认 binary 模式把它映射为全开或在
  行程中点做限力抓取。只有数据集和策略使用连续开度时，才使用
  `--robot.gripper.opening_mode=continuous`。
- 策略 preflight 只检查形状，不检查行为。形状兼容的策略仍可能行为错误。
  有人监督的低速试验是必须的。

## 不要

- 不要在 0.4.4 环境运行 `lerobot-rollout`。
- 不要在遥操作桥占用设备时部署。
- 不要复用评测数据集做训练。
- 不要在没有记录理由的情况下关闭 target timeout。
