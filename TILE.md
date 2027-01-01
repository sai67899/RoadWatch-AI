# Five frames before the first bicycle box

Look just below the header, right of center. Part of a bicycle enters the parking area from the top. The [mirror retry](BICYCLE.md) first reports it at frame 311, five frames after it becomes visible in this excerpt. A motion estimator using those boxes would have less history to estimate where the bicycle is going.

## Before · frame 308 with mirror retry

![Two wheels near the top of the picture, with zero objects reported](media/tile-before.jpg)

Neither the full view nor its horizontal flip yielded a bicycle at the 0.35 threshold.

## After · frame 308 with mirror and crop retries

![The same view with bicycle track 1 marked in yellow at 68 percent](media/tile-after.jpg)

The right crop returned a score of 0.683 and a box from (514, 1) to (548, 43) in source pixels. The yellow label covers part of the wheel. The score is the detector output, not a measured probability of correctness.

Both images are annotated RoadWatch outputs from real [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Excerpt frame 2 corresponds to source frame 308. No simulated weather or obstacles were added.

## What changed

With `--tile-bicycle`, if no bicycle can start or continue a track on a landscape frame, YOLOX processes two overlapping full-height views, each 60% of the width rounded up. In this clip a 461-pixel crop replaces the 768-pixel width for each extra pass. The bicycle appears about 1.67 times larger at the model input. This result is consistent with difficulty seeing a small object. Cropping also changes the surroundings and object position, so scale alone is unproven.

New IDs require the original threshold. With `--continue-at`, a [weak crop](BRIDGE.md) can continue a matching track. RoadWatch drops boxes touching an artificial cut, maps the rest back to the frame and keeps the higher score when overlap exceeds 0.45 intersection over union. The flag is off by default.

## Matched CPU replay

Manual ground truth follows the [presence checks](BICYCLE.md) including partial wheels and frame. Counts are frames with at least one bicycle report. There are no independent box or rider labels.

| Source frames | Bicycle visible | Mirror | Mirror + crops |
|---|---:|---:|---:|
| 306–313, entry | 8/8 | 3/8 | 8/8 |
| 28–35, pedestrian only | 0/8 | 0/8 | 0/8 |

The extra detections were on 306–310. Each entry frame now has one bicycle box with the same track ID. Neither run produced a false bicycle in the control. These short, selected sequences from one camera cannot establish general precision or recall.

Across 16 frames, detector calls rose from 30 to 56. Entry clip p95 detection and tracking time rose from 747 to 1,477 ms on this CPU run. Timing varies with hardware and load. This is offline research with no vehicle hardware or real-time validation.

A usable bicycle can block the retry for a second missed bicycle. See the [weak proposal fix](WEAK_TILE.md) for the interaction with tracking. Large objects crossing both cuts can be discarded. Nearby bicycles can merge, and inconsistent boxes can still double count. A fully hidden bicycle has no visible evidence to enlarge.

## Reproduce

Cache the demo video and weights as described in the [README](README.md). From the project root with FFmpeg installed, run

```sh
tmp=$(mktemp -d)
for n in 306 28; do
  ffmpeg -v error -i cache/street.mp4 -vf "select='between(n,$n,$((n+7)))'" -an -fps_mode passthrough -c:v ffv1 "$tmp/$n.mkv"
  python roadwatch.py "$tmp/$n.mkv" --mirror-bicycle --out "runs/tile$n-before"
  python roadwatch.py "$tmp/$n.mkv" --mirror-bicycle --tile-bicycle --out "runs/tile$n-after"
done
for stage in before after; do
  ffmpeg -v error -i "runs/tile306-$stage/review.mp4" -vf 'select=eq(n\,2)' -frames:v 1 -q:v 3 "$tmp/$stage.jpg"
done
python -m unittest -q
python lab/test_lab.py
```

Check `events.jsonl` for the bicycle label, track ID and `bicycle_tile_retry`. In `summary.json`, `bicycle_tile_retries` counts frames with two extra passes and `bicycle_tile_hits` counts frames yielding a bicycle from those passes. Expect 5 hits in 5 retries on entry and 0 in 8 on the control.
