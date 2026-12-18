"""Fit two small networks. No test frame is used for gradient or model selection."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import torch

from evaluate import detail_data, read, report
from models import (baseline, correction, detail_model, fields, fuse, load, luma,
                    motion_input, motion_model, reflect, save)

rng = np.random.default_rng(3049)


def optimizer(model, steps):
    opt = torch.optim.AdamW(model.parameters(), lr=.0016, weight_decay=.0001)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(opt, steps, eta_min=.000045)
    return opt, scheduler


def update(model, opt, scheduler, loss):
    opt.zero_grad(set_to_none=True)
    loss.backward()
    torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0, error_if_nonfinite=True)
    opt.step()
    scheduler.step()


def detail_patch(data):
    x, y = data[rng.integers(len(data))]
    r, c = rng.integers([x.shape[1]//2-15, x.shape[2]//2-15])
    a = x[:, 2*r:2*r+32, 2*c:2*c+32]
    b = y[:, 5*r:5*r+80, 5*c:5*c+80]
    dims = [dim for dim in (1, 2) if rng.random() < .5]
    a = reflect(a, dims)
    if rng.random() < .5:
        a = a[[0, 1, 5, 6, 7, 2, 3, 4]]
    if rng.random() < .12:
        a[2:] = 0
    return a, b.flip(dims)


def fit_detail(train, val, path, steps=3200):
    net = detail_model()
    opt, sched = optimizer(net, steps)
    data = [(x, torch.from_numpy(y.astype(np.float32) - b)[None] / 32)
            for x, y, b in detail_data(train)]
    validation = list(detail_data(val))
    best, selected = math.inf, None
    for step in range(1, steps+1):
        x, target = map(torch.stack, zip(*(detail_patch(data) for _ in range(12))))
        error = (net(x) - target)[:, :, 10:-10, 10:-10]
        loss = error.square().mean() + .02 * error.abs().mean()
        update(net, opt, sched, loss)
        if step % 400 == 0:
            mse = np.mean([np.square(b+correction(net, u)-y).mean()
                           for u, y, b in validation])
            print('detail', step, 'validation dB', 10*math.log10(255**2/mse), flush=True)
            if mse < best:
                best, selected = mse, step
                save(net, path)
    load(net, path)
    return net, selected


def examples(seq, gaps):
    for gap in gaps:
        for i in range(len(seq)-gap):
            a, b = seq[i], seq[i+gap]
            pair = fields(a, b)
            for j in range(1, gap):
                x, samples = motion_input(a, b, pair, j/gap)
                y = torch.from_numpy(seq[i+j].astype(np.float32))
                yield torch.cat([x, samples, y[None]])


def motion_patch(data):
    tile = data[rng.integers(len(data))]
    r, c = rng.integers([tile.shape[1]-39, tile.shape[2]-39])
    a = tile[:, r:r+40, c:c+40]
    dims = [dim for dim in (1, 2) if rng.random() < .5]
    a = a.flip(dims)
    if rng.random() < .5:
        a = a[[1, 0, 3, 2, 5, 4, 7, 6, 8, 9, 11, 10, 13, 12, 15, 14, 16]]
        a[9].neg_()
    return a


def residual(net, batch):
    weights, delta = fuse(net(batch[:, :10]), batch[:, 9])
    return (batch[:, 10:16] * weights).sum(1) + delta - batch[:, 16]


def fit_motion(train, val, path, steps=1600):
    net = motion_model()
    opt, sched = optimizer(net, steps)
    data = list(examples(train, (2, 3)))
    validation = list(examples(val, (3,)))
    best, selected = math.inf, None
    for step in range(1, steps+1):
        batch = torch.stack([motion_patch(data) for _ in range(10)])
        e = residual(net, batch)[:, 6:-6, 6:-6] / 32
        loss = e.abs().mean() + .25*e.square().mean()
        loss = loss + .07 * (e.diff(dim=1).abs().mean() + e.diff(dim=2).abs().mean())
        update(net, opt, sched, loss)
        if step % 200 == 0:
            with torch.no_grad():
                errors = torch.cat([residual(net, a[None]) for a in validation])
                score = float(errors.abs().mean() + errors.square().mean()/128)
            print('motion', step, 'validation loss', score, flush=True)
            if score < best:
                best, selected = score, step
                save(net, path)
    load(net, path)
    return net, selected


def main(src, out):
    out.mkdir(exist_ok=True, parents=True)
    frames = read(src)
    assert len(frames) == 49 and frames[0].shape[:2] == (512, 288)
    gray = list(map(luma, frames))
    train, val = gray[:32], gray[32:40]
    detail, d = fit_detail(train, val, out/'detail.npz')
    motion, m = fit_motion(train, val, out/'motion.npz')
    result = dict(train=[1, 32], validation=[33, 40], test=[41, 49],
                  selected_steps=dict(detail=d, motion=m),
                  parameters={name: sum(p.numel() for p in net.parameters())
                              for name, net in [('detail', detail), ('motion', motion)]},
                  metrics=report(frames[40:], baseline(), detail, motion))
    print(json.dumps(result, indent=2), flush=True)
    (out/'holdout.json').write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
