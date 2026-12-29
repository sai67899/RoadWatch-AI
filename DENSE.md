# Two walkers swap identities

In this synthetic example, two pedestrians move left together. The right walker stays on the right. Both are detected, yet the old tracker makes them appear to trade places. A motion predictor using those IDs would see one walker move 19 pixels right and the other jump 60 pixels left. The scripted movements are 20 and 21 pixels left.

## Before · both IDs switch

![Frame 1 assigns ID 2 to walker 1 and ID 1 to walker 2](media/dense-before.svg)

Orange bars mark incorrect IDs. Each row shows one box on the same horizontal pixel scale. Rows are separated for readability. Both boxes have the same vertical span.

## After · both histories stay intact

![Frame 1 keeps walker 1 on track 1 and walker 2 on track 2](media/dense-after.svg)

Green bars match the scripted identities. Both plots use actual tracker output on identical inputs from [RoadWatch's synthetic replay](dense_replay.py). No camera or neural detector produced these boxes.

## Why it happened

The right box scored 0.92 and chose first. Its overlap (intersection over union) with the two previous boxes was almost tied, 0.681 versus 0.653. The left box scored 0.70 but had a much clearer preference, 0.667 versus 0.250. Reversing only the scores fixed the old result.

When two strong boxes each have exactly the same two possible tracks from the previous frame, both prefer one track and no other strong box competes, the tracker now gives first choice to the box that would lose more overlap. Total overlap rises from 0.931 to 1.320 here.

| Offline CPU check | Before | After |
|---|---:|---:|
| Both IDs correct with right box at x = 118 or 119 | 0/2 | 2/2 |
| Both IDs correct with scores reversed | 2/2 | 2/2 |
| Extra false box retained at score 0.30 | 0/1 | 0/1 |
| Extra false box retained at score 0.90 | 1/1 | 1/1 |
| Frames matching the saved [Intel video detection log](example/events.jsonl) | 200/200 | 200/200 |

The [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos) log checks compatibility only. It has no independent identity labels. These small cases cannot establish real-world accuracy. People actually passing each other can still swap IDs. A strong false detection survives and can disrupt assignment. No GPU, onboard timing or road tests were performed.

## Reproduce

From a checkout with history and the README dependencies installed, run offline.

```sh
baseline=$(mktemp -d)
git show 8d4ca3e5a00a7cf82b6ea8de078626517cbde0b8:roadwatch.py > "$baseline/old_dense.py"
PYTHONPATH="$baseline" python dense_replay.py
python -m unittest -q
python lab/test_lab.py
```
