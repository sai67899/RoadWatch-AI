# A second look finds the missing walker

A person in a dark top is walking across the lower right of the parking lot. In frame 30 the person is still there, but the camera detector reports zero objects. A downstream counter would briefly lose the walker, and the tracker reports a return on frame 31.

## Before · original view

![At 2.50 seconds the walker is visible without a detection box](media/mirror-before.jpg)

The original YOLOX candidate scored 0.2776, below the 0.35 cutoff. Running the same frame at a diagnostic floor of 0.15 confirmed the candidate was present. Neither comparison run lowers the cutoff.

## After · retry with a horizontal flip

![The same frame now has a green box around the walker, track 1, score 46 percent](media/mirror-after.jpg)

With `--mirror-person`, if the first pass produces no person proposal that can start or continue a track, the detector sees a horizontally flipped copy. Only person boxes from that retry are added. The score rose to 0.4615. In the 768-pixel-wide image, the flipped box spanned x = 185–232. Subtracting the endpoints in reverse order from 768 maps it back to 536–583. The tracker kept ID 1. This shows sensitivity to orientation on this frame. It does not isolate an internal network cause.

Both images are extracted from RoadWatch review videos of the same real [Intel IoT DevKit sample](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). RoadWatch added the header and detection overlay. Only the retry input was mirrored. The [manual labels](DIM.md) cover presence, with no independent box annotations.

| Matched CPU replay | Original | Retry enabled |
|---|---:|---:|
| Person detected on labeled frames 28–35 | 7/8 | 8/8 |
| False person detections on empty frames 0–3 | 0/4 | 0/4 |
| Reacquisitions across frames 0–35 | 1 | 0 |
| Detector calls across frames 0–35 | 36 | 52 |

This is one walker and four empty controls. A second pass can introduce false positives and almost double inference work on empty footage. It skips frames with a strong person proposal or a [usable weak continuation](COLD.md), so it cannot recover another missed person in a crowd. No GPU, vehicle hardware or real-time performance was tested.

## Reproduce

Install the README dependencies and cache the model and clip using the demo. Run these commands from the repository root. FFmpeg is only needed to extract the images.

```sh
python roadwatch.py --frames 36 --out runs/plain36
python roadwatch.py --mirror-person --frames 36 --out runs/mirror36
for run in plain36 mirror36; do
  ffmpeg -i runs/$run/review.mp4 -vf 'select=eq(n\,30)' -frames:v 1 -q:v 3 runs/$run/frame30.jpg
done
python -m unittest -q
python lab/test_lab.py
```

Check `mirror_retry` in events.jsonl and `mirror_retries` and `mirror_person_frames` in summary.json. The latter counts retried frames with a person retained by the tracker.
