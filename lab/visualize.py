"""Render paired obstacle-mask diagrams from the published ONNX models."""
from pathlib import Path
import numpy as np
import onnxruntime as ort
from drive import scenes

ROOT = Path(__file__).resolve().parent / "example"


def diagram(truth, prediction, title, path):
    tp = int((truth & prediction).sum())
    fn = int((truth & ~prediction).sum())
    fp = int((~truth & prediction).sum())
    colors = ["#1b3046", "#be9aff", "#ffac63", "#4fe0c2"]
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 630" width="520" height="630">',
             '<rect width="520" height="630" fill="#0d1b2a"/>',
             '<g font-family="sans-serif" fill="#f4f8fb">',
             '<text x="36" y="35" font-size="15">SIMULATED LIDAR OUTAGE  /  SCENE 01</text>',
             f'<text x="36" y="75" font-size="26" font-weight="bold">{title}</text>']
    parts.append('<defs><pattern id="grid" width="14" height="14" x="36" y="98" patternUnits="userSpaceOnUse"><rect width="13" height="13" fill="#1b3046"/></pattern></defs>')
    parts.append('<rect x="36" y="98" width="448" height="448" fill="url(#grid)"/>')
    for (y, x), code in np.ndenumerate(truth.astype(int)*2 + prediction):
        if not code:
            continue
        parts.append(f'<rect x="{36+14*x}" y="{98+14*y}" width="13" height="13" fill="{colors[code]}"/>')
    for i, (label, n, c) in enumerate([("Correct",tp,3), ("Missed",fn,2), ("Extra",fp,1)]):
        left = 36+152*i
        parts.append(f'<rect x="{left}" y="568" width="14" height="14" fill="{colors[c]}"/>')
        parts.append(f'<text x="{left+20}" y="581" font-size="16">{label} {n}</text>')
    parts.append('<text x="36" y="611" font-size="14" fill="#b8c9db">Counts refer to grid cells, not individual obstacles.</text></g></svg>')
    path.write_text("\n".join(parts))
    print(title, tp, fn, fp)


if __name__ == "__main__":
    x, labels, _ = scenes(2026, 64)
    sample = x[:1].numpy().copy()
    np.testing.assert_array_equal(sample, np.load(ROOT/"input.npy"))
    sample[:, 1] = 0
    for name, title in [("fusion", "Standard training"), ("dropout", "Sensor dropout training")]:
        model = ort.InferenceSession(str(ROOT/f"{name}.onnx"), providers=["CPUExecutionProvider"])
        result = model.run(None, {"sensors": sample})[0]
        diagram(labels[0].numpy() == 2, result[0, :3].argmax(0) == 2, title,
                ROOT/f"{name}-outage.svg")
