# A hidden bicycle appears to return

One bicycle moves right by 12 pixels per frame. A second bicycle disappears behind an obstruction after frame 0. Only the first remains visible, but the original tracker reports the second returning and moving left. That could give a downstream motion predictor the wrong direction.

## Before · a false return

![The moving bicycle switches from ID 1 to ID 2 in frame 2](media/bike-before.svg)

The last box spans pixels 40–80. It overlaps the previous moving box (28–68) and the hidden bicycle’s last box (52–92) by exactly the same amount, 28/52. The tracker compared pairs of overlap and ID, so the larger ID won. Reversing the initial confidence order changed the winner without moving either bicycle.

## After · use the more recent observation

![The same moving bicycle retains ID 1 in frame 2](media/bike-after.svg)

On an exact overlap tie, the tracker now prefers the more recently observed track. ID still breaks ties when both were last seen together. A strictly greater overlap still wins, even with a one-pixel change.

| Synthetic replay, steps of 8–15 pixels per frame | Before | After |
|---|---:|---:|
| Correct moving identity, original score order | 0/8 | 8/8 |
| Correct moving identity, reversed score order | 8/8 | 8/8 |
| False returns across both orders | 8/16 | 0/16 |

**Limits.** The false positives here are incorrect return events. The tracker cannot tell if the moving bicycle actually vanished and the hidden one returned at that position. In that scenario recency picks the wrong bicycle. This change does not improve bicycle detection itself.

Source · [RoadWatch synthetic boxes and tracker outputs](bike_replay.py). Ground truth comes from the fixture. Each bar spans the measured horizontal range, with vertical range 0–30 pixels. The CPU tests also replay the [200-frame detection log](example/continued.jsonl) for compatibility. No real cyclist annotations, camera inference or onboard hardware were used.

## Reproduce

Use a checkout with history and the README dependencies.

```sh
baseline=$(mktemp -d)
git show c501864bad873cf07a6b2e9d9f866f1184167198:roadwatch.py > "$baseline/old_bike.py"
PYTHONPATH="$baseline" python bike_replay.py
python -m unittest -q
python lab/test_lab.py
```
