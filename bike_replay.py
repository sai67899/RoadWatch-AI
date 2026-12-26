"""Synthetic bicycle identity test with a one-frame gap in the other track."""
from pathlib import Path
import roadwatch


def ride(module, step=12, reverse=False, offset=0, score=.88):
    def bike(x, confidence):
        return ("bicycle", confidence, [x, 0, x+40, 30])

    tracker = module.Tracker()
    first = tracker.update(0, [bike(16, .80 if reverse else .95),
                               bike(16+3*step, .90)], .35)
    second = tracker.update(1, [bike(16+step, .88)], .35)
    last = tracker.update(2, [bike(16+2*step+offset, score)], .35)
    return sorted(first, key=lambda row: row["box"][0]) + second + last


def plot(name, rows):
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="740" height="320">',
             '<rect width="740" height="320" fill="#102334"/>',
             '<g font-family="sans-serif" font-size="16" fill="white">',
             f'<text x="20" y="35">{name.upper()} · Synthetic bicycle tracks · horizontal position in pixels</text>']
    for i, (row, truth) in enumerate(zip(rows, [1, 2, 1, 1])):
        y = 80 + 56*i
        x, _, end, _ = row["box"]
        color = "#8adecf" if row["track"] == truth else "#ffb470"
        lines += [f'<text x="20" y="{y}">Frame {max(0,i-1)} · true ID {truth}</text>',
                  f'<rect x="{190+5*x}" y="{y-20}" width="{5*(end-x)}" height="30" fill="{color}"/>',
                  f'<text x="{200+5*x}" y="{y}" fill="#102334">ID {row["track"]}   [{x}, {end}]</text>']
    lines.append('<text x="20" y="301">Bicycle 2 is hidden after frame 0.</text>')
    Path(f"media/bike-{name}.svg").write_text("\n".join(lines+["</g></svg>"])+"\n")


if __name__ == "__main__":
    import old_bike
    for name, module in [("before", old_bike), ("after", roadwatch)]:
        plot(name, ride(module))
        for reverse in (False, True):
            runs = [ride(module, step, reverse) for step in range(8, 16)]
            print(name, "reversed", reverse, "correct",
                  sum(r[0]["track"] == r[-1]["track"] for r in runs),
                  "false returns", sum(r[-1]["event"] == "reacquired" for r in runs))
