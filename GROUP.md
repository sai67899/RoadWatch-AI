# Why did a distant walker change two other IDs?

Two walkers move left while a third stays well to their right. The [two-person replay](PAIR.md) kept both moving identities. Adding the stationary walker alone made the tracker invent ID 4 and assign ID 1 to the wrong person. A motion predictor following ID 1 would see a seven-pixel move right instead of six pixels left.

## Before · counting everyone in the frame

![In frame 1 the tracker reports 4, 1 and 3 instead of 1, 2 and 3](media/group-before.svg)

The previous rule required exactly two strong person detections in the entire frame. The third box starts at pixel 84, beyond the other boxes, yet it disabled the rule.

## After · counting only competing matches

![The same positions now retain IDs 1, 2 and 3](media/group-after.svg)

The tracker counts how many strong boxes can match each prior track at 0.25 intersection over union or higher. When one box has two fresh options and the other has a tighter match to just one, the tighter match goes first. A third claim on either track prevents this shortcut.

| Matched CPU replay | Before | After |
|---|---:|---:|
| All IDs correct across five left positions | 0/5 | 5/5 |
| All correct with the first two scores reversed | 5/5 | 5/5 |
| Frames matching the [stored outputs](example/events.jsonl) | 200/200 | 200/200 |

**False positive check.** Treat the stationary box as persistent clutter instead. Both runs continue false ID 3 in all five cases. This change isolates its effect on others but cannot reject the clutter. Three overlapping walkers still rely on greedy matching.

Source · [RoadWatch synthetic boxes and tracker outputs](pair_replay.py). Bars show horizontal pixel ranges, all spanning y = 0–40. Ground truth comes from the fixture. The left edge varies from 14 to 18, with 14 plotted. The saved log checks compatibility only. No camera inference, road accuracy or onboard timing was evaluated.

## Reproduce

From a checkout with history and README dependencies, run offline.

```sh
baseline=$(mktemp -d)
git show a8815ca2bbf1ac0a7fb4b6972da50f465fea22f3:roadwatch.py > "$baseline/old_group.py"
PYTHONPATH="$baseline" python pair_replay.py --group
python -m unittest -q
python lab/test_lab.py
```
