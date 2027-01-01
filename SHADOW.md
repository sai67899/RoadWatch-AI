# A bright background hides a walker in shadow

The [previous blurred crossing](BRIDGE.md) prompted a second test around frame 30. What happens if a person moves through a dark part of an otherwise bright image? A downstream motion estimator loses two position updates here, even though most of the parking area remains visible.

## Before · global brightness correction, frame 29

![A faint figure at lower right and no detected objects in the review header](media/shadow-before.jpg)

Compare the [original daylight frame](media/frame-29.jpg). The pedestrian is hard to see against the dark pavement. Median gray is 133 across the whole frame and 8 in the dark region. The global correction targets 100, so it applies no gain. YOLOX returns no person above 0.35.

## After · local brightness correction, same frame

![Track 1 surrounds the pedestrian at lower right with a score of 71 percent](media/shadow-final.jpg)

RoadWatch draws detections on the unchanged input. The green box at [535, 290, 581, 392] comes from a score of 0.713. The next frame scores 0.430. The threshold stays at 0.35.

### What the detector saw after correction

![The inference image reveals the dark shirt and legs on the right, with the bright pavement on the left retained](media/shadow-input.jpg)

The optional `--lift-shadows` uses a 31 × 31 neighborhood mean. If fewer than 1% of neighborhoods are below 40 it skips correction. Elsewhere the gain rises from 1 at gray 40 to 8 at 12 or darker. All three channels share the same multiplier, limited by the brightest channel to avoid overflow. Zero-gray pixels stay unchanged. See `max_shadow_gain` in events.jsonl. The global `input_gain` field remains 1.

## Matched CPU replay

All images use [Intel IoT DevKit video](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This is daytime footage with **simulated exposure loss**. The [generator](shadow_clip.py) multiplies the rightmost 288 columns by 0.06 on frames 0–3, 14–17 and 28–30. The review images add tracking overlays. Manual labels use the daylight sequence including partial entry at 14 and [existing presence checks](DIM.md). There are no independent box annotations.

| Measure | Global | Local |
|---|---:|---:|
| Person reported at entry, frames 14–17 | 1/4 | 3/4 |
| Person reported during crossing, frames 28–35 | 6/8 | 8/8 |
| False person reports on empty frames 0–3 | 0/4 | 0/4 |
| First report, source frame | 17 | 15 |
| Detector calls | 36 | 36 |

The local adjustment ran only on the 11 altered frames. The replay used one camera and settings developed on this sequence. The first partial view at 14 still fails. Local gain can amplify noise and create halos at shadow edges. It cannot recover missing pixels. No real night, adverse weather, vehicle hardware or real-time validation.

## Reproduce

Use the README setup, cached demo assets and FFmpeg with FFV1. Frame numbers start at zero.

```sh
python shadow_clip.py
python roadwatch.py runs/shadow.mkv --normalize-dark --fingerprint --out runs/shadow-before
python roadwatch.py runs/shadow.mkv --lift-shadows --fingerprint --out runs/shadow-final
for n in before final; do
  ffmpeg -v error -i runs/shadow-$n/review.mp4 -vf 'select=eq(n\,29)' -frames:v 1 -q:v 2 runs/shadow-$n.jpg
done
python - <<'PY'
from roadwatch import cv, lift_shadows
cap = cv.VideoCapture("runs/shadow.mkv")
cap.set(cv.CAP_PROP_POS_FRAMES, 29)
cv.imwrite("runs/shadow-input.jpg", lift_shadows(cap.read()[1])[0])
PY
python -m unittest -q
python lab/test_lab.py
```

In the [optional recall environment](recall/README.md), index the baseline under the anonymous clip ID shadow. Query it in separate processes.

```sh
db=$(mktemp -d)
python recall/gaps.py --db "$db" --clip shadow --index runs/shadow-before/events.jsonl
for n in before final; do
  python recall/gaps.py --db "$db" --clip shadow --query 'person missing 30' --compare runs/shadow-$n/events.jsonl --context
done
python -m unittest discover -s recall
```

The stored gap covers 29–30. The baseline reports an interruption. The local run reports continuous candidate ID 1 across 28–31. Both checks match decoded input through 31. Comparing the earlier blurred clip instead failed the fingerprint check, as expected. The ID check alone cannot prove that a box follows the correct person.
