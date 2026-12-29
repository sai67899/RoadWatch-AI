"""Compare whole-frame and regional warnings on identical decoded inputs."""
import cv2 as cv
from blackout_replay import plot
from roadwatch import Detector, RepeatMonitor, asset, near_black, whiteout_metrics


def check(frame, monitor):
    metrics = whiteout_metrics(frame, regions=True)
    stale = monitor.observe(frame)["stale_suspected"]
    prior = stale or near_black(frame) or metrics["whiteout_suspected"]
    cells = metrics["white_cells"]
    return int(prior), int(prior or bool(cells)), len(cells)


def replay():
    cv.setNumThreads(3)
    model = Detector(.35)
    cap = cv.VideoCapture(asset("street.mp4"))
    original, altered = RepeatMonitor(), RepeatMonitor()
    before = after = 0
    rows = []
    clean_counts = []
    for n in range(200):
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Incomplete video")
        old, new, _ = check(frame, original)
        before += old
        after += new
        outage = 30 <= n <= 33
        if outage:
            clean_counts.append(sum(label == "person" for label, _, _ in model.detect(frame)))
            h, w = frame.shape[:2]
            frame[h//2:, w//2:] = 255
        old, new, count = check(frame, altered)
        if 28 <= n <= 35:
            people = sum(label == "person" for label, _, _ in model.detect(frame))
            rows.append((n, count, int(outage), people, old, new))
    cap.release()
    print("Original person counts on frames 30–33", clean_counts)
    print("Warnings on 200 original frames", before, after)
    return rows


if __name__ == "__main__":
    rows = replay()
    print(rows)
    plot(rows, "before", 4, "glare")
    plot(rows, "after", 5, "glare")
