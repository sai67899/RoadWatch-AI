"""Matched synthetic post-NMS pedestrian boxes."""
from pathlib import Path
import json
import roadwatch


def pair(module, left=14, right=27, reverse=False, extra=None):
    def person(x, score):
        return ("person", score, [x, 0, x+20, 40])

    tracker = module.Tracker()
    initial = [person(20, .95), person(36, .85)]
    if extra is not None:
        initial.append(person(extra, .80))
    tracker.update(0, initial)
    boxes = [person(left, .70), person(right, .92)]
    if reverse:
        boxes = [(label, 1.62-score, box) for label, score, box in boxes]
    if extra is not None:
        boxes.append(person(extra, .80))
    rows = tracker.update(1, boxes, .35)
    return [r["track"] for r in sorted(rows, key=lambda r: r["box"][0])]


def plot(ids, name, extra=None):
    start, end = [20, 36], [14, 27]
    prefix = "pair"
    if extra is not None:
        start.append(extra)
        end.append(extra)
        prefix = "group"
    count = len(start)
    scale = 9 if extra is None else 5
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="{300 if count == 2 else 410}">',
             f'<rect width="760" height="{300 if count == 2 else 410}" fill="#102334"/>',
             f'<g font-family="sans-serif" font-size="{17 if count == 2 else 14}" fill="white">',
             f'<text x="24" y="35">{name.upper()} · Synthetic crossing · horizontal box extents in pixels</text>']
    for i, x in enumerate(start + end):
        y = 75 + 57*i
        truth = i % count + 1
        actual = truth if i < count else ids[i-count]
        color = "#82e1ce" if actual == truth else "#ffb471"
        lines += [f'<text x="24" y="{y}">Frame {i//count} · true ID {truth}</text>',
                  f'<rect x="{186+scale*x}" y="{y-21}" width="{20*scale}" height="31" fill="{color}"/>',
                  f'<text x="{195+scale*x}" y="{y}" fill="#102334">ID {actual}{"    " if count == 2 else " "}[{x}, {x+20}]</text>']
    lines.append('</g></svg>')
    Path(f"media/{prefix}-{name}.svg").write_text("\n".join(lines)+"\n")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--group", action="store_true")
    if parser.parse_args().group:
        import old_group as old_pair
        extra = 84
    else:
        import old_pair
        extra = None
    for module, name in [(old_pair, "before"), (roadwatch, "after")]:
        plot(pair(module, extra=extra), name, extra)
        for reverse in (False, True):
            print(name, reverse, [pair(module, x, 27, reverse, extra) for x in range(14, 19)])
        tracker = module.Tracker()
        with open("example/events.jsonl") as events:
            for line in events:
                row = json.loads(line)
                boxes = [(d["label"], d["score"], d["box"]) for d in row["detections"]]
                assert tracker.update(row["frame"], boxes) == row["detections"]
        print("Recorded replay matched", row["frame"]+1)
