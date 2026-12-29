# Two old frames hide a live crossing

A person enters the lower right of the [original street view](media/frame-29.jpg). In this replay the feed alternates between two earlier images of the empty crossing. Small differences between those images make the feed look active, but YOLOX reports no pedestrian during the affected crossing. A downstream consumer reading the count could mistake stale footage for a clear road.

## Before · consecutive frames differ

![No repeat warning on the eight plotted frames with an injected loop](media/cycle-before.svg)

The replay alternates the first two decoded images through frame 35. Their largest channel difference is 29 levels, so neither an exact consecutive match nor the two-level jitter tolerance can identify the sequence as a consecutive repeat.

## After · check the image from two frames earlier

![All eight plotted loop frames are warned. Warnings clear when live images return.](media/cycle-after.svg)

Opt into `--repeat-cycle`. A frame must equal the frame from two positions back while differing from its immediate predecessor. Four consecutive matches trigger a warning at the sixth frame. The log sets both `cycle_suspected` and `stale_suspected`. The detector still processes the original decoded inputs.

| Matched CPU replay | Exact repeat | With cycle check |
|---|---:|---:|
| Injected loop frames warned after five-frame warmup | 0/31 | 31/31 |
| Warnings on 200 intact frames | 0/200 | 0/200 |
| Person reported on loop inputs at frames 28–35 | 0/8 | 0/8 |

Source · [Replay and plots](cycle_replay.py) use decoded [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Orange marks the shown portion of a simulated loop. [Manual labels](DIM.md) cover the walker in original frames 28–35. Plots share the same YOLOX outputs at threshold 0.35.

A real scene with exactly alternating pixels can trigger the warning. Loops longer than two frames and loops with added noise can escape it. The warning cannot recover the pedestrian or identify a hardware fault. Physical camera failures and onboard performance were not evaluated.

## Reproduce

Cache the model and clip using the README demo. Run from the repository root.

```sh
python cycle_replay.py
python roadwatch.py --repeat-cycle --frames 38 --out runs/cycle
python -m unittest -q
python lab/test_lab.py
```
