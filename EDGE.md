# One pedestrian at the edge, zero or two boxes

Imagine a person partly visible at the bottom of a camera view. Only a 20 × 40 pixel region is in frame. An empty output loses that observation, while two identical boxes can start two tracks for the same walker.

## Before · comparing boxes beyond the picture

![Three duplicate cases and one missed pedestrian in the synthetic decoder replay](media/edge-before.svg)

The detector pads a 640 × 320 image to a square. In the last test, a high-scoring proposal lies entirely in the padding at y = 320–400. It overlaps a lower-scoring proposal at y = 280–400 by 80/120, above the 0.45 suppression threshold. The old code dropped the visible proposal, then discarded the winner because it had no visible area.

The top rows show the opposite error. Two boxes start at y = 280 and have identical visible pixels. When one extends 60 pixels below the image their overlap is only 40/100, so both survived.

## After · compare only the visible pixels

![One box survives in each of the six matched cases](media/edge-after.svg)

RoadWatch now clips proposals and removes empty ones before comparing overlaps within each class. This changes detector postprocessing without retraining YOLOX.

| CPU check | Before | After |
|---|---:|---:|
| Synthetic single-person cases with exactly one output | 2/6 | 6/6 |
| Synthetic cases with duplicate boxes | 3/6 | 0/6 |
| Real frames reporting a visible person | 7/8 | 7/8 |
| Real empty frames reporting a person | 0/4 | 0/4 |

**Evidence and limits.** The [plots](edge_replay.py) use synthetic proposal coordinates and known counts passed through the actual decoder. The separate real control uses [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), [presence labels](DIM.md) for frames 0–3 and 28–35, and YOLOX at 0.35. Both versions miss frame 30. These controls do not establish real edge-case recall. Two different people with nearly identical visible regions can still merge. No onboard hardware was tested.

## Reproduce

Cache the video and model using the README demo first. From a checkout with history, run offline.

```sh
baseline=$(mktemp -d)
git show b13b522930a24f2a66532f8697e89634710b10ed:roadwatch.py > "$baseline/old_edge.py"
PYTHONPATH="$baseline" python edge_replay.py
python -m unittest -q
python lab/test_lab.py
```
