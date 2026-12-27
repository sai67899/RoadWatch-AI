# How can a clock in one corner hide a walker in another?

The walker appears at the lower right of [frame 29](media/frame-29.jpg). In this replay a synthetic white timer sits at the upper left. It never covers the walker, yet the detector loses three consecutive position updates on frames 29–31. That leaves a motion predictor with a gap during a crossing.

## Before · full-frame contrast estimate

![The original stretch option misses frames 29, 30, 31 and 34 with a timer](media/overlay-contrast-before.svg)

The [same faded frame without a timer](CONTRAST.md) spans just 27 brightness levels. Adding 836 white pixels out of 331,776 expands that range to 92 and raises the maximum to 255. Both exceed the original limits. Gain falls from 8× to 1× and YOLOX reports no person on frame 29.

## After · estimate contrast without sparse extreme pixels

![With the same timer every positive frame clears the cutoff and the four empty frames remain empty](media/overlay-contrast-after.svg)

Opt into `--robust-contrast` instead of `--stretch-contrast`. If at most 0.5% of pixels have any channel outside 16–239, the range estimate ignores those pixels. The detector still receives the full image. The same span and gain limits apply. On frame 29 the adjusted score was 0.8634 at box [535, 290, 582, 391]. The default path is unchanged.

| Matched CPU inputs | Original stretch | Robust stretch |
|---|---:|---:|
| Person reported on faded frames with timer | 4/8 | 8/8 |
| False person reports on empty frames with timer | 0/4 | 0/4 |
| Original frames altered without simulation | 0/200 | 0/200 |

The plots show the full faded input span in both runs. A dash means no accepted person. Orange marks a disagreement with [manual presence labels](DIM.md). The 200-frame check measures preprocessing only.

## Reproduce

Cache the model and clip using the README demo first. The first command recreates the paired plots. The second reproduces the no-timer control.

```sh
python contrast_replay.py --clock
python contrast_replay.py
python -m unittest -q
python lab/test_lab.py
```

[Replay source](contrast_replay.py) uses [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) scaled by 0.12 with 160 added before drawing the digits. These adjacent frames cover one crossing. Large overlays can still disable adjustment. Small real highlights may be clipped and noise amplified. No real fog, dashcam overlays or onboard hardware were evaluated.
