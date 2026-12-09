[English](troubleshooting.md) | 简体中文

本指南列出使用 LeRobot 0.4.4 采集、训练和部署 LiteArm 策略时遇到的故障及
处理方法。

# 故障排查

## `lerobot-record --help` 中没有 LiteArm 类型

**现象：** `--robot.type` 列表只有上游机器人。

**原因：** 插件没有安装到运行 CLI 的解释器，或导入时报错。

**处理：**

```bash
cd /home/yd/wl/VLA/litearm-vla
uv pip install \
  --python envs/lerobot-0.4.4/.venv/bin/python \
  -e ../lerobot_robot_litearm \
  "lerobot==0.4.4"
envs/lerobot-0.4.4/.venv/bin/python -c "import lerobot_robot_litearm; print('ok')"
```

如果导入失败，查看 traceback。缺少 `litearm` 模块通常说明固定 commit 的
GitHub 依赖没有装上；缺少 `litegrip` 模块说明包索引依赖没有装上。

## `torch.cuda.is_available()` 为 false

**现象：** 训练退回 CPU，或 `nvidia-smi` 报
`Driver/library version mismatch`。

**原因：** 正在运行的内核模块与已安装的用户态驱动库版本不一致。常见于升级
驱动后没有重启。

**处理：** 重启主机。如果仍不一致，先对齐 NVIDIA 驱动和库版本，再排查
LeRobot。工作区环境无法修复主机驱动不匹配。

## LeRobot 加载了错误的 torch 或 rclpy

**现象：** source ROS 后出现导入错误、CUDA 错误或 `rclpy` 错误。

**原因：** ROS 为另一套 Python 设置了 `PYTHONPATH` 和 `LD_LIBRARY_PATH`。

**处理：** 每条 LeRobot 命令都清除这两个变量：

```bash
env -u PYTHONPATH -u LD_LIBRARY_PATH \
  envs/lerobot-0.4.4/.venv/bin/lerobot-record --help
```

不要在运行 LeRobot 的 shell 中激活 ROS 工作区。

## 串口设备 Permission denied

**现象：** 连接机械臂时出现 `PermissionError` 或 `Errno 13`。

**处理：**

```bash
sudo usermod -aG dialout "$USER"
```

重新登录。确认设备路径：

```bash
ls -l /dev/serial/by-id/
```

`station.env` 使用 by-id 路径，不要用 `/dev/ttyACM0`。

## `can0` 处于 down 状态或夹爪无响应

**处理：**

```bash
sudo ip link set can0 up type can bitrate 1000000
ip -details link show can0
```

确认 CAN 接口与 CDC 设备属于同一台机械臂。两者不一致时，插件会拒绝启动
录制桥。

## 相机缺失或画面冻结

**处理：** 用 LeRobot 的工具列出相机：

```bash
envs/lerobot-0.4.4/.venv/bin/lerobot-find-cameras
```

更新 `stations/bench-a/cameras.json` 和 `station.env`。使用稳定的设备路径，
例如 `/dev/video0` 或 udev 别名，不要使用重启后会变化的枚举序号。画面冻结
通常是 USB 带宽或供电问题；降低分辨率或使用带电源的 Hub。

## 数据集没有上传，或意外上传了

**现象：** 无网络时本地运行失败，或运行未经显式推送就出现在 Hub 上。

**原因：** LeRobot 0.4.4 的 `--dataset.push_to_hub` 默认是 `true`。

**处理：** 本地运行传 `--dataset.push_to_hub=false`。工作区配方已经这样
处理。只有数据集检查通过且存储负责人批准上传后，才设为 `true`。

## 数据集名中的 `eval_` 触发 `ValueError`

**现象：** 提供策略时 LeRobot 拒绝 `local/run_01`；未提供策略时拒绝
`local/eval_run_01`。

**原因：** LeRobot 0.4.4 对评测运行强制命名约定。

**处理：** 策略 rollout 使用 `local/eval_<run_id>`，训练采集使用
`local/<run_id>`。前缀属于路径的第二段。

## 数据集目录存在但 `LeRobotDataset` 无法加载

**现象：** 缺少 `meta/info.json`、parquet footer 缺失，或视频无法解码。

**原因：** 录制进程在数据集收尾前被杀掉，或磁盘空间耗尽。

**处理：** 停止使用该运行，重新录制。不要修补 `meta/stats.json`，也不要
手工编辑 parquet。LeRobotDataset v3.0 依赖收尾时生成的元数据和文件 footer。

## checkpoint 无法通过策略 preflight

**现象：** `check_policy.py` 退出码为 `1`，报告特征不匹配。

**原因：** checkpoint 训练时的 state/action 维度、相机名或 `robot_type` 与
部署适配器不一致。

**处理：** 用匹配的数据集重新训练，或改用与训练契约一致的适配器。不要强行
把 checkpoint 套到不同契约上。

## 找不到 `lerobot-rollout`

**原因：** `lerobot-rollout` 从 LeRobot 0.6.1 开始提供。本工作区固定 0.4.4。

**处理：** 使用 `recipes/deploy.sh`，它调用
`lerobot-record --policy.path`。不要把 0.7 装进 0.4.4 环境。

## `--help` 中看不到 `--policy.path`

**原因：** LeRobot 0.4.4 通过配置解析器接受 `--policy.path`，但不在生成的
帮助里列出。

**处理：** 按文档使用。插件的部署测试覆盖这条路径。
