"""Offline black-level substitution on the Intel pedestrian sequence."""
from pathlib import Path
import cv2 as cv
import numpy as np
from roadwatch import Detector, RepeatMonitor, asset, near_black


def replay():
    cv.setNumThreads(3)
    detector = Detector(.35)
    monitor = RepeatMonitor()
    cap = cv.VideoCapture(asset("street.mp4"))
    rows = []
    for n in range(36):
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Incomplete clip")
        if n < 28:
            continue
        outage = 30 <= n <= 33
        if outage:
            frame = np.full_like(frame, (0, 2, 1, 4)[n-30])
        stale = monitor.observe(frame)["stale_suspected"]
        people = sum(label == "person" for label, _, _ in detector.detect(frame))
        rows.append((n, int(frame.max()), int(outage), people,
                     int(stale), int(stale or near_black(frame))))
    cap.release()
    return rows


def plot(rows, mode, column):
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="300">',
             '<rect width="760" height="300" fill="#102334"/>',
             '<g font-family="sans-serif" font-size="17" fill="white">',
             f'<text x="22" y="35">{mode.upper()} · Intel sample with simulated blackout · 1 = yes, 0 = no</text>']
    for i, (title, index) in enumerate(zip(
            ["Frame", "Peak channel value", "Injected outage", "YOLOX person count", "Review warning"],
            [0, 1, 2, 3, column])):
        y = 81 + 44*i
        lines.append(f'<text x="22" y="{y}">{title}</text>')
        for j, row in enumerate(rows):
            color = "#ffb471" if row[2] else "#84e7d6"
            lines.append(f'<text x="{245+j*65}" y="{y}" fill="{color}" text-anchor="middle">{row[index]}</text>')
    lines.append('</g></svg>')
    Path(f"media/blackout-{mode}.svg").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    data = replay()
    print(data)
    plot(data, "before", 4)
    plot(data, "after", 5)
