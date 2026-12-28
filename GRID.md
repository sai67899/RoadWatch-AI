# Two blackout checks miss the same dark feed

A pedestrian crosses the lower right of [frame 29](media/frame-29.jpg). In the simulated failure that follows, the street vanishes and only a few bright specks remain. YOLOX reports zero people in all four affected frames. A downstream system reading the count alone could mistake unavailable visual evidence for an empty road.

## Before · neither check raises a warning

![The four orange columns mark injected failures. All four have zero people and zero warnings.](media/grid-before.svg)

The strict whole-frame check requires every channel to be at most 4. Even the optional sparse check allows only 33 bright pixels at this resolution. Each substitution contains 64 white pixels, four in each of 16 tiles. Every tile meets the regional darkness test, but the old code suppressed all regional warnings whenever all 16 tiles qualified. Changing speck positions prevent exact repeat warnings.

## After · keep the regional warning when tiles contain bright pixels

![The same four orange columns have zero people and four warnings.](media/grid-after.svg)

With `--dark-regions`, the regional check now defers only when every pixel meets the strict whole-frame darkness criterion. A dark feed with scattered bright pixels can report all 16 cells in `dark_cells`. Detection and tracking receive the same image.

| Matched CPU replay with regional and sparse checks | Before | After |
|---|---:|---:|
| Injected failures flagged | 0/4 | 4/4 |
| Warnings on intact frames | 0/200 | 0/200 |
| Person reported during the injected failure | 0/4 | 0/4 |

The plots share the same YOLOX outputs at threshold 0.35. Orange marks synthetic replacements on frames 30–33. [Manual presence labels](DIM.md) cover the original walker. The [unmodified run](EDGE.md) already missed frame 30, so three additional misses coincide with the injected failure. The intact control measures warnings only.

Source · [Replay code](grid_replay.py) and [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). A real dark scene with a few lights can still be flagged. Distributed noise can prevent tiles from reaching 98% darkness. The check cannot recover missing objects or establish a physical camera fault. No onboard hardware was tested.

## Reproduce

Cache the demo assets and use a Git checkout with history.

```sh
baseline=$(mktemp -d)
git show f608bb96678f93836551d1680c30502d678dd0ae:roadwatch.py > "$baseline/old_grid.py"
PYTHONPATH="$baseline" python grid_replay.py
python roadwatch.py --dark-regions --sparse-blackout --frames 36 --out runs/grid
python -m unittest -q
python lab/test_lab.py
```
