"""Paired training runs, identical examples and mini-batches per seed."""
import json
from pathlib import Path
import numpy as np
import torch
from drive import scenes, train, metrics


@torch.no_grad()
def evaluate(model, x, y, velocity):
    results = {}
    for name, channels in [("all", []), ("no_lidar", [1]), ("no_radar", [2]),
                           ("no_appearance", [0]), ("appearance_only", [1, 2])]:
        sample = x.clone()
        sample[:, channels] = 0
        results[name] = metrics(model(sample).numpy(), y.numpy(), velocity.numpy())
    return results


def compare(seeds=(7, 17, 27)):
    scenes_test = scenes(2026, 64)
    report = {}
    for method in ("standard", "dropout"):
        runs = {}
        for seed in seeds:
            model = train(sensor_dropout=method == "dropout", seed=seed, save=False)
            runs[seed] = evaluate(model, *scenes_test)
        means = {
            case: {key: round(float(np.mean([r[case][key] for r in runs.values()])), 4)
                   for key in row}
            for case, row in runs[seeds[0]].items()
        }
        report[method] = {"runs": runs, "mean": means}
        print(method, means, flush=True)
    return report


if __name__ == "__main__":
    torch.set_num_threads(2)
    out = Path("runs/lab")
    out.mkdir(parents=True, exist_ok=True)
    (out/"comparison.json").write_text(json.dumps(compare(), indent=2)+"\n")
