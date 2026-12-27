# A pedestrian fades into the background

A walker crosses the lower right of [frame 29](media/frame-29.jpg). When the street and clothing become similar shades of gray, YOLOX stops reporting the walker for frames 29–31. A motion predictor loses three consecutive position updates even though the camera still delivers changing images.

## Before · simulated contrast loss

![Four of eight pedestrian frames have no accepted person score](media/contrast-before.svg)

The [replay](contrast_replay.py) multiplies each decoded channel by 0.12, adds 160 and rounds to eight bits. In frame 29 the brightest and darkest channel values are just 27 levels apart. The frame triggers neither the black nor white warning. A dash means no person cleared 0.35. Orange marks a mismatch with the presence label.

## After · stretch the same inputs

![All eight pedestrian frames now have a person score and all four empty frames remain clear](media/contrast-after.svg)

The optional `--stretch-contrast` applies one linear adjustment to all three channels before inference. It centers the range at 128 and caps gain at 8×. It only acts on spans of 16–64 with all values between 16 and 239. The review video retains the original scene. Check `input_gain` and `input_offset` in events.jsonl.

On frame 29 the adjusted box was [535, 290, 582, 391], within one pixel per edge of the [original detection](example/events.jsonl). That comparison checks location against another model output. Human labels cover presence only.

| Matched CPU replay | Default | Stretch |
|---|---:|---:|
| Faded frames reporting a person when present | 4/8 | 8/8 |
| Faded empty frames reporting a person | 0/4 | 0/4 |
| Unmodified frames altered by preprocessing | 0/200 | 0/200 |

## Reproduce

Use the README environment and cache the demo assets first. The replay regenerates the plots. The second command tests the option on the original video.

```sh
python contrast_replay.py
python roadwatch.py --stretch-contrast --frames 36 --out runs/contrast
python -m unittest -q
python lab/test_lab.py
```

Source · [Intel IoT DevKit sample](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), [manual labels](DIM.md) for frames 0–3 and 28–35. The plots use real model outputs under synthetic contrast loss. The 200-frame control checks preprocessing only. These adjacent frames show one crossing. Real fog varies with distance, noise may be amplified and a bright overlay can disable the adjustment. No real adverse weather or onboard hardware was tested.
