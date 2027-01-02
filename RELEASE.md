# Offline portfolio release · January 4, 2027 (Arizona)

Work in progress as of January 2, 2027. No vehicle deployment or real-time validation.

## Scenario audit

| Priority | Evidence available | Open work |
|---|---|---|
| Sudden pedestrian entry | [Real partial entry at frame 14](BLUR.md), first report 15 → 14 | No sudden road crossing from behind a vehicle |
| Occlusion and tracking | [Real bicycle edge](TILE.md), [simulated stop](STOP.md), [blurred pedestrian](BLUR.md) | [Frame 30 recovered with weak continuation](BRIDGE.md) on simulated blur. No crowded street benchmark |
| Night and weather | [Simulated shadow](SHADOW.md), [artificial dimming](DIM.md), [glare](GLARE.md), simulated blur | Real night, rain, fog and snow untested |
| Emergency vehicles | Generic car and truck labels only | No emergency classification or response tests |
| Construction and lane ambiguity | [Synthetic obstacle lab](lab/SEGMENT.md) | No lane detector, work-zone or temporary marking evaluation |
| Sensor outages | [Simulated LiDAR loss](README.md#what-if-lidar-goes-silent), [empty freeze](STALL.md), [held pedestrian](HELD.md) | Physical sensor failures untested |

## Verification

- [x] Dec 31 · Reviewed code, open issues, previous changes and documented cases. Decoded all 200 [demo](RoadWatch-demo.mp4) frames with FFmpeg (16.67 s).
- [x] Dec 31 · [Matched replay](BLUR.md) and local Mem0 comparison. Passed 91 tracker, 12 lab and 7 recall tests, including restart, duplicate import, wrong label and wrong frame. CPU only.
- [x] Dec 31 · [Crop continuation and Mem0 input check](BRIDGE.md). 93 tracker, 12 lab and 9 recall tests passed. Matching replay accepted, unblurred replay rejected. Legacy logs lack input verification.
- [x] Jan 1 · [Mixed exposure and partial entry](SHADOW.md). First report 17 → 15. Frame 14 still missed. Passed 96 tracker, 12 lab and 11 recall tests. Demo decoded without errors.
- [x] Jan 1 · Compared shadow and blur separately with Mem0 context. Cross-clip mismatch rejected, duplicate import added zero records.
- [x] Jan 1 · [Held pedestrian](HELD.md). Three repeated observations skipped, zero skips on 36 original frames. Mem0 recovered the skipped interval after restart and rejected mismatched footage. Passed 98 tracker, 12 lab and 14 recall tests. Demo decoded.
- [x] Jan 2 · Checked early on Jan 1. [Two simulated holds](LONG_HOLD.md) retrieved after restart, zero duplicate inserts, wrong frame, class and replay rejected. Passed 100 tracker, 12 lab and 16 recall tests. Demo decoded. Independent camera scenes remain open.
- [x] Jan 1 · [Clock hold and Mem0 review](CLOCK_HOLD.md). First warning 32 → 30. Moving control 0/36 notices. Synthetic static background with changing corner 5/5 notices. Physical still camera remains open.
- [x] Jan 2 · [Weak pedestrian evidence](STRENGTH.md). Clean Python 3.12 environments with cached assets. 104 tracker, 12 CPU lab and 20 recall tests passed. One gap retrieved after restart, no duplicate inserts or false class, frame or clip matches. Demo decoded all 200 frames.
- [ ] Jan 3 · Rebuild clean environments, rerun documented commands and suites, review all links and media.
- [ ] Jan 4 · Verify from 8 AM, target tested main revision by 6 PM, recheck at 10 PM. Report outstanding limits.
