"""Paired diagnostic replay on simulated exposure clipping."""
import cv2 as cv
from blackout_replay import plot
from roadwatch import Detector, RepeatMonitor, asset, near_black, whiteout_metrics


def replay():
    cv.setNumThreads(3)
    detector = Detector(.35)
    monitor = RepeatMonitor()
    cap = cv.VideoCapture(asset("street.mp4"))
    rows = []
    original = RepeatMonitor()
    baseline = controls = 0
    for n in range(200):
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Incomplete sample")
        prior = original.observe(frame)["stale_suspected"] or near_black(frame)
        baseline += prior
        controls += prior or whiteout_metrics(frame)["whiteout_suspected"]
        if not 28 <= n <= 35:
            continue
        injected = 30 <= n <= 33
        if injected:
            frame = cv.convertScaleAbs(frame, beta=250+n-30)
        old = monitor.observe(frame)["stale_suspected"] or near_black(frame)
        quality = whiteout_metrics(frame)
        people = sum(label == "person" for label, _, _ in detector.detect(frame))
        rows.append((n, round(100*quality["near_white_fraction"], 2), int(injected),
                     people, int(old), int(old or quality["whiteout_suspected"])))
    cap.release()
    print("Unmodified frames flagged before and after", baseline, controls, "of 200")
    return rows


if __name__ == "__main__":
    rows = replay()
    print(rows)
    plot(rows, "before", 4, "whiteout")
    plot(rows, "after", 5, "whiteout")
