[English](index.md) | 简体中文

本目录记录 LiteArm 的 LeRobot 0.4.4 工作区，面向需要在真机上采集示教、
训练策略和部署 checkpoint 的工程师。

# 文档

## 从这里开始

- [环境安装](setup.zh-CN.md)：安装 LeRobot 0.4.4 和硬件插件。
- [架构](architecture.zh-CN.md)：上游、插件和工作区的职责边界。

## 任务

- [采集](record.zh-CN.md)：在工位上录制 7 维或 8 维示教数据。
- [数据集裁剪](dataset-trimming.zh-CN.md)：去掉每集开头和结尾的静止帧，可选压缩视频。
- [训练](train.zh-CN.md)：用本地数据集训练 ACT 或微调策略。
- [部署](deploy.zh-CN.md)：在真机上运行 checkpoint。
- [资源管理](resource-management.zh-CN.md)：命名、登记和归档资产。
- [故障排查](troubleshooting.zh-CN.md)：处理设备、导入和数据集错误。
- [升级 LeRobot](upgrade-lerobot.zh-CN.md)：后续从 0.4.4 迁移到 0.7.x。

## 参考

- [工位模板](../stations/bench-a/station.env.example)
- [兼容矩阵](../compat/matrix.yaml)
- [数据集清单](../registry/datasets.yaml)
