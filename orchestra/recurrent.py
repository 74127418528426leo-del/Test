"""CPU byte LSTM for two compactness budgets, with a self-contained checkpoint."""
import argparse
from pathlib import Path
import struct

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

import codec

# Magic, width, storage mode. Alphabet is always the 256 UTF-8 byte values.
HEADER = struct.Struct("<4sBB")


class ByteLSTM(nn.Module):
    def __init__(self, width=64):
        super().__init__()
        if width not in (64, 128):
            raise ValueError("width")
        self.width = width
        self.shared = "recurrent"
        self.tokens = nn.Embedding(256, 64)
        self.cell = nn.LSTM(64, width, batch_first=True)
        self.norm = nn.LayerNorm(width)
        self.head = nn.Linear(width, 256, bias=False) if width == 128 else None
        nn.init.normal_(self.tokens.weight, std=0.10)
        with torch.no_grad():
            self.cell.bias_ih_l0[width:2*width].fill_(1.)
            self.cell.bias_hh_l0.zero_()

    def forward(self, x):
        h, _ = self.cell(self.tokens(x))
        w = self.tokens.weight if self.head is None else self.head.weight
        return F.linear(self.norm(h), w)


def save(model, path, plan=None):
    with open(path, "wb") as f:
        f.write(HEADER.pack(b"OBL1", model.width, int(plan is not None)))
        for name, p in model.named_parameters():
            if name == "cell.bias_hh_l0":
                continue
            v = p.detach().numpy()
            if name == "cell.bias_ih_l0":
                v = v + model.cell.bias_hh_l0.detach().numpy()
            if plan is not None and v.ndim == 2:
                data = codec.encode(v, plan[name])
            else:
                data = v.astype("<f2").tobytes()
            f.write(struct.pack("<I", len(data)))
            f.write(data)


@torch.no_grad()
def load(path):
    with open(path, "rb") as f:
        magic, width, coded = HEADER.unpack(f.read(HEADER.size))
        if magic != b"OBL1" or coded not in (0, 1):
            raise ValueError("format")
        net = ByteLSTM(width)
        for name, p in net.named_parameters():
            if name == "cell.bias_hh_l0":
                p.zero_()
                continue
            size, = struct.unpack("<I", f.read(4))
            if size > p.numel()*2:
                raise ValueError("payload size")
            payload = f.read(size)
            if coded and p.ndim == 2:
                values = codec.decode(payload, p.shape)
            else:
                values = np.frombuffer(payload, "<f2").reshape(p.shape).astype(np.float32)
            if not np.isfinite(values).all():
                raise ValueError("nonfinite weights")
            p.copy_(torch.from_numpy(values))
        if f.read(1):
            raise ValueError("trailing bytes")
    return net.eval()


if __name__ == "__main__":
    from compact import generate
    cli = argparse.ArgumentParser(description="Sample a small byte model. Experimental text continuation only.")
    cli.add_argument("file", type=Path)
    cli.add_argument("prompt")
    cli.add_argument("--bytes", type=int, default=96)
    a = cli.parse_args()
    if not a.prompt or not 1 <= a.bytes <= 1024:
        cli.error("Non-empty prompt and 1 to 1024 output bytes required")
    torch.set_num_threads(1)
    print(generate(load(a.file), a.prompt, a.bytes, 27))
