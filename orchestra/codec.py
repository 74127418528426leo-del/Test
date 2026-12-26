"""Data-only matrix codec. Each block has one signed binary16 scale."""
from functools import reduce
import math
import struct

import numpy as np

GROUP = 64
HEADER = struct.Struct("<BII")
BITS = (2, 3, 4, 5, 6, 8)


def _round(x, scale, offset):
    return np.clip(np.rint(x / scale), -offset, offset - 1)


def _fit(x, offset):
    # Give the endpoint with the largest magnitude the extra negative code.
    lo, hi = x.min(-1, keepdims=True), x.max(-1, keepdims=True)
    scale = np.where(-lo >= hi, -lo, -hi) / offset
    scale = np.where(scale == 0, 1., scale)
    for _ in range(2):
        q = _round(x, scale, offset)
        sq = (q*q).sum(-1, keepdims=True)
        scale = np.divide((q*x).sum(-1, keepdims=True), sq, out=scale, where=sq > 0)
    scale = scale.astype("<f2").astype(np.float32)
    if not np.isfinite(scale).all():
        raise ValueError("nonfinite scale")
    return np.where(scale == 0, np.float32(2**-24), scale)


def factor(gram, damp=0.05):
    """Upper Cholesky factor of the regularized inverse input second moment."""
    if not np.isfinite(damp) or damp <= 0:
        raise ValueError("positive damping required")
    g = np.array(gram, dtype=np.float64, copy=True)
    if g.ndim != 2 or g.shape[0] != g.shape[1] or not np.isfinite(g).all():
        raise ValueError("invalid second moment")
    g = (g + g.T) * 0.5
    g.flat[::len(g)+1] += max(float(g.diagonal().mean())*damp, 1e-8)
    inv = np.linalg.inv(g)
    return np.linalg.cholesky((inv + inv.T)*0.5).T.astype(np.float32)


