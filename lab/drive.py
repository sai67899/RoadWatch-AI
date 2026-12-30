"""Synthetic bird's-eye-view experiments only. No vehicle interfaces."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

SIZE = 32
OUT = Path("runs/lab")


def scenes(seed, count):
    """Return aligned appearance, sparse range hits and signed motion rasters."""
    rng = np.random.default_rng(seed)
    x = np.zeros((count, 3, SIZE, SIZE), np.float32)
    labels = np.zeros((count, SIZE, SIZE), np.int64)
    speed = np.zeros_like(labels, dtype=np.float32)
    for i in range(count):
        center = rng.integers(13, 20)
        labels[i, :, center-10:center+10] = 1
        for y in (4, 12, 20):
            if rng.random() < .15:
                continue
            col = center + rng.integers(-7, 8)
            region = (i, slice(y, y+4), slice(col-1, col+2))
            labels[region] = 2
            speed[region] = rng.choice([-1., -.5, .5, 1.])
    hit = labels == 2
    x[:, 0] = labels * .4 + rng.normal(0, .13, labels.shape)
    x[:, 1] = hit * (rng.random(labels.shape) < .7)
    x[:, 2] = speed * (rng.random(labels.shape) < .8)
    return torch.from_numpy(x), torch.from_numpy(labels), torch.from_numpy(speed)


class Fusion(nn.Module):
    """Three class logits plus one forward displacement channel."""
    def __init__(self):
        super().__init__()
        self.layers = nn.ModuleList([nn.Conv2d(3, 16, 3, padding=1),
                                     nn.Conv2d(16, 16, 3, padding=1),
                                     nn.Conv2d(16, 4, 1)])
        self.qat = False

    def forward(self, x):
        for i, layer in enumerate(self.layers):
            w = layer.weight
            if self.qat:
                x = torch.fake_quantize_per_tensor_affine(x, 4/127, 0, -128, 127)
                w = torch.fake_quantize_per_tensor_affine(w, 1/127, 0, -128, 127)
            x = F.conv2d(x, w, layer.bias, padding=layer.padding)
            if i < 2:
                x = F.relu(x)
        return x


def mask_sensor(batch, generator):
    """Keep half intact and blank one whole modality in other scenes."""
    choices = torch.randint(6, (len(batch),), generator=generator)
    result = batch.clone()
    for channel in range(3):
        result[choices == channel, channel] = 0
    return result


def train(sensor_dropout=False, seed=7, save=True):
    torch.manual_seed(seed)
    rng = torch.Generator().manual_seed(seed + 100)
    model = Fusion()
    optimizer = torch.optim.Adam(model.parameters(), lr=.005)
    x, y, motion = scenes(7, 320)
    for step in range(240):
        model.qat = step >= 160
        ids = torch.randint(len(x), (16,))
        z = model(mask_sensor(x[ids], rng) if sensor_dropout else x[ids])
        mask = y[ids] == 2
        loss = F.cross_entropy(z[:, :3], y[ids], weight=torch.tensor([1., 1., 4.]))
        loss += F.mse_loss(z[:, 3][mask], motion[ids][mask])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    if save:
        torch.save(model.state_dict(), OUT/"fusion.pt")
    return model.eval()


def _opposing_parts(mask, velocity):
    """Split only two coherent groups with substantial opposing motion."""
    if mask.sum() < 8:
        return [mask]
    positive = mask & (velocity > 0)
    negative = mask & (velocity < 0)
    if positive.sum() < 4 or negative.sum() < 4:
        return [mask]
    if velocity[positive].mean() < .45 or velocity[negative].mean() > -.45:
        return [mask]
    # Keep zero-motion cells with the nearest moving group.
    stationary = mask & (velocity == 0)
    if stationary.any():
        distances = [cv2.distanceTransform((~part).astype(np.uint8), cv2.DIST_L2, 5)
                     for part in (positive, negative)]
        closer = distances[0] <= distances[1]
        positive |= stationary & closer
        negative |= stationary & ~closer
    if any(cv2.connectedComponents(part.astype(np.uint8))[0] != 2
           for part in (positive, negative)):
        return [mask]
    return [positive, negative]


def instances(output, *, split_motion=True):
    semantic = output[:3].argmax(0)
    count, ids, stats, _ = cv2.connectedComponentsWithStats(
        (semantic == 2).astype(np.uint8))
    objects = []
    next_id = count
    for k in range(1, count):
        if stats[k, 4] < 4:
            continue
        mask = ids == k
        parts = _opposing_parts(mask, output[3]) if split_motion else [mask]
        for index, part in enumerate(parts):
            key = k
            if index:
                key = next_id
                next_id += 1
                ids[part] = key
            ys, xs = np.nonzero(part)
            x, y = xs.mean(), ys.mean()
            box = list(cv2.boundingRect(part.astype(np.uint8)))
            dy = float(np.clip(output[3][part].mean(), -1, 1))
            objects.append(dict(id=key, box=box,
                                future=[[x, y+t*dy] for t in range(1, 5)]))
    return semantic, ids, objects


def segment_cells(start, end):
    """Yield cells traversed between centers, excluding corner-only contact."""
    x, y = start
    dx, dy = end[0] - x, end[1] - y
    sx, sy = np.sign(dx), np.sign(dy)
    nx, ny = abs(dx), abs(dy)
    ix = iy = 0
    yield x, y
    while ix < nx or iy < ny:
        # Compare the next half-cell boundary times without dividing.
        tx = (2*ix + 1)*ny
        ty = (2*iy + 1)*nx
        if tx <= ty:
            x += sx
            ix += 1
        if ty <= tx:
            y += sy
            iy += 1
        yield x, y


def plan(semantic, objects, command):
    """Score smooth candidate paths on the predicted grid, in cells per tick."""
    target = {"left": 10, "straight": 16, "right": 22}[command]
    options = []
    for end in range(6, 27):
        path = []
        for t in range(1, 5):
            x = round(16+(end-16)*(t/4)**2)
            y = 30-3*t
            start = path[-1] if path else (16, 30)
            if any(semantic[row, col] != 1
                   for col, row in segment_cells(start, (x, y))) or any(
                abs(x-o["future"][t-1][0]) <= 2 and abs(y-o["future"][t-1][1]) <= 3
                for o in objects
            ):
                break
            path.append([x, y])
        if len(path) == 4:
            options.append((abs(end-target)+.15*abs(end-16), path))
    if not options:
        return dict(path=[], lateral_step=0, forward_step=0)
    path = min(options)[1]
    return dict(path=path, lateral_step=path[0][0]-16, forward_step=3)


def metrics(out, truth, motion):
    labels = out[:, :3].argmax(1)
    ious = []
    for c in range(3):
        a, b = labels == c, truth == c
        ious.append(float((a & b).sum() / max(1, (a | b).sum())))
    error = np.abs(out[:, 3]-motion)[truth == 2]
    return dict(mean_iou=round(float(np.mean(ious)), 4), obstacle_iou=round(ious[2], 4),
                motion_mae=round(float(error.mean()), 4))


@torch.no_grad()
def evaluate(model, command):
    import onnx
    import onnxruntime as ort
    x, y, v = scenes(2026, 64)
    path = OUT/"fusion.onnx"
    torch.onnx.export(model, x[:1], str(path), opset_version=17, dynamo=False,
                      input_names=["sensors"], output_names=["prediction"])
    graph = onnx.load(path)
    onnx.checker.check_model(graph)
    assert any(n.op_type == "QuantizeLinear" for n in graph.graph.node)
    session = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    def run(frames):
        return np.concatenate([session.run(None, {"sensors": f[None]})[0] for f in frames])
    inputs = x.numpy()
    output = run(inputs)
    delta = float(np.max(np.abs(output-model(x).numpy())))
    report = {"max_logit_or_motion_difference": delta}
    for name, channels in {"baseline": [], "no_radar": [2], "no_lidar": [1],
                           "appearance_only": [1, 2], "no_appearance": [0]}.items():
        sample = inputs.copy()
        sample[:, channels] = 0
        result = run(sample) if channels else output
        report[name] = metrics(result, y.numpy(), v.numpy())
    (OUT/"metrics.json").write_text(json.dumps(report, indent=2))
    semantic, ids, objects = instances(output[0])
    action = plan(semantic, objects, command)
    np.savez(OUT/"maps.npz", semantic=semantic, instance=ids)
    np.save(OUT/"input.npy", inputs[:1])
    output[0].tofile(OUT/"logits.bin")
    (OUT/"scene.json").write_text(json.dumps(dict(objects=objects, command=command,
                                                   control=action), indent=2))
    image = np.array([[48,34,22], [108,95,76], [74,144,254]], np.uint8)[semantic]
    image = cv2.resize(image, (512,512), interpolation=cv2.INTER_NEAREST)
    def pixel(point):
        return tuple(round(16*n+8) for n in point)
    for obj in objects:
        for point in obj["future"]:
            cv2.circle(image, pixel(point), 4, (255,240,90), -1)
    for point in [[16,30]]+action["path"]:
        cv2.circle(image, pixel(point), 6, (120,255,100), -1)
    cv2.imwrite(str(OUT/"map.png"), image)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sensor-dropout", action="store_true",
                        help="Train with randomly missing sensor channels in a separate output directory")
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--command", choices=["left", "straight", "right"], default="straight")
    args = parser.parse_args()
    torch.set_num_threads(2)
    if args.sensor_dropout:
        OUT = OUT/"dropout"
    OUT.mkdir(parents=True, exist_ok=True)
    if args.reuse:
        net = Fusion()
        net.load_state_dict(torch.load(OUT/"fusion.pt", weights_only=True))
        net.qat = True
        net.eval()
    else:
        net = train(args.sensor_dropout)
    evaluate(net, args.command)
