"""Threshold probes with synthetic YOLOX outputs and real video controls."""
from pathlib import Path
import cv2 as cv
import roadwatch
from edge_replay import decode

SCORES = (.34990, .34996, .34999, .35001, .35004, .35010)


def probe(module, value, previous=False, threshold=.35):
    boxes = decode(module, [(50, 60, 20, 40, value, 0)], threshold=.15)
    tracker = module.Tracker()
    if previous:
        tracker.update(0, [("person", .90, [50, 60, 70, 100])], threshold)
    return tracker.update(1, boxes, threshold)


def plot(module, name):
    starts = [len(probe(module, s)) for s in SCORES]
    print(name, starts)
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="780" height="230">',
             '<rect width="780" height="230" fill="#102334"/>',
             '<g font-family="sans-serif" font-size="16" fill="white">',
             f'<text x="20" y="35">{name.upper()} · Synthetic person proposals · new track cutoff 0.35</text>']
    for i, (title, values) in enumerate([
            ("Injected score", [f"{s:.5f}" for s in SCORES]),
            ("Expected starts", [int(s >= .35) for s in SCORES]),
            ("Actual starts", starts)]):
        y = 85 + 50*i
        lines.append(f'<text x="20" y="{y}">{title}</text>')
        for j, value in enumerate(values):
            color = "#ffb470" if i == 2 and value != int(SCORES[j] >= .35) else "#8adecf"
            lines.append(f'<text x="{212+98*j}" text-anchor="middle" y="{y}" fill="{color}">{value}</text>')
    Path(f"media/score-{name}.svg").write_text("\n".join(lines+["</g></svg>"])+"\n")


if __name__ == "__main__":
    import old_score
    cv.setNumThreads(3)
    for name, module in [("before", old_score), ("after", roadwatch)]:
        plot(module, name)
        detector = module.Detector(.15)
        cap = cv.VideoCapture(module.asset("street.mp4"))
        tracker = module.Tracker()
        for n in range(32):
            ok, frame = cap.read()
            if not ok:
                raise RuntimeError("Incomplete clip")
            if n < 4 or n >= 29:
                print(n, tracker.update(n, detector.detect(frame), .35), flush=True)
        cap.release()
