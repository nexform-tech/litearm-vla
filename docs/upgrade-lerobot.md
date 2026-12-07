English | [简体中文](upgrade-lerobot.zh-CN.md)

This guide plans the move from LeRobot 0.4.4 to 0.7.x for engineers who need
new policies, dataset streaming, or the `lerobot-rollout` command.

# Upgrade LeRobot

## Why the workspace pins 0.4.4

The current hardware plugin is qualified on 0.4.4. The recording and deployment
tests, the policy preflight, and the station recipes all use that version.
LeRobot 0.6.1 and later require Python 3.12. Upgrading changes Python, the
deployment command, and parts of the policy and dataset API.

Do not upgrade one host at a time without an acceptance run. A checkpoint
trained by one version may not load in the other.

## What changes in 0.7.x

| Area | 0.4.4 | 0.7.x |
| --- | --- | --- |
| Python | 3.10 | 3.12 |
| Deployment | `lerobot-record --policy.path` | `lerobot-rollout` |
| Datasets | v3.0 | v3.0 plus streaming and LanceDB |
| Training | single-process or basic multi-GPU | FSDP2, HSDP, distributed checkpoints |
| Async inference | `lerobot.async_inference` | removed; use `lerobot-policy-server` |
| Experiment tracking | Weights & Biases | Trackio |
| New policies | ACT, Diffusion, Pi0.5, SmolVLA, GR00T, XVLA | plus DM0.5, G0.5, Cosmos 3, and others |

The dataset path templates and feature schema stay compatible. A v3.0 dataset
recorded by 0.4.4 should load in 0.7.x. Test the round trip before you trust it.

## Upgrade checklist

1. Create a separate Python 3.12 environment. Do not modify the 0.4.4
   environment in place.
2. Install LeRobot 0.7.x and the plugin version that supports it:

   ```bash
   uv venv --python 3.12 "$HOME/.venvs/litearm-deploy"
   env -u PYTHONPATH -u LD_LIBRARY_PATH \
     uv pip install --python "$HOME/.venvs/litearm-deploy/bin/python" \
     -e ../lerobot_robot_litearm 'lerobot==0.7.0'
   ```

3. Verify plugin discovery:

   ```bash
   env -u PYTHONPATH -u LD_LIBRARY_PATH \
     "$HOME/.venvs/litearm-deploy/bin/lerobot-record" --help \
     | grep litearm
   ```

4. Record one episode with 0.7 and compare the dataset metadata with a 0.4.4
   recording. Check `robot_type`, feature names, shapes, fps, and video codec.
5. Run the policy preflight with the 0.7 environment.
6. Deploy one supervised, low-speed episode with `lerobot-rollout`.
7. Compare the 0.4.4 and 0.7 runs before changing the production path.

## Rollback

Keep the 0.4.4 environment and the last known-good checkpoint until the 0.7
acceptance is signed off. If the new path fails, run the 0.4.4 recipe again.
Do not delete the old environment during the pilot.

## Do not

- Do not install 0.7 into the 0.4.4 virtual environment.
- Do not assume a checkpoint crosses versions. Re-export or retrain when the
  policy configuration changes.
- Do not change the dataset contract during the upgrade. Upgrade one variable
  at a time.
