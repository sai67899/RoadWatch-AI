# How a weak score started a pedestrian track

In [the real crossing](media/frame-29.jpg), a walker is visible at lower right. A low score on the next frame can help follow that walker. The same weak evidence on an empty road should not start a track. Otherwise a downstream predictor could assign motion to a person who was never there.

## Before · a rounded score crosses the cutoff

![Two of three below-cutoff proposals start tracks in the synthetic replay](media/score-before.svg)

The detector rounded 0.34996 and 0.34999 to 0.3500 before tracking. With a proposal floor of 0.15 and a new-track cutoff of 0.35, the tracker treated both as strong. Each column is an independent synthetic proposal with no prior track. The expected row is the threshold rule, not an image annotation.

## After · compare the original detector score

![Only the three above-cutoff proposals start tracks](media/score-after.svg)

The decoder now passes the model score through to tracking and the event log. The video still displays percentages. Rounding down could also hide a valid start at a custom threshold, which the regression tests cover.

| CPU replay with weak continuation | Before | After |
|---|---:|---:|
| Unwanted starts on synthetic below-cutoff proposals | 2/3 | 0/3 |
| Accepted synthetic above-cutoff proposals | 3/3 | 3/3 |
| Real empty frames with false tracks | 0/4 | 0/4 |
| Real pedestrian frames carrying ID 1 | 3/3 | 3/3 |

[Replay source](score_replay.py) injects scores through the [decoder fixture](edge_replay.py) for both plots. The separate control runs YOLOX on unmodified [Intel IoT DevKit video](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). [Manual presence labels](DIM.md) cover empty frames 0–3 and walker frames 29–31. Both runs continued ID 1 at frame 30 with a score near 0.2776.

This fixes a threshold error. It cannot distinguish a confident false detection from a real pedestrian. These seven real frames show no accuracy gain. No onboard hardware was tested.

## Reproduce

Use the README environment and cache the model and clip with the demo. From a checkout with history, run offline.

```sh
baseline=$(mktemp -d)
git show 8b67a84665ad62d0be9bbbe6e626ba7d76c7d15d:roadwatch.py > "$baseline/old_score.py"
PYTHONPATH="$baseline" python score_replay.py
python -m unittest -q
python lab/test_lab.py
```
