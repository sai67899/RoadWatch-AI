# When a dark image hides a pedestrian

In the [original frame 29](media/frame-29.jpg) a person crosses the lower right of the picture. In a dimmed copy, the detector returned no pedestrian box. A tracker cannot start a new track without that observation. An empty list alone is weak evidence of a clear path.

## Before · dimmed input

![YOLOX missed the pedestrian in all eight positive frames](media/dim-before.svg)

We visually checked the original [Intel IoT DevKit clip](https://github.com/intel-iot-devkit/sample-videos) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Frames 0–3 are empty and frames 28–35 show one person. The [CPU replay](dim_replay.py) multiplies decoded channel values by 0.06 and rounds to 8-bit pixels. These are synthetic exposure changes to daytime footage. The labels describe presence only.

## After · bounded brightness adjustment

![Eight accepted person scores after correction and none on the empty controls](media/dim-after.svg)

The two runs use identical dimmed frames, YOLOX weights and a 0.35 score threshold. Only inference brightness changes. Frame 29 now scores 0.8254. This points to sensitivity to input intensity in this sample. The experiment does not isolate a particular network layer.

| Frame-level result | Dimmed | Dimmed with gain |
| --- | ---: | ---: |
| Visible person detected | 0/8 | 8/8 |
| Empty frames with a false person detection | 0/4 | 0/4 |

The option scales channels toward median gray 100 when the input median is between 1 and 44, with a maximum gain of 8. Black and brighter frames pass through unchanged. The review video and repeat monitor retain the original input brightness. The event log records input_gain.

## Reproduce

After installing the base requirements, run `python dim_replay.py` from the repository root to regenerate both plots and print accepted person boxes in before/after order. First use downloads the public clip and weights. Run `python -m unittest -q` for regression checks. To try an existing dim recording, use `python roadwatch.py clip.mp4 --lift-dark --out runs/dim`.

These adjacent frames cover one person and one camera. The controls are too few to estimate a false alarm rate. Gain can amplify noise, clip headlights and fluctuate across the threshold. It cannot reconstruct erased detail. The option stays off by default. Real night footage and onboard hardware remain untested.
