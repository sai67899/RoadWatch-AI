# A bicycle candidate that could never become a track

A wheel and part of a bicycle are visible near the top, right of center. When review starts here, a downstream motion estimator loses its earliest observation. It has to wait an extra frame before it can compare two positions.

## Before · source frame 306

![The wheel is visible just below the header. RoadWatch reports zero objects.](media/weak-tile-before.jpg)

YOLOX produced a bicycle score of 0.203 at [510, 0, 541, 36]. The tracking option `--continue-at 0.10` keeps that candidate for matching. It cannot start a track at the usual 0.35 cutoff, and the first frame has no previous track. Its mere presence stopped the [crop retry](TILE.md). The event log shows `bicycle_tile_retry: false` and no objects.

## After · same frame and settings

![A yellow box and bicycle track 1 label appear over the wheel.](media/weak-tile-fixed.jpg)

RoadWatch now checks whether a weak box can actually continue a track before skipping the crops. Here the retry ran and returned [515, 0, 541, 37] at 0.603. The label covers part of the wheel. Track 1 continued through frame 313. The model and thresholds stayed fixed.

## Evidence and limits

Both images are RoadWatch annotations of real [Intel IoT DevKit video](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [manual presence labels](BICYCLE.md) include partial bicycles. There are no independent box or rider annotations.

| Source frames | Bicycle visible | Before, frames reporting bicycle | After |
|---|---:|---:|---:|
| 306–313 | 8 | 7 | 8 |
| 28–35, pedestrian only | 0 | 0 | 0 |

These runs use tracking continuation without mirroring, unlike the earlier crop experiment. The new run added two detector calls (40 to 42 across 16 frames). Neither run produced duplicate bicycle boxes or false bicycles on the controls. This small sample from one camera cannot establish general accuracy. A usable box still blocks a retry for another bicycle. Cropping can produce false detections and cannot reveal fully hidden objects. Offline CPU replay only. No onboard or real-time tests.

## Reproduce

From a checkout with the README dependencies and cached demo assets, use FFmpeg and a fresh tracker per excerpt.

```sh
tmp=$(mktemp -d)
git show 6c4b4752f5d8b4403e8acc2aba8da76f6959a882:roadwatch.py > "$tmp/before.py"
for n in 306 28; do
  ffmpeg -v error -i cache/street.mp4 -vf "select='between(n,$n,$((n+7)))'" -an -fps_mode passthrough -c:v ffv1 "$tmp/$n.mkv"
  python "$tmp/before.py" "$tmp/$n.mkv" --continue-at .10 --tile-bicycle --out "runs/w$n-before"
  python roadwatch.py "$tmp/$n.mkv" --continue-at .10 --tile-bicycle --out "runs/w$n-fixed"
done
for stage in before fixed; do
  ffmpeg -v error -i "runs/w306-$stage/review.mp4" -frames:v 1 -q:v 3 "$tmp/$stage.jpg"
done
python - "$tmp/306.mkv" <<'PY'
import sys
from roadwatch import Detector, cv
print(Detector(.10).detect(cv.VideoCapture(sys.argv[1]).read()[1]))
PY
python -m unittest -q
python lab/test_lab.py
```

Count frames containing a bicycle in each events.jsonl file. The entry summaries should show four crop retries before and five after. Both controls should show eight retries and zero hits.
