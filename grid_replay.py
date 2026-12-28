"""Evaluate near-black footage with sparse bright artifacts in every tile."""
import cv2 as cv
import numpy as np
from blackout_replay import plot
from roadwatch import Detector, RepeatMonitor, asset, dark_regions, near_black, whiteout_metrics


def replay(baseline):
    cv.setNumThreads(3)
    detector = Detector(.35)
    cap = cv.VideoCapture(asset("street.mp4"))
    control, simulated = RepeatMonitor(), RepeatMonitor()
    rows = []
    before = after = 0
    for n in range(200):
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Incomplete clip")
        shared = (control.observe(frame)["stale_suspected"]
                  or near_black(frame, sparse=True)
                  or whiteout_metrics(frame)["whiteout_suspected"])
        before += shared or bool(baseline(frame))
        after += shared or bool(dark_regions(frame))
        if not 28 <= n <= 35:
            continue
        injected = 30 <= n <= 33
        if injected:
            frame = np.zeros_like(frame)
            h, w = frame.shape[:2]
            for y in range(4):
                for x in range(4):
                    frame[y*h//4+10+n-30, x*w//4+10:x*w//4+14] = 255
        shared = (simulated.observe(frame)["stale_suspected"]
                  or near_black(frame, sparse=True)
                  or whiteout_metrics(frame)["whiteout_suspected"])
        people = sum(label == "person" for label, _, _ in detector.detect(frame))
        bright = int(np.count_nonzero(frame.max(axis=2) > 4))
        rows.append((n, bright, int(injected), people,
                     int(shared or bool(baseline(frame))),
                     int(shared or bool(dark_regions(frame)))))
    cap.release()
    print("Warnings on intact footage", before, after, "of 200")
    return rows


if __name__ == "__main__":
    from old_grid import dark_regions as baseline
    rows = replay(baseline)
    print(rows)
    plot(rows, "before", 4, "grid")
    plot(rows, "after", 5, "grid")