def quantize(weight, bits, upper=None):
    """Round to a group grid. Optional sequential feedback uses GPTQ's update."""
    w = np.asarray(weight, dtype=np.float32)
    if w.ndim != 2 or bits not in BITS or min(w.shape) < 1 or w.shape[1] % GROUP:
        raise ValueError("expected a non-empty matrix with columns divisible by 64")
    if not np.isfinite(w).all():
        raise ValueError("nonfinite input")
    rows, cols = w.shape
    offset = 1 << (bits - 1)
    codes = np.empty(w.shape, np.uint8)
    scales = np.empty((rows, cols//GROUP), "<f2")
    if upper is None:
        # Bound scratch usage even for large embeddings.
        for i in range(0, rows, 1024):
            a = w[i:i+1024].reshape(-1, cols//GROUP, GROUP)
            scale = _fit(a, offset)
            scales[i:i+1024] = scale[..., 0]
            codes[i:i+1024] = (_round(a, scale, offset) + offset).reshape(-1, cols)
    else:
        if upper.shape != (cols, cols) or not np.isfinite(upper).all() or (upper.diagonal() <= 0).any():
            raise ValueError("invalid feedback factor")
        work = w.copy()
        for j in range(0, cols, GROUP):
            block = work[:, j:j+GROUP].copy()
            scale = _fit(block, offset)[:, 0]
            scales[:, j//GROUP] = scale
            errors = np.empty_like(block)
            for k in range(GROUP):
                col = j+k
                q = _round(block[:, k], scale, offset)
                codes[:, col] = q + offset
                residual = (block[:, k]-q*scale)/upper[col, col]
                errors[:, k] = residual
                block[:, k+1:] -= residual[:, None]*upper[col, col+1:j+GROUP]
            if j+GROUP < cols:
                work[:, j+GROUP:] -= errors @ upper[j:j+GROUP, j+GROUP:]
    return codes, scales


def restore(codes, scales, bits):
    rows, cols = codes.shape
    delta = codes.reshape(rows, -1, GROUP).astype(np.float32) - (1 << (bits-1))
    return (delta * scales[..., None].astype(np.float32)).reshape(rows, cols)


def encode(w, bits, upper=None):
    if bits == 0:
        if w.ndim != 1 or not np.isfinite(w).all():
            raise ValueError("raw mode is for finite vectors only")
        return HEADER.pack(0, len(w), 0) + w.astype("<f4").tobytes()
    codes, scales = quantize(w, bits, upper)
    parts = [HEADER.pack(bits, *w.shape), scales.tobytes()]
    for i in range(0, len(codes), 1024):
        values = codes[i:i+1024]
        if bits == 8:
            parts.append(values.tobytes())
        elif bits == 4:
            parts.append((values[:, ::2] | (values[:, 1::2] << 4)).tobytes())
        else:
            for k in range(bits):
                parts.append(np.packbits((values >> k) & 1, bitorder="little").tobytes())
    return b"".join(parts)


def decode(data, shape):
    if len(data) < HEADER.size:
        raise ValueError("truncated header")
    bits, m, n = HEADER.unpack_from(data)
    pos = HEADER.size
    if bits == 0:
        if (m,) != tuple(shape) or n != 0 or len(data) != pos+4*m:
            raise ValueError("invalid raw vector")
        w = np.frombuffer(data, "<f4", m, pos).copy()
    else:
        if (m, n) != tuple(shape) or bits not in BITS or n % GROUP or min(m, n) < 1:
            raise ValueError("invalid matrix")
        count = m*n//GROUP
        if len(data) != pos + 2*count + m*n*bits//8:
            raise ValueError("payload length")
        scales = np.frombuffer(data, "<f2", count, pos).reshape(m, -1)
        pos += count*2
        codes = np.empty((m, n), np.uint8)
        for i in range(0, m, 1024):
            block = codes[i:i+1024]
            size = block.size
            raw = np.frombuffer(data, np.uint8, size*bits//8, pos)
            if bits == 8:
                block[:] = raw.reshape(block.shape)
            elif bits == 4:
                block[:, ::2] = (raw & 15).reshape(len(block), -1)
                block[:, 1::2] = (raw >> 4).reshape(len(block), -1)
            else:
                block.fill(0)
                for k, plane in enumerate(raw.reshape(bits, -1)):
                    block[:] |= np.unpackbits(plane, bitorder="little").reshape(block.shape) << k
            pos += raw.size
        w = restore(codes, scales, bits)
    if not np.isfinite(w).all():
        raise ValueError("nonfinite decoded values")
    return w


def allocate(damage, counts, target):
    """Exact multiple-choice knapsack for fixed group size and fixed directory costs."""
    if not counts or counts.keys() != damage.keys() or any(n <= 0 for n in counts.values()):
        raise ValueError("inconsistent matrix inventory")
    unit = reduce(math.gcd, counts.values())
    capacity = sum(counts.values())*target//unit
    if not isinstance(capacity, int) or not 0 < capacity <= 2_000_000:
        raise ValueError("invalid budget or too many states")
    # Sparse predecessor maps keep the small-model problem exact.
    dp = {0: 0.}
    steps = []
    for name, count in counts.items():
        nxt, back = {}, {}
        for bits, loss in sorted(damage[name].items()):
            if bits not in BITS or not math.isfinite(loss) or loss < 0:
                raise ValueError("invalid distortion")
            cost = bits*(count//unit)
            for used, err in dp.items():
                key = cost+used
                if key <= capacity and loss+err < nxt.get(key, math.inf):
                    nxt[key], back[key] = loss+err, (used, bits)
        dp = nxt
        steps.append((name, back))
    if not dp:
        raise ValueError("infeasible budget")
    used = min(dp, key=lambda k: (dp[k], k))
    plan = {}
    for name, back in reversed(steps):
        used, plan[name] = back[used]
    return plan
