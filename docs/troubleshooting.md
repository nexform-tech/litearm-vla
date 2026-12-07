English | [简体中文](troubleshooting.zh-CN.md)

This guide lists the failures seen while recording, training, and deploying
LiteArm policies with LeRobot 0.4.4, and the fix for each.

# Troubleshooting

## The LiteArm types are missing from `lerobot-record --help`

**Symptom:** the `--robot.type` list contains only upstream robots.

**Cause:** the plugin is not installed in the interpreter that runs the CLI, or
the import raised an error.

**Fix:**

```bash
cd /home/yd/wl/VLA/litearm-vla
uv pip install \
  --python envs/lerobot-0.4.4/.venv/bin/python \
  -e ../lerobot_robot_litearm \
  "lerobot==0.4.4"
envs/lerobot-0.4.4/.venv/bin/python -c "import lerobot_robot_litearm; print('ok')"
```

If the import fails, read the traceback. A missing `litearm` module usually
means the pinned GitHub dependency was not installed. A missing `litegrip`
module means the package-index dependency was not installed.

## `torch.cuda.is_available()` is false

**Symptom:** training falls back to CPU, or `nvidia-smi` reports
`Driver/library version mismatch`.

**Cause:** the running NVIDIA kernel module and the installed user-space
library differ. This often happens after a driver upgrade without a reboot.

**Fix:** reboot the host. If the mismatch remains, align the NVIDIA driver and
library versions before you debug LeRobot. The workspace environment cannot fix
a host driver mismatch.

## LeRobot loads the wrong torch or rclpy

**Symptom:** import errors, CUDA errors, or `rclpy` errors after sourcing ROS.

**Cause:** ROS sets `PYTHONPATH` and `LD_LIBRARY_PATH` for a different Python.

**Fix:** clear both variables for every LeRobot command:

```bash
env -u PYTHONPATH -u LD_LIBRARY_PATH \
  envs/lerobot-0.4.4/.venv/bin/lerobot-record --help
```

Do not activate a ROS workspace in the shell that runs LeRobot.

## Permission denied on the serial device

**Symptom:** `PermissionError` or `Errno 13` when connecting the arm.

**Fix:**

```bash
sudo usermod -aG dialout "$USER"
```

Start a new login session. Confirm the device path:

```bash
ls -l /dev/serial/by-id/
```

Use the by-id path in `station.env`, not `/dev/ttyACM0`.

## `can0` is down or the gripper does not respond

**Fix:**

```bash
sudo ip link set can0 up type can bitrate 1000000
ip -details link show can0
```

Confirm that the CAN interface belongs to the same physical arm as the CDC
device. The plugin refuses to start the recording bridge when they differ.

## A camera is missing or the image is frozen

**Fix:** list cameras with LeRobot's helper:

```bash
envs/lerobot-0.4.4/.venv/bin/lerobot-find-cameras
```

Update `stations/bench-a/cameras.json` and `station.env`. Use stable device
paths such as `/dev/video0` or a udev alias, not an enumeration index that
changes after reboot. A frozen frame is usually a USB bandwidth or power
problem; lower the resolution or use a powered hub.

## The dataset did not upload, or it uploaded unexpectedly

**Symptom:** a local run fails without network, or a run appears on the Hub
without an explicit push.

**Cause:** LeRobot 0.4.4 defaults `--dataset.push_to_hub` to `true`.

**Fix:** pass `--dataset.push_to_hub=false` for local runs. The workspace
recipes already do this. Set it to `true` only after the dataset passes
inspection and the storage owner approves the upload.

## `ValueError` about `eval_` in the dataset name

**Symptom:** LeRobot rejects `local/run_01` when a policy is provided, or
rejects `local/eval_run_01` when no policy is provided.

**Cause:** LeRobot 0.4.4 enforces a naming convention for evaluation runs.

**Fix:** use `local/eval_<run_id>` for policy rollouts and `local/<run_id>` for
training captures. The prefix belongs to the second path component.

## A dataset directory exists but `LeRobotDataset` cannot load it

**Symptom:** missing `meta/info.json`, missing parquet footer, or a video that
does not decode.

**Cause:** the recording process was killed before the dataset was finalized,
or the disk ran out of space.

**Fix:** stop using the run. Re-record it. Do not patch `meta/stats.json` or
hand-edit parquet files. LeRobotDataset v3.0 relies on the metadata and file
footers produced at finalization.

## The checkpoint fails policy preflight

**Symptom:** `check_policy.py` exits with status `1` and reports a feature
mismatch.

**Cause:** the checkpoint was trained on different state/action dimensions,
camera names, or a different `robot_type`.

**Fix:** retrain on a matching dataset, or deploy with the adapter that matches
the training contract. Do not force the checkpoint onto a different contract.

## `lerobot-rollout` is not found

**Cause:** `lerobot-rollout` exists in LeRobot 0.6.1 and later. This workspace
pins 0.4.4.

**Fix:** use `recipes/deploy.sh`, which calls `lerobot-record --policy.path`.
Do not install 0.7 into the 0.4.4 environment.

## `--policy.path` does not appear in `--help`

**Cause:** LeRobot 0.4.4 accepts `--policy.path` through its config parser but
does not list it in the generated help.

**Fix:** use it as documented. The plugin deployment tests exercise this path.
