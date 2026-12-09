#!/usr/bin/env python3
"""Trim idle head/tail frames from a LeRobot v3.0 dataset.

The source dataset is never modified. By default the output keeps the original
video files byte-for-byte and only moves the per-episode video windows. Pass
``--reencode-video`` to cut the kept frames into new, smaller videos instead.

Run it with the LeRobot environment, not the system Python:

    envs/lerobot-0.4.4/.venv/bin/python scripts/trim_idle_episodes.py \\
        --src data/litearm-pick-place-v10 \\
        --dst data/litearm-pick-place-v10-trimmed \\
        --dry-run

Then drop ``--dry-run`` to write the new dataset. The detector normalizes each
joint's frame-to-frame motion by that joint's 1st-99th percentile range, so
``--threshold 0.005`` means "0.5% of the joint range per frame". The output root
also gets ``trim_report.json`` with the per-episode head/tail decision.

To write a smaller, lossy dataset:

    envs/lerobot-0.4.4/.venv/bin/python scripts/trim_idle_episodes.py \\
        --src data/litearm-pick-place-v10 \\
        --dst data/litearm-pick-place-v10-trimmed-compact \\
        --reencode-video --video-crf 23 --video-preset veryfast

Video modes:

- default: copy the source mp4 bytes and update the per-episode windows. Fast and
  lossless, but the dropped frames stay in the file as unreferenced bytes.
- ``--reencode-video``: re-encode the kept frames with PyAV/libx264 and write one
  new mp4 per camera. Smaller output, but lossy and slower. Control the size and
  quality with ``--video-crf`` and ``--video-preset``.

Numerical statistics are recomputed; image/video statistics are kept from the
source because they are sampled rather than frame-exact. Their ``count`` is the
source sample count, not the kept frame count. Re-encoding shifts the pixel
statistics slightly.

The output is written to a sibling temporary directory, validated, and then
moved into place; a failed ``--overwrite`` leaves the previous dataset
untouched. Source ``info.json`` splits are remapped to the kept episodes.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import tempfile
import uuid
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq


def _read_episode_metadata(root: Path) -> pd.DataFrame:
    files = sorted((root / "meta" / "episodes").rglob("*.parquet"))
    if not files:
        raise SystemExit(f"no episode metadata found under {root / 'meta' / 'episodes'}")
    frames = [pq.read_table(path).to_pandas() for path in files]
    return pd.concat(frames, ignore_index=True).sort_values("episode_index").reset_index(drop=True)


def _read_data(root: Path) -> pd.DataFrame:
    files = sorted((root / "data").rglob("*.parquet"))
    if not files:
        raise SystemExit(f"no data parquet found under {root / 'data'}")
    return pd.concat([pd.read_parquet(path) for path in files], ignore_index=True)


def _read_data_schema(root: Path) -> pa.Schema | None:
    files = sorted((root / "data").rglob("*.parquet"))
    return pq.read_schema(files[0]) if files else None


def _motion_scale(values: np.ndarray) -> np.ndarray:
    scale = np.percentile(values, 99, axis=0) - np.percentile(values, 1, axis=0)
    fallback = values.max(axis=0) - values.min(axis=0)
    scale = np.where(scale > 0, scale, fallback)
    return np.where(scale > 0, scale, 1.0)


def _run_lengths(mask: np.ndarray) -> list[tuple[int, int]]:
    """Return half-open [start, end) runs of True values."""
    runs: list[tuple[int, int]] = []
    start = None
    for i, value in enumerate(mask):
        if value and start is None:
            start = i
        elif not value and start is not None:
            runs.append((start, i))
            start = None
    if start is not None:
        runs.append((start, len(mask)))
    return runs


def _smooth_active(active: np.ndarray, gap_frames: int, min_run_frames: int) -> np.ndarray:
    active = active.copy()
    runs = _run_lengths(active)
    for (_, prev_end), (next_start, _) in zip(runs, runs[1:]):
        if next_start - prev_end <= gap_frames:
            active[prev_end:next_start] = True
    for start, end in _run_lengths(active):
        if end - start < min_run_frames:
            active[start:end] = False
    return active


def _find_trim_range(
    state: np.ndarray,
    scale: np.ndarray,
    threshold: float,
    buffer: int,
    gap_frames: int,
    min_run_frames: int,
    min_active_frames: int,
    trim_start: bool,
    trim_end: bool,
) -> tuple[int, int, int, str]:
    """Return (start, end, active_frames, status) for one episode."""
    if len(state) < 2:
        return 0, len(state), 0, "too_short"
    motion = np.linalg.norm(np.diff(state, axis=0) / scale, axis=1)
    active = np.concatenate([[False], motion >= threshold])
    active = _smooth_active(active, gap_frames, min_run_frames)
    active_frames = int(active.sum())
    if active_frames < min_active_frames:
        return 0, len(state), active_frames, "static"
    indices = np.flatnonzero(active)
    start = max(0, int(indices[0]) - buffer) if trim_start else 0
    end = min(len(state), int(indices[-1]) + 1 + buffer) if trim_end else len(state)
    return start, end, active_frames, "ok"


def _stats_for_buffer(batch: np.ndarray, integer: bool) -> dict[str, list]:
    # Keep the same shape conventions as LeRobot: scalars are stored as [value].
    from lerobot.datasets.compute_stats import RunningQuantileStats

    batch = batch.astype(np.float64)
    if batch.ndim == 1:
        batch = batch[:, None]
    stats = RunningQuantileStats()
    stats.update(batch)
    out = {key: np.asarray(value).reshape(-1).tolist() for key, value in stats.get_statistics().items()}
    if integer:
        for key in ("min", "max", "count"):
            out[key] = [int(round(v)) for v in out[key]]
    return out


def _feature_is_integer(name: str, dtype: str) -> bool:
    return dtype.startswith("int") and name not in {"timestamp"}


def _stats_columns(feature: str, stats: dict[str, list]) -> dict[str, list]:
    return {f"stats/{feature}/{key}": value for key, value in stats.items()}


def _global_stats(df: pd.DataFrame, features: dict) -> dict:
    out = {}
    for name, feature in features.items():
        dtype = feature.get("dtype", "")
        if dtype in {"video", "image"}:
            continue
        batch = np.asarray(df[name].to_list(), dtype=np.float64).reshape(len(df), -1)
        out[name] = _stats_for_buffer(batch, integer=dtype.startswith("int"))
    return out


def _reencode_videos(
    src: Path,
    dst: Path,
    kept_plans: list[dict],
    info: dict,
    fps: float,
    video_keys: list[str],
    video_crf: int,
    video_preset: str,
) -> None:
    """Cut the kept ranges out of the source videos and encode one mp4 per camera."""
    try:
        import av
        from av.video.frame import PictureType
    except ImportError as exc:
        raise SystemExit("--reencode-video needs PyAV (use the lerobot environment)") from exc
    from fractions import Fraction

    if not float(fps).is_integer():
        raise SystemExit("--reencode-video currently requires an integer fps")
    frame_time_base = Fraction(1, int(fps))

    for video_key in video_keys:
        feature = info["features"][video_key]
        height, width = int(feature["shape"][0]), int(feature["shape"][1])
        output_video = dst / info["video_path"].format(
            video_key=video_key, chunk_index=0, file_index=0
        )
        output_video.parent.mkdir(parents=True, exist_ok=True)

        container = av.open(
            str(output_video), mode="w", format="mp4", options={"movflags": "faststart"}
        )
        stream = container.add_stream("libx264", rate=int(fps))
        stream.width = width
        stream.height = height
        stream.pix_fmt = "yuv420p"
        stream.options = {"crf": str(video_crf), "preset": video_preset}
        output_index = 0
        expected_frames = 0
        try:
            for plan in kept_plans:
                episode = plan["episode_meta"]
                chunk_key = f"videos/{video_key}/chunk_index"
                file_key = f"videos/{video_key}/file_index"
                from_key = f"videos/{video_key}/from_timestamp"
                if from_key not in episode or chunk_key not in episode or file_key not in episode:
                    raise SystemExit(
                        f"episode {plan['episode_index']} has no {video_key} metadata"
                    )
                source_video = src / info["video_path"].format(
                    video_key=video_key,
                    chunk_index=int(episode[chunk_key]),
                    file_index=int(episode[file_key]),
                )
                if not source_video.is_file():
                    raise SystemExit(f"missing source video: {source_video}")

                start_s = float(episode[from_key]) + plan["start"] / fps
                length = plan["end"] - plan["start"]
                target_index = int(round(start_s * fps))
                written = 0
                with av.open(str(source_video)) as source:
                    source_stream = source.streams.video[0]
                    source.seek(
                        int(start_s / float(source_stream.time_base)),
                        stream=source_stream,
                        backward=True,
                    )
                    for frame in source.decode(source_stream):
                        if frame.time is None:
                            continue
                        if int(round(frame.time * fps)) < target_index:
                            continue
                        if written >= length:
                            break
                        frame = frame.reformat(width=width, height=height, format="yuv420p")
                        # Keep the source's I/P frame types from forcing keyframes in the output.
                        frame.pict_type = int(PictureType.NONE)
                        frame.pts = output_index
                        frame.time_base = frame_time_base
                        for packet in stream.encode(frame):
                            container.mux(packet)
                        written += 1
                        output_index += 1
                if written != length:
                    raise RuntimeError(
                        f"{video_key}: episode {plan['episode_index']} expected {length} frames, "
                        f"decoded {written} from {source_video}"
                    )
                expected_frames += length

            for packet in stream.encode():
                container.mux(packet)
        finally:
            container.close()

        _validate_video_timestamps(output_video, fps, expected_frames)
        print(
            f"re-encoded {video_key}: {expected_frames} frames, "
            f"{output_video.stat().st_size / 1e6:.1f} MB"
        )


def _validate_video_timestamps(path: Path, fps: float, expected_frames: int) -> None:
    """Check that the new video has exactly one frame per timestamp on the fps grid."""
    import av

    with av.open(str(path)) as container:
        stream = container.streams.video[0]
        count = 0
        for frame in container.decode(stream):
            if frame.time is None:
                raise RuntimeError(f"{path}: frame {count} has no timestamp")
            expected = count / fps
            if abs(frame.time - expected) > 1e-4:
                raise RuntimeError(
                    f"{path}: frame {count} has timestamp {frame.time:.6f}, expected {expected:.6f}"
                )
            count += 1
    if count != expected_frames:
        raise RuntimeError(f"{path}: expected {expected_frames} frames, found {count}")


def _parse_split_episodes(value: str) -> set[int]:
    episodes: set[int] = set()
    for chunk in str(value).split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if ":" in chunk:
            start_s, end_s = chunk.split(":", 1)
            start, end = int(start_s), int(end_s)
            if end < start:
                raise SystemExit(f"invalid split range: {chunk!r}")
            episodes.update(range(start, end))
        else:
            episodes.add(int(chunk))
    return episodes


def _format_split_ranges(indices: list[int]) -> str:
    if not indices:
        return "0:0"
    ranges: list[tuple[int, int]] = []
    start = previous = indices[0]
    for index in indices[1:]:
        if index == previous + 1:
            previous = index
            continue
        ranges.append((start, previous + 1))
        start = previous = index
    ranges.append((start, previous + 1))
    return ",".join(f"{range_start}:{range_end}" for range_start, range_end in ranges)


def _build_splits(source_splits: dict | None, kept_plans: list[dict]) -> dict[str, str]:
    source_splits = source_splits or {}
    if not source_splits:
        return {"train": f"0:{len(kept_plans)}"}

    episode_to_split: dict[int, str] = {}
    for split_name, value in source_splits.items():
        for episode_index in _parse_split_episodes(value):
            previous = episode_to_split.get(episode_index)
            if previous is not None and previous != split_name:
                raise SystemExit(
                    f"episode {episode_index} appears in splits {previous!r} and {split_name!r}"
                )
            episode_to_split[episode_index] = split_name

    new_by_split: dict[str, list[int]] = {}
    unassigned: list[int] = []
    for new_index, plan in enumerate(kept_plans):
        split_name = episode_to_split.get(plan["episode_index"])
        if split_name is None:
            unassigned.append(plan["episode_index"])
            split_name = "train"
        new_by_split.setdefault(split_name, []).append(new_index)

    if unassigned:
        print(f"warning: episodes {unassigned} are not in any source split; assigning them to train")
    for split_name in source_splits:
        if split_name not in new_by_split:
            print(f"warning: split {split_name!r} has no kept episodes; omitted")

    splits: dict[str, str] = {}
    for split_name, indices in new_by_split.items():
        indices = sorted(indices)
        splits[split_name] = _format_split_ranges(indices)
        if any(right != left + 1 for left, right in zip(indices, indices[1:])):
            print(f"warning: split {split_name!r} is non-contiguous: {splits[split_name]}")
    return splits


def _replace_output(temp_root: Path, dst: Path) -> None:
    backup = None
    if dst.exists():
        backup = dst.with_name(f".{dst.name}.bak-{uuid.uuid4().hex}")
        dst.rename(backup)
    try:
        os.replace(temp_root, dst)
    except Exception:
        if backup is not None and not dst.exists():
            try:
                backup.rename(dst)
            except Exception:
                print(f"warning: previous output kept at {backup}")
        raise
    if backup is not None:
        shutil.rmtree(backup, ignore_errors=True)


def _check_paths(src: Path, dst: Path, overwrite: bool) -> tuple[Path, Path]:
    src = src.resolve()
    dst = dst.resolve()
    if not (src / "meta" / "info.json").is_file():
        raise SystemExit(f"{src} does not look like a LeRobot dataset (missing meta/info.json)")
    if dst == src or dst in src.parents or src in dst.parents:
        raise SystemExit(
            "--dst must not be the source directory, inside it, or a parent of it"
        )
    if dst.exists():
        if not dst.is_dir():
            raise SystemExit(f"{dst} exists and is not a directory")
        if not overwrite:
            raise SystemExit(f"{dst} already exists; pass --overwrite to replace it")
    return src, dst


def trim(
    src: Path,
    dst: Path,
    threshold: float,
    buffer: int,
    gap_frames: int,
    min_run_frames: int,
    min_active_frames: int,
    min_kept_frames: int,
    trim_start: bool,
    trim_end: bool,
    drop_static: bool,
    dry_run: bool,
    overwrite: bool,
    state_key: str,
    validate: bool,
    validate_frames: int,
    reencode_video: bool,
    video_crf: int,
    video_preset: str,
) -> dict:
    info_path = src / "meta" / "info.json"
    if not info_path.is_file():
        raise SystemExit(f"{src} does not look like a LeRobot dataset (missing meta/info.json)")
    info = json.loads(info_path.read_text())
    if info.get("codebase_version") != "v3.0":
        raise SystemExit(
            f"expected LeRobot v3.0, got {info.get('codebase_version')!r}. "
            "Convert a v2.1 dataset first, for example:\n"
            "  python -m lerobot.datasets.v30.convert_dataset_v21_to_v30 "
            "--repo-id <dataset-dir-name> --root <parent-dir> --push-to-hub=false"
        )
    fps = float(info["fps"])
    features = info["features"]
    if state_key not in features:
        if "action" not in features:
            raise SystemExit(f"{state_key!r} not in dataset features and no action fallback")
        state_key = "action"
    video_keys = [key for key, feature in features.items() if feature.get("dtype") == "video"]
    image_keys = [key for key, feature in features.items() if feature.get("dtype") == "image"]
    if image_keys:
        print(f"warning: image features keep their source statistics: {', '.join(image_keys)}")

    data = _read_data(src)
    data_schema = _read_data_schema(src)
    episodes_meta = _read_episode_metadata(src)
    if "episode_index" not in data.columns:
        raise SystemExit("data parquet has no episode_index column")

    state_all = np.asarray(data[state_key].to_list(), dtype=np.float64)
    if state_all.ndim == 1:
        state_all = state_all[:, None]
    scale = _motion_scale(state_all)

    plans = []
    for _, episode in episodes_meta.iterrows():
        episode_index = int(episode["episode_index"])
        rows = data[data["episode_index"] == episode_index].sort_values("frame_index")
        if rows.empty:
            plans.append({
                "episode_index": episode_index,
                "length": int(episode["length"]),
                "start": 0,
                "end": 0,
                "active_frames": 0,
                "status": "missing",
            })
            continue
        state = np.asarray(rows[state_key].to_list(), dtype=np.float64)
        if state.ndim == 1:
            state = state[:, None]
        start, end, active_frames, status = _find_trim_range(
            state, scale, threshold, buffer, gap_frames, min_run_frames,
            min_active_frames, trim_start, trim_end,
        )
        kept = end - start
        if status == "static":
            if drop_static:
                status = "drop_static"
            else:
                start, end, kept, status = 0, len(rows), len(rows), "keep_static"
        elif kept < min_kept_frames:
            status = "drop_short"
        plans.append({
            "episode_index": episode_index,
            "length": len(rows),
            "start": start,
            "end": end,
            "active_frames": active_frames,
            "status": status,
            "rows": rows,
            "episode_meta": episode,
        })

    kept_plans = [plan for plan in plans if plan["status"] in {"ok", "keep_static"}]
    if not kept_plans:
        raise SystemExit("no episode survived trimming; adjust the thresholds")
    total_before = int(sum(plan["length"] for plan in plans))
    total_after = int(sum(plan["end"] - plan["start"] for plan in kept_plans))
    summary = {
        "src": str(src),
        "dst": str(dst),
        "fps": fps,
        "threshold": threshold,
        "buffer": buffer,
        "state_key": state_key,
        "video_mode": "reencode" if reencode_video else "copy",
        "video_crf": video_crf if reencode_video else None,
        "video_preset": video_preset if reencode_video else None,
        "episodes_before": len(plans),
        "episodes_after": len(kept_plans),
        "frames_before": total_before,
        "frames_after": total_after,
        "frames_removed": total_before - total_after,
        "episodes": [
            {key: value for key, value in plan.items() if key not in {"rows", "episode_meta"}}
            for plan in plans
        ],
    }

    print(f"source: {src}")
    print(f"videos: {', '.join(video_keys) or '(none)'}  fps={fps:g}  state_key={state_key}")
    if reencode_video:
        print(f"video_mode=reencode  crf={video_crf}  preset={video_preset}")
    else:
        print("video_mode=copy (pass --reencode-video to shrink the output)")
    print(f"threshold={threshold:g}  buffer={buffer}  gap={gap_frames}  min_run={min_run_frames}")
    print(f"{'ep':>4} {'len':>5} {'trim_head':>9} {'trim_tail':>9} {'kept':>5}  status")
    for plan in plans:
        tail = plan["length"] - plan["end"]
        print(f"{plan['episode_index']:>4} {plan['length']:>5} {plan['start']:>9} {tail:>9} {plan['end'] - plan['start']:>5}  {plan['status']}")
    print(
        f"total: {total_before} -> {total_after} frames "
        f"(-{total_before - total_after}, {(total_before - total_after) / max(total_before, 1) * 100:.1f}%), "
        f"episodes {len(plans)} -> {len(kept_plans)}"
    )
    if dry_run:
        return summary

    src, dst = _check_paths(src, dst, overwrite)
    summary["src"] = str(src)
    summary["dst"] = str(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    final_dst = dst
    temp_root = Path(tempfile.mkdtemp(prefix=f".{dst.name}.tmp-", dir=dst.parent))
    dst = temp_root
    try:
        # Data rows: keep the planned ranges, renumber every bookkeeping column.
        out_frames = []
        global_index = 0
        for new_episode_index, plan in enumerate(kept_plans):
            rows = plan["rows"].iloc[plan["start"]:plan["end"]].copy()
            length = len(rows)
            rows["episode_index"] = new_episode_index
            rows["frame_index"] = np.arange(length, dtype=np.int64)
            rows["timestamp"] = (np.arange(length, dtype=np.float64) / fps).astype(np.float32)
            rows["index"] = np.arange(global_index, global_index + length, dtype=np.int64)
            out_frames.append(rows)
            global_index += length
        out_data = pd.concat(out_frames, ignore_index=True)
        data_path_pattern = info.get(
            "data_path", "data/chunk-{chunk_index:03d}/file-{file_index:03d}.parquet"
        )
        data_path = dst / data_path_pattern.format(chunk_index=0, file_index=0)
        data_path.parent.mkdir(parents=True, exist_ok=True)
        data_table = (
            pa.Table.from_pandas(out_data, schema=data_schema, preserve_index=False)
            if data_schema is not None
            else pa.Table.from_pandas(out_data, preserve_index=False)
        )
        if data_schema is not None:
            preserved = {
                key: value
                for key, value in (data_schema.metadata or {}).items()
                if key != b"pandas"
            }
            if preserved:
                data_table = data_table.replace_schema_metadata(
                    {**(data_table.schema.metadata or {}), **preserved}
                )
        pq.write_table(data_table, data_path)

        if reencode_video:
            _reencode_videos(src, dst, kept_plans, info, fps, video_keys, video_crf, video_preset)
        elif (src / "videos").exists():
            # Copy video bytes exactly; only the episode windows move.
            shutil.copytree(src / "videos", dst / "videos")

        # Copy non-index metadata, then replace info/stats/episodes.
        meta_dst = dst / "meta"
        meta_dst.mkdir(parents=True, exist_ok=True)
        for path in (src / "meta").iterdir():
            if path.name in {"info.json", "stats.json", "episodes"}:
                continue
            target = meta_dst / path.name
            if path.is_dir():
                shutil.copytree(path, target)
            else:
                shutil.copy2(path, target)

        if (meta_dst / "subtasks.parquet").exists():
            print("warning: copied meta/subtasks.parquet without remapping frame indices")

        # Episode metadata: preserve every column, update the rows we keep.
        episode_rows = []
        global_index = 0
        video_cursor = {key: 0.0 for key in video_keys}
        for new_episode_index, plan in enumerate(kept_plans):
            episode = plan["episode_meta"].to_dict()
            length = plan["end"] - plan["start"]
            episode["episode_index"] = new_episode_index
            episode["length"] = length
            episode["data/chunk_index"] = 0
            episode["data/file_index"] = 0
            episode["dataset_from_index"] = global_index
            episode["dataset_to_index"] = global_index + length
            episode["meta/episodes/chunk_index"] = 0
            episode["meta/episodes/file_index"] = 0
            for video_key in video_keys:
                from_key = f"videos/{video_key}/from_timestamp"
                to_key = f"videos/{video_key}/to_timestamp"
                if from_key not in episode:
                    continue
                if reencode_video:
                    episode[from_key] = video_cursor[video_key]
                    episode[to_key] = video_cursor[video_key] + length / fps
                    episode[f"videos/{video_key}/chunk_index"] = 0
                    episode[f"videos/{video_key}/file_index"] = 0
                    video_cursor[video_key] += length / fps
                else:
                    original_from = float(episode[from_key])
                    episode[from_key] = original_from + plan["start"] / fps
                    episode[to_key] = original_from + plan["end"] / fps
            rows = out_data.iloc[global_index:global_index + length]
            for feature_name, feature in features.items():
                dtype = feature.get("dtype", "")
                if dtype in {"video", "image"}:
                    continue
                values = np.asarray(rows[feature_name].to_list(), dtype=np.float64)
                episode.update(_stats_columns(feature_name, _stats_for_buffer(values, _feature_is_integer(feature_name, dtype))))
            episode_rows.append(episode)
            global_index += length
        episodes_path = meta_dst / "episodes" / "chunk-000" / "file-000.parquet"
        episodes_path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(episode_rows).to_parquet(episodes_path, index=False)

        # Global statistics: recompute numeric features; keep the source video stats.
        source_stats = json.loads((src / "meta" / "stats.json").read_text())
        global_stats = _global_stats(out_data, features)
        for name, feature in features.items():
            if feature.get("dtype") in {"video", "image"} and name in source_stats:
                global_stats[name] = source_stats[name]
        (meta_dst / "stats.json").write_text(json.dumps(global_stats, indent=4) + "\n")

        info["total_episodes"] = len(kept_plans)
        info["total_frames"] = total_after
        info["splits"] = _build_splits(info.get("splits"), kept_plans)
        if "total_videos" in info and info["total_videos"] is not None:
            info["total_videos"] = len(video_keys) if reencode_video else len(kept_plans) * len(video_keys)
        if reencode_video:
            for video_key in video_keys:
                video_info = info["features"][video_key].setdefault("info", {})
                video_info["video.codec"] = "h264"
                video_info["video.pix_fmt"] = "yuv420p"
        (meta_dst / "info.json").write_text(json.dumps(info, indent=4) + "\n")
        (dst / "trim_report.json").write_text(json.dumps(summary, indent=4) + "\n")
        if validate:
            _validate(
                src, dst, kept_plans, total_after, validate_frames,
                pixel_exact=not reencode_video,
            )
        _replace_output(dst, final_dst)
    except BaseException:
        shutil.rmtree(dst, ignore_errors=True)
        raise
    return summary


def _validate(
    src: Path,
    dst: Path,
    kept_plans: list[dict],
    total_after: int,
    validate_frames: int,
    pixel_exact: bool,
) -> None:
    from lerobot.datasets.lerobot_dataset import LeRobotDataset

    source = LeRobotDataset("local/trim-source", root=src)
    trimmed = LeRobotDataset("local/trim-output", root=dst)
    source_episodes = {int(episode["episode_index"]): episode for episode in source.meta.episodes}
    assert len(trimmed) == total_after, (len(trimmed), total_after)
    assert trimmed.meta.total_episodes == len(kept_plans)
    assert trimmed.meta.total_frames == total_after
    for new_episode_index, plan in enumerate(kept_plans):
        episode = trimmed.meta.episodes[new_episode_index]
        length = plan["end"] - plan["start"]
        assert episode["length"] == length
        assert episode["episode_index"] == new_episode_index
        assert episode["dataset_to_index"] - episode["dataset_from_index"] == length
        if new_episode_index:
            previous = trimmed.meta.episodes[new_episode_index - 1]
            assert previous["dataset_to_index"] == episode["dataset_from_index"]
    print(f"validated: {len(trimmed)} frames, {trimmed.meta.total_episodes} episodes")

    if validate_frames <= 0 or not trimmed.meta.video_keys:
        return
    # Compare the first and last kept frame of a few episodes against the source.
    stride = max(1, len(kept_plans) // validate_frames)
    checked = 0
    min_psnr = float("inf")
    for new_episode_index in range(0, len(kept_plans), stride):
        if checked >= validate_frames:
            break
        plan = kept_plans[new_episode_index]
        old_episode = source_episodes[plan["episode_index"]]
        new_episode = trimmed.meta.episodes[new_episode_index]
        old_base = old_episode["dataset_from_index"]
        new_base = new_episode["dataset_from_index"]
        for relative in (0, plan["end"] - plan["start"] - 1):
            for video_key in trimmed.meta.video_keys:
                before = source[old_base + plan["start"] + relative][video_key]
                after = trimmed[new_base + relative][video_key]
                if pixel_exact:
                    difference = (before - after).abs().max().item()
                    if difference > 1e-6:
                        raise AssertionError(
                            f"frame mismatch: episode {plan['episode_index']} -> {new_episode_index}, "
                            f"relative {relative}, {video_key}, max difference {difference}"
                        )
                else:
                    mse = ((before - after) ** 2).mean().item()
                    psnr = 10 * np.log10(1.0 / max(mse, 1e-12))
                    min_psnr = min(min_psnr, psnr)
                    if psnr < 30.0:
                        raise AssertionError(
                            f"low PSNR: episode {plan['episode_index']} -> {new_episode_index}, "
                            f"relative {relative}, {video_key}, {psnr:.1f} dB"
                        )
        checked += 1
    if pixel_exact:
        print(f"validated: {checked} episodes are pixel-identical at both kept boundaries")
    else:
        print(f"validated: {checked} episodes, min boundary PSNR {min_psnr:.1f} dB")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, required=True)
    parser.add_argument("--dst", type=Path, required=True)
    parser.add_argument("--threshold", type=float, default=0.005)
    parser.add_argument("--buffer", type=int, default=10)
    parser.add_argument("--gap-frames", type=int, default=3)
    parser.add_argument("--min-run-frames", type=int, default=2)
    parser.add_argument("--min-active-frames", type=int, default=10)
    parser.add_argument("--min-kept-frames", type=int, default=10)
    parser.add_argument("--state-key", default="observation.state")
    parser.add_argument("--no-trim-start", action="store_true")
    parser.add_argument("--no-trim-end", action="store_true")
    parser.add_argument("--keep-static", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--no-validate", action="store_true")
    parser.add_argument("--validate-frames", type=int, default=3)
    parser.add_argument(
        "--reencode-video",
        action="store_true",
        help="Re-encode the kept frames with ffmpeg instead of copying the source mp4",
    )
    parser.add_argument("--video-crf", type=int, default=23, help="libx264 CRF (lower is higher quality)")
    parser.add_argument(
        "--video-preset",
        default="veryfast",
        help="libx264 preset (default: veryfast; medium/slow keep slightly more detail)",
    )
    args = parser.parse_args()
    trim(
        src=args.src,
        dst=args.dst,
        threshold=args.threshold,
        buffer=args.buffer,
        gap_frames=args.gap_frames,
        min_run_frames=args.min_run_frames,
        min_active_frames=args.min_active_frames,
        min_kept_frames=args.min_kept_frames,
        trim_start=not args.no_trim_start,
        trim_end=not args.no_trim_end,
        drop_static=not args.keep_static,
        dry_run=args.dry_run,
        overwrite=args.overwrite,
        state_key=args.state_key,
        validate=not args.no_validate,
        validate_frames=args.validate_frames,
        reencode_video=args.reencode_video,
        video_crf=args.video_crf,
        video_preset=args.video_preset,
    )


if __name__ == "__main__":
    main()
