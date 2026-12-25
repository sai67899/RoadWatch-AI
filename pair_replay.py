"""Matched synthetic post-NMS pedestrian boxes."""
from pathlib import Path
import json
import roadwatch


def pair(module, left=14, right=27, reverse=False):
    def person(x, score):
        return ("person", score, [x, 0, x+20, 40])

    tracker = module.Tracker()
    tracker.update(0, [person(20, .95), person(36, .85)])
    boxes = [person(left, .70), person(right, .92)]
    if reverse:
        boxes = [(label, 1.62-score, box) for label, score, box in boxes]
    rows = tracker.update(1, boxes, .35)
    return [r["track"] for r in sorted(rows, key=lambda r: r["box"][0])]


def plot(ids, name):
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="760" height="300">',
             '<rect width="760" height="300" fill="#102334"/>',
             '<g font-family="sans-serif" font-size="17" fill="white">',
             f'<text x="24" y="35">{name.upper()} · Synthetic crossing · horizontal box extents in pixels</text>']
    for i, x in enumerate([20, 36, 14, 27]):
        y = 75 + 57*i
        truth = i % 2 + 1
        actual = truth if i < 2 else ids[i-2]
        color = "#82e1ce" if actual == truth else "#ffb471"
        lines += [f'<text x="24" y="{y}">Frame {i//2} · true ID {truth}</text>',
                  f'<rect x="{186+9*x}" y="{y-21}" width="180" height="31" fill="{color}"/>',
                  f'<text x="{195+9*x}" y="{y}" fill="#102334">ID {actual}    [{x}, {x+20}]</text>']
    lines.append('</g></svg>')
    Path(f"media/pair-{name}.svg").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    import old_pair
    for module, name in [(old_pair, "before"), (roadwatch, "after")]:
        plot(pair(module), name)
        for reverse in (False, True):
            print(name, reverse, [pair(module, x, 27, reverse) for x in range(14, 19)])
        tracker = module.Tracker()
        with open("example/events.jsonl") as events:
            for line in events:
                row = json.loads(line)
                boxes = [(d["label"], d["score"], d["box"]) for d in row["detections"]]
                assert tracker.update(row["frame"], boxes) == row["detections"]
        print("Recorded replay matched", row["frame"]+1)
