# CV-07 · The clock ticks, but the walker has not moved on screen

The timestamp reads 2.500 seconds. At the lower right a pedestrian is still in the exact position shown at 2.417 seconds. The green box looks like another observation. If a motion estimator takes it at face value it could infer that the person stopped. The image cannot tell us where the walker went during the hold.

### Before · frame 30, first injected repeat

![Frame 30 shows person 1 at 85 percent and an advancing clock with no warning](media/tick-before.jpg)

[Baseline f4dcdc4](https://github.com/sai67899/RoadWatch-AI/commit/f4dcdc49137cd97c35cfbdd4682c58f1bdb76e1a) already [excludes a known clock](CLOCK.md) when configured. The repeat counter reached one on frame 30. The warning needed three, so the first two repeated boxes appeared without a warning. Track 1 continued throughout, leaving no reacquisition to find in memory.

### After · same frame 30

![The same box and timestamp with an immediate notice that only the overlay changed](media/clock-hold.jpg)

With exact comparison and a known clock rectangle, RoadWatch compares the clock pixels separately. If those change and every other pixel matches, it logs `overlay_only_change` and shows a review notice. This leaves detections available and the three-repeat threshold intact. The notice clears on the first changed scene at frame 35.

### Matched evidence

Both images are actual CPU review outputs on [Intel IoT DevKit daylight footage](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [The generator](clock_hold.py) adds a simulated clock and copies frame 29 over 30–34. Those five injected frames are ground truth for the hold. No independent position labels are available.

| Same 36 decoded frames, same clock exclusion | Before | After |
|---|---:|---:|
| First visible warning, zero-based | 32 | 30 |
| Held frames with a review warning | 3/5 | 5/5 |
| Frames marked stale by the original threshold | 3 | 3 |
| Person detections across the replay | 21 | 21 |
| False person reports on empty frames 0–3 | 0 | 0 |

All 36 input fingerprints and detection rows matched. The frame 30 box was [535, 289, 582, 391] at 0.853 in both.

**Controls and limits.** The moving scene with the same clock produced zero overlay notices in 36 frames. Freezing the clock too produced zero overlay notices and three ordinary repeat warnings. A synthetic perfectly still background with a changing corner pixel triggered 5/5 notices. Treating these as proven outages would produce five false alarms. A physical still camera remains untested. Compression noise outside the rectangle can hide a freeze and real motion inside it can cause a notice. No physical outage, night, vehicle hardware or real-time tests were performed.

### Reproduce

Use the [tracker setup](README.md), Git history, cached assets and FFV1 support. Both runs use the same 112 × 32 rectangle.

```sh
python clock_hold.py
git show f4dcdc4:roadwatch.py > runs/clock_base.py
python runs/clock_base.py runs/clock-hold.mkv --fingerprint --repeat-ignore 0 0 112 32 --out runs/tick-before
for f in clock-hold clock-moving still; do
  python roadwatch.py runs/$f.mkv --fingerprint --repeat-ignore 0 0 112 32 --out runs/$f
done
for f in tick-before clock-hold; do
  ffmpeg -v error -i runs/$f/review.mp4 -vf 'select=eq(n\,30)' -frames:v 1 -q:v 2 runs/$f.jpg
done
python -m unittest -q
```

### M-03 · Search visible detections with questionable freshness

In the [local Mem0 environment](recall/README.md), run from the repository root. The anonymous clip ID `tick` refers to `runs/clock-hold.mkv`. Each process reopens the same temporary directory.

```sh
db=$(mktemp -d)
for i in 1 2; do
  python recall/gaps.py --clip tick --db "$db" --index runs/clock-hold/events.jsonl --include-overlay --query 'person overlay 30' --compare runs/clock-hold/events.jsonl --context
done
for q in 'person overlay 35' 'bicycle overlay 30' 'person missing 30'; do
  python recall/gaps.py --clip tick --db "$db" --query "$q"
done
# Expected rejection with exit code 2 at frame 30
python recall/gaps.py --clip tick --db "$db" --query 'person overlay 30' --compare runs/clock-moving/events.jsonl
```

Five records were added on first import and zero on restart. Frame 30 returned track 1 at 0.853 with freshness unverified. All three negative queries returned no matches. The moving clip failed the input comparison at 30. The fingerprint covers input through the event frame only. The memory contains no images and has no effect on tracking.
