# A washed-out corner hides a pedestrian

A walker enters the lower right of the [original street view](media/frame-29.jpg). In this simulation the lower-right quarter turns solid white for four frames. Most of the road is still visible. A system relying on the pedestrian count could mistake a lost view for an empty crossing.

## Before · the whole picture looks usable

![Frames 30 through 33 have four saturated cells, zero people reported and zero warnings](media/glare-before.svg)

Orange columns mark the injected fault. The whole-frame check needs 98% near-white coverage. The substituted quarter falls short and the remaining scene keeps changing, so the repeat check stays quiet too.

## After · the affected corner is flagged

![The same four frames now have warnings, which clear on frame 34. Person counts are unchanged.](media/glare-after.svg)

Both plots show the same decoded inputs and YOLOX counts at threshold 0.35. The first plot includes the cell count for comparison only. With `--white-regions`, RoadWatch checks a 4×4 grid before brightness correction. At least 98% of pixels in each of two edge-sharing cells must reach 250 or higher in all three channels. Cells run left to right from 0 to 15. The log records `white_cells` 10, 11, 14 and 15 here. The video displays WHITE REGION and the summary counts `white_region_frames`. Whole-frame washouts keep their existing warning and are counted separately.

| Offline CPU replay | Default | Regional check |
|---|---:|---:|
| Injected frames warned | 0/4 | 4/4 |
| Warnings on intact footage | 0/200 | 0/200 |
| Affected frames with a person detected | 0/4 | 0/4 |

[Manual labels](DIM.md) place a pedestrian in the original frames 28–35. On intact frames 30–33 the detector returned 0, 1, 1, 1 people. The simulation introduced three additional misses. The warning helps reviewers locate missing evidence. It cannot reconstruct the pedestrian.

## Reproduce

[RoadWatch replay and plot data](glare_replay.py) use [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Only the replay replaces pixels with white. Cache the clip and model using the README demo first. The first command regenerates both plots. The second reviews intact footage.

```sh
python glare_replay.py
python roadwatch.py --white-regions --frames 36 --out runs/white-regions
python -m unittest -q
python lab/test_lab.py
```

The intact control measures warnings on one clip. Snow or a bright sky could trigger a false alarm. Smaller patches, tinted glare and partial transparency may go unnoticed. This is an offline diagnostic tested on CPU. Real lens glare, vehicle hardware and real-time performance remain untested.
