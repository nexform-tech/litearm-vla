[English](architecture.md) | 简体中文

本文描述 LiteArm LeRobot 0.4.4 工作区的架构，面向需要新增工位、数据或策略的
工程师。

# 架构

## 背景

工作区支持一条机械臂、可选的 LiteGrip 和最多两路相机，覆盖采集、训练和
部署。它不实现训练循环、数据流水线服务或 QA 系统，这些由 LeRobot 0.4.4
提供。

主要约束是硬件安全、稳定的观测/动作契约，以及快速变化的上游。设计上把
公司代码集中在硬件插件，让本仓库保持可替换。

## 组件

| 组件 | 职责 | 依赖 |
| --- | --- | --- |
| LeRobot 0.4.4 | 采集、训练、评测、数据格式、策略 | PyTorch、`datasets` |
| `lerobot_robot_litearm` | Robot、Teleop、Camera、标定、安全、录制桥 | LiteArm SDK、LeRobot |
| 工作区 | 文档、工位配置、命令配方、资源清单、环境锁 | LeRobot、插件 |
| 本地资产 | 数据集、checkpoint、标定、URDF | 文件系统 |

## 数据流

```text
遥操作 GUI + 录制桥
        |
        v
lerobot-record  ->  LeRobotDataset v3.0  ->  data/<run_id>/
        |
        v
lerobot-train   ->  checkpoint  ->  outputs/train/<run_id>/
        |
        v
lerobot-record --policy.path  ->  评测数据集  ->  data/eval_<run_id>/
```

数据集是采集和训练之间的接口。训练主机不需要硬件插件、SDK、CAN 工具或
相机。

## 边界

- 本仓库只放文档、工位配置、命令配方、环境固定版本和资产清单。
- 插件放所有设备代码、标定、限位、watchdog 和 preflight 检查。
- 上游 LeRobot 放采集、训练、评测和策略实现。
- 数据集和 checkpoint 暂时放在本地。清单只存指针和元数据，不存大文件。
- 不做编排服务。配方只是带变量的命令，不是 API。

## 决策

**固定 LeRobot 0.4.4。** 当前插件在 0.4.4 上完成验证。新版本需要 Python
3.12，并重新验收录制路径。升级是独立项目，需要单独的验收运行。

**不 fork LeRobot。** 官方支持插件机制。fork 会让每个策略和 CLI 变更都多
一条升级路径。

**以 8 维作为目标契约。** 新的操作数据记录七个关节位置加 `gripper.pos`。
7 维适配器保留给旧数据集。

**训练与硬件解耦。** 训练环境只安装 LeRobot。这样训练可以搬到 GPU 服务器
或云端，而不需要复现工位环境。

**先本地存储。** `data/` 和 `outputs/` 已被 Git 忽略。资源清单已为后续
切换到私有 Hugging Face 仓库做好准备。
