# When an empty view stops updating

A pedestrian is visible in the [original frame 29](media/frame-29.jpg). Now imagine the camera keeps returning the empty first image while timestamps advance. A system that reads only the object count could treat an outdated view as evidence that the area is clear.

This offline CPU experiment uses real [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We simulated a stall by replacing decoded frames 1 through 36 with exact copies of frame 0. Both plots use the same [YOLOX replay](freeze_replay.py) at threshold 0.35. The person rows are model predictions, without independent box labels.

## Before · no camera warning

![Detector alone reports no person or warning throughout frames 29 to 36](media/stall-before.svg)

The original images yielded a person detection on seven of those eight frames. Frame 30 already had a [score cutoff failure](README.md#a-one-frame-gap-at-25-seconds). The repeated input yielded zero person detections. The old pipeline had no warning channel.

## After · repeated image warning

![All eight stalled frames shown carry warnings which clear at frame 37](media/stall-after.svg)

The monitor compares decoded pixels before annotations. It flags the third consecutive repeat, so frames 3 through 36 carry a warning. The first changed image clears it. The detector still sees zero people during the stall. The warning tells a reviewer to check the feed.

| CPU replay | Previous warnings | Updated warnings |
| --- | ---: | ---: |
| Injected repeat frames | 0/36 | 34/36 |
| Original clip without injected faults | 0/647 | 0/647 |

A genuinely unchanged scene with identical pixels will also trigger this heuristic. Even one changing pixel, including a timestamp overlay, can hide a stall. The two initial repeats go unflagged. No hardware fault was measured.

## Reproduce

Run `python freeze_replay.py` from the repository root with the base dependencies installed. This fetches the model and clip on first use and regenerates both plots. Run `python -m unittest -q` for delay, reset and mutation checks.

Normal video runs now write repeat_count and stale_suspected in events.jsonl, stale_suspected_frames in summary.json and a red warning in review.mp4. Existing logs predate these fields. Detection and tracking stay unchanged.
