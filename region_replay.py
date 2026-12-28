"""Matched partial camera blackout replay with real detector outputs."""
import cv2 as cv
from blackout_replay import plot
from roadwatch import Detector, RepeatMonitor, asset, dark_regions, near_black, whiteout_metrics


def replay():
    cv.setNumThreads(3)
    model = Detector(.35)
    cap = cv.VideoCapture(asset("street.mp4"))
    original, altered = RepeatMonitor(), RepeatMonitor()
    before = after = 0
    rows = []
    for n in range(200):
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Incomplete video")
        old = original.observe(frame)["stale_suspected"] or near_black(frame) or whiteout_metrics(frame)["whiteout_suspected"]
        before += old
        after += old or bool(dark_regions(frame))
        if not 28 <= n <= 35:
            continue
        outage = 30 <= n <= 33
        if outage:
            h, w = frame.shape[:2]
            frame[h//2:, w//2:] = 0
        prior = altered.observe(frame)["stale_suspected"] or near_black(frame) or whiteout_metrics(frame)["whiteout_suspected"]
        cells = dark_regions(frame)
        people = sum(label == "person" for label, _, _ in model.detect(frame))
        rows.append((n, len(cells), int(outage), people, int(prior), int(prior or bool(cells))))
    cap.release()
    print("Warnings on 200 original frames", before, after)
    return rows


if __name__ == "__main__":
    rows = replay()
    print(rows)
    plot(rows, "before", 4, "region")
    plot(rows, "after", 5, "region")
