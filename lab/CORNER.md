# Two obstacles become one forecast

In this synthetic overhead view, two rectangles touch at one corner. The upper one moves up and the lower one moves down. The lab used to report one nearly stationary obstacle between them. A path planner looking at that forecast could miss both future positions.

## Before · one group

![The two outlined obstacles share one predicted group and the forecast stays between the true destinations](../media/corner-before.svg)

The lab joins obstacle cells that touch along an edge or at a corner. On seed 0, the single group's average vertical motion was −0.08 cells per tick. Averaging the opposing predictions nearly canceled them.

## After · two forecasts

![Two different cell colors mark separate groups and each large pink dot approaches its own white target ring](../media/corner-after.svg)

Both plots use the same seed 0 output from the [bundled fusion network](example/fusion.onnx). The [RoadWatch replay](corner_replay.py) supplies the synthetic sensor inputs and ground truth. White boxes show initial positions and rings show scripted centers after four ticks. The network's obstacle mask stays identical. Only the grouping and resulting forecasts change.

The decoder now checks whether each direction has at least four cells with an average speed of at least 0.45 cells per tick in that direction. It assigns stationary cells to the closest group, breaking ties toward positive motion. Each group must be connected. Seed 0 yields average vertical speeds of −0.96 and +0.80.

## CPU replay results

Each row uses seeds 0–63. The script varies position, direction, appearance noise and missing sensor hits. The first pair of columns counts scenes with the right number of objects. The second counts scenes where that number is correct **and** every predicted center finishes within 1.5 cells of its target after four ticks. Matching uses left-to-right order because horizontal positions are fixed.

| Synthetic scene | Count before | Count after | Forecast before | Forecast after |
|---|---:|---:|---:|---:|
| Opposite motion, corners touch | 0/64 | 64/64 | 0/64 | 63/64 |
| Separated pair | 64/64 | 64/64 | 64/64 | 64/64 |
| One obstacle | 64/64 | 64/64 | 64/64 | 64/64 |
| Corners touch, motion input zeroed | 9/64 | 9/64 | 0/64 | 0/64 |

Neither version added a false second object on the single-obstacle control. One object with conflicting motion estimates could still split incorrectly. Two moving together can still merge. The change depends on motion evidence, as the last row shows. These are small simulated grids with generic obstacles. No real pedestrian, cyclist, GPU or vehicle performance was measured.

## Reproduce offline

After installing [lab dependencies](requirements.txt), run from the repository root. The replay regenerates both plots with ONNX Runtime on CPU. It calls the same decoder with `split_motion=False` for the baseline and the new default for comparison. No retraining is needed.

```sh
python lab/corner_replay.py
python lab/test_lab.py
python -m unittest -q
```
