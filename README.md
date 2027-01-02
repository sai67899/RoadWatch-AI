# RoadWatch | Seeing where a detector loses track

An offline computer vision portfolio project by Sai Uppala. The tracker follows road users across video frames and records when a detection disappears and returns.

[![RoadWatch tracking a pedestrian and a car in two excerpts](media/tracking.gif)](https://raw.githubusercontent.com/sai67899/RoadWatch-AI/main/RoadWatch-demo.mp4)

[Open or download the full MP4 (17 seconds)](https://raw.githubusercontent.com/sai67899/RoadWatch-AI/main/RoadWatch-demo.mp4) · [See the frame log](example/events.jsonl)

The preview combines two excerpts from the Intel IoT DevKit video credited below. The full video includes the intervening frames.

[Search past tracking gaps with Mem0](recall/README.md) using the included event log. This optional offline tool runs after tracking.

[January 4 release checklist](RELEASE.md) · [Replay and compare a pedestrian gap](BLUR.md)

## Where perception can fail
- [Why a continuous pedestrian ID can hide a weak match](STRENGTH.md). Compare two ways to keep the walker at frame 30 in the video and local Mem0 report.
- [Only the clock changes above a frozen walker](CLOCK_HOLD.md). Inspect the first repeated box at frame 30 and retrieve it separately from missing detections.
- [A walker returns with a different ID](LONG_HOLD.md). See frame 35 and compare two simulated camera freezes with local Mem0.
- [A frozen walker looks like a fresh track](HELD.md). Compare repeated observations and inspect the skipped frames in local Mem0.
- [A bright background hides a walker in shadow](SHADOW.md). Compare local and global brightness correction, then check ID continuity in Mem0.
- [A weak crop keeps the walker in view](BRIDGE.md). Check frame 30 and compare matching inputs with offline Mem0.
- [Why a weak bicycle box blocked a second look](WEAK_TILE.md). See the first frame of a real clip with tracking enabled.
- [Five frames before the first bicycle box](TILE.md). Compare overlapping crops with a full-frame mirror retry on real footage.
- [One car counted twice](VEHICLE.md). Check overlapping car and truck labels with `--resolve-vehicles`.
- [A bicycle vanishes beside a person](BICYCLE.md). See how `--mirror-bicycle` restores three missed detections at the frame edge.
- [The first frame loses a walker](COLD.md). See how weak detections blocked a second look when a clip started mid-crossing.
- [A second look finds the missing walker](MIRROR.md). Compare actual frame 30 outputs with and without `--mirror-person` at the same threshold.
- [The model sees an obstacle but the path crosses it](lab/SEGMENT.md). See what happens between sampled waypoints.
- [Two obstacles become one forecast](lab/CORNER.md). Compare opposing motion in the synthetic sensor lab.
- [A walker stops behind an obstruction](STOP.md). Compare motion predictions with the last visible position using `--motion-gap --prefer-direct`.
- [A washed-out corner hides a pedestrian](GLARE.md). Use `--white-regions` to flag local loss of visibility in the video and logs.
- [Two walkers swap identities](DENSE.md). See how comparing both possible matches keeps nearby pedestrians distinct in a synthetic replay.
- [Two old frames hide a live crossing](CYCLE.md). See why alternating images can defeat a freeze warning.
- [Brightness jitter hides a frozen crossing](JITTER.md). See why frames can change even when the street view has stopped.
- [Two blackout checks miss the same dark feed](GRID.md). See how a few bright pixels hid a lost view of a crossing.
- [A new pedestrian takes an existing track ID](CLAIM.md). Compare two detections competing for one previous box.
- [A partial blackout hides a walker](REGION.md). See why checking the whole frame can miss a blocked corner.
- [One bright pixel hides a blackout](SPECK.md). Compare warnings when a pedestrian disappears from the camera feed.
- [A small timer hides a pedestrian from the detector](OVERLAY_CONTRAST.md). Test contrast correction with bright overlays.
- [A pedestrian fades into the background](CONTRAST.md). Compare YOLOX on identical low-contrast inputs with and without contrast stretching.
- [A washed-out camera hides the pedestrian](WHITEOUT.md). Compare the first warning with the first lost view.
- [A visible bicycle inherits a hidden bicycle’s ID](BIKE.md). See how equal overlaps caused a false return.
- [A weak score starts a pedestrian track](SCORE.md). See how rounding changed the decision.
- [One pedestrian, zero or two boxes](EDGE.md). How image padding changed which detections survived.
- [A distant walker changes two other IDs](GROUP.md). Test whether unrelated pedestrians affect a local match.
- [Two walkers get three IDs](PAIR.md). See how competing matches distort motion history.
- [A bright timer hides a blackout during a crossing](TIMER.md). Compare warnings with and without a fixed overlay exclusion.
- [The pedestrian disappears when the camera goes dark](BLACKOUT.md). See why changing black levels defeat repeat checks.
- [Two weak boxes compete for one pedestrian track](COMPETITION.md). See why the higher score can point the wrong way.
- [A brighter frame turns darker at the detector](EXPOSURE.md). See how smoothing the gain affects pedestrian scores.
- [A pedestrian disappears under simulated low exposure](DIM.md). Compare YOLOX scores with and without brightness correction.
- [A moving clock hides a frozen view](CLOCK.md). Compare the same simulated outage with and without a timestamp exclusion.
- [An empty frame hides a pedestrian during a simulated camera stall](STALL.md). Check for repeated images before trusting a quiet log.

- [One pedestrian gets two IDs after a brief obstruction](MOTION.md). Test motion matching and mistaken identity.

- [A track persists after a pedestrian leaves](WEAK_TRACKS.md) in a controlled replay. Compare false alarms against missed frames.

- [A pedestrian disappears for one frame](#a-one-frame-gap-at-25-seconds) in real footage. A score cutoff hides a weak detection.
- [Obstacle cells disappear when simulated LiDAR fails](#what-if-lidar-goes-silent). Training with missing inputs recovers part of the map.

### A one-frame gap at 2.5 seconds

A system relying only on the current frame could briefly lose the pedestrian’s position. The person stays in view. The detection box disappears for one frame, then the tracker assigns the same ID again.

| Frame 29 · detected | Frame 30 · missed | Frame 31 · recovered |
| --- | --- | --- |
| ![Track 1 before the gap](media/frame-29.jpg) | ![Person visible without a box](media/frame-30.jpg) | ![Track 1 returns](media/frame-31.jpg) |

### Can a weaker detection keep the track alive?

At frame 30, YOLOX produced a candidate with score 0.2776. The default 0.35 threshold discarded it. The optional second pass accepts it for ID 1 and marks the box pink.

| Default at frame 30 | Optional continuation at frame 30 |
| --- | --- |
| ![Gap](media/frame-30.jpg) | ![Pink box for low-confidence track 1](media/continued-30.jpg) |

After setup, run the comparison from the repository root.

```sh
python roadwatch.py --frames 200 --continue-at 0.15 --out runs/continued
```

Strong detections match before weak ones. New events.jsonl logs preserve detector precision. Older examples show rounded scores. [Paired strong detections](PAIR.md) may trade priority based on overlap. A weaker candidate must overlap an unmatched same-class box from the previous frame by at least 0.50 IoU. It cannot start a track or revive an expired ID. A weak match can prolong a false track, so review the original score and the continued_low event before relying on it.

The [second-pass log](example/continued.jsonl) contains one weak match in 200 frames. Both modes created three track IDs. Only frame 30 and the subsequent event label on frame 31 changed in the detection records. This is a single-clip example, without a labeled precision or recall evaluation.

## What if LiDAR goes silent?

In this simulation, three rectangular obstacles occupy 36 grid cells. We set the LiDAR channel to zero and kept the appearance and radar inputs identical for both models. The diagrams compare each prediction with the known obstacle locations. Orange means missed, green means correctly detected and purple means an extra detection.

### Before · standard training

![Standard model misses all 36 obstacle cells in the scene](lab/example/fusion-outage.svg)

The model missed every obstacle cell. A planner relying on this mask alone would have no obstacle locations to work with. The test shows that the prediction depends heavily on the simulated LiDAR input.

### After · training with missing sensors

![Dropout model identifies 27 obstacle cells and misses nine](lab/example/dropout-outage.svg)

During training we sometimes blanked one sensor so the model could learn from the remaining inputs. On the same scene it marked 27 of 36 obstacle cells correctly and missed nine. Neither model marked extra obstacle cells here. A partial outline could still underestimate how much space an obstacle occupies.

**The trade-off** matters. Across 64 synthetic scenes and three training seeds, average obstacle overlap with LiDAR missing improved from 0.1124 to 0.8433. With all channels present it fell from 0.9694 to 0.8815. These are simulation results. They do not establish real driving performance.

[Inspect the full results](lab/example/comparison.json) or run `python lab/visualize.py` with the lab dependencies to reproduce both diagrams from the seed 7 ONNX models.

## Synthetic driving lab

[![Synthetic grid with predicted obstacles and motion](lab/example/map.png)](lab/README.md)

Orange marks obstacles, cyan dots show forecast positions, and green marks the simulated agent. The agent stays still in this example. This grid comes from a separate simulation.

[Open the lab](lab/README.md) · [Compare training with and without sensor dropout](lab/README.md#training-with-missing-sensors)

## Run on a Mac or Linux machine

Use Python 3.12. Clone this repository and run:

```sh
git clone https://github.com/sai67899/RoadWatch-AI.git
cd RoadWatch-AI
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python roadwatch.py --frames 200
open runs/demo/review.mp4
```

The last command is for macOS. First run downloads about 41 MB of public assets to cache/ and checks SHA-256 hashes. No API key or GPU required. Video processing is local and may be slower than playback. To use your own authorized footage:

```sh
python roadwatch.py "/path/to/traffic.mp4" --out runs/mine
```

Each run replaces the files in its output directory. Use a new directory to compare experiments. Input should be constant frame rate. Audio is omitted.

## What happens

1. OpenCV DNN runs pretrained [YOLOX from OpenCV Zoo](https://github.com/opencv/opencv_zoo/tree/main/models/object_detection_yolox) at 640 × 640. The program decodes the outputs, filters by objectness × class score, clips boxes to visible pixels and removes overlapping duplicates within each class. Labels cover people, bicycles, cars, motorcycles, buses and trucks.
2. A simple tracker assigns each detection to the best available same-class box with intersection over union of at least 0.25. When an isolated pair of strong detections competes, the tighter single match can go first. When both boxes favor the same one of two fresh tracks and both can match either, the larger loss in overlap gets priority. Equal overlaps favor the most recently seen track. Tracks survive up to three missing frames. A return after a short gap is flagged for review.
3. review.mp4 shows predicted boxes, track IDs and scores. events.jsonl contains one record per frame including empty frames, source time in seconds, processing latency and pixel boxes [left, top, right, bottom]. summary.json aggregates detections and timing. Latency excludes video decoding, rendering and writing.

## Splunk investigation

Import events.jsonl as line-delimited JSON in a test index. Replace the index name below. Use a separate source per run. This query finds possible tracking interruptions:

```spl
index=roadwatch sourcetype=_json
| spath path=detections{} output=detection
| mvexpand detection
| spath input=detection
| search event=reacquired
| table source frame seconds label track gap_frames score
| sort 0 source frame
```

## Experiment

Run the same 200 frames with --threshold 0.65 --out runs/strict. Compare the number of tracks and gaps. Review each change against the source video. A stricter threshold can suppress both false positives and real objects. For an accuracy study, annotate held-out frames and measure precision and recall at a fixed overlap threshold. The sample has no ground truth supplied here.

## Limits and credits

This is a perception and monitoring prototype. It performs no distance estimation, hazard prediction, braking or steering. IDs may switch after occlusion or rapid motion. A gap can reflect a real obstruction or a tracker error. Counts across frames repeat objects. Do not use for driving decisions.

Model weights are downloaded separately. See [YOLOX](https://github.com/Megvii-BaseDetection/YOLOX) for the original research and training code. Source video: Intel IoT DevKit [person-bicycle-car-detection.mp4](https://github.com/intel-iot-devkit/sample-videos), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Demo changes include trimming, muting, detection overlays and transcoding. Keep these credits with the video.

## Reproduced finding

In the included 200-frame run, see example/events.jsonl at frames 29–31. Person track 1 scores 0.8534, disappears for one frame at 2.500 seconds, then returns at 0.8666. The tracker preserves the ID and records one reacquisition. The run produced 69 person detections and 12 car detections across frames. This illustrates a monitoring signal, not an accuracy benchmark. Splunk query provided for local testing.
