[English](dataset-trimming.md) | 简体中文

本指南说明如何裁剪 LeRobot v3.0 数据集中每条 episode 开头和结尾的静止帧，
面向希望去除操作员等待时间、减小数据集体积的工程师。

# 数据集裁剪

`scripts/trim_idle_episodes.py` 会检测机械臂没有运动的帧，从每条 episode 的
开头和结尾删除这些帧，并写出一个新数据集。源数据集不会被修改。

脚本默认读取 `observation.state`。它按每个关节自身 1%–99% 分位范围归一化
逐帧运动量，因此阈值不依赖弧度、编码器计数或夹爪单位。

## 前置条件

- 已安装 [环境安装](setup.zh-CN.md) 中的 LeRobot 0.4.4 环境。
- 数据集是 LeRobotDataset v3.0 目录。脚本遇到 v2.1 会拒绝并提示转换。
- 如果输入是 v2.1，先转换副本。转换器会原地操作：把 v2.1 目录移到
  `<name>_old`，并在 `<name>` 写出 v3.0。

```bash
envs/lerobot-0.4.4/.venv/bin/python \
  -m lerobot.datasets.v30.convert_dataset_v21_to_v30 \
  --repo-id <dataset-dir-name> \
  --root <parent-dir> \
  --push-to-hub=false
```

转换器以流复制方式合并视频，转换过程本身不会重新编码画面。

## 快速开始

只预览裁剪结果，不写文件：

```bash
cd /home/yd/wl/VLA/litearm-vla
envs/lerobot-0.4.4/.venv/bin/python scripts/trim_idle_episodes.py \
  --src data/litearm-pick-place-v10 \
  --dst data/litearm-pick-place-v10-trimmed \
  --dry-run
```

写出无损裁剪数据集：

```bash
envs/lerobot-0.4.4/.venv/bin/python scripts/trim_idle_episodes.py \
  --src data/litearm-pick-place-v10 \
  --dst data/litearm-pick-place-v10-trimmed
```

写出体积更小的重编码数据集：

```bash
envs/lerobot-0.4.4/.venv/bin/python scripts/trim_idle_episodes.py \
  --src data/litearm-pick-place-v10 \
  --dst data/litearm-pick-place-v10-trimmed-compact \
  --reencode-video --video-crf 23 --video-preset veryfast
```

`--dry-run` 会为每条 episode 打印裁头帧数、裁尾帧数、保留帧数和状态。
正式运行前先检查这张表。

## 检测方式

对每条 episode，脚本计算 `observation.state` 的逐帧运动量。归一化运动量
不小于 `--threshold` 的帧视为有效帧。脚本会填补不超过 `--gap-frames` 的
无效间隙，忽略短于 `--min-run-frames` 的有效段，并在有效区间两侧各保留
`--buffer` 帧。

有效帧少于 `--min-active-frames` 的 episode 视为静止集，默认删除；传入
`--keep-static` 可整集保留。裁剪后短于 `--min-kept-frames` 的 episode
也会被删除。

默认参数适合第一遍处理。请结合 `trim_report.json` 中每条 episode 的裁剪
结果和视频画面调整阈值，不要只为凑目标帧数而调参。

## 输出

输出是一个完整的 LeRobot v3.0 数据集：

- `data/` 保存裁剪后的行，并重排 `index`、`frame_index`、`timestamp` 和
  `episode_index`。
- `videos/` 默认按字节复制；传入 `--reencode-video` 时重新编码。
- `meta/info.json`、`meta/stats.json` 和 `meta/episodes/` 会重建。
- `trim_report.json` 记录每条 episode 的裁剪决定和视频模式。

新数据集先写到同级的临时目录，校验通过后才替换 `--dst`。`--overwrite`
失败时，原有输出保持不变。源数据可用时，data parquet 会保留源 Arrow schema。

源 `info.json` 的 splits 会映射到保留的 episode。没有保留 episode 的 split
会被省略；裁剪后不连续的 split 写成逗号分隔的区间。

