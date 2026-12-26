"""Paired exposure sweep using the same source pixels for both gain modes."""
import json
from pathlib import Path

import cv2 as cv
import numpy as np
from roadwatch import Detector, asset, lift_dark


def level(frame):
    return float(np.median(cv.cvtColor(frame, cv.COLOR_BGR2GRAY)))


def sweep():
    cv.setNumThreads(3)
    model = Detector(.35)
    cap = cv.VideoCapture(asset("street.mp4"))
    rows = []
    for n in range(36):
        ok, source = cap.read()
        if not ok:
            raise RuntimeError("Incomplete sample")
        if 4 <= n < 28:
            continue
        for target in (44, 45):
            dim = cv.convertScaleAbs(source, alpha=target / level(source))
            if level(dim) != target:
                raise ValueError("Unexpected decoded median")
            row = dict(frame=n, person=n >= 28, median=target)
            for mode in ("legacy", "continuous"):
                image, gain = lift_dark(dim, continuous=mode == "continuous")
                people = [score for label, score, _ in model.detect(image) if label == "person"]
                row[mode] = dict(output=level(image), gain=round(gain, 4),
                                 score=round(max(people, default=0), 4))
            rows.append(row)
            print(row, flush=True)
    cap.release()
    return rows


def plots(rows):
    for mode, name in (("legacy", "before"), ("continuous", "after")):
        svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="820" height="350">',
               '<rect width="100%" height="100%" fill="#102239"/>',
               '<g fill="white" font-family="sans-serif" font-size="16">',
               f'<text x="24" y="32">{name.upper()}  /  {mode} gain   •   Synthetic dimming of Intel IoT DevKit video</text>',
               '<text x="24" y="64">Detector input median (0–100)   •   blue = source median 44, gold = 45</text>']
        for i, (a, b) in enumerate(zip(rows[::2], rows[1::2])):
            x = 66 + i * 62
            for row, dx, color in [(a, -13, "#61d6fa"), (b, 13, "#ffca70")]:
                h = int(row[mode]["output"])
                svg.append(f'<rect x="{x+dx-11}" y="{200-h}" width="22" height="{h}" fill="{color}"/>')
                svg.append(f'<text x="{x+dx}" y="{194-h}" font-size="12" text-anchor="middle">{h}</text>')
            svg.append(f'<text x="{x}" y="224" text-anchor="middle">{a["frame"]}</text>')
        svg.append('<text x="24" y="257">Frame labels     0–3 empty     /     28–35 one pedestrian</text>')
        scores = [r[mode]["score"] for r in rows if r["frame"] == 30]
        svg.append(f'<text x="24" y="294">Frame 30   •   YOLOX person score at 44 and 45 respectively     {scores[0]} → {scores[1]}</text>')
        svg.append('</g></svg>')
        Path(f"media/exposure-{name}.svg").write_text("\n".join(svg)+"\n")


if __name__ == "__main__":
    rows = sweep()
    Path("example/exposure.json").write_text(json.dumps(rows, indent=2)+"\n")
    plots(rows)
