"""Inject controlled YOLOX proposals upstream of the actual detector decoder."""
from pathlib import Path
from unittest.mock import Mock
import cv2 as cv
import numpy as np
import roadwatch


def decode(module, proposals, threshold=.35):
    detector = module.Detector.__new__(module.Detector)
    detector.threshold = threshold
    detector.grid = np.zeros((len(proposals), 2))
    detector.stride = np.full((len(proposals), 1), 8)
    raw = np.zeros((1, len(proposals), 85), np.float32)
    for i, (x, y, w, h, score, category) in enumerate(proposals):
        raw[0, i, :5] = [(x+w/2)/8, (y+h/2)/8, np.log(w/8), np.log(h/8), score]
        raw[0, i, category+5] = 1
    detector.net = Mock()
    detector.net.forward.return_value = raw
    return detector.detect(np.zeros((320, 640, 3), np.uint8))


def boundary(height):
    return [(100, 280, 20, height, .9, 0), (100, 280, 20, 40, .8, 0)]


def plot(name, counts, recovered):
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="280">',
             '<rect width="720" height="280" fill="#102334"/>',
             '<g font-family="sans-serif" font-size="17" fill="white">',
             f'<text x="24" y="35">{name.upper()} · One synthetic pedestrian at the lower image edge</text>']
    for i, (title, values) in enumerate([
            ("Pixels beyond frame", list(counts)),
            ("Ground truth", [1]*len(counts)),
            ("Detector boxes", list(counts.values()))]):
        y = 88 + i*55
        lines.append(f'<text x="24" y="{y}">{title}</text>')
        for j, value in enumerate(values):
            color = "#ffaf72" if i == 2 and value != 1 else "#89e2cf"
            lines.append(f'<text x="{260+j*95}" y="{y}" fill="{color}">{value}</text>')
    lines.append(f'<text x="24" y="252">Padding-only competitor · true count 1 · detector boxes {recovered}</text>')
    Path(f"media/edge-{name}.svg").write_text("\n".join(lines+["</g></svg>"])+"\n")


if __name__ == "__main__":
    import old_edge
    cv.setNumThreads(3)
    for name, module in [("before", old_edge), ("after", roadwatch)]:
        counts = {p: len(decode(module, boundary(40+p))) for p in (0, 40, 60, 80, 100)}
        print(name, counts, flush=True)
        conflict = [(100, 320, 20, 80, .95, 0), (100, 280, 20, 120, .8, 0)]
        plot(name, counts, len(decode(module, conflict)))
        model = module.Detector(.35)
        cap = cv.VideoCapture(roadwatch.asset("street.mp4"))
        for n in range(36):
            ok, frame = cap.read()
            if not ok:
                raise RuntimeError("Incomplete video")
            if n < 4 or n >= 28:
                print(name, n, model.detect(frame), flush=True)
        cap.release()
