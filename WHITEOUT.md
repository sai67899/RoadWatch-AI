# The pedestrian disappears into a white frame

A walker is visible at the lower right of [frame 29](media/frame-29.jpg). In the next four simulated exposures the street turns white. YOLOX reports zero people. A downstream system relying on that count alone could mistake an unreadable crossing for an empty one.

## Before · warning arrives on the last affected frame

![The orange columns mark four injected washouts. Only frame 33 has a review warning.](media/whiteout-before.svg)

The original monitor checked darkness and repeated images. The near-black test stayed silent. Clipping produced identical white images, so only the third repeat raised a warning.

## After · warning starts on frame 30

![All four orange columns have warnings. They clear on frame 34 when the pedestrian is detected again.](media/whiteout-after.svg)

RoadWatch now counts pixels where all three color channels reach at least 250 out of 255 before brightness correction. At 98% coverage the review video shows NEAR WHITE. Inspect `near_white_fraction` and `whiteout_suspected` in events.jsonl and `whiteout_frames` in summary.json. Detector inputs and track assignments are unchanged.

| Same CPU replay | Before | After |
|---|---:|---:|
| Injected washout frames warned | 1/4 | 4/4 |
| Frames missed before first warning | 3 | 0 |
| Warnings on unmodified control | 0/200 | 0/200 |
| Person detected during washout | 0/4 | 0/4 |

## Evidence and limits

[Replay and plot code](whiteout_replay.py) uses [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). [Manual labels](DIM.md) identify a walker in original frames 28–35. We added 250–253 levels to frames 30–33 with 8-bit clipping. Orange marks injected conditions. Both plots share the same YOLOX outputs at 0.35. [Frame 30 was already missed](EDGE.md) without modification, so only three additional misses occurred. The 200-frame control checks warnings only.

This extreme simulation cannot establish performance in real glare or snow. Bright blank scenes can trigger the heuristic and localized glare can hide a person without reaching the cutoff. No onboard hardware was tested.

## Reproduce

Use the README environment and cache the model and video via the demo. Run offline from the repository root.

```sh
python whiteout_replay.py
python -m unittest -q
python lab/test_lab.py
```
