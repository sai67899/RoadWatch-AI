"""Matched synthetic obstacles through the bundled CPU fusion network."""
from pathlib import Path
import numpy as np
import onnxruntime as ort

HERE = Path(__file__).resolve().parent


def sample(seed, kind):
    rng = np.random.default_rng(seed)
    truth = np.zeros((32, 32), np.uint8)
    truth[:, 6:26] = 1
    motion = np.zeros_like(truth, dtype=np.float32)
    left = 11 + seed % 5
    speed = 1 if seed % 2 else -1
    boxes = [(left, 12, speed)]
    if kind != "single":
        boxes.append((left + (5 if kind == "apart" else 3), 16, -speed))
    for x, y, dy in boxes:
        truth[y:y+4, x:x+3] = 2
        motion[y:y+4, x:x+3] = dy
    sensors = np.stack([truth*.4 + rng.normal(0, .13, truth.shape),
                        (truth == 2) * (rng.random(truth.shape) < .7),
                        motion * (rng.random(truth.shape) < .8)])
    return sensors[None].astype(np.float32), boxes


def network():
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    return ort.InferenceSession(str(HERE/"example/fusion.onnx"), opts,
                                providers=["CPUExecutionProvider"])


def plot(stage, boxes, ids, objects):
    """Draw cell centers in grid coordinates, with separate truth outlines."""
    colors = ["#53d4be", "#ffb563"]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="450">',
           '<rect width="720" height="450" fill="#102334"/>',
           '<g font-family="sans-serif" font-size="17" fill="white">',
           f'<text x="24" y="34">{stage.upper()} · Synthetic grid · seed 0 · {len(objects)} forecast(s)</text>']
    for y in range(7, 25):
        for x in range(7, 21):
            k = ids[y, x]
            color = colors[(k-1) % 2] if k else "#253d52"
            svg.append(f'<rect x="{30+20*(x-7)}" y="{62+20*(y-7)}" width="19" height="19" fill="{color}"/>')
    for x, y, dy in boxes:
        svg.append(f'<rect x="{30+20*(x-7)}" y="{62+20*(y-7)}" width="60" height="80" fill="none" stroke="white" stroke-width="2"/>')
        svg.append(f'<circle cx="{40+20*(x+1-7)}" cy="{72+20*(y+1.5+4*dy-7)}" r="11" fill="none" stroke="white" stroke-width="2"/>')
    for obj in objects:
        for step, (x, y) in enumerate(obj["future"], 1):
            svg.append(f'<circle cx="{40+20*(x-7)}" cy="{72+20*(y-7)}" r="{6 if step == 4 else 3}" fill="#ff5986" stroke="#102334"/>')
    for i, line in enumerate(["White outlines · true obstacles", "White rings · true centers at tick 4",
                              "Cell colors · predicted groups", "Pink dots · predicted centers",
                              "Larger dot · tick 4", "Grid crop · x 7–20, y 7–24", "Source · RoadWatch fusion.onnx"]):
        svg.append(f'<text x="345" y="{100+i*45}">{line}</text>')
    (HERE.parent/"media"/f"corner-{stage}.svg").write_text("\n".join(svg+["</g></svg>"])+"\n")


def evaluate():
    from drive import instances
    net = network()
    for kind in ("corner", "apart", "single", "no_motion"):
        for enabled, stage in [(False, "before"), (True, "after")]:
            correct = accurate = extra = 0
            for seed in range(64):
                sensors, boxes = sample(seed, kind)
                if kind == "no_motion":
                    sensors[:, 2] = 0
                out = net.run(None, {"sensors": sensors})[0][0]
                _, ids, objects = instances(out, split_motion=enabled)
                if seed == 0 and kind == "corner":
                    plot(stage, boxes, ids, objects)
                extra += len(objects) > len(boxes)
                if len(objects) == len(boxes):
                    correct += 1
                    # Truth columns differ. Match by initial horizontal position.
                    ordered = sorted(objects, key=lambda obj: obj["future"][0][0])
                    accurate += all(np.linalg.norm(np.subtract(obj["future"][-1],
                                    [x+1, y+1.5+4*dy])) <= 1.5
                                    for obj, (x, y, dy) in zip(ordered, boxes))
            print(kind, stage, "correct count", correct, "all endpoints", accurate,
                  "overcount", extra)


if __name__ == "__main__":
    evaluate()
