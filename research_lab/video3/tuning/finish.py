"""Temporal finishing for V3. Operates on luminance, with no new texture source."""
import cv2 as cv
import numpy as np
import torch

from models import features, correction, fields, fuse, luma, motion_input, offsets, resize, warp
from evaluate import context

# Additional exponent on the temporal prior and local contrast strength.
CANDIDATES = ((0., 0.), (0., .55), (0., 1.), (.27, .55), (.27, 1.), (.47, 1.))


def plus_y(image, adjustment):
    if image.ndim == 3:
        adjustment = adjustment[..., None]
    return (image.astype(np.float32) + adjustment).round().clip(0, 255).astype(np.uint8)


def project(pred, source):
    # Restore agreement with the known input samples. Leave details that
    # vanish under area downsampling alone.
    low = resize(pred, source.shape[::-1], cv.INTER_AREA)
    drift = source.astype(np.float32) - low
    return pred + .85 * resize(drift, pred.shape[::-1]).clip(-6, 6)


def anchor(y, left, right, detail):
    base = resize(y, (y.shape[1]*5//2, y.shape[0]*5//2))
    return project(base+correction(detail, features(y, left, right)), y)


def reconstruct_anchors(frames, gray, detail):
    for i, (image, y) in enumerate(zip(frames, gray)):
        target = anchor(y, *context(gray, i), detail)
        up = resize(image, target.shape[::-1])
        yield plus_y(up, target-luma(up))


def energy(y):
    y = y.astype(np.float32)
    dx = np.abs(cv.Sobel(y, cv.CV_32F, 1, 0, ksize=1))
    dy = np.abs(cv.Sobel(y, cv.CV_32F, 0, 1, ksize=1))
    return cv.boxFilter(.25*(dx+dy), -1, (33, 33), borderType=cv.BORDER_REFLECT)


def adjust(frame, goal, strength):
    if not strength:
        return frame
    y = luma(frame).astype(np.float32)
    local = energy(y)
    gain = ((goal-local) / (local+.45)).clip(0, .46)
    gain = cv.GaussianBlur(gain, (13, 13), 3.)
    # Restore part of the missing high-frequency contrast, with a strict
    # per-pixel cap. Smooth regions and already sharp edges need no boost.
    band = y - cv.GaussianBlur(y, (13, 13), 2.3)
    return plus_y(frame, (strength*gain*band*1.3).clip(-9, 9))


@torch.inference_mode()
def alternatives(a, b, pair, high_a, high_b, net, t, candidates):
    x, _ = motion_input(a, b, pair, t)
    weight, delta = fuse(net(x[None]), x[None, 9])
    size = high_a.shape[1], high_a.shape[0]
    bias = resize(delta[0].numpy(), size, cv.INTER_LINEAR)
    scale = np.array([size[0] / a.shape[1], size[1] / a.shape[0]], np.float32)
    if high_a.ndim == 3:
        bias = bias[..., None]
    maps, accumulated = {}, {}
    for power, _ in candidates:
        if power not in maps:
            w = weight[0].numpy() * np.array([1-t, t]*3, np.float32)[:, None, None]**power
            maps[power] = w / w.sum(0, keepdims=True)
            accumulated[power] = bias.copy()
    goal = 0
    for k, offset in enumerate(offsets(pair, t)):
        field = resize(offset, size, cv.INTER_LINEAR) * scale
        image = (high_a, high_b)[k%2]
        sampled = warp(image, field, cv.INTER_CUBIC)
        if k in (2, 3):
            goal = goal + (1-t if k == 2 else t)*warp(energy(luma(image)), field)
        for power, w in maps.items():
            wk = resize(w[k], size, cv.INTER_LINEAR)
            if sampled.ndim == 3:
                wk = wk[..., None]
            accumulated[power] = accumulated[power] + sampled*wk
    result = {p: im.round().clip(0,255).astype(np.uint8) for p, im in accumulated.items()}
    return [adjust(result[p], goal, s) for p,s in candidates]


def finished(frames, detail, motion, profile):
    gray = list(map(luma, frames))
    hi = list(reconstruct_anchors(frames, gray, detail))
    for i, (a,b) in enumerate(zip(gray, gray[1:])):
        pair = fields(a, b)
        yield hi[i]
        for t in (1/3, 2/3):
            yield alternatives(a, b, pair, hi[i], hi[i+1], motion, t, [profile])[0]
    for _ in range(3):
        yield hi[-1]
