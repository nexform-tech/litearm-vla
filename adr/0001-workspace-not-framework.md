English | [简体中文](0001-workspace-not-framework.zh-CN.md)

This record explains why litearm-vla is a documentation and configuration
workspace instead of a Python orchestration layer over LeRobot.

# 0001 Workspace, not framework

## Context

LeRobot already ships `lerobot-record`, `lerobot-train`, `lerobot-eval`, and
`lerobot-rollout`. The first proposal for this repository added Python wrappers
for record, train, eval, and deploy. The wrappers would have duplicated CLI
parsing, hidden upstream options, and created a second API to maintain.

The company-specific work is the LiteArm hardware adapter, the station
configuration, the data contract, and the asset registry. The training loop and
the dataset format are upstream concerns.

## Decision

Keep this repository free of pipeline code. It contains documentation, station
configuration, command recipes, environment pins, and YAML registries. All
device code stays in `lerobot_robot_litearm`. All pipeline steps call LeRobot
commands directly.

Rules:

1. No `src/` directory and no installable Python package in this repository.
2. Do not wrap `lerobot-*` commands. A recipe may set variables and call the
   command; it must not reimplement argument parsing or state.
3. `recipes/*.sh` stay under 60 lines and keep no state between steps.
4. New runtime code goes into the plugin repository. An exception needs a new
   ADR.
5. Every guide ends with a copy-pasteable command.
6. Every released dataset, policy, calibration, and evaluation has a registry
   entry.

## Consequences

- Upstream upgrades change the environment pin, the compatibility matrix, and
  the guides, not a wrapper API.
- Engineers use the official LeRobot documentation and error messages.
- The repository has little code to test. The plugin carries the test burden.
- Operators must follow the guides and station files. There is no launcher to
  enforce the sequence. If that becomes a real operational problem, add a
  small tool with a new ADR.
- The registry is manual. A missing entry is a review defect. Automation can
  come later when the volume justifies it.
