"""Offline black-level substitution on the Intel pedestrian sequence."""
from pathlib import Path
import cv2 as cv
import numpy as np
from roadwatch import Detector, RepeatMonitor, asset, near_black


def replay(clock=False):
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
        region = None
        if clock:
            region = (0, 0, 150, 36)
            cv.putText(frame, f"00:00:{n}", (5, 26), 0, .75, (255, 255, 255), 2)
        stale = monitor.observe(frame)["stale_suspected"]
        people = sum(label == "person" for label, _, _ in detector.detect(frame))
        rows.append((n, int(frame.max()), int(outage), people,
                     int(stale or (clock and near_black(frame))),
                     int(stale or near_black(frame, region))))
    cap.release()
    return rows


def plot(rows, mode, column, prefix="blackout"):
    measure = "Peak channel value"
    title = "Intel sample with simulated blackout" if prefix == "blackout" else "Intel sample + timer + blackout"
    if prefix == "grid":
        title = "Intel sample + simulated dark feed"
        measure = "Pixels above 4"
    if prefix == "glare":
        title = "Intel sample + simulated partial washout"
        measure = "Near-white cells"
    if prefix == "region":
        title = "Intel sample + partial blackout"
        measure = "Dark cells found"
    if prefix == "speck":
        title = "Intel sample + simulated faulty pixels"
        measure = "Pixels above 4"
    if prefix == "whiteout":
        title = "Intel sample + simulated washout"
        measure = "Near-white pixels %"
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="300">',
             '<rect width="760" height="300" fill="#102334"/>',
             '<g font-family="sans-serif" font-size="17" fill="white">',
             f'<text x="22" y="35">{mode.upper()} · {title} · 1 = yes, 0 = no</text>']
    for i, (title, index) in enumerate(zip(
            ["Frame", measure, "Injected outage", "YOLOX person count", "Review warning"],
            [0, 1, 2, 3, column])):
        y = 81 + 44*i
        lines.append(f'<text x="22" y="{y}">{title}</text>')
        for j, row in enumerate(rows):
            color = "#ffb471" if row[2] else "#84e7d6"
            lines.append(f'<text x="{245+j*65}" y="{y}" fill="{color}" text-anchor="middle">{row[index]}</text>')
    lines.append('</g></svg>')
    Path(f"media/{prefix}-{mode}.svg").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--clock", action="store_true")
    clock = parser.parse_args().clock
    prefix = "timer" if clock else "blackout"
    data = replay(clock)
    print(data)
    plot(data, "before", 4, prefix)
    plot(data, "after", 5, prefix)
