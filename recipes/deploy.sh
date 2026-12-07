#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

STATION_FILE="${STATION_FILE:-$REPO_ROOT/stations/bench-a/station.env}"
if [[ ! -f "$STATION_FILE" ]]; then
  echo "Missing $STATION_FILE. Copy station.env.example first." >&2
  exit 1
fi

set -a
# shellcheck disable=SC1090
source "$STATION_FILE"
set +a

: "${POLICY_PATH:?Set POLICY_PATH to a local checkpoint directory}"
: "${RUN_ID:?Set RUN_ID, for example 20261207_eval_act_01}"
: "${TASK:?Set TASK to the instruction from the task card}"

CAMERAS_JSON="$(cat "$REPO_ROOT/$CAMERAS_FILE")"
PYTHON="${LITEARM_PYTHON:-$REPO_ROOT/envs/lerobot-0.4.4/.venv/bin/python}"

case "$CAPTURE_ROOT" in
  /*) EVAL_ROOT="$CAPTURE_ROOT/eval_$RUN_ID" ;;
  *) EVAL_ROOT="$REPO_ROOT/$CAPTURE_ROOT/eval_$RUN_ID" ;;
esac

env -u PYTHONPATH -u LD_LIBRARY_PATH \
  "$PYTHON" -m lerobot.scripts.lerobot_record \
  --robot.type=litearm_grip_camera \
  --robot.id="$ARM_ID" \
  --robot.port="$LITEARM_PORT" \
  --robot.enable_on_connect=true \
  --robot.gripper.enabled=true \
  --robot.gripper.calibration_file="$LITEGRIP_CALIBRATION" \
  --robot.cameras="$CAMERAS_JSON" \
  --policy.path="$POLICY_PATH" \
  --policy.device="${POLICY_DEVICE:-cuda}" \
  --dataset.repo_id="local/eval_$RUN_ID" \
  --dataset.root="$EVAL_ROOT" \
  --dataset.fps="$DATASET_FPS" \
  --dataset.video=true \
  --dataset.vcodec=h264 \
  --dataset.num_episodes="${NUM_EPISODES:-1}" \
  --dataset.episode_time_s="${EPISODE_TIME_S:-10}" \
  --dataset.reset_time_s="${RESET_TIME_S:-5}" \
  --dataset.single_task="$TASK" \
  --dataset.push_to_hub=false \
  --play_sounds=false
