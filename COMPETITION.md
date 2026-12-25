# Two boxes, one pedestrian

In this synthetic example a walker moves two pixels right. A false box six pixels left scores higher. Following it makes the walker appear to move in the opposite direction, which could mislead a motion predictor.

## Before · higher score wins

![The old tracker selects 14–34 while the walker occupies 22–42](media/competition-before.svg)

## After · closer overlap wins

![The updated tracker follows the walker from 20–40 to 22–42](media/competition-after.svg)

Source · [RoadWatch synthetic fixture and tracker outputs](competition.py). Bars plot horizontal box edges on the same scale. Every box spans y = 0–30. Ground truth is specified by the fixture. No camera footage or detector inference was used.

Both scores clear a 0.15 proposal floor but fall below 0.35. Their mutual intersection over union is 0.429, below the detector's 0.45 suppression threshold. The old tracker assigned the 0.32 proposal first. Its overlap with the previous box was 0.538 versus 0.818 for the 0.21 proposal. With weak continuation enabled, strong detections still go first. Remaining weak proposals now compete by best eligible overlap, with score breaking ties.

| Matched replay | Before | After |
|---|---:|---:|
| Horizontal center error | 8 px | 0 px |
| Output overlap with truth | 0.429 | 1.000 |
| False continuations on three empty scenes | 1/3 | 1/3 |

An empty list and a distant false box were rejected. A lone nearby false box still continued the track. If the walker actually moved six pixels left and the right box were clutter, the new choice would be wrong by eight pixels. Greedy matching can also confuse nearby walkers. This CPU check establishes no real-world accuracy or onboard timing.

## Reproduce from the repository root

Install the README dependencies and use a checkout with history.

```sh
baseline=$(mktemp -d)
git show 30f7fa5a4c11049c447b27e969d7481ea4f1edcd:roadwatch.py > "$baseline/prior.py"
PYTHONPATH="$baseline" python competition.py
python -m unittest -q
python lab/test_lab.py
```
