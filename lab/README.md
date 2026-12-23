# What happens when a sensor disappears?

This offline lab asks how a small network behaves when one input disappears. It uses synthetic 32 × 32 grids, separate from the real video in the parent project. No vehicle interface is included.

![Example local map](example/map.png)

Orange cells mark predicted obstacles. Cyan points show four predicted positions. Green marks the simulated agent and its chosen steps. In [this example](example/scene.json) the planner finds no feasible path and stays still.

## Run from the repository root

Use Python 3.12 in a virtual environment. For CPU-only Linux, install the matching CPU build of PyTorch first if desired.

```bash
python -m pip install -r lab/requirements.txt
python lab/test_lab.py
python lab/drive.py
python lab/drive.py --reuse --command left
```

The first run trains from scratch and writes to runs/lab. Reuse loads the local checkpoint and overwrites generated outputs. The [exported model](example/fusion.onnx) and [input tensor](example/input.npy) can also run independently.

```python
import numpy as np
import onnxruntime as ort
session = ort.InferenceSession("lab/example/fusion.onnx", providers=["CPUExecutionProvider"])
out, = session.run(None, {"sensors": np.load("lab/example/input.npy")})
print(out.shape)  # (1, 4, 32, 32)
```

## Design and limitations

- Three aligned channels approximate appearance, LiDAR hits and signed radar motion. The generator samples rectangles on straight roads. Appearance is derived from noisy labels. The range and motion channels are sparse samples of ground truth. This makes the task much easier than raw sensor processing.
- Three convolution layers predict background, road and obstacle scores plus vertical motion per cell. Training uses weighted cross entropy and obstacle-only motion loss. The last 80 of 240 updates use fixed-scale INT8 fake quantization on weights and inputs. The export includes quantize/dequantize nodes. Actual kernel precision depends on the runtime.
- Connected components split obstacle regions into instance IDs. Regions under four cells are excluded from object forecasts. Touching objects may merge. This is a simple semantic and instance map, without a learned panoptic head or persistent global mapping.
- Four-step forecasts extrapolate constant vertical motion. A rule-based planner samples four positions per path and returns a first grid step or a stop. It ignores dynamics, intervening cells and uncertainty. Commands are fixed choices. This is not a trained control policy or a safety system.

## Sensor stress test

[Recorded results](example/metrics.json) use 320 training scenes and 64 separately seeded evaluation scenes from the same generator. Each ablation zeros the indicated input during inference. IoU measures overlap with the generated mask. Motion error is absolute error in cells per tick on ground-truth obstacle cells, including missed detections.

| Inputs removed | Obstacle IoU | Motion error |
|---|---:|---:|
| None | 0.9719 | 0.0864 |
| Radar | 0.9420 | 0.7286 |
| LiDAR | 0.0084 | 0.1105 |
| Both range and motion | 0.0000 | 0.7253 |
| Appearance | 0.0000 | 0.3958 |

The network relies heavily on the synthetic hit channel. Removing radar primarily hurts motion estimation. A useful next experiment would train with missing channels and compare against these same seeds. These scores say nothing about road safety. Maximum absolute difference between PyTorch and ONNX Runtime CPU outputs was 0.00000239.

## Runtime and migration experiments

Compile the CPU decoder after running drive.py. It reads one four-channel float32 output and writes one class byte per cell. The CPU result matched all 1,024 labels in the recorded scene.

```bash
c++ -std=c++17 -O2 lab/decode.cpp -o runs/lab/decode
runs/lab/decode runs/lab/logits.bin runs/lab/classes.bin
```

For matching TF1-style weights, export an NPZ containing conv0/kernel through conv2/kernel in HWIO order and corresponding conv0/bias through conv2/bias. Run `python lab/migrate.py weights.npz runs/lab/fusion.pt` in a fresh output directory before using --reuse. This overwrites the checkpoint. Tests cover tensor conversion with generated weights only.

## Optional NVIDIA experiments · unverified on hardware

On a compatible CUDA and TensorRT installation, try the CUDA version of the same decoder and build an engine from the explicit Q/DQ model. Inspect layer precision and compare outputs on your hardware before drawing conclusions. No DRIVE deployment or real-time performance claim is made.

```bash
nvcc -x cu -std=c++17 lab/decode.cpp -o runs/lab/decode_gpu
runs/lab/decode_gpu runs/lab/logits.bin runs/lab/gpu.bin
cmp runs/lab/classes.bin runs/lab/gpu.bin
trtexec --onnx=lab/example/fusion.onnx --stronglyTyped --saveEngine=runs/lab/fusion.engine --dumpLayerInfo
```

The separate [Alpamayo-R1 adapter](alpamayo_demo.py) follows [NVIDIA's inference example](https://github.com/NVlabs/alpamayo/blob/main/src/alpamayo_r1/test_inference.py). Use the official project's environment, compatible GPU, and authorized model and dataset access. Run `python lab/alpamayo_demo.py 030c760c-ae38-49aa-9ad8-f5650a545d26` for a single sampled trajectory and average and final displacement errors. It uses the official dataset independently of the synthetic lab. Model weights and dataset are not redistributed. Only the CLI help was tested here.
