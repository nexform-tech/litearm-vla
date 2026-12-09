English | [简体中文](train.zh-CN.md)

This guide trains a LeRobot 0.4.4 policy on a local LiteArm dataset for
engineers who prepare checkpoints for deployment.

# Train

## Prerequisites

- The dataset is a LeRobotDataset v3.0 directory under `data/`.
- The environment from [Setup](setup.md) is installed.
- A CUDA GPU is available for practical training. The reference laptop has an
  RTX 4060 with 8 GB, which is enough for ACT on small datasets and for
  inference. Pi0.5 and larger VLA fine-tuning need 24 GB or more.

Check the dataset schema before training:

```bash
cd /home/yd/wl/VLA/litearm-vla
envs/lerobot-0.4.4/.venv/bin/python - <<'PY'
import json
from pathlib import Path

root = Path("data/litearm-pick-place-v10")
info = json.loads((root / "meta/info.json").read_text())
print("robot_type:", info["robot_type"])
print("episodes:", info["total_episodes"])
print("fps:", info["fps"])
for key in sorted(info["features"]):
    if key.startswith("observation") or key == "action":
        print(key, info["features"][key]["shape"])
PY
```

Recorders often leave a long idle head and tail. Trim them before a long
training run; see [Dataset trimming](dataset-trimming.md).

The state and action dimensions must match the adapter you plan to deploy.
An 8-D dataset uses `litearm_grip_camera`, which requires the fixed `wrist`
and `front` cameras. The current plugin does not ship a single-camera 8-D
adapter; a one-camera capture needs a matching adapter before deployment. A
7-D dataset uses `litearm_camera` or `litearm`.

The registry's `litearm-pick-place-v10` has one `wrist` camera. Treat it as
training data until a matching single-camera deployment adapter exists, or
re-record with both `wrist` and `front`.

## 1. Train ACT

ACT is the recommended first policy. It trains from scratch, needs less compute
than a VLA, and exposes data or contract problems quickly.

```bash
cd /home/yd/wl/VLA/litearm-vla
DATASET_ROOT=data/litearm-pick-place-v10 \
DATASET_ID=local/litearm-pick-place-v10 \
RUN_ID=act_pick_place_v10 \
recipes/train_act.sh
```

The recipe calls:

```bash
lerobot-train \
  --dataset.repo_id=local/litearm-pick-place-v10 \
  --dataset.root=data/litearm-pick-place-v10 \
  --policy.type=act \
  --output_dir=outputs/train/act_pick_place_v10 \
  --job_name=act_pick_place_v10 \
  --policy.device=cuda \
  --steps=20000 \
  --batch_size=8 \
  --save_freq=5000
```

Adjust `BATCH_SIZE`, `STEPS`, `SAVE_FREQ`, and `DEVICE` with environment
variables when the recipe exposes them. Keep the defaults for the first run.

## 2. Find the checkpoint

LeRobot writes checkpoints under the run directory:

```text
outputs/train/act_pick_place_v10/
└── checkpoints/
    ├── 005000/pretrained_model/
    ├── 010000/pretrained_model/
    ├── 015000/pretrained_model/
    ├── 020000/pretrained_model/
    └── last -> 020000
```

Use `checkpoints/last/pretrained_model` as the policy path. It contains
`config.json`, `model.safetensors`, `train_config.json`, and the processor
state.

## 3. Fine-tune a policy

To continue from a checkpoint, pass `--policy.path` instead of
`--policy.type`. LeRobot reads the policy class and configuration from the
checkpoint:

```bash
cd /home/yd/wl/VLA/litearm-vla
env -u PYTHONPATH -u LD_LIBRARY_PATH \
  envs/lerobot-0.4.4/.venv/bin/lerobot-train \
  --dataset.repo_id=local/litearm-pick-place-v10 \
  --dataset.root=data/litearm-pick-place-v10 \
  --policy.path=outputs/train/act_pick_place_v10/checkpoints/last/pretrained_model \
  --output_dir=outputs/train/act_pick_place_v10_ft \
  --job_name=act_pick_place_v10_ft \
  --policy.device=cuda \
  --steps=10000 \
  --batch_size=8
```

For a VLA, use the checkpoint and policy type that match the model. Check the
model card for the required LeRobot version and GPU memory. Do not assume a
checkpoint trained with LeRobot 0.7.x loads in 0.4.4.

## 4. Evaluate

Offline loss is not a deployment metric. Use the real arm:

```bash
POLICY_PATH=outputs/train/act_pick_place_v10/checkpoints/last/pretrained_model \
RUN_ID=20261207_eval_act_01 \
recipes/deploy.sh
```

LeRobot's simulation benchmarks, such as LIBERO and Meta-World, use different
embodiments. Use them for algorithm sanity checks, not as LiteArm acceptance.

## Do not

- Do not train on an evaluation dataset. Evaluation runs use a name starting
  with `eval_`; keep them out of the training set.
- Do not mix 7-D and 8-D datasets in one run unless the policy config and
  action space explicitly support it.
- Do not change normalization statistics by editing `meta/stats.json`. Fix the
  recording instead.
- Do not start a long run before one short run has produced a loadable
  checkpoint and a successful policy preflight.
