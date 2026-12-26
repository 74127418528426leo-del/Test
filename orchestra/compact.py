"""Byte-level causal transformer with optional parameter sharing across depth."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_STORED
import argparse
import json
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

import codec

WIDTH, DEPTH, CONTEXT, HEADS = 128, 4, 64, 4


class Block(nn.Module):
    def __init__(self):
        super().__init__()
        self.attn_norm = nn.LayerNorm(WIDTH)
        self.qkv = nn.Linear(WIDTH, 3*WIDTH, bias=False)
        self.proj = nn.Linear(WIDTH, WIDTH, bias=False)
        self.ff_norm = nn.LayerNorm(WIDTH)
        self.up = nn.Linear(WIDTH, 2*WIDTH, bias=False)
        self.down = nn.Linear(2*WIDTH, WIDTH, bias=False)

    def forward(self, x):
        b, t, d = x.shape
        qkv = self.qkv(self.attn_norm(x)).view(b, t, 3, HEADS, d//HEADS)
        q, k, v = qkv.permute(2, 0, 3, 1, 4).unbind(0)
        attn = F.scaled_dot_product_attention(q, k, v, is_causal=True)
        x = x + self.proj(attn.transpose(1, 2).reshape(b, t, d))
        return x + self.down(F.gelu(self.up(self.ff_norm(x))))


class ByteLM(nn.Module):
    def __init__(self, shared):
        super().__init__()
        self.shared = shared
        self.tokens = nn.Embedding(256, WIDTH)
        self.positions = nn.Parameter(torch.zeros(CONTEXT, WIDTH))
        self.steps = nn.Parameter(torch.zeros(DEPTH, WIDTH))
        self.blocks = nn.ModuleList(Block() for _ in range(1 if shared else DEPTH))
        self.norm = nn.LayerNorm(WIDTH)
        for param in self.parameters():
            if param.ndim == 2:
                nn.init.normal_(param, std=.02)

    def forward(self, x):
        h = self.tokens(x) + self.positions[:x.size(1)]
        # Both architectures execute exactly four attention and feed-forward passes.
        for i in range(DEPTH):
            h = self.blocks[0 if self.shared else i](h + self.steps[i])
        return F.linear(self.norm(h), self.tokens.weight)


def quant_view(model, plan):
    """Use the actual encoder's grid in training. Straight-through weight gradients."""
    result = {}
    for name, p in model.named_parameters():
        if p.ndim == 2:
            b = plan[name]
            values = codec.restore(*codec.quantize(p.detach().numpy(), b), b)
            result[name] = torch.from_numpy(values) + (p-p.detach())
        else:
            result[name] = p
    return result


def save(model, path, plan=None):
    conf = {"format": 1, "shared": model.shared, "storage": "coded" if plan else "fp16"}
    with ZipFile(path, "w", ZIP_STORED) as z:
        z.writestr(ZipInfo("config.json"), json.dumps(conf))
        for name, tensor in model.named_parameters():
            w = tensor.detach().numpy()
            data = codec.encode(w, plan.get(name, 0)) if plan else w.astype("<f2").tobytes()
            z.writestr(ZipInfo(name), data)


@torch.no_grad()
def load(path):
    with ZipFile(path) as z:
        conf = json.loads(z.read("config.json"))
        if conf["format"] != 1 or conf["storage"] not in ("coded", "fp16") or type(conf["shared"]) is not bool:
            raise ValueError("unexpected model config")
        model = ByteLM(conf["shared"])
        for name, p in model.named_parameters():
            data = z.read(name)
            if conf["storage"] == "coded":
                values = codec.decode(data, p.shape)
            else:
                values = np.frombuffer(data, "<f2").reshape(p.shape).astype(np.float32)
            if not np.isfinite(values).all():
                raise ValueError("nonfinite weight")
            p.copy_(torch.from_numpy(values))
    return model.eval()


@torch.no_grad()
def generate(model, text, steps, seed):
    rng = torch.Generator().manual_seed(seed)
    ids = list(text.encode("utf8"))
    for _ in range(steps):
        logits = model(torch.tensor([ids[-CONTEXT:]]))[0, -1]
        ids.append(torch.multinomial((logits/0.85).softmax(-1), 1, generator=rng).item())
    return bytes(ids).decode("utf8", errors="replace")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description="Sample the small byte prediction research model.")
    cli.add_argument("file", type=Path)
    cli.add_argument("prompt")
    cli.add_argument("--bytes", type=int, default=96)
    args = cli.parse_args()
    if not args.prompt or not 1 <= args.bytes <= 1024:
        cli.error("Use a nonempty prompt and 1 to 1024 additional bytes")
    torch.set_num_threads(1)
    print(generate(load(args.file), args.prompt, args.bytes, 27))
