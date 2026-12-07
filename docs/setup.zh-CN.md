[English](setup.md) | 简体中文

本指南安装并验证 LiteArm 的 LeRobot 0.4.4 工作区，面向需要在真机上采集、
训练和部署的工程师。

# 环境安装

## 前置条件

- 采集和部署主机使用 Ubuntu 22.04。
- Python 3.10.12。当前硬件插件及其 SDK 只在 3.10 上完成验证，因此工作区
  环境固定为 3.10。
- `uv` 0.8 或更新版本。
- `git`、`ffmpeg`、`can-utils` 和 `iproute2`。
- 有 `nexform-tech` 仓库的读取权限。插件从 GitHub 的固定 commit 安装
  `litearm-python`，`litegrip-python` 从包索引安装。
- 能访问机械臂 USB、夹爪 SocketCAN 和相机。当前用户必须对串口设备有读写
  权限。

运行 LeRobot 命令前不要 source ROS 环境。ROS 会注入 `PYTHONPATH` 和
`LD_LIBRARY_PATH`，可能加载另一套 Python 或 `rclpy`。使用干净的 shell，
或按下文清除这两个变量。

## 1. 克隆硬件插件

插件是独立仓库，与本工作区放在同一级目录：

```bash
cd /home/yd/wl/VLA/litearm-vla
test -d ../lerobot_robot_litearm || \
  git clone https://github.com/nexform-tech/lerobot_robot_litearm.git ../lerobot_robot_litearm
```

## 2. 创建环境

环境定义在 `envs/lerobot-0.4.4`。`uv sync` 会创建
`envs/lerobot-0.4.4/.venv` 并安装 LeRobot 0.4.4：

```bash
cd /home/yd/wl/VLA/litearm-vla
uv sync --project envs/lerobot-0.4.4
```

首次同步会下载 PyTorch 及相关 wheel，通常需要几分钟，下载量约 1 GB。

## 3. 安装插件

把插件安装到同一个环境。开发适配器时使用 editable 安装；发布主机使用固定
版本的 wheel 或 git tag：

```bash
uv pip install \
  --python envs/lerobot-0.4.4/.venv/bin/python \
  -e ../lerobot_robot_litearm \
  "lerobot==0.4.4"
```

## 4. 验证插件发现

LeRobot 通过发行包名和类命名约定发现第三方硬件。下面的命令必须列出
LiteArm 类型：

```bash
cd /home/yd/wl/VLA/litearm-vla
env -u PYTHONPATH -u LD_LIBRARY_PATH \
  envs/lerobot-0.4.4/.venv/bin/lerobot-record --help \
  | grep -E 'litearm(_camera|_grip_camera)?'
```

预期输出包含：

```text
litearm,litearm_camera,litearm_grip_camera,litearm_teleop_mirror
```

如果没有这些类型，说明插件没有安装到该环境，或导入失败。用同一个解释器
运行 `python -c "import lerobot_robot_litearm"` 并查看 traceback。

## 5. 检查主机设备

使用 by-id 路径记录串口，不要依赖枚举顺序：

```bash
ls -l /dev/serial/by-id/
ip -details link show can0
envs/lerobot-0.4.4/.venv/bin/lerobot-find-cameras
```

机械臂使用 USB CDC。夹爪使用 1 Mbit/s 的 SocketCAN。确认 CAN 接口与 CDC
设备属于同一台机械臂。两者不匹配时，插件的录制桥会拒绝启动。

## 6. 复制工位模板

工位文件包含本机设备路径，不能提交：

```bash
cp stations/bench-a/station.env.example stations/bench-a/station.env
$EDITOR stations/bench-a/station.env
```

`station.env` 已被 Git 忽略。保留 `station.env.example` 作为评审过的模板，
只把机器相关的值写进 `station.env`。

## 故障排查

**`ModuleNotFoundError: No module named 'lerobot_robot_litearm'`**

用运行 `lerobot-record` 的解释器安装插件，不要用系统 Python：

```bash
uv pip install --python envs/lerobot-0.4.4/.venv/bin/python -e ../lerobot_robot_litearm
```

**LeRobot 加载了错误的 `torch` 或 `rclpy`**

已 source 的 ROS 环境泄漏进了进程。清除两个变量：

```bash
env -u PYTHONPATH -u LD_LIBRARY_PATH envs/lerobot-0.4.4/.venv/bin/lerobot-record --help
```

**访问 `/dev/ttyACM*` 提示 Permission denied**

把当前用户加入 `dialout` 组，然后重新登录：

```bash
sudo usermod -aG dialout "$USER"
```

**`can0` 处于 down 状态**

按夹爪使用的比特率拉起接口：

```bash
sudo ip link set can0 up type can bitrate 1000000
ip -details link show can0
```
