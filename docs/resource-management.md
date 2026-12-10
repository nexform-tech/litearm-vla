English | [简体中文](resource-management.zh-CN.md)

This guide defines how the workspace names, stores, and registers LiteArm
datasets, checkpoints, calibrations, and evaluation runs.

# Resource management

## Naming

| Resource | Convention | Example |
| --- | --- | --- |
| Dataset | `litearm_<task>_<station>_<contract>_v<N>` | `litearm_pick_red_cup_bench-a_c1_v1` |
| Policy | `<policy>_<task>_<dataset>_v<N>` | `act_pick_red_cup_v1` |
| Calibration | `<arm_serial>_<date>.json` | `ARM-0007_2026-12-07.json` |
| Run | `<date>_<operator>_<task>_<n>` | `20261207_op07_pick_red_cup_01` |

A dataset or policy version is immutable after release. Add a new version
instead of overwriting a directory or a Hub revision.

## Derived datasets

Keep the source dataset and write each trimmed version to a new directory.
Append a suffix that describes the treatment:

| Output | Suffix | Use |
| --- | --- | --- |
| Lossless trim | `-trimmed` | Compare or re-encode later |
| Re-encoded trim | `-trimmed-compact` | Training and storage |

Register the derived dataset as its own entry with its own episode and frame
counts. See [Dataset trimming](dataset-trimming.md).

## Local layout

```text
litearm-vla/
├── data/
│   ├── litearm-pick-place-v10/
│   └── eval_20261207_eval_act_01/
├── outputs/
│   └── train/
│       └── act_pick_place_v10/
│           └── checkpoints/last/pretrained_model/
├── assets/
│   ├── calibration/
│   ├── camera_intrinsics/
│   └── urdf/
└── registry/
    ├── datasets.yaml
    ├── policies.yaml
    ├── calibrations.yaml
    └── evals.yaml
```

`data/` and `outputs/` are ignored by Git. `assets/` holds small files that
belong in Git LFS: URDF, camera intrinsics, and calibration JSON. Do not put
videos, datasets, or checkpoint weights in Git.

## Registry

The registry stores pointers and metadata, not blobs. Every released dataset,
policy, calibration, and evaluation has one entry.

`registry/datasets.yaml`:

```yaml
datasets:
  - id: litearm-pick-place-v10
    robot_type: litearm_kinesthetic
    camera_keys: [observation.images.wrist]
    state_dim: 8
    action_dim: 8
    episodes: 34
    frames: 12001
    fps: 30
    codebase_version: v3.0
    storage: local
    root: data/litearm-pick-place-v10
    status: recorded
```

`registry/policies.yaml`:

```yaml
policies:
  - id: act_pick_place_v10
    base: act
    dataset: litearm-pick-place-v10
    checkpoint: outputs/train/act_pick_place_v10/checkpoints/last/pretrained_model
    lerobot: 0.4.4
    status: trained
```

`registry/calibrations.yaml`:

```yaml
calibrations:
  - arm_serial: ARM-0007
    file: assets/calibration/ARM-0007_2026-12-07.json
    sha256: replace-with-the-file-hash
    status: active
```

`registry/evals.yaml`:

```yaml
evals:
  - id: 20261207_eval_act_01
    policy: act_pick_place_v10
    dataset: eval_20261207_eval_act_01
    episodes: 1
    success: 0
    status: pilot
```

The `status` values are:

| Resource | States |
| --- | --- |
| Dataset | `recorded`, `ready`, `deprecated` |
| Policy | `trained`, `evaluated`, `pilot`, `production`, `retired` |
| Calibration | `active`, `superseded` |
| Evaluation | `pilot`, `accepted`, `rejected` |

## Local first, Hub later

The workspace uses a local `storage` value and a `root` path. When the company
moves to private Hugging Face repositories, keep the same `id` and add:

```yaml
storage: hub
repo_id: internal/litearm_pick_red_cup_bench-a_c1_v1
revision: main@<commit>
```

The recording and training commands then add:

```bash
--dataset.push_to_hub=true --dataset.private=true
--policy.push_to_hub=true --policy.repo_id=internal/<policy_id>
```

Do not upload camera recordings until the data owner approves the storage
location and access list. Camera frames can contain people and production
details.

## Lifecycle

1. Record a run under `data/<run_id>`.
2. Inspect `meta/info.json` and add a dataset registry entry.
3. Train under `outputs/train/<run_id>`.
4. Preflight the checkpoint with `tools/check_policy.py`.
5. Run a supervised pilot and add an evaluation entry.
6. Mark the policy `production` only after the acceptance review.

A registry entry without a file or a run without a registry entry is a defect.
Fix it before you start the next run.
