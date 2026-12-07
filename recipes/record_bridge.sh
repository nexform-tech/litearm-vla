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

: "${RUN_ID:?Set RUN_ID, for example 20261207_op07_pick_red_cup_01}"
: "${TASK:?Set TASK to the instruction from the task card}"

CAMERAS_JSON="$(cat "$REPO_ROOT/$CAMERAS_FILE")"
PYTHON="${LITEARM_PYTHON:-$REPO_ROOT/envs/lerobot-0.4.4/.venv/bin/python}"

case "$CAPTURE_ROOT" in
  /*) DATASET_ROOT="$CAPTURE_ROOT/$RUN_ID" ;;
  *) DATASET_ROOT="$REPO_ROOT/$CAPTURE_ROOT/$RUN_ID" ;;
esac

env -u PYTHONPATH -u LD_LIBRARY_PATH \
  "$PYTHON" -m lerobot.scripts.lerobot_record \
  --robot.type=litearm_teleop_mirror \
  --robot.record_protocol=gui_bridge \
  --robot.topic_prefix="$TELEOP_TOPIC_PREFIX" \
  --robot.record_host="$TELEOP_RECORD_HOST" \
  --robot.record_port="$TELEOP_RECORD_PORT" \
  --robot.arm_id="$ARM_ID" \
  --robot.session_id="$RUN_ID" \
  --robot.require_gripper="$REQUIRE_GRIPPER" \
  --robot.cameras="$CAMERAS_JSON" \
  --teleop.type="$TELEOP_TYPE" \
  --teleop.record_protocol=gui_bridge \
  --teleop.topic_prefix="$TELEOP_TOPIC_PREFIX" \
  --teleop.record_host="$TELEOP_RECORD_HOST" \
  --teleop.record_port="$TELEOP_RECORD_PORT" \
  --teleop.arm_id="$ARM_ID" \
  --teleop.session_id="$RUN_ID" \
  --teleop.require_gripper="$REQUIRE_GRIPPER" \
  --dataset.repo_id="local/$RUN_ID" \
  --dataset.root="$DATASET_ROOT" \
  --dataset.fps="$DATASET_FPS" \
  --dataset.video=true \
  --dataset.vcodec=h264 \
  --dataset.num_episodes="${NUM_EPISODES:-1}" \
  --dataset.episode_time_s="${EPISODE_TIME_S:-10}" \
  --dataset.reset_time_s="${RESET_TIME_S:-5}" \
  --dataset.single_task="$TASK" \
  --dataset.push_to_hub=false \
  --play_sounds=false
