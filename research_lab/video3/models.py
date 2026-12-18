"""Small, CPU-only temporal reconstruction and learned frame interpolation models."""
from functools import lru_cache
from pathlib import Path

import cv2 as cv
import numpy as np
import torch
from torch import nn

cv.setNumThreads(3)
torch.set_num_threads(4)
torch.manual_seed(3049)
HERE = Path(__file__).resolve().parent


def conv(cin, cout):
    return nn.Conv2d(cin, cout, 3, padding=1, padding_mode="reflect")


def baseline():
    layers = nn.Sequential(nn.PixelUnshuffle(2), conv(8, 32), nn.LeakyReLU(.1),
                           conv(32, 32), nn.LeakyReLU(.1), conv(32, 32),
                           nn.LeakyReLU(.1), conv(32, 25), nn.PixelShuffle(5))
    load(layers, HERE.parent / "video_example/v2.npz")
    return layers


def load(net, path):
    with np.load(path, allow_pickle=False) as d:
        net.load_state_dict({k: torch.from_numpy(d[k]) for k in d.files})
    net.eval()


def save(net, path):
    np.savez(path, **{k: v.detach().numpy() for k, v in net.state_dict().items()})


class Block(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.layers = nn.Sequential(conv(width, width), nn.LeakyReLU(.1),
                                    conv(width, width))

    def forward(self, x):
        return x + .3 * self.layers(x)


def network(channels, width, blocks, factor, outputs):
    return nn.Sequential(nn.PixelUnshuffle(2), conv(channels * 4, width),
                         nn.LeakyReLU(.1), *[Block(width) for _ in range(blocks)],
                         conv(width, factor * factor * outputs), nn.PixelShuffle(factor))


def detail_model():
    return network(8, 48, 3, 5, 1)


def motion_model():
    # Six color weights, plus one small, bounded luminance residual.
    return network(10, 24, 2, 2, 7)


def luma(frame):
    return cv.cvtColor(frame, cv.COLOR_BGR2GRAY) if frame.ndim == 3 else frame


def hp(y, sigma):
    y = y.astype(np.float32)
    return y - cv.GaussianBlur(y, (9, 9), sigma)


def resize(a, size, algorithm=cv.INTER_CUBIC):
    return cv.resize(a, size, interpolation=algorithm)


@lru_cache(8)
def grid(h, w):
    return np.stack(np.meshgrid(np.arange(w), np.arange(h)), axis=2).astype(np.float32)


def warp(frame, offset, algorithm=cv.INTER_LINEAR):
    coords = grid(*frame.shape[:2]) + offset
    return cv.remap(frame, coords, None, algorithm, borderMode=cv.BORDER_REFLECT)


def flow(a, b, patch=16):
    model = cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
    model.setFinestScale(0)
    model.setPatchSize(patch)
    model.setPatchStride(5 if patch == 16 else 3)
    return model.calc(a, b, None)


def neighbor(y, z):
    # Signed channels keep track of subpixel sampling phase. Reject mismatches
    # using both forward/backward agreement and photometric error.
    if z is None:
        return np.zeros((3, *y.shape), np.float32)
    f, b = flow(y, z, 12), flow(z, y, 12)
    cycle = np.square(f + warp(b, f)).sum(2)
    diff = warp(z.astype(np.float32), f, cv.INTER_CUBIC) - y
    reliability = 1 / (1 + cycle / 1.5 + (diff / 18)**2)
    d = reliability * diff / 16
    phase = np.sin(f * (2 * np.pi))
    return np.stack([d, d * phase[..., 0], d * phase[..., 1]])


def features(y, left=None, right=None):
    return torch.from_numpy(np.concatenate([
        np.stack([hp(y, .8), hp(y, 2)]) / 32,
        neighbor(y, left), neighbor(y, right)
    ]))


def reflect(x, dims):
    # x is CHW. Phase in x changes sign on horizontal flips, y on vertical.
    y = x.flip(dims)
    if 1 in dims:
        y[4].neg_()
        y[7].neg_()
    if 2 in dims:
        y[3].neg_()
        y[6].neg_()
    return y


@torch.inference_mode()
def correction(net, x, mode="v3"):
    if mode == "v2":
        x = x[:2]
    elif mode == "no_neighbors":
        x = x.clone()
        x[2:] = 0
    result = 0
    for dims in ([], [1], [2], [1, 2]):
        u = x.flip(dims) if mode == "v2" else reflect(x, dims)
        result = result + net(u[None])[0].flip(dims)[0]
    return (result * 8).clamp(-48, 48).numpy()


def reconstruct(frame, net, left=None, right=None, mode="v3"):
    h, w = frame.shape[:2]
    delta = correction(net, features(luma(frame), left, right), mode)
    base = resize(frame, (w * 5 // 2, h * 5 // 2))
    result = base + (delta[:, :, None] if frame.ndim == 3 else delta)
    return np.rint(result).clip(0, 255).astype(np.uint8)


def fields(a, b):
    return flow(a, b), flow(b, a), flow(a, b, 8), flow(b, a, 8)


def v2_mix(a, b, pair, t):
    return cv.addWeighted(warp(a, -t * pair[0]), 1-t,
                          warp(b, -(1-t) * pair[1]), t, 0)


def offsets(pair, t):
    # V2's direct field and two symmetric, inverse-mapped alternatives.
    f, b, fine_f, fine_b = pair
    yield -t * f
    yield -(1-t) * b
    for forward, backward in ((f, b), (fine_f, fine_b)):
        v = (1-t) * forward - t * backward
        for _ in range(2):
            v = (1-t) * warp(forward, -t*v) - t * warp(backward, (1-t)*v)
        yield -t * v
        yield (1-t) * v


def motion_input(a, b, pair, t):
    samples = np.stack([warp((a, b)[i % 2], u, cv.INTER_CUBIC)
                        for i, u in enumerate(offsets(pair, t))]).astype(np.float32)
    center = (1-t)*samples[0] + t*samples[1]
    x = np.concatenate([(samples-center)/48, np.stack([
        hp(samples[0], 1)/32, hp(samples[1], 1)/32, hp(center, 2)/32,
        np.full_like(center, 2*t-1)
    ])])
    return torch.from_numpy(x), torch.from_numpy(samples)


def fuse(pred, time):
    # The temporal prior makes endpoints dominant at small separations.
    t = (time + 1) / 2
    prior = torch.stack([1-t, t] * 3, dim=1)
    weights = torch.softmax(pred[:, :6] + prior.clamp_min(1e-6).log(), dim=1)
    delta = 8 * torch.tanh(pred[:, 6]) * (4 * t * (1-t))
    return weights, delta


@torch.inference_mode()
def mix(net, a, b, pair, t, high_a=None, high_b=None):
    x, samples = motion_input(a, b, pair, t)
    w, d = fuse(net(x[None]), x[None, 9])
    if high_a is None:
        return (w[0] * samples).sum(0).add(d[0]).round().clamp(0, 255).byte().numpy()
    h, width = high_a.shape[:2]
    size = (width, h)
    scale = np.array([width / a.shape[1], h / a.shape[0]], np.float32)
    out = resize(d[0].numpy(), size, cv.INTER_LINEAR)
    if high_a.ndim == 3:
        out = out[:, :, None]
    for i, u in enumerate(offsets(pair, t)):
        uv = resize(u, size, cv.INTER_LINEAR) * scale
        image = warp((high_a, high_b)[i % 2], uv, cv.INTER_CUBIC)
        weight = resize(w[0, i].numpy(), size, cv.INTER_LINEAR)
        out = out + image * (weight[:, :, None] if image.ndim == 3 else weight)
    return np.rint(out).clip(0, 255).astype(np.uint8)
