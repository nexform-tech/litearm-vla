English | [简体中文](index.zh-CN.md)

This directory documents the LiteArm LeRobot 0.4.4 workspace for engineers who
record demonstrations, train policies, and deploy checkpoints on the real arm.

# Documentation

## Start here

- [Setup](setup.md): install LeRobot 0.4.4 and the hardware plugin.
- [Architecture](architecture.md): upstream, plugin, and workspace boundaries.

## Tasks

- [Record](record.md): capture 7-D or 8-D demonstrations on a station.
- [Trim datasets](dataset-trimming.md): remove idle head and tail frames and
  optionally shrink videos.
- [Train](train.md): train ACT or fine-tune a policy on a local dataset.
- [Deploy](deploy.md): run a checkpoint on the real arm.
- [Resource management](resource-management.md): name, register, and archive assets.
- [Troubleshooting](troubleshooting.md): fix devices, imports, and dataset errors.
- [Upgrade LeRobot](upgrade-lerobot.md): move from 0.4.4 to 0.7.x later.

## Reference

- [Station template](../stations/bench-a/station.env.example)
- [Compatibility matrix](../compat/matrix.yaml)
- [Dataset registry](../registry/datasets.yaml)
