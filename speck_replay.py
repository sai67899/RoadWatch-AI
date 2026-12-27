"""Simulate a lost picture with isolated bright pixels."""
import cv2 as cv
import numpy as np
from blackout_replay import plot
from roadwatch import Detector, RepeatMonitor, asset, near_black, whiteout_metrics


def replay():
    cv.setNumThreads(3)
    detector = Detector(.35)
    cap = cv.VideoCapture(asset("street.mp4"))
    monitor = RepeatMonitor()
    rng = np.random.default_rng(17)
    rows = []
    strict = sparse = 0
    for n in range(200):
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Incomplete clip")
        strict += near_black(frame)
        sparse += near_black(frame, sparse=True)
        if not 28 <= n <= 35:
            continue
        outage = 30 <= n <= 33
        if outage:
            frame = np.full_like(frame, (0, 2, 1, 4)[n-30])
            pixels = frame.reshape(-1, 3)
            indices = rng.choice(len(pixels), (1, 4, 16, 32)[n-30], replace=False)
            pixels[indices] = 255
        other = monitor.observe(frame)["stale_suspected"] or whiteout_metrics(frame)["whiteout_suspected"]
        people = sum(label == "person" for label, _, _ in detector.detect(frame))
        count = np.count_nonzero(frame.max(axis=2) > 4)
        rows.append((n, count, int(outage), people, int(other or near_black(frame)),
                     int(other or near_black(frame, sparse=True))))
    cap.release()
    print("Blackout flags on 200 intact frames", strict, sparse)
    return rows


if __name__ == "__main__":
    rows = replay()
    print(rows)
    plot(rows, "before", 4, "speck")
    plot(rows, "after", 5, "speck")
