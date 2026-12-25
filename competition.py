"""Synthetic post-NMS boxes. Run with prior.py on PYTHONPATH for comparison."""
from pathlib import Path

import prior
import roadwatch


def replay(selected, name):
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="700" height="315">',
           '<rect width="700" height="315" fill="#11233a"/>',
           '<g font-family="sans-serif" fill="white" font-size="16">',
           f'<text x="24" y="32">{name.upper()}   /   Synthetic pedestrian boxes · frame 1 · horizontal extent</text>']
    for i, (label, left, score) in enumerate([
            ("Previous track", 20, .9),
            ("Ground truth", 22, None),
            ("False proposal", 14, .32),
            ("True proposal", 22, .21),
            ("Track 1 output", None, None)]):
        if i == 4:
            left = selected
        y = 65 + 44*i
        color = "#f8a76f" if left == 14 else "#60dbc7" if left == 22 else "#abc2da"
        title = label if score is None else f"{label} ({score:.2f})"
        svg += [f'<text x="24" y="{y+6}">{title}</text>',
                f'<rect x="{100+12*left}" y="{y-11}" width="240" height="22" fill="{color}"/>',
                f'<text x="{106+12*left}" y="{y+6}" fill="#11233a">{left} – {left+20} px</text>']
    svg.append('</g></svg>')
    Path(f"media/competition-{name}.svg").write_text("\n".join(svg)+"\n")


def run(module, boxes):
    tracker = module.Tracker()
    tracker.update(0, [("person", .9, [20, 0, 40, 30])])
    return tracker.update(1, [("person", score, [x, 0, x+20, 30])
                              for x, score in boxes], .35)


if __name__ == "__main__":
    for model, name in [(prior, "before"), (roadwatch, "after")]:
        row, = run(model, [(14, .32), (22, .21)])
        assert row["track"] == 1
        selected = row["box"][0]
        print(name, selected, "false continuations on empty scenes",
              sum(len(run(model, boxes)) for boxes in ([], [(2, .32)], [(14, .32)])))
        replay(selected, name)
