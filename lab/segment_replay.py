"""Short obstacle between waypoints on the lab's synthetic road."""
from pathlib import Path

import numpy as np
from corner_replay import network


def sample(seed, center=16, row=23):
    rng = np.random.default_rng(seed)
    truth = np.zeros((32, 32), np.uint8)
    truth[:, 6:26] = 1
    if center is not None:
        truth[row, center-1:center+2] = 2
    sensors = np.stack([truth*.4 + rng.normal(0, .13, truth.shape),
                        truth == 2, np.zeros_like(truth)])
    return sensors[None].astype(np.float32), truth


def crosses(path, truth):
    """Independent dense sampling inside cells, omitting exact boundaries."""
    start = np.array([16, 30])
    for end in path:
        points = start + ((np.arange(120)+.5)/120)[:, None]*(np.array(end)-start)
        x, y = np.rint(points).astype(int).T
        if (truth[y, x] != 1).any():
            return True
        start = np.array(end)
    return False


def plot(stage, grid, truth, path):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="420">',
             '<rect width="720" height="420" fill="#102334"/>',
             '<g fill="white" font-family="sans-serif" font-size="17">',
             f'<text x="24" y="32">{stage.upper()} · Synthetic road · seed 0 · straight request</text>']
    for y in range(17, 32):
        for x in range(7, 23):
            fill = ["#102334", "#354c60", "#ffaf59"][grid[y, x]]
            stroke = "white" if truth[y, x] == 2 else "none"
            parts.append(f'<rect x="{25+22*(x-7)}" y="{60+22*(y-17)}" width="21" height="21" fill="{fill}" stroke="{stroke}"/>')
    points = [(36+22*(x-7), 71+22*(y-17)) for x, y in [[16, 30]]+path]
    coords = " ".join(f"{x},{y}" for x, y in points)
    parts.append(f'<polyline points="{coords}" fill="none" stroke="#56ffe4" stroke-width="3"/>')
    for x, y in points:
        parts.append(f'<circle cx="{x}" cy="{y}" r="5" fill="#56ffe4"/>')
    for i, label in enumerate(["Start at bottom · (16, 30)", "Teal dots · start and waypoints",
                               "Teal line · simulated path", "Orange · predicted obstacle",
                               "White borders · true obstacle", "Grid crop · x 7–22, y 17–31",
                               "RoadWatch · fusion.onnx"]):
        parts.append(f'<text x="400" y="{95+43*i}">{label}</text>')
    directory = Path(__file__).resolve().parent.parent / "media"
    (directory/f"segment-{stage}.svg").write_text("\n".join(parts+["</g></svg>"])+"\n")


if __name__ == "__main__":
    import old_segment
    import drive
    net = network()
    for center, row in [(16, 23), (16, 28), (10, 23), (None, 23)]:
        for stage, module in [("before", old_segment), ("after", drive)]:
            hits = stops = changed = exact = 0
            for seed in range(64):
                sensors, truth = sample(seed, center, row)
                output = net.run(None, {"sensors": sensors})[0][0]
                grid, _, objects = drive.instances(output)
                exact += int(np.array_equal(grid == 2, truth == 2))
                path = module.plan(grid, objects, "straight")["path"]
                hits += crosses(path, truth)
                stops += not path
                changed += bool(path) and any(x != 16 for x, _ in path)
                if seed == 0 and (center, row) == (16, 23):
                    plot(stage, grid, truth, path)
            print(center, row, stage, "crossings", hits, "stops", stops,
                  "detours", changed, "exact obstacle masks", exact)
