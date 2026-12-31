# A bicycle vanishes beside a person

Near the top of the picture a person and a white bicycle are partly visible. The person stays tracked, but the bicycle disappears from the log for one frame. A downstream system relying on the person box alone could underestimate the space occupied by the pair.

## Before · the bicycle track breaks

![Source frame 557. A green box marks the person but the bicycle wheels have no bicycle box.](media/bicycle-before.jpg)

The bicycle candidate scored about 0.19 in a diagnostic run with a 0.15 floor. The usual 0.35 cutoff excludes it. A person detection cannot continue a bicycle track.

## After · bicycle 2 keeps its ID

![Same frame with a yellow bicycle box near the upper edge, labeled bicycle 2 at 56 percent.](media/bicycle-after.jpg)

With `--mirror-bicycle`, RoadWatch retries a horizontally flipped view when no bicycle proposal can start or continue a track. The same YOLOX model scored the bicycle 0.556. Mapping the box back to the original image gave [530, 13, 576, 67]. The cutoff stayed at 0.35. This comparison shows sensitivity to orientation on this frame. It cannot explain which network features changed.

The review overlays overlap at the top edge. Both logs also label the same vehicle on the left as a car and a truck. The bicycle retry alone leaves that duplicate unresolved. See the [separate vehicle check](VEHICLE.md). The object count in the header includes both labels.

## Evidence from real footage

Source · [Intel IoT DevKit sample](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Both images are RoadWatch review outputs with annotations. Frame 3 of the excerpt starting at 554 is source frame 557. I visually checked bicycle presence, including partially visible wheels and frames. There are no independent box or rider labels.

| Source frames, inclusive | Bicycle visible | Default reports | With retry |
|---|---:|---:|---:|
| 306–313, entering | 8 | 2 | 3 |
| 344–351, leaving | 8 | 7 | 8 |
| 554–561, near vehicle | 8 | 7 | 8 |
| 28–35, pedestrian only | 0 | 0 | 0 |

The counts measure frames with a bicycle box. The retry recovered frames 311, 351 and 557. It still missed 306–310. The eight negative controls showed no false bicycle reports. All non-bicycle boxes and scores were unchanged. These selected excerpts from one camera cannot establish general accuracy or whether someone is riding or walking a bicycle.

The CPU replay used 48 detector calls for 32 frames, up from 32. Combine with `--mirror-person` to share one extra pass when both classes need it. The event log lists `mirror_classes` and the summary counts `mirror_retries` and `mirror_bicycle_frames`. A usable bicycle box skips the retry even if another bicycle is missed. Vehicle hardware and real-time latency remain untested.

## Reproduce

Cache the demo clip and weights using the README. Run from the repository root with FFmpeg and the base dependencies installed.

```sh
tmp=$(mktemp -d)
for n in 306 344 554 28; do
  ffmpeg -loglevel error -i cache/street.mp4 -vf "select='between(n,$n,$((n+7)))'" -an -fps_mode passthrough -c:v ffv1 "$tmp/b$n.mkv"
  python roadwatch.py "$tmp/b$n.mkv" --out "runs/b$n-before"
  python roadwatch.py "$tmp/b$n.mkv" --mirror-bicycle --out "runs/b$n-after"
done
for stage in before after; do
  ffmpeg -i "runs/b554-$stage/review.mp4" -vf 'select=eq(n\,3)' -frames:v 1 -q:v 3 "$tmp/$stage.jpg"
done
python -m unittest -q
python lab/test_lab.py
```
