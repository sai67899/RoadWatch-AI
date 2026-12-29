# A walker stops behind an obstruction

A pedestrian moves right, disappears for two frames and stops. When the view clears, a second walker is where the first would have been at constant speed. In this scripted example the tracker gives the newcomer the first person's history. A downstream motion estimate could show the stopped person continuing across the road.

## Before · motion matching alone

![Synthetic frame 4 assigns the stopped walker ID 2 and the newcomer ID 1](media/stop-before.svg)

The first box moved from x = 0 to 8 in one frame. The dashed outline shows where that motion would put it in frame 4, at x = 32. The new walker there scores 0.95 and gets processed first. The motion fallback assigns ID 1 before the 0.70 detection at x = 8 can claim it. Raising only the stopped walker's score to 0.98 reverses the mistake.

## After · protect a clear match at the last position

![The same synthetic frame now assigns ID 1 to the stopped walker and ID 2 to the newcomer](media/stop-after.svg)

With `--motion-gap --prefer-direct`, a strong detection reserves its only viable same-class track if their overlap is at least 0.60 intersection over union and no other strong detection has a viable direct match to that track. Viability starts at 0.25. A motion prediction cannot take that reserved ID. Ambiguous projections still fail the uniqueness check. Both flags are optional.

## Evidence and tradeoff

Source for both plots is the [RoadWatch synthetic replay](stop_replay.py). Rows separate horizontal box spans for readability. True IDs come from the script. Colored IDs are tracker outputs. Orange marks errors. Both runs use 20 × 40 pixel boxes, motion of eight pixels per frame before the gap and a strong score threshold of 0.35. The sweep combines one to three missed frames with offsets of −2, 0 and +2 pixels from the last observation.

| Offline CPU check | Motion alone | Prefer direct |
|---|---:|---:|
| Stopped walker retains ID at score 0.70 | 0/9 | 9/9 |
| Stopped walker retains ID at score 0.98 | 9/9 | 9/9 |
| False ID transfers to the newcomer at the projection, stopped walker scores 0.70 | 9/9 | 0/9 |
| Alternative truth below, moving walker retains ID | 9/9 | 0/9 |
| Frames matching the [saved Intel clip log](example/events.jsonl) | 200/200 | 200/200 |

**Alternative truth.** If the original walker kept moving and the 0.70 box at the last position is clutter, the same geometry favors the wrong box under the new rule. Both methods keep all nine false detections. Neither can infer identity from position alone. This is why the default stays unchanged.

The [Intel IoT DevKit](https://github.com/intel-iot-devkit/sample-videos) log checks compatibility only. The occlusion is simulated by withholding detections. No real identity labels, GPU benchmarks or vehicle tests were used.

## Reproduce

With the README dependencies installed, regenerate the plots and counts offline. The last command runs the option on the original sample with the model and video already cached.

```sh
python stop_replay.py
python -m unittest -q
python lab/test_lab.py
python roadwatch.py --motion-gap --prefer-direct --frames 36 --out runs/direct
```
