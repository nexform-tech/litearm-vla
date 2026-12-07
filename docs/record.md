English | [简体中文](record.zh-CN.md)

This guide records LiteArm demonstrations with LeRobot 0.4.4 for engineers who
operate the arm on a configured station.

# Record

## Prerequisites

- The environment from [Setup](setup.md) is installed.
- The arm, gripper, and cameras are connected and checked.
- The station file exists at `stations/bench-a/station.env`.
- The teleop GUI and the recording bridge are running. Start them as described
  in the plugin repository at `../lerobot_robot_litearm/docs/teleop-record-bridge.md`.
  The recipe assumes the bridge publishes on `127.0.0.1:17449`.

The teleop GUI owns the follower USB CDC device and the gripper CAN bus while
you record. The recording bridge subscribes to the GUI status stream, and the
LeRobot recorder reads from the bridge. Do not start another process that opens
the same devices.

## 1. Configure the station

Copy the reviewed template once per host and edit the device paths:

```bash
cd /home/yd/wl/VLA/litearm-vla
cp stations/bench-a/station.env.example stations/bench-a/station.env
$EDITOR stations/bench-a/station.env
```

The template sets:

| Variable | Meaning |
| --- | --- |
| `ARM_ID` | Logical arm identifier shared with the teleop bridge |
| `LITEARM_PORT` | Follower USB CDC by-id path |
| `LITEGRIP_CALIBRATION` | Calibrated gripper JSON for this unit |
| `CAPTURE_ROOT` | Local dataset root, usually `data` |
| `TELEOP_RECORD_HOST` | Bridge host, usually `127.0.0.1` |
| `TELEOP_RECORD_PORT` | Bridge record port, usually `17449` |
| `TELEOP_TOPIC_PREFIX` | Zenoh topic prefix, usually `litearm/record_bridge/v1` |
| `REQUIRE_GRIPPER` | `true` for 8-D arm plus gripper data, `false` for 7-D |

Do not commit `station.env`. It contains local device paths and unit-specific
calibration paths.

## 2. Record

Set a run identifier and run the recipe. Keep the identifier stable: it becomes
the dataset directory name and the teleop session id.

```bash
cd /home/yd/wl/VLA/litearm-vla
RUN_ID=20261207_op07_pick_red_cup_01 \
TASK='pick the red cup and place it in the box' \
recipes/record_bridge.sh
```

The recipe calls `lerobot-record` with:

- `--robot.type=litearm_teleop_mirror`
- `--teleop.type=litearm_teleop_action`
- `--dataset.repo_id=local/<RUN_ID>`
- `--dataset.root=<CAPTURE_ROOT>/<RUN_ID>`
- `--dataset.push_to_hub=false`
- `--dataset.video=true`
- `--dataset.vcodec=h264`
- `--dataset.fps=30`

It also forwards the bridge session, host, port, topic prefix, and gripper
flags to both adapters. The adapters verify that they see the same publisher
session before recording.

## 3. Operate the episode

The LeRobot recorder uses the keyboard:

| Key | Action |
| --- | --- |
| `Right` or `n` | Save the current episode and continue |
| `Left` or `r` | Discard the current episode and retry |
| `Esc` or `q` | Stop, finalize videos, and exit |

Record one episode first. Check the dataset before you record a batch.

## 4. Verify the dataset

The dataset is a LeRobotDataset v3.0 directory:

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

Expected:

- `robot_type` is `litearm_teleop_mirror` for bridge captures.
- The state and action shapes are 8-D when `REQUIRE_GRIPPER=true`.
- `observation.images.wrist` and `observation.images.front` exist when both
  cameras are configured.
- `fps` is 30.

Do not train on a dataset whose `robot_type`, feature names, or dimensions do
not match the deployment adapter.

## 5. Record a batch

After one episode passes inspection, raise `--dataset.num_episodes` in the
recipe or pass `NUM_EPISODES` if the recipe exposes it. Keep the same station,
task instruction, camera layout, and gripper mode for the whole batch.

Use the task card under `tasks/` as the source of the instruction and success
criteria. A different instruction is a different dataset.

## Do not

- Do not run a direct-hardware adapter such as `litearm_grip_camera` while the
  teleop GUI owns the follower device. The bridge recipe uses the read-only
  mirror adapter.
- Do not mix evaluation rollouts into a training dataset. Evaluation runs use
  a dataset name that starts with `eval_`.
- Do not change camera names or joint order between recordings. The policy
  learns the contract you record.
- Do not enable Hub upload until the local dataset has passed inspection.
  LeRobot 0.4.4 defaults `--dataset.push_to_hub` to `true`; the recipe passes
  `false` explicitly.
