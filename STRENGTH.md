# M-04 · How did the walker keep the same ID?

At 2.50 seconds a person in a dark shirt is walking at the lower right. The [default replay](media/mirror-before.jpg) misses the walker at frame 30. The score of 0.278 falls below the 0.35 cutoff. Two settings keep ID 1 through frames 29–31. One relies on the previous box. The other [tries a mirrored image](MIRROR.md) and scores 0.461. A motion estimator could give a weak position too much weight if it treated every continuous ID as equally well supported.

## Before · real frame 30, continuation enabled

![The old pink label shows person 1 at 28 percent](media/m04-weak.jpg)

[80ad32a](https://github.com/sai67899/RoadWatch-AI/commit/80ad32a9e464807f9d67ce228fdc44f2a4033b0f) showed the score and used pink for weak matches. Its Mem0 comparison said “continuous candidate ID 1” for both runs. The comparison checked IDs but omitted the tracker's recorded reason for accepting the box.

## After · identical frame 30 and settings

![The same box explicitly labels person 1 as WEAK at 28 percent](media/m04-after.jpg)

The video and local replay comparison now label a `continued_low` event explicitly. With `--context`, a continuous ID lists the weak frames inside the gap and its two neighbors. For this clip the result is “continuous candidate ID 1 (weak continuation at 30)”. The tracker's overlap rule allowed the weak box to continue a recent track. It could not start a new ID. Recall runs after tracking.

| Matched CPU check | Before | After |
|---|---:|---:|
| Weak frames explicitly identified in comparison text | 0/1 | 1/1 |
| Mirror retry incorrectly marked weak at 30 | 0/1 | 0/1 |
| Continuation replay, walker detected on frames 28–35 | 8/8 | 8/8 |
| False person reports on empty frames 0–3 | 0/4 | 0/4 |

All 36 detection rows matched before and after. The default reference found the walker on 7/8 labeled frames. Both images come from RoadWatch review videos of the same unmodified [Intel IoT DevKit source](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), with tracking overlays. [Manual presence labels](DIM.md) do not establish exact positions or identities.

**Limits.** This improves review only. A weak box can still [follow an empty scene](WEAK_TRACKS.md). Logs without event tags cannot identify weak matches. The absence of a warning does not prove identity or accuracy. One daylight clip on CPU cannot establish performance in crowds, at night or on a vehicle.

## Reproduce

Use the [tracker setup](README.md) with cached assets and Git history. Source frame numbers start at zero. The old files run inside the ignored runs directory.

```sh
mkdir -p runs
git show 80ad32a:roadwatch.py > runs/m04_old_tracker.py
git show 80ad32a:recall/gaps.py > runs/m04_old.py
git show 80ad32a:recall/store.py > runs/store.py
python roadwatch.py --frames 36 --fingerprint --out runs/m04-base
python runs/m04_old_tracker.py --frames 36 --fingerprint --continue-at .15 --limit-weak --out runs/m04-weak
python roadwatch.py --frames 36 --fingerprint --continue-at .15 --limit-weak --out runs/m04-after
python roadwatch.py --frames 36 --fingerprint --mirror-person --out runs/m04-strong
for f in weak after; do
  ffmpeg -v error -i runs/m04-$f/review.mp4 -vf 'select=eq(n\,30)' -frames:v 1 -q:v 2 runs/m04-$f.jpg
done
python -m unittest -q
```

Use the [recall environment](recall/README.md). The local alias `walker` identifies the default source replay above. The first command pair reproduces the old summaries. The new check uses a separate temporary database.

```sh
db=$(mktemp -d)
for f in weak strong; do
  python runs/m04_old.py --db "$db" --clip walker --index runs/m04-base/events.jsonl --query 'person missing 30' --compare runs/m04-$f/events.jsonl --context
done
python recall/check_strength.py
python -m unittest discover -s recall
```

One historical gap was retrieved after restart. The second import added zero duplicates. Both candidates matched decoded input through frame 31. Queries for a bicycle at 30, a missing person at 31 and another clip returned no matches.
