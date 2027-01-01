# The walker returns one frame sooner

The [saved pedestrian gap](example/events.jsonl#L30-L32) led us back to frame 30. A [mirror retry](MIRROR.md) finds the walker in the original. What if the camera also blurs for two frames? A downstream motion estimator would have to rely on older positions while observations are missing.

## Before · simulated blur, frame 31

![A blurred person in dark clothing at lower right, with no reported objects](media/blur-before.jpg)

The person is still visible. On this blurred frame, YOLOX scored the full view 0.183 and the mirror 0.155 at a diagnostic floor of 0.10. Neither passes 0.35. The original unblurred [frame log](example/events.jsonl#L32) records 0.867.

## After · same blurred frame 31

![A green box encloses the walker, reacquired as track 1 at 48 percent](media/blur-after.jpg)

With optional `--tile-person`, if no person can start or continue a track after any mirror pass, RoadWatch checks two overlapping landscape crops. The right crop scores 0.481 and maps to [531, 279, 596, 388]. The cutoff stays at 0.35. The crop enlarges the walker and changes the context. We cannot isolate which mattered. Frame 30 still fails with these settings. See the [continuation follow-up](BRIDGE.md).

## Before · real entry, frame 14

![Part of a head appears near the bottom edge, right of center. No box.](media/entry-before.jpg)

The mirror run starts the track at 15. Only the upper part of the person is visible at 14.

## After · same unblurred frame 14

![The crop pass marks the partial person with a 55 percent score at the bottom](media/entry-after.jpg)

The track starts at 14. This is a person entering a fixed camera view. It does not test someone suddenly emerging into traffic.

## Matched evidence

Source and credit for all four review images: [Intel IoT DevKit video](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). RoadWatch added overlays. The [clip generator](blur_clip.py) applies a 17 × 1 horizontal box blur only on frames 0–3 and 30–31. This is an artificial stress test selected after trying several widths. Manual presence checks use the [original labels](DIM.md) and visual inspection at 14. No independent box labels.

| Measure | Mirror | Mirror + person crops |
|---|---:|---:|
| Person reported on frames 28–35 | 6/8 | 7/8 |
| Missed frames between observations at 29 and 32 | 2 | 1 |
| False person reports on blurred empty frames 0–3 | 0/4 | 0/4 |
| Detector calls across 36 frames | 53 | 87 |

Both summaries count one reacquisition. The shorter gap only becomes clear from the frame evidence. The extra passes are costly on CPU. A second person can still be missed if one is already found. Crops can cut a person or generate false boxes. One camera and four negative controls cannot establish general accuracy, real weather performance or onboard timing.

## Reproduce from the repository root

Use the README dependencies, FFmpeg with FFV1 and cached demo assets. The two replays share the same lossless input.

```sh
python blur_clip.py
python roadwatch.py runs/blur.mkv --mirror-person --out runs/blur-before
python roadwatch.py runs/blur.mkv --mirror-person --tile-person --out runs/blur-after
for stage in before after; do
  for n in 14 31; do
    ffmpeg -v error -i "runs/blur-$stage/review.mp4" -vf "select=eq(n\\,$n)" -frames:v 1 -q:v 3 "runs/$stage-$n.jpg"
  done
done
python -m unittest -q
python lab/test_lab.py
```

Switch to the [optional recall environment](recall/README.md). Both logs start at source frame zero. Compare the historical missing interval against the new run.

```sh
db=$(mktemp -d)
python recall/gaps.py --db "$db" --index runs/blur-before/events.jsonl --clip blur
python recall/gaps.py --db "$db" --clip blur --query 'person missing 30' --compare runs/blur-after/events.jsonl
python recall/gaps.py --db "$db" --query 'bicycle missing 30'
python -m unittest discover -s recall
```

Expect a gap at 30–31, then candidate evidence of absence at 30 and track 1 at 0.481 on 31. The bicycle query should return no matches. A same-class detection alone cannot verify identity.
