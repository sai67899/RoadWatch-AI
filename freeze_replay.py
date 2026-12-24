"""Replay an injected image hold on the Intel sample and plot measured events."""
from pathlib import Path
import cv2 as cv
from roadwatch import asset, Detector, RepeatMonitor


def plot(rows, enabled):
    name = "after" if enabled else "before"
    title = "Repeat monitor enabled" if enabled else "Detector alone"
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="680" height="300" viewBox="0 0 680 300">',
             '<rect width="680" height="300" fill="#102334"/>',
             '<g font-family="sans-serif" font-size="16" fill="#f3f7fc">',
             f'<text x="20" y="34" font-size="22">{title} · simulated camera stall</text>',
             '<text x="20" y="65">Frames 1–36 repeat frame 0. Live input resumes at 37.</text>']
    labels = ["Frame", "Person on original", "Person on input", "Repeat warning"]
    for i, label in enumerate(labels):
        lines.append(f'<text x="20" y="{107+43*i}">{label}</text>')
    for j, (frame, original, observed, alert) in enumerate(rows):
        for i, value in enumerate([frame, original, observed, alert if enabled else False]):
            color = "#eef4ff" if not i else "#ffb75a" if i == 3 and value else "#60dec6" if value else "#b1bfd2"
            text = frame if not i else "Yes" if value else "No"
            lines.append(f'<text x="{190+51*j}" y="{107+43*i}" fill="{color}">{text}</text>')
    lines.append('<text x="20" y="279">Person rows show YOLOX outputs. Warnings flag identical pixels.</text></g></svg>')
    Path(__file__).with_name("media").joinpath(f"stall-{name}.svg").write_text("\n".join(lines)+"\n")


def run():
    cv.setNumThreads(2)
    cap = cv.VideoCapture(asset("street.mp4"))
    model = Detector(.35)
    clean, held = RepeatMonitor(), RepeatMonitor()
    rows = []
    def person(frame):
        return any(label == "person" for label, _, _ in model.detect(frame))
    n = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if n == 0:
            first = frame.copy()
        clean.observe(frame)
        feed = first if 1 <= n <= 36 else frame
        warning = held.observe(feed)["stale_suspected"]
        if 29 <= n <= 37:
            rows.append((n, person(frame), person(feed), warning))
        n += 1
    cap.release()
    if n != 647:
        raise RuntimeError(f"Expected 647 decoded frames, got {n}")
    print(rows, clean.flagged, held.flagged)
    for enabled in (False, True):
        plot(rows, enabled)


if __name__ == "__main__":
    run()
