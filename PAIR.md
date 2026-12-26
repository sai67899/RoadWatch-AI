# Two walkers get three IDs

Two pedestrians move left. The walker on the right ends up near the other walker’s previous position. A tracker that switches their names makes the first walker appear to move right and leaves a motion predictor with a broken history.

## Before · confidence decides who goes first

![Frame 1 shows ID 3 for walker 1 and ID 1 for walker 2](media/pair-before.svg)

The right box scores 0.92. Its overlap with the previous left box is 0.481 versus 0.379 with its own box, measured by intersection over union. It takes ID 1. The left box scores 0.70 and overlaps ID 1 more closely (0.538), but now has no match above the 0.25 threshold.

## After · let the tighter match go first

![Frame 1 preserves IDs 1 and 2 at the same coordinates](media/pair-after.svg)

With two strong detections forming an [isolated pair](GROUP.md), the tracker can defer a box with two eligible tracks from the previous frame. The other box must have only one eligible track and overlap it more than the competing box does. Weak proposals still go last.

Source · [RoadWatch synthetic boxes and actual tracker outputs](pair_replay.py). Both plots use the same ground truth. Bars show horizontal extent, with vertical extent 0–40 px throughout. This is an illustrative scenario without detector inference.

| CPU replay | Before | After |
|---|---:|---:|
| Both IDs correct, left edge varied from 14 to 18 px | 0/5 | 5/5 |
| Both correct with scores reversed | 5/5 | 5/5 |
| Frames matching the [saved video log](example/events.jsonl) | 200/200 | 200/200 |

**False positive check.** Reinterpret the plotted left box as clutter after walker 1 exits. Both versions retain one false box. The old tracker gives it a new ID and the updated tracker incorrectly continues ID 1. The change cannot reject strong false positives. The video log checks compatibility with earlier outputs, not identity accuracy. Larger groups, abrupt turns and onboard hardware remain untested.

## Reproduce

From a checkout with history and the README dependencies, run the following offline.

```sh
baseline=$(mktemp -d)
git show c111616a6ef4827cabe7f35f967ea29a13c287cb:roadwatch.py > "$baseline/old_pair.py"
PYTHONPATH="$baseline" python pair_replay.py
python -m unittest -q
python lab/test_lab.py
```
