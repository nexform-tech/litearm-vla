#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

: "${POLICY_PATH:?Set POLICY_PATH to a LIBERO-compatible checkpoint}"

PYTHON="${LITEARM_PYTHON:-$REPO_ROOT/envs/lerobot-0.4.4/.venv/bin/python}"

env -u PYTHONPATH -u LD_LIBRARY_PATH \
  "$PYTHON" -m lerobot.scripts.lerobot_eval \
  --policy.path="$POLICY_PATH" \
  --policy.device="${DEVICE:-cuda}" \
  --env.type=libero \
  --env.task="${LIBERO_TASK:-libero_object}" \
  --eval.n_episodes="${N_EPISODES:-10}" \
  --eval.batch_size="${BATCH_SIZE:-1}"
