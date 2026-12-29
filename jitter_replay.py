"""Simulate a frozen street view with small brightness jitter."""
from pathlib import Path
import cv2 as cv
from roadwatch import Detector, RepeatMonitor, asset


def replay():
    cv.setNumThreads(3)
    model = Detector(.35)
    cap = cv.VideoCapture(asset("street.mp4"))
    exact, tolerant = RepeatMonitor(), RepeatMonitor(tolerant=True)
    clean_exact, clean_tolerant = RepeatMonitor(), RepeatMonitor(tolerant=True)
    rows = []
    for n in range(200):
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Incomplete video")
        if n == 0:
            held = frame.copy()
        clean_exact.observe(frame)
        clean_tolerant.observe(frame)
        frozen = 0 <= n <= 35
        feed = cv.convertScaleAbs(held, beta=n % 3) if frozen else frame
        before = exact.observe(feed)["stale_suspected"]
        after = tolerant.observe(feed)["stale_suspected"]
        if 28 <= n <= 37:
            person = any(label == "person" for label, _, _ in model.detect(feed))
            rows.append((n, frozen, person, before, after))
    cap.release()
    print("Original warnings", clean_exact.flagged, clean_tolerant.flagged)
    print("Replay warnings", exact.flagged, tolerant.flagged)
    return rows


def plot(rows, name, column, *, prefix="jitter", scenario="Simulated frozen frame with brightness jitter"):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="830" height="260">',
           '<rect width="100%" height="100%" fill="#102334"/>',
           '<g fill="white" font-family="sans-serif" font-size="16">',
           f'<text x="22" y="35">{name.upper()} · {scenario}</text>']
    for i, (label, index) in enumerate([("Frame", 0), ("Injected freeze", 1),
                                        ("YOLOX person", 2), ("Repeat warning", column)]):
        y = 82 + i*46
        svg.append(f'<text x="22" y="{y}">{label}</text>')
        for j, row in enumerate(rows):
            value = row[index] if index == 0 else "Yes" if row[index] else "No"
            color = "#ffb577" if row[1] else "#92dfce"
            svg.append(f'<text x="{206+64*j}" y="{y}" text-anchor="middle" fill="{color}">{value}</text>')
    Path(f"media/{prefix}-{name}.svg").write_text("\n".join(svg + ["</g></svg>"])+"\n")


if __name__ == "__main__":
    rows = replay()
    print(rows)
    plot(rows, "before", 3)
    plot(rows, "after", 4)
