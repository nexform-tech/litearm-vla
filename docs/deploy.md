English | [简体中文](deploy.zh-CN.md)

This guide runs a trained checkpoint on the LiteArm with LeRobot 0.4.4 for
engineers who perform a supervised real-robot rollout.

# Deploy

## Status

The validated deployment path in the plugin repository is LeRobot 0.4.4 with
`lerobot-record --policy.path`. Physical acceptance is still pending: safety
gates, gripper semantics, and the hardware pilot are tracked in the plugin
repository. Run only supervised, low-speed trials until those checks close.

LeRobot 0.7.x uses `lerobot-rollout` instead. That command does not exist in
the 0.4.4 environment. Do not install both versions into one environment.

## Safety checks

Complete every item before the first rollout:

- The emergency stop is reachable and tested.
- The arm has clear travel and the workspace is free of people.
- The current user has read and write access to the follower CDC device.
- `can0` is up at 1 Mbit/s and belongs to the same arm as the CDC device.
- The gripper calibration matches the mounted unit.
- Camera identities match the training dataset.
- The teleop bridge and GUI are stopped. The deployment process must be the
  only owner of the follower CDC and gripper CAN.
- The policy preflight passes.
- Start with conservative speed and acceleration. Do not raise the defaults
  for the first trial.

## 1. Check the policy offline

The plugin ships an offline checker. It loads the policy configuration, builds
the robot feature contract without opening a device, and compares input and
output shapes:

```bash
cd /home/yd/wl/VLA/litearm-vla
env -u PYTHONPATH -u LD_LIBRARY_PATH \
  envs/lerobot-0.4.4/.venv/bin/python \
  ../lerobot_robot_litearm/tools/check_policy.py \
  --policy "$POLICY_PATH" \
  --robot-type litearm_grip_camera
```

Exit status must be `0`. A mismatch means the checkpoint was trained on a
different feature contract and must not run on this arm.

## 2. Run one episode

Set the policy path and a run identifier. The dataset name must start with
`eval_` when a policy is provided; LeRobot 0.4.4 enforces this rule.

```bash
cd /home/yd/wl/VLA/litearm-vla
POLICY_PATH=outputs/train/act_pick_place_v10/checkpoints/last/pretrained_model \
RUN_ID=20261207_eval_act_01 \
TASK='pick the red cup and place it in the box' \
recipes/deploy.sh
```

The recipe calls `lerobot-record` with:

- `--robot.type=litearm_grip_camera`
- `--policy.path=<POLICY_PATH>`
- `--dataset.repo_id=local/eval_<RUN_ID>`
- `--dataset.root=<CAPTURE_ROOT>/eval_<RUN_ID>`
- `--dataset.num_episodes=1`
- `--dataset.episode_time_s=10`
- `--dataset.reset_time_s=5`
- `--dataset.push_to_hub=false`

It also enables the arm and gripper together and passes the calibrated gripper
file. The plugin clamps the policy action to firmware soft limits and applies
the configured slew limit in the servo loop.

## 3. Stop and roll back

`Ctrl-C` stops the loop. LeRobot finalizes the episodes already saved and calls
`robot.disconnect()`. The plugin hands the arm back with a zero-motion `movej`
to the measured pose.

If the arm does not stop, use the physical emergency stop. Do not rely on the
terminal.

Keep the deployment log and the evaluation dataset under `data/eval_<RUN_ID>`.
They are evidence for the acceptance review.

## 4. Inspect the rollout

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

The evaluation dataset must not be added to a training set. Keep evaluation
and training data separate by name and by directory.

## Limits

- `target_timeout_s=2.0`: if the policy loop stops producing actions for two
  seconds after the first action, the plugin treats the loop as stalled and
  hands the arm back. Raise it only when inference is intentionally slower
  than 0.5 Hz.
- The gripper action is a calibrated opening in radians. The default binary
  mode maps it to full open or a force-limited grasp at mid-travel. Use
  `--robot.gripper.opening_mode=continuous` only when the dataset and policy
  use continuous opening.
- The policy preflight checks shapes, not behaviour. A shape-compatible policy
  can still be wrong. Supervised, low-speed trials are mandatory.

## Do not

- Do not run `lerobot-rollout` in the 0.4.4 environment.
- Do not deploy while the teleop bridge owns the devices.
- Do not reuse an evaluation dataset for training.
- Do not disable the target timeout without a documented reason.
