"""Hold the first two decoded frames in a simulated camera loop."""
import cv2 as cv
from jitter_replay import plot
from roadwatch import Detector, RepeatMonitor, asset


def replay():
    cv.setNumThreads(3)
    model = Detector(.35)
    cap = cv.VideoCapture(asset("street.mp4"))
    exact, cycle = RepeatMonitor(), RepeatMonitor(cycle=True)
    control_exact, control_cycle = RepeatMonitor(), RepeatMonitor(cycle=True)
    held, rows = [], []
    for n in range(200):
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Incomplete video")
        if n < 2:
            held.append(frame.copy())
        control_exact.observe(frame)
        control_cycle.observe(frame)
        frozen = n < 36
        feed = held[n%2] if frozen else frame
        before = exact.observe(feed)["stale_suspected"]
        after = cycle.observe(feed)["stale_suspected"]
        if 28 <= n <= 37:
            person = any(label == "person" for label, _, _ in model.detect(feed))
            rows.append((n, frozen, person, before, after))
    cap.release()
    print("Peak source pair difference", cv.norm(*held, cv.NORM_INF))
    print("Intact warnings", control_exact.flagged, control_cycle.flagged)
    print("Replay warnings", exact.flagged, cycle.flagged)
    return rows


if __name__ == "__main__":
    rows = replay()
    print(rows)
    for name, column in (("before", 3), ("after", 4)):
        plot(rows, name, column, prefix="cycle", scenario="Simulated two-frame camera loop")
