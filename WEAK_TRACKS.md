# When the person leaves but the track stays

In this synthetic test, a pedestrian leaves after frame 1. For five frames the scene is empty, yet a detector keeps reporting a weak person candidate at the same spot. A downstream system counting active tracks could report someone still standing there. The test isolates tracking logic using scripted boxes and scores. No camera, vehicle or driving decisions were simulated.

## Before · repeated confirmations

![Default tracker reports an ID on all five empty frames](media/weak-before.svg)

The default second pass checks class, overlap and whether the track was visible one frame ago. Each weak match qualifies the next one. Identical boxes have perfect overlap even when their scores fall below 0.35.

## After · require fresh evidence

![Limited tracker reports an ID on only the first empty frame](media/weak-after.svg)

With the optional limit, a weak match can bridge one frame. Another weak match needs a strong observation first. The first false report remains. After the gap the returning person receives a new ID because the old track has expired.

| Same eight candidate boxes, different ground truth | Default | Limited |
| --- | ---: | ---: |
| Person leaves for five frames, false reports | 5/5 | 1/5 |
| Person stays for all eight frames, misses | 0/8 | 4/8 |

The second scenario shows why this option stays off by default. The scores alone cannot distinguish an empty scene from a continuously visible person in poor contrast. The two scenarios are constructed stress tests, not estimates of real-world error rates.

## Reproduce

From the repository root with the base requirements installed, run these CPU checks.

```sh
python weak_replay.py
python -m unittest -q
```

The [replay script](weak_replay.py) generates both plots from actual tracker responses to scripted candidates. It also checks the limited tracker against all 200 frames of [accepted detections](example/continued.jsonl) from the Intel IoT DevKit clip credited in the [README](README.md). All detection records matched, including the isolated weak match at frame 30. This replay excludes rejected candidates and does not rerun YOLOX or measure real-world false positives.

To try the option with the sample video and model downloads enabled, run
```sh
python roadwatch.py --frames 200 --continue-at 0.15 --limit-weak --out runs/limited
```
