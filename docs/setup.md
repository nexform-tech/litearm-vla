English | [简体中文](setup.zh-CN.md)

This guide installs and verifies the LiteArm LeRobot 0.4.4 workspace for
engineers who record, train, and deploy on the real arm.

# Setup

## Prerequisites

- Ubuntu 22.04 on the recording and deployment host.
- Python 3.10.12. The workspace environment is pinned to 3.10 because the
  current hardware plugin and its SDK are qualified on 3.10.
- `uv` 0.8 or newer.
- `git`, `ffmpeg`, `can-utils`, and `iproute2`.
- Read access to the `nexform-tech` repositories. The plugin installs
  `litearm-python` from a pinned GitHub commit and `litegrip-python` from the
  package index.
- USB access to the arm, SocketCAN access to the gripper, and access to the
  cameras. The current user must be able to read and write the serial device.

Do not source a ROS environment before running LeRobot commands. ROS injects
`PYTHONPATH` and `LD_LIBRARY_PATH` and can load a different Python or a
different `rclpy`. Use a clean shell, or clear both variables as shown below.

## 1. Clone the hardware plugin

The plugin is a separate repository. Keep it next to this workspace:

```bash
cd /home/yd/wl/VLA/litearm-vla
test -d ../lerobot_robot_litearm || \
  git clone https://github.com/nexform-tech/lerobot_robot_litearm.git ../lerobot_robot_litearm
```

## 2. Create the environment

The environment definition lives in `envs/lerobot-0.4.4`. `uv sync` creates
`envs/lerobot-0.4.4/.venv` and installs LeRobot 0.4.4:

```bash
cd /home/yd/wl/VLA/litearm-vla
uv sync --project envs/lerobot-0.4.4
```

The first sync downloads PyTorch and related wheels. Expect several minutes
and about 1 GB of downloads.

## 3. Install the plugin

Install the plugin into the same environment. Use an editable install while
you work on the adapter; use a pinned wheel or git tag for a release host:

```bash
uv pip install \
  --python envs/lerobot-0.4.4/.venv/bin/python \
  -e ../lerobot_robot_litearm \
  "lerobot==0.4.4"
```

## 4. Verify plugin discovery

LeRobot discovers third-party hardware by distribution name and class naming.
The command must list the LiteArm types:

```bash
cd /home/yd/wl/VLA/litearm-vla
env -u PYTHONPATH -u LD_LIBRARY_PATH \
  envs/lerobot-0.4.4/.venv/bin/lerobot-record --help \
  | grep -E 'litearm(_camera|_grip_camera)?'
```

Expected output includes:

```text
litearm,litearm_camera,litearm_grip_camera,litearm_teleop_mirror
```

If the types are missing, the plugin is not installed in this environment or
the import failed. Run `python -c "import lerobot_robot_litearm"` with the same
interpreter and read the traceback.

## 5. Check the host devices

Record the serial path by ID, not by enumeration order:

```bash
ls -l /dev/serial/by-id/
ip -details link show can0
envs/lerobot-0.4.4/.venv/bin/lerobot-find-cameras
```

The arm uses USB CDC. The gripper uses SocketCAN at 1 Mbit/s. Confirm that the
CAN interface belongs to the same physical arm as the CDC device. The plugin
refuses to start the recording bridge when the two do not match.

## 6. Copy the station template

The station file contains local device paths and must not be committed:

```bash
cp stations/bench-a/station.env.example stations/bench-a/station.env
$EDITOR stations/bench-a/station.env
```

`station.env` is ignored by Git. Keep `station.env.example` as the reviewed
template and put only machine-specific values in `station.env`.

## Troubleshooting

**`ModuleNotFoundError: No module named 'lerobot_robot_litearm'`**

Install the plugin with the interpreter that runs `lerobot-record`, not with
the system Python:

```bash
uv pip install --python envs/lerobot-0.4.4/.venv/bin/python -e ../lerobot_robot_litearm
```

**LeRobot imports the wrong `torch` or `rclpy`**

A sourced ROS environment is leaking into the process. Clear both variables:

```bash
env -u PYTHONPATH -u LD_LIBRARY_PATH envs/lerobot-0.4.4/.venv/bin/lerobot-record --help
```

**Permission denied on `/dev/ttyACM*`**

Add the current user to the `dialout` group, then start a new login session:

```bash
sudo usermod -aG dialout "$USER"
```

**`can0` is down**

Bring the interface up at the bitrate used by the gripper:

```bash
sudo ip link set can0 up type can bitrate 1000000
ip -details link show can0
```
