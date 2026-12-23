"""Scripted pedestrian boxes. No image detector or vehicle model."""
from pathlib import Path
from roadwatch import Tracker


def walk(enabled, step=8, gap=2, offset=0, label="person", score=.9):
    tracker = Tracker(motion_gap=enabled)
    result = []
    for i in range(gap+3):
        end = i == gap+2
        x = step*i + (offset if end else 0)
        detection = (label if end else "person", score if end else .9,
                     [x, 0, x+20, 40])
        result.append(tracker.update(i, [detection] if i < 2 or end else [], .35))
    return result


def counts(enabled, offset=0):
    return sum(walk(enabled, step, gap, offset)[-1][0]["track"] == 1
               for step in (4, 6, 8, 10) for gap in (1, 2, 3))


def plot(enabled):
    rows = walk(enabled)
    mode = "after" if enabled else "before"
    title = "Motion fallback" if enabled else "Last box only"
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="630" height="300" viewBox="0 0 630 300">',
             '<rect width="630" height="300" fill="#102334"/>',
             '<g font-family="sans-serif" font-size="17" fill="#f4f8ff">',
             f'<text x="20" y="32" font-size="22">{title} · synthetic pedestrian</text>',
             '<text x="20" y="61">One person moving right · dashed boxes show ground truth</text>']
    for i, row in enumerate(rows):
        x, y = 143+48*i, 81+42*i
        parts.append(f'<text x="20" y="{y+20}">Frame {i}</text>')
        if row:
            key = row[0]["track"]
            color = "#61dec6" if key == 1 else "#ffac65"
            parts.append(f'<rect x="{x}" y="{y}" width="120" height="28" fill="{color}"/>')
            text = f"ID {key}"
        else:
            text = "No detection"
        parts.append(f'<rect x="{x}" y="{y}" width="120" height="28" fill="none" stroke="white" stroke-dasharray="4 4"/>')
        parts.append(f'<text x="{x+138}" y="{y+20}">{text}</text>')
    Path(__file__).with_name("media").joinpath(f"motion-{mode}.svg").write_text(
        "\n".join(parts+["</g></svg>"])+"\n")


if __name__ == "__main__":
    for enabled in (False, True):
        print("Motion", enabled, "same ID", counts(enabled), "offset matches", counts(enabled, 40))
        plot(enabled)
