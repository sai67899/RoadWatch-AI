# The street is visible but the walker is gone

A pedestrian crosses the lower right of [frame 29](media/frame-29.jpg). Covering just that quarter of the picture leaves the rest of the street visible. YOLOX reports no person during the simulated obstruction. A downstream system could interpret the missing observation as the pedestrian leaving the scene.

## Before · full-frame checks

![No warning on the four orange frames with a blocked lower-right quarter](media/region-before.svg)

The rest of the picture still changes and contains bright pixels. Neither exact repetition nor whole-frame brightness catches this failure. Both plots include the same dark-cell measurement for comparison. Only the second uses it to issue warnings.

## After · check adjacent regions

![Warnings cover all four affected frames and clear on frame 34](media/region-after.svg)

Enable `--dark-regions` to divide the original image into 16 cells numbered 0–15 from left to right, starting at the top. A cell qualifies if at least 98% of its pixels have every channel at or below 4. Two qualifying cells must share an edge. If every pixel is near-black, the regional check stays silent and the whole-frame check applies. [A few bright artifacts](GRID.md) can leave all 16 cells eligible for a regional warning.

The review video shows DARK REGION. The `dark_cells` field in events.jsonl identifies cells 10, 11, 14 and 15 here. The summary counts affected frames under `dark_region_frames`.

| Matched CPU replay | Default | Regional check |
|---|---:|---:|
| Blocked frames warned | 0/4 | 4/4 |
| Warnings on intact footage | 0/200 | 0/200 |
| Person reported during blockage | 0/4 | 0/4 |

## Evidence and limitations

[Replay source](region_replay.py) uses [Intel IoT DevKit video](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Orange marks the lower-right substitution with black pixels on frames 30–33. [Manual labels](DIM.md) indicate a walker in the original frames 28–35. [Unmodified YOLOX](EDGE.md) already missed frame 30, so three additional misses coincide with the obstruction. Both plots use identical YOLOX outputs at 0.35. The 200-frame control checks warnings only.

The warning cannot recover hidden objects. Letterboxing and dark scenery can trigger it. Smaller or translucent obstructions can escape detection. No real sensor failures or onboard hardware were tested.

## Reproduce

Cache the model and clip via the README demo. The replay regenerates both plots. The second command runs the option on intact footage.

```sh
python region_replay.py
python roadwatch.py --dark-regions --frames 36 --out runs/regions
python -m unittest -q
python lab/test_lab.py
```
