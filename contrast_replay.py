"""Artificial low contrast on a labeled subset of the Intel sample."""
from pathlib import Path
import cv2 as cv
from roadwatch import Detector, asset, stretch_contrast


def replay(clock=False):
    cv.setNumThreads(3)
    detector = Detector(.35)
    cap = cv.VideoCapture(asset("street.mp4"))
    rows = []
    changed = 0
    for n in range(200):
        ok, frame = cap.read()
        if not ok:
            raise RuntimeError("Incomplete sample")
        changed += stretch_contrast(frame, robust=clock)[1] != 1
        if not (n < 4 or 28 <= n <= 35):
            continue
        faded = cv.convertScaleAbs(frame, alpha=.12, beta=160)
        if clock:
            cv.putText(faded, f"00:00:{n:02}", (5, 26), 0, .75, (255, 255, 255), 2)
        baseline = stretch_contrast(faded)[0] if clock else faded
        adjusted, gain, _ = stretch_contrast(faded, robust=clock)
        scores = []
        for image in (baseline, adjusted):
            people = [s for label, s, _ in detector.detect(image) if label == "person"]
            scores.append(round(max(people, default=0), 4))
        rows.append((n, int(faded.max())-int(faded.min()), round(gain, 3), *scores))
        print(rows[-1], flush=True)
    cap.release()
    print("Original frames changed", changed, "of 200")
    return rows


def plot(rows, name, column, clock=False):
    prefix = "overlay-contrast" if clock else "contrast"
    scene = "Intel sample with simulated contrast loss" + (" and timer" if clock else "")
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="920" height="260">',
           '<rect width="100%" height="100%" fill="#102334"/>',
           '<g font-family="sans-serif" font-size="16" fill="white">',
           f'<text x="20" y="35">{name.upper()} · {scene} · YOLOX cutoff 0.35</text>']
    for i, label in enumerate(["Frame", "Person present", "Faded span", "Top person score"]):
        y = 82+i*46
        svg.append(f'<text x="20" y="{y}">{label}</text>')
        for j, row in enumerate(rows):
            present = row[0] >= 28
            value = [row[0], "yes" if present else "no", row[1], row[column] or "–"][i]
            color = "#ffb370" if i == 3 and bool(row[column]) != present else "#95e3d6"
            svg.append(f'<text x="{190+63*j}" y="{y}" text-anchor="middle" fill="{color}">{value}</text>')
    Path(f"media/{prefix}-{name}.svg").write_text("\n".join(svg+["</g></svg>"])+"\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--clock", action="store_true")
    clock = parser.parse_args().clock
    data = replay(clock)
    plot(data, "before", 3, clock)
    plot(data, "after", 4, clock)
