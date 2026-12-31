# One car counted twice

One silver car moves across the left side of the picture. A person with a bicycle is near the top. RoadWatch records the same car as two separate vehicles. A downstream counter could overstate traffic, and a motion predictor could follow a second track for an object that isn't there.

## Before · two labels share one outline

![The header counts three objects. The truck label covers the car label on the same silver vehicle.](media/vehicle-before.jpg)

Frame 11 of the excerpt is source frame 557. The header counts a person, a car and a truck. The truck label is drawn last, hiding the car label. The log shows why one outline is misleading.

| YOLOX label | Score | Box in source pixels (left, top, right, bottom) |
|---|---:|---|
| Car | 0.540 | 152, 113, 272, 295 |
| Truck | 0.401 | 151, 117, 275, 294 |

The two boxes share 94.2% of their combined area. Both exceed the 0.35 score cutoff. The detector normally removes duplicates within each class, so these two never compete.

## After · one vehicle track

![Same source frame with car track 1 retained and two objects reported in total](media/vehicle-after.jpg)

With `--resolve-vehicles`, a car and truck box must overlap by at least 90% intersection over union and have no other qualifying partner. At least one score must reach the track creation threshold. The higher score normally wins. When both qualify and differ by at most 0.05, a recent track can break the tie. Support requires a strong observation within two frames of the same class with at least 60% overlap. If both have support, both survive.

On frames 561 and 562 the truck narrowly outscored the car. Recent car observations kept the original ID. The log records the dropped label, score, coordinates, retained label and overlap in `suppressed_vehicles`. The summary totals `suppressed_vehicle_boxes`.

## Matched CPU replay

Both images are annotated RoadWatch outputs from real [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Visual review shows one car in each of frames 546–577. These are manual counts without independent box annotations.

| Vehicle count per frame | Default | With check |
|---|---:|---:|
| Two vehicles reported | 4/32 | 0/32 |
| One vehicle reported | 27/32 | 31/32 |
| Vehicle missed | 1/32 | 1/32 |

The duplicate frames were 557, 559, 561 and 562. Frame 560 still had no accepted vehicle. All 36 person and 27 bicycle records matched across runs. Neither run enables the [separate bicycle retry](BICYCLE.md), so the bicycle remains missed in the pictured frame.

**False suppression check.** Two real vehicles in heavy occlusion can look like one. In the synthetic control below, two distinct 100-pixel squares start without track history. Offsets of 1–5 pixels incorrectly collapse to one box. Offsets of 6–10 preserve both. The option stays off by default. This one clip cannot establish performance in traffic or on vehicle hardware.

## Reproduce

Cache the demo video and model using the README instructions. With FFmpeg and the base dependencies installed, run from the repository root.

```sh
tmp=$(mktemp -d)
ffmpeg -i cache/street.mp4 -vf "select='between(n,546,577)'" -an -fps_mode passthrough -c:v ffv1 "$tmp/vehicles.mkv"
python roadwatch.py "$tmp/vehicles.mkv" --out runs/vehicle-before
python roadwatch.py "$tmp/vehicles.mkv" --resolve-vehicles --out runs/vehicle-after
for stage in before after; do
  ffmpeg -i "runs/vehicle-$stage/review.mp4" -vf 'select=eq(n\,11)' -frames:v 1 -q:v 3 "$tmp/$stage.jpg"
done
python - <<'PY'
from roadwatch import Tracker
for x in range(1, 11):
    boxes = [("car", .7, [0,0,100,100]), ("truck", .6, [x,0,100+x,100])]
    print(x, len(Tracker().resolve_vehicle_pairs(0, boxes, .35)[0]))
PY
python -m unittest -q
python lab/test_lab.py
```
