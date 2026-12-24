# The clock moves while the street stands still

A pedestrian enters the [original view at frame 29](media/frame-29.jpg). In this replay the camera image stays on an earlier empty scene while a timestamp keeps advancing. The person is absent from the frozen pixels. A downstream reviewer could mistake an empty detection log for a clear road.

The [CPU replay](overlay_replay.py) uses [Intel IoT DevKit footage](https://github.com/intel-iot-devkit/sample-videos) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We held frame 0 through frame 36 and added a simulated 12 fps clock in the upper left after decoding. Orange shows the known injection interval and teal shows actual monitor warnings. Both plots show frames 0–39 of the same 647-frame run.

## Before · full image

![Clock changes hide every injected repeat](media/clock-before.svg)

Every timestamp change resets the exact pixel comparison. The default monitor flags zero of 36 held frames.

## After · exclude the clock from comparison

![Warnings begin on frame 3 and end after frame 36](media/clock-after.svg)

Ignoring only the 112 × 32 clock region reveals the unchanged scene. The third consecutive repeat triggers a warning. The monitor flags 34 of 36 held frames and clears at frame 37. On a separate control with the same clock and no injected hold, it flags zero of 647 frames.

The option affects only the repeat monitor. It cannot recover the missing pedestrian. This experiment measures warning behavior on decoded pixels, without rerunning detection or testing camera hardware. Compression noise outside the rectangle can still conceal a freeze. A static scene or motion confined to the excluded region can trigger a false warning.

## Reproduce

From the project root with base dependencies installed, run `python overlay_replay.py` to download the sample if needed, print warning indices and regenerate the plots. Run `python -m unittest -q` for boundary, reset and input preservation checks.

For a video with a known overlay, use `python roadwatch.py clip.mp4 --repeat-ignore 0 0 112 32`. Set the four values to the overlay's left edge, top edge, width and height in decoded pixels. The summary records the rectangle in repeat_ignore. Leave the option unset for full-frame checks.
