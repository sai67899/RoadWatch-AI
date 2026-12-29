# One pedestrian, two IDs

A pedestrian walks right, disappears behind an obstruction for two frames and emerges farther along. A viewer following the walk would expect one person. A new ID could make a downstream counter count two people or discard the earlier motion history.

This is an offline synthetic association test. The [RoadWatch replay](motion_replay.py) supplies boxes directly and simulates occlusion by withholding detections. Both diagrams plot the same horizontal positions over time. Dashed outlines are scripted truth, colored bars are observations labeled by the tracker. No boxes are reported during the gap.

## Before · lost identity

![The returning pedestrian gets ID 2 in frame 4](media/motion-before.svg)

The last box spans pixels 8 to 28. The returning box spans 32 to 52. With zero overlap, the usual 0.25 intersection-over-union threshold rejects the match.

## After · motion fallback

![The returning pedestrian keeps ID 1 in frame 4](media/motion-after.svg)

Two consecutive strong observations imply eight pixels per frame. Three steps after frame 1 the projected left edge is 32. If ordinary matching fails, the optional tracker accepts a strong detection after one to three missing frames only when exactly one available same-class projection reaches 0.60 overlap. Look for `motion_reacquired` in the event log.

If another box is near the last observation, [compare the optional direct-match rule](STOP.md) before interpreting the recovered identity.

## When the method helps and when it fails

The sweep combines four speeds (4, 6, 8 and 10 pixels per frame) with gaps of one to three frames. All boxes are 20 pixels wide and 40 high. Both modes receive identical inputs within each pair.

| Outcome | Default | Motion fallback |
| --- | ---: | ---: |
| Original person keeps ID | 3/12 | 12/12 |
| Different person 40 pixels beyond prediction gets old ID | 0/12 | 0/12 |
| Different person exactly at prediction gets old ID | 3/12 | 12/12 |

The last row reuses the first row's detections with a different identity label. Geometry alone cannot tell those cases apart. Turns, camera motion and crowded scenes can also break the assumption. The default remains unchanged. These CPU checks do not measure real pedestrian detection accuracy or onboard performance.

## Reproduce

From the repository root with the base dependencies installed, run `python motion_replay.py` to regenerate the diagrams and counts, then `python -m unittest -q`. To try this on the sample video, run `python roadwatch.py --motion-gap --frames 200 --out runs/motion`. The video command downloads the sample and detector on first use.
