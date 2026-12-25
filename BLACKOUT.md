# When a black frame looks like an empty road

A pedestrian is visible at the lower right in [frame 29](media/frame-29.jpg). In the next four simulated frames the entire view goes dark. YOLOX reports zero people. A downstream system using the count alone could interpret lost visibility as an empty scene.

## Before · no warning

![Repeat checking misses every orange outage frame](media/blackout-before.svg)

Frames 30–33 have uniform pixel values of 0, 2, 1 and 4. Each differs from its predecessor, so the exact repeat counter never advances. The orange columns mark the known outage.

## After · immediate warning

![Review warnings match all four injected outages and clear on frame 34](media/blackout-after.svg)

The review video now displays NEAR BLACK when every decoded channel value is at most 4 out of 255, before gain or overlay exclusion. Look for `near_black` in events.jsonl and `near_black_frames` in summary.json. Repeat checks remain separate. Detections and tracking are unchanged.

| Same eight inputs | Repeat only | Combined warning |
|---|---:|---:|
| Outage frames flagged | 0/4 | 4/4 |
| False warnings on intact frames | 0/4 | 0/4 |
| Person detected during outage | 0/4 | 0/4 |
| Person detected on intact frames | 4/4 | 4/4 |

## Reproduce

Use the README environment and cache the clip and YOLOX model via the demo first.

```sh
python blackout_replay.py
python -m unittest -q
python lab/test_lab.py
```

[Replay and plot source](blackout_replay.py) uses [Intel IoT DevKit sample video](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) with four synthetic substitutions. [Original presence labels](DIM.md) cover one walker across frames 28–35. Both plots use the same CPU inference at threshold 0.35.

This conservative cutoff can miss a blackout with even one bright pixel or timestamp. A genuinely dark scene can trigger it. The flag describes image content and cannot diagnose a sensor failure or recover the walker. No real outages, onboard hardware or driving behavior were tested.
