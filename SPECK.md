# One bright pixel hides a blackout

A pedestrian crosses the lower right of [frame 29](media/frame-29.jpg). In the simulated outage that follows, the street disappears except for scattered white dots. YOLOX returns zero people. Without a warning, a downstream system could mistake the missing picture for evidence of an empty crossing.

## Before · the brightest pixel decides

![No warning on the four orange outage frames with 1, 4, 16 and 32 white pixels](media/speck-before.svg)

The strict check requires every channel to be at most 4. Even one white pixel raises the maximum to 255. Changing dots also prevent exact repeats. The [no-dot control](BLACKOUT.md) triggered four warnings with the same dark backgrounds.

## After · count the exceptions

![All four injected outages are flagged, with no warning on either side](media/speck-after.svg)

With `--sparse-blackout`, one pixel per 10,000 inspected pixels may exceed 4 in any channel. At 768 × 432 that allows 33 pixels. An optional [overlay exclusion](TIMER.md) reduces the inspected area. This changes the review warning and `near_black` log field only, leaving detector input intact.

| CPU replay | Strict | Sparse |
|---|---:|---:|
| Simulated outages flagged | 0/4 | 4/4 |
| Blackout warnings on unmodified frames | 0/200 | 0/200 |
| Person detected during outage | 0/4 | 0/4 |

The threshold is a research choice. A dark street with a few real lights could trigger a false alarm. More than 33 bright pixels in this example can still hide an outage. The warning cannot restore the pedestrian or diagnose a hardware fault.

## Reproduce

Cache the demo assets first using the README instructions. The replay regenerates both plots. The CLI example checks the original clip.

```sh
python speck_replay.py
python roadwatch.py --sparse-blackout --frames 36 --out runs/speck
python -m unittest -q
python lab/test_lab.py
```

[Replay source](speck_replay.py) uses [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). [Manual labels](DIM.md) identify a walker in frames 28–35. Orange columns mark synthetic substitutions on frames 30–33 using dark levels 0, 2, 1 and 4 plus randomly positioned white pixels with seed 17. Both plots share YOLOX outputs at 0.35. The 200-frame check covers warnings only. No physical sensor failure or onboard hardware was tested.
