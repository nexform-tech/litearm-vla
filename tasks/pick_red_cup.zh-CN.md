[English](pick_red_cup.md) | 简体中文

本任务卡定义 LiteArm 工作区的 `pick_red_cup` 示教任务，为操作员和训练者
提供统一的指令字符串和成功判据。

# 抓取红色杯子

## 任务

| 字段 | 值 |
| --- | --- |
| 任务 ID | `pick_red_cup` |
| 指令 | `pick the red cup and place it in the box` |
| 机器人 | `litearm_grip_camera` |
| 相机 | `wrist`、`front` |
| 状态与动作 | 8 维：`joint1.pos` 到 `joint7.pos`，`gripper.pos` |
| 控制 | 30 Hz，绝对关节目标，弧度 |

## 初始场景

- 前视相机能看到一个红色杯子，位于标记的起始位置。
- 一个打开的盒子位于标记的目标位置。
- 可达工作区内没有其他物体。
- 整批数据保持相同光照。

## 成功判据

以下三个条件同时满足才算成功：

1. 夹爪夹住杯子并把它抬离桌面。
2. 杯子在盒子内释放。
3. 机械臂回到起始位姿，途中没有掉落杯子。

在数据集 sidecar 或运行日志中把 episode 标为 `success`。失败 episode 要
记录原因：`grasp_slip`、`missed_cup`、`collision` 或 `operator_abort`。

## 复位

把杯子放回起始位置，打开夹爪，把机械臂移到起始位姿。盒子移动时也要复位。
相机位置保持固定。

## 录制注意事项

- 每条 episode 使用相同的指令字符串。
- 杯子和盒子保持在标记区域内。布局改变就是另一张任务卡。
- 操作员介入后不要记为成功。发生介入时停止当前 episode 并标为失败。
