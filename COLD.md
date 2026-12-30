# Starting a clip mid-crossing hides the walker

A person in a dark top is walking across the lower right of a parking lot. Starting the video at that moment used to delay the first track by one frame. A downstream counter would see an empty scene even though the person was already visible.

## Before · the weak box blocks a retry

![Frame 0 of the excerpt shows the walker but the review header says zero objects](media/cold-before.jpg)

Both runs enable `--continue-at .15 --mirror-person`. The original YOLOX score of 0.2776 clears the continuation floor but falls below the 0.35 threshold for starting a track. The old retry check saw a person proposal and skipped the second pass. With no prior track, the tracker then discarded that proposal.

## After · check whether the tracker can use the box

![On the same frame the green box marks the person as track 1 with a 46 percent score](media/cold-after.jpg)

The retry now checks for a strong person detection or a weak box that can actually continue an eligible person track. Otherwise it tries the [mirrored view](MIRROR.md). Its 0.4615 score starts track 1. A weak box alone still cannot create an ID.

Both images are review video frames from the same losslessly cut [Intel IoT DevKit recording](https://github.com/intel-iot-devkit/sample-videos/blob/master/person-bicycle-car-detection.mp4) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). The header counts from zero in the excerpt. Original frame 30 is at 2.50 seconds. The only changes to the displayed view are RoadWatch annotations and video encoding. [Manual presence labels](DIM.md) cover one walker on original frames 30–35 and no people on 0–3.

| Offline CPU check | Previous | Updated |
|---|---:|---:|
| Frames reporting the walker in the six-frame excerpt | 5/6 | 6/6 |
| Mirrored retries in the excerpt | 0 | 1 |
| Empty frames reporting a person | 0/4 | 0/4 |

As a control, processing the original recording from frame 0 gives frame 30 an existing ID. The updated log reports `continued_low` with score 0.2776 and `mirror_retry=false`. This isolates the effect of track history. The four empty frames are too few to estimate a false alarm rate. A retry costs another inference and can add false detections. A usable person box can still mask another missed walker. GPU and vehicle hardware were not tested.

## Reproduce

Use a checkout with history, the README dependencies, FFmpeg and cached demo assets. Run from the repository root.

```sh
tmp=$(mktemp -d)
git show 6df17106b1c336c6eb2443b211b678f3f526fcd9:roadwatch.py > "$tmp/before.py"
ffmpeg -loglevel error -i cache/street.mp4 -vf "select='between(n,30,35)'" -fps_mode passthrough -c:v ffv1 "$tmp/cold.mkv"
ffmpeg -loglevel error -i cache/street.mp4 -frames:v 4 -c:v ffv1 "$tmp/empty.mkv"
for clip in cold empty; do
  python "$tmp/before.py" "$tmp/$clip.mkv" --mirror-person --continue-at .15 --out "runs/$clip-before"
  python roadwatch.py "$tmp/$clip.mkv" --mirror-person --continue-at .15 --out "runs/$clip-after"
done
python roadwatch.py --frames 36 --mirror-person --continue-at .15 --out runs/warm-after
for stage in before after; do
  ffmpeg -i "runs/cold-$stage/review.mp4" -frames:v 1 -q:v 3 "$tmp/$stage.jpg"
done
python -m unittest -q
python lab/test_lab.py
```
