# A frozen walker looks like a fresh track

Look at the walker in the lower right. The camera image is stuck on frame 29 while the clock advances. A downstream motion estimator could mistake three identical positions for evidence that the person stopped walking. The last known position is all the repeated image can show.

## Before · simulated stall, frame 31

![The frozen image still shows a green person 1 box at 85 percent and an object count of one](media/held-before.jpg)

The [existing monitor](STALL.md) warns on the third repeat. Frame 31 is only the second. Even when the warning appears on 32, the tracker still accepts the same box [535, 289, 582, 391] and score 0.853 as on 29. The original [daylight log](example/events.jsonl#L30-L34) shows the detected position changing by 31.

## After · same simulated frame 31

![The same walker remains visible with no fresh box and a red no-new-observation banner](media/held-after.jpg)

With `--skip-exact-repeats`, the first identical decoded image starts a gap. RoadWatch skips the detector and all retries, advances the tracker with no measurements and logs `observation_skipped`. The walker remains in the stale picture. A zero object count here means no new observation. On frame 33 the video changes and track 1 returns at [543, 266, 591, 358] with a three-frame gap.

## Evidence and controls

Both review images are annotated outputs based on [Intel IoT DevKit video](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [lossless test clip](held_clip.py) replaces frames 30–32 with copies of 29. Those three injected repeats are the ground truth. The [original presence checks](DIM.md) cover the walker and empty controls. No independent box labels are available.

| CPU replay measure | Default | Skip exact repeats |
|---|---:|---:|
| Repeated boxes accepted as new measurements | 3/3 | 0/3 |
| Detector calls on the 36-frame test | 36 | 33 |
| Logged reacquisitions after the hold | 0 | 1 |
| False person reports on empty frames 0–3 | 0/4 | 0/4 |

On the original 36 frames the new option skipped zero observations. This short test cannot distinguish a true failure from legitimate identical frames, including those introduced by frame-rate conversion. Compression noise or a moving timestamp can defeat the check. Approximate matching and ignored regions are incompatible with this option. Longer gaps can expire an ID. No camera hardware or real-time vehicle tests were performed.

## Reproduce

Use the README setup and FFmpeg with FFV1. Source numbers start at zero.

```sh
python held_clip.py
python roadwatch.py runs/held.mkv --fingerprint --out runs/held-before
python roadwatch.py runs/held.mkv --fingerprint --skip-exact-repeats --out runs/held-after
python roadwatch.py --frames 36 --fingerprint --skip-exact-repeats --out runs/held-control
for stage in before after; do
  ffmpeg -v error -i runs/held-$stage/review.mp4 -vf 'select=eq(n\,31)' -frames:v 1 -q:v 3 runs/held-$stage.jpg
done
python -m unittest -q
python lab/test_lab.py
```

## Does Mem0 mistake a repeated ID for fresh evidence?

Switch to the [optional local environment](recall/README.md). Index the updated log because the old tracker recorded no gap. The anonymous ID held refers to the simulated clip above.

```sh
db=$(mktemp -d)
python recall/gaps.py --db "$db" --index runs/held-after/events.jsonl --clip held
for stage in before after; do
  python recall/gaps.py --db "$db" --clip held --query 'person skipped 31' --compare runs/held-$stage/events.jsonl --context
done
python -m unittest discover -s recall
```

The stored gap spans 30–32 and the input fingerprints match through 33. Previously the comparison checked IDs alone. Now it flags the old repeated boxes and identifies the new skipped observations separately. Neither run supplies fresh evidence across that interval. Reimporting adds zero summaries. Substituting the unmodified control for the candidate correctly fails the fingerprint check.
