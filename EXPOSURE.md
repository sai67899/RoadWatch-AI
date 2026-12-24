# Why did a brighter frame turn darker?

A person walks across the lower right of [the original scene](media/frame-29.jpg). In this replay, making the picture one gray level brighter made the detector see a much darker image. A score that crosses a detection threshold could interrupt a track and leave a downstream system with an incomplete history of the walker.

## Before · correction switches off at 45

![Before, the second bar drops to 45 in every pair](media/exposure-before.svg)

Each pair uses the same decoded frame. Only the simulated exposure changes. With `--lift-dark`, a median of 44 gets 2.27× gain while 45 gets 1×. The [recorded gains and outputs](example/exposure.json) show the drop occurs before YOLOX runs. Motion and occlusion cannot explain it within a pair.

## After · gain tapers to 1× at 100

![After, both bars reach the same median in every pair](media/exposure-after.svg)

Opt into `--normalize-dark` to scale positive medians below 100 by the smaller of 8 and 100 divided by the median. Zero stays unchanged. The original video, camera checks, default inference and older flag keep their behavior. Check `input_gain` in the frame log.

| CPU replay at score threshold 0.35 | Before | After |
|---|---:|---:|
| Absolute median jump across 12 pairs | 54–55 | 0 |
| Person reported when present | 16/16 | 16/16 |
| Person reported on empty inputs | 0/8 | 0/8 |

**No missed pedestrian was recovered here.** On frame 30 at median 45 the top person score fell from 0.7370 to 0.4196. A 0.50 score filter would discard that result. Smoother brightness can still hurt detection. Gain can amplify noise and clip highlights.

## Reproduce

Use the README environment and cache the sample and model first with the standard demo. Run from the repository root.

```sh
python exposure_replay.py
python roadwatch.py --normalize-dark --frames 36 --out runs/exposure
python -m unittest -q
python lab/test_lab.py
```

The first command regenerates both plots and JSON. A zero score means no accepted person. The second checks the option on unmodified footage.

Source · [Intel IoT DevKit sample videos](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), scaled and rounded to synthetic daytime brightness variants. [Manual presence labels](DIM.md) cover frames 0–3 and 28–35 only. These correlated views of one scene cannot measure box accuracy, duplicate detections or real night performance. Offline OpenCV CPU run only. No onboard hardware or driving validation.
