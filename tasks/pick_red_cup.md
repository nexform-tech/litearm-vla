English | [简体中文](pick_red_cup.zh-CN.md)

This task card defines the `pick_red_cup` demonstration for the LiteArm
workspace. It gives the operator and the trainer one instruction string and one
success criterion.

# Pick the red cup

## Task

| Field | Value |
| --- | --- |
| Task ID | `pick_red_cup` |
| Instruction | `pick the red cup and place it in the box` |
| Robot | `litearm_grip_camera` |
| Cameras | `wrist`, `front` |
| State and action | 8-D: `joint1.pos` to `joint7.pos`, `gripper.pos` |
| Control | 30 Hz, absolute joint targets, radians |

## Initial scene

- One red cup is visible in the front camera at the marked start position.
- One open box is at the marked target position.
- No other objects are inside the reachable workspace.
- Lighting is fixed for the whole batch.

## Success

The episode succeeds when all three conditions hold:

1. The gripper closes on the cup and lifts it clear of the table.
2. The cup is released inside the box.
3. The arm returns to the start pose without dropping the cup.

Mark the episode `success` in the dataset sidecar or the run log. Mark failed
episodes with the reason: `grasp_slip`, `missed_cup`, `collision`, or
`operator_abort`.

## Reset

Return the cup to the start position, open the gripper, and move the arm to the
start pose. Reset the box if it moved. Keep the camera positions fixed.

## Recording notes

- Use the same instruction string in every episode.
- Keep the cup and box positions within the marked area. A different layout is
  a different task card.
- Do not record a success after the operator intervenes. If the operator
  intervenes, stop the episode and mark it as a failure.