数值统计会重新计算。图像和视频统计沿用源数据，因为这些统计基于采样而非
逐帧精确值；其中 `count` 是源数据的采样数量，不是裁剪后的帧数。重编码会
带来轻微偏移。

## 参数

| 参数 | 默认值 | 含义 |
| --- | --- | --- |
| `--threshold` | `0.005` | 判定为有效运动的归一化逐帧运动量 |
| `--buffer` | `10` | 有效区间前后保留的帧数 |
| `--gap-frames` | `3` | 不超过该长度的无效间隙会被填补 |
| `--min-run-frames` | `2` | 短于该长度的有效段会被忽略 |
| `--min-active-frames` | `10` | 有效帧少于该值的 episode 视为静止集 |
| `--min-kept-frames` | `10` | 裁剪后短于该值的 episode 会被删除 |
| `--no-trim-start` | 关闭 | 保留原始开头 |
| `--no-trim-end` | 关闭 | 保留原始结尾 |
| `--keep-static` | 关闭 | 整集保留完全静止的 episode |
| `--reencode-video` | 关闭 | 重新编码视频，而不是复制 |
| `--video-crf` | `23` | libx264 CRF；数值越低保留细节越多 |
| `--video-preset` | `veryfast` | libx264 预设；`medium` 保留的细节略多 |
| `--overwrite` | 关闭 | 新输出校验通过后替换已有目录 |

## 视频模式

默认模式按字节复制视频，只移动每条 episode 的 `from_timestamp`/
`to_timestamp` 窗口。速度快且无损，但被裁掉的画面仍以未引用字节的形式留在
文件里。

使用 `--reencode-video` 时，脚本用 PyAV 只解码保留帧，用 libx264 为每路
相机编码一个新的 mp4，并把 episode 时间窗改写到新时间线。源视频码率较高
时，这样可以显著减小体积；源视频码率较低时，请提高 `--video-crf`（例如
26 或 28），否则输出可能比输入更大。

脚本会逐帧检查重编码视频：每一帧都必须落在预期的 `1 / fps` 时间戳上，
抽样边界帧相对源视频的 PSNR 不得低于 30 dB。

## 校验结果

用 LeRobot 加载输出：

```bash
envs/lerobot-0.4.4/.venv/bin/python - <<'PY'
from pathlib import Path
from lerobot.datasets.lerobot_dataset import LeRobotDataset

root = Path("data/litearm-pick-place-v10-trimmed")
dataset = LeRobotDataset("local/litearm-pick-place-v10-trimmed", root=root)
print(dataset.meta.total_episodes, dataset.meta.total_frames, len(dataset))
PY
```

除非传入 `--no-validate`，脚本自身也会做同样的加载检查，并把抽样
episode 的首尾帧与源数据比较。重编码模式下，它报告边界 PSNR 的最小值，
而不是要求逐像素一致。

## 限制

- 脚本只支持 LeRobot v3.0。
- 重编码要求整数 `fps`。
- 重编码为每路相机写一个 mp4。超大数据集更适合默认复制模式加外部视频
  流水线。
- 重编码是有损的。如果画面细节比体积更重要，使用 `--video-crf 18` 或
  更低的值。
- 策略可能需要结尾的一小段静止来学习稳定停位。任务依赖最终保持时，使用
  `--no-trim-end` 保留原始结尾。

## 派生的数据集命名

源目录保持不变，每个裁剪版本写到新目录，并追加描述处理方式的固定后缀：

| 输出 | 后缀 | 用途 |
| --- | --- | --- |
| 无损裁剪 | `-trimmed` | 对比或后续重编码 |
| 重编码裁剪 | `-trimmed-compact` | 训练和存储 |

每个发布的数据集都要在 [数据集清单](../registry/datasets.yaml) 中单独登记，
并记录自己的 episode 数和帧数。命名和状态规则见
[资源管理](resource-management.zh-CN.md)。
