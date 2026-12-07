#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

: "${POLICY_PATH:?Set POLICY_PATH to a SmolVLA checkpoint}"
: "${DATASET_ROOT:?Set DATASET_ROOT, for example data/litearm-pick-place-v10}"
: "${DATASET_ID:?Set DATASET_ID, for example local/litearm-pick-place-v10}"
: "${RUN_ID:?Set RUN_ID, for example smolvla_pick_place_v10}"

PYTHON="${LITEARM_PYTHON:-$REPO_ROOT/envs/lerobot-0.4.4/.venv/bin/python}"

env -u PYTHONPATH -u LD_LIBRARY_PATH \
  "$PYTHON" -m lerobot.scripts.lerobot_train \
  --dataset.repo_id="$DATASET_ID" \
  --dataset.root="$DATASET_ROOT" \
  --policy.path="$POLICY_PATH" \
  --output_dir="outputs/train/$RUN_ID" \
  --job_name="$RUN_ID" \
  --policy.device="${DEVICE:-cuda}" \
  --steps="${STEPS:-20000}" \
  --batch_size="${BATCH_SIZE:-4}" \
  --save_freq="${SAVE_FREQ:-5000}" \
  --seed="${SEED:-0}"
