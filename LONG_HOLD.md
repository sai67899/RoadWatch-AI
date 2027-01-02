# M-02 · The walker returns with a different ID

In this extension of the [frozen camera test](HELD.md), a person is walking across a parking lot. At frame 29 the tracker calls the walker person 1. We copy that frame over frames 30–34. When the picture changes at 35, a walker is visible farther up the image. A motion estimator using only the new ID would have no prior speed for that track. An engineer searching only for returning IDs would miss the interruption entirely.

### Before · first fresh frame 35

![The detector reports person 2 at 90 percent without explaining the interruption](media/long-before.jpg)

[Baseline 404f86e](https://github.com/sai67899/RoadWatch-AI/commit/404f86e49a8f7b00027a00ebaf9241e85d316f21) correctly skips all five copies. But the tracker drops an ID once its last measurement is more than four frames old. The distance from 29 to 35 is six frames. The new box starts track 2, so the old indexer, which required a reacquisition, records nothing.

### After · same frame 35

![The same person 2 box with a banner reporting five skips and one unlinked track](media/long-after.jpg)

With `--skip-exact-repeats`, RoadWatch now checks which IDs from the last measured frame are missing on resumption. The log names person 1 in `unlinked_tracks`. The banner counts missing links. Optional local Mem0 can retrieve the interval without merging identities or changing predictions.

| 36-frame CPU replay | Before | After |
|---|---:|---:|
| Five-frame interruption found by searching for person skipped 31 | 0/1 | 1/1 |
| Repeated images accepted as measurements | 0/5 | 0/5 |
| Person detections across frames | 16 | 16 |
| False person reports on empty frames 0–3 | 0/4 | 0/4 |

Decoded input fingerprints and detection rows matched at every frame. Both outputs show box [545, 256, 595, 356] at 35 with score 0.899. The images are review video frames from [Intel IoT DevKit daylight footage](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), with simulated holds and RoadWatch overlays. Ground truth covers the injected copies. There are no independent box or identity annotations.

### Reproduce from the repository root

Use the [tracker setup](README.md) with cached assets, FFV1 support and Git history including the baseline. Frame numbers start at zero.

```sh
python held_clip.py
python held_clip.py --long
git show 404f86e:roadwatch.py > runs/prev.py
git show 404f86e:recall/gaps.py > runs/prev_gaps.py
git show 404f86e:recall/store.py > runs/store.py
python runs/prev.py runs/long-held.mkv --fingerprint --skip-exact-repeats --out runs/long-before
python roadwatch.py runs/long-held.mkv --fingerprint --skip-exact-repeats --out runs/long-after
python roadwatch.py runs/held.mkv --fingerprint --skip-exact-repeats --out runs/short-after
for run in long-before long-after; do
  ffmpeg -v error -i runs/$run/review.mp4 -vf 'select=eq(n\,35)' -frames:v 1 -q:v 2 runs/$run.jpg
done
```

Switch to the [local recall environment](recall/README.md). Use a fresh temporary database for the baseline. The check script creates and removes its own database.

```sh
python runs/prev_gaps.py --db "$(mktemp -d)" --clip long --index runs/long-before/events.jsonl --query 'person skipped 31'
python recall/check_holds.py
```

The baseline returns no matches. After separate process restarts, the same query finds one result per clip. Short returns frames 30–32 with ID 1 reacquired at 33 and zero unlinked reports. Long returns 30–34 with ID 1 unlinked at 35. Importing both again adds zero records. The short clip rejects frame 34, the long clip rejects bicycle at 31, and comparing short history to long footage fails the input check at 33.

These are two edits of one real scene. A person could leave during a freeze, or the detector could miss them at resumption. A later reacquisition can still occur. No resumption means no recovery event. Still images can trigger skips and moving timestamps can defeat them. No physical outage, night, weather, onboard hardware or real-time performance was tested here.
