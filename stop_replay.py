"""Scripted stop behind an occluder and a second pedestrian at the projection."""
import json
from pathlib import Path

from roadwatch import Tracker


def scene(prefer, gap=2, shift=0, score=.70, label="person", motion=True):
    def box(x, confidence=.95, kind="person"):
        return kind, confidence, [x, 0, x+20, 40]

    tracker = Tracker(motion_gap=motion, prefer_direct=prefer)
    tracker.update(0, [box(0)])
    tracker.update(1, [box(8)])
    for t in range(2, gap+2):
        assert not tracker.update(t, [])
    step = gap+2
    rows = tracker.update(step, [box(8*step), box(8+shift, score, label)], .35)
    return sorted(rows, key=lambda row: row["box"][0])


def plot(rows, stage):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="350">',
             '<rect width="760" height="350" fill="#102334"/>',
             '<g font-family="sans-serif" font-size="17" fill="white">',
             f'<text x="24" y="34">{stage.upper()} · Synthetic occlusion · horizontal positions in pixels</text>',
             '<text x="24" y="68">Frames 2–3 have no detections. Dashed outline = frame 4 projection.</text>']
    for x in range(0, 61, 10):
        px = 220+8*x
        parts.append(f'<path d="M{px} 90v215" stroke="#506477"/>'
                     f'<text x="{px}" y="330" text-anchor="middle">{x}</text>')
    for i, (x, key) in enumerate([(0, 1), (8, 1)] +
                                  [(r["box"][0], r["track"]) for r in rows]):
        y = 120+53*i
        truth = 1 if i < 3 else 2
        color = "#82e1ce" if key == truth else "#ffb471"
        parts.append(f'<text x="24" y="{y}">Frame {4 if i > 1 else i} · true ID {truth}</text>'
                     f'<rect x="{220+8*x}" y="{y-23}" width="160" height="34" fill="{color}"/>'
                     f'<text x="{234+8*x}" y="{y}" fill="#102334">Tracker ID {key}</text>')
    parts.append('<rect x="476" y="198" width="160" height="44" fill="none" stroke="white" stroke-dasharray="5 5"/>')
    Path(f"media/stop-{stage}.svg").write_text("\n".join(parts+["</g></svg>"])+"\n")


if __name__ == "__main__":
    for prefer, stage in [(False, "before"), (True, "after")]:
        plot(scene(prefer), stage)
        for score in (.70, .98):
            cases = [scene(prefer, gap, shift, score) for gap in (1, 2, 3)
                     for shift in (-2, 0, 2)]
            print(stage, score, "stopped ID retained", sum(r[0]["track"] == 1 for r in cases),
                  "projected box inherits ID", sum(r[1]["track"] == 1 for r in cases),
                  "boxes retained", sum(map(len, cases)))
        tracker = Tracker(motion_gap=True, prefer_direct=prefer)
        with open("example/events.jsonl") as log:
            for n, line in enumerate(log, 1):
                frame = json.loads(line)
                boxes = [(d["label"], d["score"], d["box"]) for d in frame["detections"]]
                assert tracker.update(frame["frame"], boxes) == frame["detections"]
        print("Saved frames matched", n)
