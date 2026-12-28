"""Synthetic post-NMS person boxes competing for one fresh track."""
import json
from pathlib import Path
import roadwatch


def scene(module, left=16, gap=0):
    tracker = module.Tracker()
    tracker.update(0, [("person", .95, [20, 0, 60, 40])])
    # The existing walker moves left. A second walker enters from the right.
    proposals = [("person", .70, [left, 0, left+40, 40]),
                 ("person", .92, [42, 0, 82, 40])]
    rows = tracker.update(1+gap, proposals, .35)
    return sorted(rows, key=lambda row: row["box"][0])


def plot(name, rows):
    items = [("Previous box · ID 1", 20, "#aec4da")]
    for row, truth in zip(rows, (1, 2)):
        label = f"Expected ID {truth} · output {row['track']}"
        color = "#87e1cb" if row["track"] == truth else "#ffb679"
        items.append((label, row["box"][0], color))
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="750" height="245">',
             '<rect width="100%" height="100%" fill="#102334"/>',
             '<g fill="white" font-family="sans-serif" font-size="17">',
             f'<text x="22" y="35">{name.upper()} · Synthetic walkers · horizontal box extents</text>']
    for i, (label, x, color) in enumerate(items):
        y = 79+54*i
        lines.extend([f'<text x="22" y="{y+6}">{label}</text>',
                      f'<rect x="{240+5*x}" y="{y-13}" width="200" height="26" fill="{color}"/>',
                      f'<text x="{248+5*x}" y="{y+6}" fill="#102334">{x}–{x+40} px</text>'])
    Path(f"media/claim-{name}.svg").write_text("\n".join(lines+["</g></svg>"]) + "\n")


if __name__ == "__main__":
    import old_claim
    for name, module in [("before", old_claim), ("after", roadwatch)]:
        cases = [scene(module, x) for x in range(14, 19)]
        print(name, "correct IDs", sum([r["track"] for r in c] == [1, 2] for c in cases),
              "false track frames if right box is clutter", sum(len(c)-1 for c in cases))
        plot(name, scene(module))

    before, after = old_claim.Tracker(), roadwatch.Tracker()
    matched = 0
    with Path("example/events.jsonl").open() as log:
        for line in log:
            frame = json.loads(line)
            boxes = [(d["label"], d["score"], d["box"]) for d in frame["detections"]]
            matched += before.update(frame["frame"], boxes) == after.update(frame["frame"], boxes)
    print("Saved frames with identical output", matched)
