[English](upgrade-lerobot.md) | 简体中文

本指南规划从 LeRobot 0.4.4 迁移到 0.7.x，面向需要新策略、数据流式读取或
`lerobot-rollout` 的工程师。

# 升级 LeRobot

## 工作区为什么固定 0.4.4

当前硬件插件在 0.4.4 上完成验证。录制和部署测试、策略 preflight、工位配方
都使用这个版本。LeRobot 0.6.1 及以后要求 Python 3.12。升级会同时改变
Python、部署命令，以及部分策略和数据集 API。

不要在没有验收运行的情况下逐台升级主机。一个版本训练的 checkpoint 可能
无法在另一个版本加载。

## 0.7.x 的主要变化

| 方面 | 0.4.4 | 0.7.x |
| --- | --- | --- |
| Python | 3.10 | 3.12 |
| 部署 | `lerobot-record --policy.path` | `lerobot-rollout` |
| 数据集 | v3.0 | v3.0，另支持流式读取和 LanceDB |
| 训练 | 单进程或基础多卡 | FSDP2、HSDP、分布式 checkpoint |
| 异步推理 | `lerobot.async_inference` | 移除；改用 `lerobot-policy-server` |
| 实验跟踪 | Weights & Biases | Trackio |
| 新策略 | ACT、Diffusion、Pi0.5、SmolVLA、GR00T、XVLA | 另有 DM0.5、G0.5、Cosmos 3 等 |

数据集路径模板和特征 schema 保持兼容。0.4.4 录制的 v3.0 数据集应当能在
0.7.x 加载。信任之前先做往返测试。

## 升级清单

1. 新建独立的 Python 3.12 环境，不要原地修改 0.4.4 环境。
2. 安装 LeRobot 0.7.x 和支持它的插件版本：

   ```bash
   uv venv --python 3.12 "$HOME/.venvs/litearm-deploy"
   env -u PYTHONPATH -u LD_LIBRARY_PATH \
     uv pip install --python "$HOME/.venvs/litearm-deploy/bin/python" \
     -e ../lerobot_robot_litearm 'lerobot==0.7.0'
   ```

3. 验证插件发现：

   ```bash
   env -u PYTHONPATH -u LD_LIBRARY_PATH \
     "$HOME/.venvs/litearm-deploy/bin/lerobot-record" --help \
     | grep litearm
   ```

4. 用 0.7 录一条 episode，与 0.4.4 录制的数据集元数据对比。检查
   `robot_type`、特征名、形状、fps 和视频编码。
5. 用 0.7 环境运行策略 preflight。
6. 用 `lerobot-rollout` 做一次有人监督的低速部署。
7. 对比 0.4.4 和 0.7 的运行结果，再切换生产路径。

## 回滚

在 0.7 验收签字前，保留 0.4.4 环境和最后一个可用 checkpoint。新路径失败时，
重新运行 0.4.4 配方。试点期间不要删除旧环境。

## 不要

- 不要把 0.7 装进 0.4.4 的虚拟环境。
- 不要假设 checkpoint 能跨版本使用。策略配置变化时重新导出或重新训练。
- 不要在升级期间修改数据契约。一次只改一个变量。
