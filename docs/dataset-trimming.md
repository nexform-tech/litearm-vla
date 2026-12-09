English | [简体中文](dataset-trimming.zh-CN.md)

This guide trims idle head and tail frames from a LeRobot v3.0 dataset for
engineers who want to remove operator wait time and reduce dataset size.

# Dataset trimming

`scripts/trim_idle_episodes.py` detects frames where the arm is not moving,
cuts them from the start and end of each episode, and writes a new dataset. The
source dataset is never modified.

The script reads `observation.state` by default. It normalizes each joint's
frame-to-frame motion by that joint's 1st-99th percentile range, so the
threshold works for radians, encoder counts, and gripper units alike.

## Prerequisites

- The environment from [Setup](setup.md) is installed.
- The dataset is a LeRobotDataset v3.0 directory. The script rejects v2.1 with
  a conversion hint.
- For v2.1 input, convert a copy first. The converter works in place: it moves
  the v2.1 directory to `<name>_old` and writes v3.0 at `<name>`.

```bash
envs/lerobot-0.4.4/.venv/bin/python \
  -m lerobot.datasets.v30.convert_dataset_v21_to_v30 \
  --repo-id <dataset-dir-name> \
  --root <parent-dir> \
  --push-to-hub=false
```

The converter stream-copies video, so the conversion itself does not re-encode
the frames.

## Quick start

Preview the decision without writing:

```bash
cd /home/yd/wl/VLA/litearm-vla
envs/lerobot-0.4.4/.venv/bin/python scripts/trim_idle_episodes.py \
  --src data/litearm-pick-place-v10 \
  --dst data/litearm-pick-place-v10-trimmed \
  --dry-run
```

Write the lossless dataset:

```bash
envs/lerobot-0.4.4/.venv/bin/python scripts/trim_idle_episodes.py \
  --src data/litearm-pick-place-v10 \
  --dst data/litearm-pick-place-v10-trimmed
```

Write a smaller, re-encoded dataset:

```bash
envs/lerobot-0.4.4/.venv/bin/python scripts/trim_idle_episodes.py \
  --src data/litearm-pick-place-v10 \
  --dst data/litearm-pick-place-v10-trimmed-compact \
  --reencode-video --video-crf 23 --video-preset veryfast
```

The dry-run prints one row per episode with the head trim, tail trim, kept
frames, and status. Review it before a real run.

## How detection works

For each episode, the script computes the per-frame motion of
`observation.state`. A frame is active when the normalized motion is at least
`--threshold`. The script fills inactive gaps no longer than `--gap-frames`,
ignores active runs shorter than `--min-run-frames`, and keeps `--buffer`
frames on each side of the active range.

Episodes with fewer than `--min-active-frames` active frames are treated as
static. They are removed by default; pass `--keep-static` to keep them whole.
Episodes shorter than `--min-kept-frames` after trimming are also removed.

The default settings are conservative for a first pass. Tune the threshold
after inspecting the per-episode decisions in `trim_report.json` and, when
needed, the videos. Do not tune only to hit a target frame count.

## Output

The output is a complete LeRobot v3.0 dataset:

- `data/` contains the trimmed rows with renumbered `index`, `frame_index`,
  `timestamp`, and `episode_index`.
- `videos/` is copied byte-for-byte by default, or re-encoded with
  `--reencode-video`.
- `meta/info.json`, `meta/stats.json`, and `meta/episodes/` are rebuilt.
- `trim_report.json` records the per-episode decision and the video mode.

The new dataset is written to a sibling temporary directory, validated, and
only then replaces `--dst`. A failed `--overwrite` leaves the previous output
untouched. The data parquet keeps the source Arrow schema when it is available.

Source `info.json` splits are mapped onto the kept episodes. A split with no
kept episodes is omitted; a non-contiguous split is written as comma-separated
ranges.

Numeric statistics are recomputed. Image and video statistics are copied from
the source because they are sampled rather than frame-exact; their `count` is
the source sample count, not the kept frame count. Re-encoding shifts the pixel
statistics slightly.

## Parameters

| Option | Default | Meaning |
| --- | --- | --- |
| `--threshold` | `0.005` | Normalized per-frame motion that counts as active |
| `--buffer` | `10` | Kept frames before and after the active range |
| `--gap-frames` | `3` | Inactive gaps up to this length are filled |
| `--min-run-frames` | `2` | Active runs shorter than this are ignored |
| `--min-active-frames` | `10` | Below this, the episode is treated as static |
| `--min-kept-frames` | `10` | Episodes shorter than this after trimming are dropped |
| `--no-trim-start` | off | Keep the original head |
| `--no-trim-end` | off | Keep the original tail |
| `--keep-static` | off | Keep fully static episodes unchanged |
| `--reencode-video` | off | Re-encode video instead of copying it |
| `--video-crf` | `23` | libx264 CRF; lower keeps more detail |
| `--video-preset` | `veryfast` | libx264 preset; `medium` keeps slightly more detail |
| `--overwrite` | off | Replace an existing output after the new output validates |

## Video modes

By default, video bytes are copied and only the per-episode
`from_timestamp`/`to_timestamp` windows move. This is fast and lossless, but the
dropped frames stay in the file as unreferenced bytes.

With `--reencode-video`, the script decodes only the kept frames with PyAV,
encodes one new mp4 per camera with libx264, and rewrites the episode windows to
the new timeline. This reduces size when the source bitrate is high. On a
low-bitrate source, raise `--video-crf` (for example, 26 or 28) so the output is
smaller than the input.

The script checks the re-encoded video frame by frame: every frame must sit on
the expected `1 / fps` timestamp, and sampled boundary frames must reach at
least 30 dB PSNR against the source.

## Validate the result

Load the output with LeRobot:

```bash
envs/lerobot-0.4.4/.venv/bin/python - <<'PY'
from pathlib import Path
from lerobot.datasets.lerobot_dataset import LeRobotDataset

root = Path("data/litearm-pick-place-v10-trimmed")
dataset = LeRobotDataset("local/litearm-pick-place-v10-trimmed", root=root)
print(dataset.meta.total_episodes, dataset.meta.total_frames, len(dataset))
PY
```

The script performs the same load check itself unless you pass
`--no-validate`. It also compares the first and last kept frame of a sample of
episodes against the source. In re-encode mode it reports the minimum boundary
PSNR instead of requiring an exact match.

## Limits

- The script only supports LeRobot v3.0.
- Re-encoding requires an integer `fps`.
- Re-encoding writes one mp4 per camera. Very large datasets may prefer the
  default copy mode and an external video pipeline.
- Re-encoding is lossy. Use `--video-crf 18` or lower when image detail matters
  more than size.
- A policy may need a short tail to learn the settling pose. Use
  `--no-trim-end` when the task depends on the final hold.

## Naming derived datasets

Keep the source directory unchanged and write each trimmed version to a new
directory. Append a suffix that describes the treatment:

| Output | Suffix | Use |
| --- | --- | --- |
| Lossless trim | `-trimmed` | Compare or re-encode later |
| Re-encoded trim | `-trimmed-compact` | Training and storage |

Register each released dataset separately with its own episode and frame counts
in [the dataset registry](../registry/datasets.yaml). See
[Resource management](resource-management.md) for the naming and status rules.
