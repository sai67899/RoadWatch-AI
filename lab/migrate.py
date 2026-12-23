"""Import TF1-style HWIO kernels exported as NumPy arrays for Fusion only."""
import sys
import numpy as np
import torch
from drive import Fusion


def convert(weights):
    net = Fusion()
    state = {}
    for i, layer in enumerate(net.layers):
        kernel = weights[f"conv{i}/kernel"]
        bias = weights[f"conv{i}/bias"]
        state[f"layers.{i}.weight"] = torch.tensor(kernel.transpose(3, 2, 0, 1))
        state[f"layers.{i}.bias"] = torch.tensor(bias)
    net.load_state_dict(state, strict=True)
    return net


if __name__ == "__main__":
    with np.load(sys.argv[1], allow_pickle=False) as data:
        torch.save(convert(data).state_dict(), sys.argv[2])
