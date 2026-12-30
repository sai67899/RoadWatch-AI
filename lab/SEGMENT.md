# The model sees an obstacle but the path crosses it

A narrow orange strip lies across a synthetic road. The white outlines mark the three true obstacle cells. The network identified all three, yet the simulated route went straight through them. A downstream system inspecting only the selected waypoints would see four clear positions.

## Before · the gap between checks

![Seed 0. The straight teal path crosses the three orange cells between its second and third waypoints.](../media/segment-before.svg)

The path starts at column 16, row 30 and advances three rows per tick. It checks rows 27, 24, 21 and 18. The strip occupies row 23. With only three cells it also falls below the four-cell minimum for an object forecast. The information was still in the road mask.

## After · follow each segment

![Same seed and mask. The teal path bends to the left of the white ground-truth outlines.](../media/segment-after.svg)

The planner now walks through the grid from each cell center to the next waypoint, starting at the simulated agent. A non-road cell anywhere along that line rejects the candidate. A corner touched only at one point does not count. The model and forecast thresholds stay unchanged.

## Matched offline CPU replay

The [RoadWatch generator](segment_replay.py) uses seeds 0–63 for each layout. It varies appearance noise, supplies exact simulated range hits and sets motion to zero. The [bundled fusion network](example/fusion.onnx) produced the exact obstacle mask in all 256 cases. Both plots use its seed 0 output. An independent check samples 120 interior points per segment against the scripted labels.

| Layout | Paths crossing non-road cells before | After | Updated action |
|---|---:|---:|---|
| Center strip at row 23 | 64/64 | 0/64 | 64 detours |
| Center strip at row 28 | 64/64 | 0/64 | 64 stops |
| Strip away from path at row 23 | 0/64 | 0/64 | 64 straight |
| Empty road | 0/64 | 0/64 | 64 straight |

Neither version stopped or detoured unnecessarily in the two controls. Stops count as no crossing. All candidates encounter the closer strip before the first waypoint. These are four simple layouts, with no real footage or onboard hardware testing. A false obstacle can still cause an unnecessary stop. The line has no vehicle width, and moving forecasts are still checked only at waypoints.

## Reproduce

From a checkout with history and the [lab dependencies](requirements.txt) installed, load the prior planner in a temporary directory and run the comparison. No retraining or download is required.

```sh
baseline=$(mktemp -d)
git show 6927dd52832f446fd6cffb32cea4a473b600fcd1:lab/drive.py > "$baseline/old_segment.py"
PYTHONPATH="$baseline" python lab/segment_replay.py
python -m unittest -q
python lab/test_lab.py
```
