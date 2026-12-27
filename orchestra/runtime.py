"""Single-stream SmolLM2 CPU decoder. Requires NumPy and tokenizers, no PyTorch."""
import argparse
import ctypes
import json
from pathlib import Path
import zipfile

import numpy as np

import codec

F32 = np.float32


def native():
    lib = ctypes.CDLL(str(Path(__file__).with_name("kernel.so").resolve()))
    fn = lib.orchestra_gemv
    real = np.ctypeslib.ndpointer(dtype=np.float32, flags="C_CONTIGUOUS")
    fn.argtypes = [np.ctypeslib.ndpointer(dtype=np.uint8, flags="C_CONTIGUOUS"),
                   real, real, real, ctypes.c_int, ctypes.c_int, ctypes.c_int]
    fn.restype = None
    return fn


class Projection:
    """Repack once into vector-friendly nibble/byte lanes. Store each scale as FP32."""
    def __init__(self, data, shape, kernel):
        self.kernel = kernel
        if len(data) < codec.HEADER.size:
            raise ValueError("truncated")
        b, m, n = codec.HEADER.unpack_from(data)
        if (m, n) != shape or b not in codec.BITS or n % 64 or m < 1 or n < 1:
            raise ValueError("matrix shape or precision")
        pos = codec.HEADER.size
        if len(data) != pos + m*n//32 + b*m*n//8:
            raise ValueError("unexpected payload length")
        self.scales = np.frombuffer(data, "<f2", m*n//64, pos).astype(F32).reshape(m, -1)
        if not np.isfinite(self.scales).all():
            raise ValueError("invalid scales")
        pos += m*n//32
        self.packed = b <= 4
        self.shape = shape
        self.codes = np.empty((m, n//64, 32 if self.packed else 64), np.uint8)
        for i in range(0, m, 1024):
            rows = min(m-i, 1024)
            size = rows*n*b//8
            raw = np.frombuffer(data, np.uint8, size, pos)
            pos += size
            codes = np.zeros((rows, n//64, 64), np.uint8)
            if b == 4:
                raw = raw.reshape(rows, -1, 32)
                codes[:, :, ::2], codes[:, :, 1::2] = raw & 15, raw >> 4
            elif b == 8:
                codes[:] = raw.reshape(codes.shape)
            else:
                for j, plane in enumerate(raw.reshape(b, -1)):
                    codes |= np.unpackbits(plane, bitorder="little").reshape(codes.shape) << j
            codes += (8 if self.packed else 128) - (1 << (b-1))
            if self.packed:
                self.codes[i:i+rows] = codes[:, :, :32] | (codes[:, :, 32:] << 4)
            else:
                self.codes[i:i+rows] = codes

    def __getitem__(self, row):
        q = self.codes[row]
        if self.packed:
            v = np.concatenate([q & 15, q >> 4], -1).astype(F32) - 8
        else:
            v = q.astype(F32) - 128
        return (v * self.scales[row, :, None]).ravel()

    @property
    def nbytes(self):
        return self.codes.nbytes + self.scales.nbytes

    def __matmul__(self, x):
        if x.shape != (self.shape[1],):
            raise ValueError("matrix input size")
        y = np.empty(self.shape[0], F32)
        self.kernel(self.codes, self.scales, np.ascontiguousarray(x, F32), y,
                    self.shape[0], self.shape[1]//64, int(self.packed))
        return y


def inventory():
    items = {"model.embed_tokens.weight": (49152, 576), "model.norm.weight": (576,)}
    for j in range(30):
        prefix = f"model.layers.{j}."
        for name, shape in [
            ("input_layernorm", (576,)), ("post_attention_layernorm", (576,)),
            ("self_attn.q_proj", (576, 576)), ("self_attn.k_proj", (192, 576)),
            ("self_attn.v_proj", (192, 576)), ("self_attn.o_proj", (576, 576)),
            ("mlp.up_proj", (1536, 576)), ("mlp.gate_proj", (1536, 576)),
            ("mlp.down_proj", (576, 1536))]:
            items[prefix+name+".weight"] = shape
    return items


def normalize(x, weight):
    return (x * (F32(1.) / np.sqrt((x*x).mean()+F32(1e-5)))) * weight


def rotate(x, cos, sin):
    a, b = x[:, :32], x[:, 32:]
    return np.concatenate([a*cos-b*sin, b*cos+a*sin], axis=1)


class Decoder:
    """One stateful decoder per stream. Fixed topology for the verified 135M model."""
    def __init__(self, path, packed=True, limit=512):
        from tokenizers import Tokenizer
        if not 1 <= limit <= 8192:
            raise ValueError("unsupported context length")
        w = {}
        fn = native() if packed else None
        with zipfile.ZipFile(path) as z:
            if any(i.file_size > 120_000_000 or i.compress_type != zipfile.ZIP_STORED
                   for i in z.infolist()):
                raise ValueError("unexpected archive")
            config = json.loads(z.read("config.json"))
            if (config["num_hidden_layers"], config["hidden_size"], config["num_key_value_heads"],
                config["rope_theta"], config["rms_norm_eps"]) != (30, 576, 3, 100000, 1e-5):
                raise ValueError("wrong architecture")
            self.tok = Tokenizer.from_str(z.read("tokenizer.json").decode())
            for name, shape in inventory().items():
                data = z.read("weights/"+name)
                w[name] = (Projection(data, shape, fn) if packed and len(shape) == 2
                           else codec.decode(data, shape))
        self.weight_bytes = sum(t.nbytes for t in w.values())
        self.emb = w["model.embed_tokens.weight"]
        self.final = w["model.norm.weight"]
        self.blocks = []
        for j in range(30):
            prefix = f"model.layers.{j}."
            self.blocks.append({k[len(prefix):-7]: v for k, v in w.items() if k.startswith(prefix)})
        self.limit = limit
        self.cache = np.empty((30, 2, 3, limit, 64), dtype=F32)
        self.freq = 1./(F32(100000.) ** (np.arange(0, 64, 2, dtype=F32)/64))
        self.pos = 0

    def step(self, token):
        t = self.pos
        if not 0 <= token < 49152 or t >= self.limit:
            raise ValueError("token or context out of bounds")
        phase = t*self.freq
        cos, sin = np.cos(phase), np.sin(phase)
        x = self.emb[token]
        for j, block in enumerate(self.blocks):
            h = normalize(x, block["input_layernorm"])
            q = rotate((block["self_attn.q_proj"] @ h).reshape(9, 64), cos, sin)
            k = rotate((block["self_attn.k_proj"] @ h).reshape(3, 64), cos, sin)
            v = (block["self_attn.v_proj"] @ h).reshape(3, 64)
            self.cache[j, 0, :, t] = k
            self.cache[j, 1, :, t] = v
            keys, values = self.cache[j, :, :, :t+1]
            logits = (q.reshape(3, 3, 64) @ keys.transpose(0, 2, 1)) * F32(.125)
            probs = np.exp(logits-logits.max(-1, keepdims=True))
            context = (probs/probs.sum(-1, keepdims=True)) @ values
            x = x + block["self_attn.o_proj"] @ context.ravel()
            h = normalize(x, block["post_attention_layernorm"])
            gate = block["mlp.gate_proj"] @ h
            up = block["mlp.up_proj"] @ h
            gated = gate / (1+np.exp(np.clip(-gate, -80, 80)))
            x = x + block["mlp.down_proj"] @ (gated*up)
        self.pos = t+1
        return self.emb @ normalize(x, self.final)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("archive", type=Path)
    cli.add_argument("prompt")
    cli.add_argument("--tokens", type=int, default=32)
    cli.add_argument("--dense", action="store_true")
    args = cli.parse_args()
    net = Decoder(args.archive, packed=not args.dense)
    tokens = net.tok.encode(args.prompt, add_special_tokens=False).ids
    if not tokens or args.tokens < 1 or len(tokens)+args.tokens > net.limit:
        cli.error("Use a nonempty prompt and a positive generation length within 512 tokens.")
    for token in tokens:
        logits = net.step(token)
    for _ in range(args.tokens):
        token = int(logits.argmax())
        if token == 0:
            break
        tokens.append(token)
        logits = net.step(token)
    print(net.tok.decode(tokens))
