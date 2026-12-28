# A frozen crossing with changing pixels

A person walks into the lower right of the [original scene](media/frame-29.jpg). In this simulation the camera keeps showing frame 0, from before the person arrived. Slight brightness changes make the feed look active to the repeat check. YOLOX reports zero people on the frozen feed throughout frames 28–35. A downstream reader could mistake these old observations for a current view of the crossing.

## Before · exact pixels must match

![No warnings on the eight plotted frames with simulated freeze](media/jitter-before.svg)

The replay shows frame 0 for frames 0–35 and adds 0, 1 or 2 levels to each channel in rotation, with 8-bit clipping. Consecutive inputs differ, so the exact-repeat counter keeps resetting.

## After · allow small changes against a fixed reference

![Every plotted frozen frame is flagged and warnings clear on return to live footage](media/jitter-after.svg)

Opt into `--tolerant-repeat` to count a frame as repeated if every inspected channel is within two levels of the first image in that run. Three such repeats trigger a warning, as in exact mode. A larger change starts a new run. Comparing to a fixed image prevents small changes from accumulating indefinitely. The detector still processes each input and the `stale_suspected` field records the warning.

| Matched CPU replay | Exact | Tolerant |
|---|---:|---:|
| Frozen frames warned after the initial three-frame warmup | 0/33 | 33/33 |
| Warnings on 200 unmodified frames | 0/200 | 0/200 |
| Person reported on frozen inputs at frames 28–35 | 0/8 | 0/8 |

Source · [Replay and plots](jitter_replay.py) use [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)) with simulated image hold and brightness jitter. [Manual labels](DIM.md) identify one walker on the original frames 28–35. Both plots use one set of YOLOX outputs at 0.35. Orange shows the displayed portion of the injected freeze.

A static scene or slow changes within the tolerance can raise a false warning. A single larger artifact outside any configured `--repeat-ignore` rectangle can reset the count. The warning cannot recover the walker. Real compression artifacts, physical camera failures and onboard performance were not evaluated.

## Reproduce

Cache the model and clip using the README demo. Run from the repository root.

```sh
python jitter_replay.py
python roadwatch.py --tolerant-repeat --frames 38 --out runs/jitter
python -m unittest -q
python lab/test_lab.py
```
