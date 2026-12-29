"""Synthetic two-person tracking experiment with known identities."""
from pathlib import Path
import json
import roadwatch


def person(x, score):
    return "person", score, [x, 0, x+100, 200]


def replay(module, right=119, reverse=False, gap=False, extra=False):
    tracker = module.Tracker()
    tracker.update(0, [person(100, .95), person(140, .85)])
    scores = (.92, .70) if reverse else (.70, .92)
    boxes = [person(80, scores[0]), person(right, scores[1])]
    if extra:
        boxes.append(person(180, .65))
    rows = tracker.update(2 if gap else 1, boxes, .35)
    return [r["track"] for r in sorted(rows, key=lambda r: r["box"][0])]


def plot(ids, stage):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 340" width="800" height="340">',
             '<rect width="800" height="340" fill="#102334"/>',
             '<g font-family="sans-serif" fill="white" font-size="17">',
             f'<text x="24" y="34">{stage.upper()} · Synthetic pedestrians · horizontal box span (pixels)</text>']
    for x in range(80, 241, 40):
        pos = 3*x+20
        parts.append(f'<path d="M{pos} 55v235" stroke="#506477"/>'
                     f'<text x="{pos}" y="318" text-anchor="middle">{x}</text>')
    for i, (x, output) in enumerate(zip([100, 140, 80, 119], [1, 2]+ids)):
        truth, y = i%2+1, 90+i*56
        color = "#82e1ce" if output == truth else "#ffb471"
        parts.append(f'<text x="24" y="{y}">Frame {i//2} · true ID {truth}</text>'
                     f'<rect x="{3*x+20}" y="{y-23}" width="300" height="34" fill="{color}"/>'
                     f'<text x="{3*x+34}" y="{y}" fill="#102334">Tracker ID {output} · [{x}, {x+100}]</text>')
    Path(f"media/dense-{stage}.svg").write_text("\n".join(parts+["</g></svg>"])+"\n")


if __name__ == "__main__":
    import old_dense
    for module, stage in [(old_dense, "before"), (roadwatch, "after")]:
        ids = replay(module)
        plot(ids, stage)
        print(stage, ids)
        for reverse in (False, True):
            print("reverse", reverse, [replay(module, x, reverse) for x in (118, 119)])
        for score in (.30, .90):
            tracker = module.Tracker()
            tracker.update(0, [person(100, .95), person(140, .85)])
            rows = tracker.update(1, [person(119, .92), person(80, .70),
                                      person(100, score)], .35)
            print("Clutter", score, "retained", sum(r["box"][0] == 100 for r in rows))
        tracker = module.Tracker()
        with open("example/events.jsonl") as events:
            for n, line in enumerate(events, 1):
                row = json.loads(line)
                boxes = [(d["label"], d["score"], d["box"]) for d in row["detections"]]
                assert tracker.update(row["frame"], boxes) == row["detections"]
        print("Recorded frames matched", n)
