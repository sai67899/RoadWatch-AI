# The clock keeps running after the street goes dark

A walker crosses the lower right of [frame 29](media/frame-29.jpg). In this simulated outage the next four pictures show only a changing white timer on a nearly black background. YOLOX returns no people. A consumer of the log could mistake lost visibility for an empty crossing.

## Before · full frame

![White digits keep the peak at 255 and all four orange outage frames go unflagged](media/timer-before.svg)

The timer keeps the maximum channel value above the cutoff of 4. Changing pixels also defeat exact repeat detection. The [same replay without the timer](BLACKOUT.md) flags all four outages.

## After · exclude the timer from the brightness check

![Warnings match all four orange substitutions and clear on frame 34](media/timer-after.svg)

Both plots show the original peak, including the timer. Outside the top-left 150 × 36 pixels, the substituted frames have levels 0, 2, 1 and 4. Only the diagnostic uses a masked copy. Detection, gain and repeat checks still see the timer by default.

| Matched inputs | Full frame | Exclusion |
|---|---:|---:|
| Outages flagged | 0/4 | 4/4 |
| False warnings on intact views | 0/4 | 0/4 |
| Person detected during outage | 0/4 | 0/4 |
| Person detected on intact views | 4/4 | 4/4 |

## Reproduce

Cache the model and clip with the README demo. The first command regenerates these plots. The second runs the no-timer control.

```sh
python blackout_replay.py --clock
python blackout_replay.py
python -m unittest -q
python lab/test_lab.py
```

For a recording with this exact overlay, run `python roadwatch.py recording.mp4 --blackout-ignore 0 0 150 36`. Arguments are x, y, width and height in decoded pixels. Check `blackout_ignore` in summary.json and `near_black` in events.jsonl. Leave the option off unless the overlay location is known. An oversized rectangle can hide real light and cause false warnings. Compression artifacts or a moving overlay outside it can still suppress warnings.

[Replay source](blackout_replay.py) uses [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) with synthetic digits on frames 28–35 and substitutions on 30–33. [Manual presence labels](DIM.md) cover the original walker. CPU YOLOX at 0.35 ran once per input for both checks. This small offline test cannot establish real outage rates or onboard performance.
