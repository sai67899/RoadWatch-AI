# The walker stays visible through a weak crop

The [previous blur replay](BLUR.md) left a one-frame hole at 2.50 seconds. The walker is visible near the lower right. A motion estimator would have to predict the person's position until a new observation arrived.

## Before · frame 30, simulated horizontal blur

![The walker in a dark shirt has no box. The header reports zero objects.](media/bridge-before.jpg)

The crop did find a candidate. Previously the crop code rejected every score below 0.35, even with `--continue-at .25`. That discarded a 0.308 observation before the tracker could check it.

## After · frame 30, same blurred pixels

![A green box with a pink person 1 label marks the walker at 31 percent.](media/bridge-after.jpg)

The right crop maps to [529, 286, 592, 391]. Its overlap with track 1 at frame 29 is 0.725 by intersection over union, above the 0.50 continuation requirement. The log marks this as `continued_low`. Frame 31 has a strong match again. The model score did not improve.

Both images are RoadWatch review outputs from [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The [generator](blur_clip.py) applies an artificial 17-pixel horizontal blur at 0–3 and 30–31. [Manual presence labels](DIM.md) come from the original footage. No independent box labels or real weather tests.

## Matched CPU results

| Check | Before | After |
|---|---:|---:|
| Frames reporting the visible walker, 28–35 | 7/8 | 8/8 |
| False person reports on empty frames 0–3 | 0/4 | 0/4 |
| Reacquisitions across 36 frames | 1 | 0 |
| Detector calls | 87 | 87 |

The previous crop rule with continuation enabled and the current strong-only reference below produced identical detection records across all 36 frames. The weak box also failed to start a track when tested alone, as intended. Weak matches can prolong a false track or follow the wrong person in a crowd. Use `--limit-weak` to prevent consecutive weak matches. No recovery is possible here without a qualifying prior track. One short CPU replay cannot establish real-time or vehicle performance.

## Reproduce and check the remembered gap

Use the README setup with cached assets and FFmpeg. Run from the repository root.

```sh
python blur_clip.py
python roadwatch.py runs/blur.mkv --mirror-person --tile-person --fingerprint --out runs/bridge-reference
python roadwatch.py runs/blur.mkv --mirror-person --tile-person --fingerprint --continue-at .25 --limit-weak --out runs/bridge-after
python roadwatch.py --frames 32 --fingerprint --out runs/no-blur
for n in reference after; do
  ffmpeg -v error -i "runs/bridge-$n/review.mp4" -vf 'select=eq(n\,30)' -frames:v 1 -q:v 3 "runs/bridge-$n.jpg"
done
python -m unittest -q
python lab/test_lab.py
```

Switch to the [local Mem0 environment](recall/README.md). The anonymous ID bridge refers to the blurred Intel clip starting at source frame zero.

```sh
db=$(mktemp -d)
python recall/gaps.py --db "$db" --clip bridge --index runs/bridge-reference/events.jsonl
python recall/gaps.py --db "$db" --clip bridge --query 'person missing 30' --compare runs/bridge-after/events.jsonl
python -m unittest discover -s recall
```

Expect matching decoded input through the return frame 31 and person track 1 at 0.308 on frame 30. Repeating the import adds zero gaps. For a negative check, the command below **should exit 2**. Frame numbers match, but the unblurred pixels differ. Older comparisons silently accepted this pairing.

```sh
python recall/gaps.py --db "$db" --clip bridge --query 'person missing 30' --compare runs/no-blur/events.jsonl
```
