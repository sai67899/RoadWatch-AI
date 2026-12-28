# A new pedestrian takes an existing track ID

In this synthetic sequence, one walker moves a few pixels left while another enters on the right. The original tracker gives the newcomer the existing ID. A motion predictor following that ID could see a 22-pixel jump right even though the original walker moved four pixels left.

## Before · the higher score gets first choice

![The model output assigns ID 2 to the original walker and ID 1 to the newcomer](media/claim-before.svg)

The current boxes span 16–56 and 42–82 pixels. Both overlap the previous box at 20–60 enough to match. The newcomer scores 0.92 with overlap 18/62. The continuing walker scores 0.70 with overlap 36/44. Processing by confidence lets the newcomer claim the track first. The proposals overlap each other by 14/66, below the detector's duplicate suppression cutoff of 0.45.

## After · the tighter claim keeps the ID

![The same boxes retain ID 1 for the original walker and assign ID 2 to the newcomer](media/claim-after.svg)

When two strong detections each have the same single eligible track from the preceding frame, the closer match goes first. Equal overlaps, older tracks and weak proposals still follow their existing matching rules.

| CPU replay | Before | After |
|---|---:|---:|
| Both identities correct across five synthetic positions | 0/5 | 5/5 |
| False box retained when the newcomer is treated as clutter | 5/5 | 5/5 |
| Saved frames with identical tracker output | 200/200 | 200/200 |

The two plots show actual tracker output for the same synthetic boxes. Expected IDs come from the fixture. Every box has a vertical range of 0–40 pixels. The five trials vary the left edge from 14 to 18. The clutter check reinterprets the same right-hand box as a false detection. It still starts or inherits a track.

If the original walker really moves right quickly and a different walker appears near the previous position, the closer match can still be wrong. The saved video log checks compatibility only. No real identity annotations, new detector inference or onboard hardware were tested.

Sources · [Synthetic replay](claim_replay.py) and [saved detection log](example/events.jsonl) from the [Intel IoT DevKit sample](https://github.com/intel-iot-devkit/sample-videos).

## Reproduce

Use the README dependencies and a Git checkout with history. Run from the repository root.

```sh
baseline=$(mktemp -d)
git show 9d69e3a95fe979cef2faf1a949b384e365dfb6db:roadwatch.py > "$baseline/old_claim.py"
PYTHONPATH="$baseline" python claim_replay.py
python -m unittest -q
python lab/test_lab.py
```
