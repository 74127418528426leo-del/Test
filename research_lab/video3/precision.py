"""Learn to correct the calibrated intermediate frames using multiple scales."""
import argparse
from functools import partial
import json
from pathlib import Path

import cv2 as cv
import numpy as np
import torch
from torch.nn import functional as F

from evaluate import degrade, measure, read
from models import (HERE, baseline, detail_model, fields, hp, load, luma,
                    motion_model, network, offsets, resize, save, warp)
from render import export, digest
from train import optimizer, update
from tuning.finish import alternatives, plus_y, reconstruct_anchors
from finalize import gradient

PROFILE = tuple(json.loads((HERE/'weights/profile.json').read_text())['selected'])
rng = np.random.default_rng(711)


def refiner():
    return network(10, 24, 2, 2, 1)


def residual_input(raw, a, b, pair, t):
    # All features derive from either visible endpoint or their interpolation.
    y = luma(raw).astype(np.float32)
    size = y.shape[::-1]
    scale = np.array([size[0]/pair[0].shape[1], size[1]/pair[0].shape[0]], np.float32)
    directions = offsets(pair, t)
    next(directions)
    next(directions)
    def aligned(image):
        uv = resize(next(directions), size, cv.INTER_LINEAR)*scale
        return warp(luma(image), uv, cv.INTER_CUBIC).astype(np.float32)
    u, v = aligned(a), aligned(b)
    if t > .5:
        u, v = v, u
    gap = np.abs(u-v)
    smooth = cv.GaussianBlur(gap, (13, 13), 2.5)
    x = np.stack([hp(y,.85), hp(y,2.), y-cv.GaussianBlur(y,(19,19),4.),
                  u-y, v-y, gap, smooth, hp(u,1.8), hp(v,1.8),
                  cv.boxFilter(y, -1, (9,9))-cv.boxFilter((u+v)*.5, -1, (9,9))])
    return torch.from_numpy(x.clip(-96,96)/32)


def interim(a, b, left, right, pair, net, t):
    raw = alternatives(a, b, pair, left, right, net, t, [PROFILE])[0]
    return raw, residual_input(raw, left, right, pair, t)


def make_examples(seq, detail, motion, native=False):
    hi, low = (seq,seq) if native else degrade(seq)
    for phase in range(3):
        use = low[phase::3]
        sr = use if native else list(reconstruct_anchors(use, use, detail))
        for i, (a,b) in enumerate(zip(use, use[1:])):
            pair = fields(a,b)
            for j in (1,2):
                raw, x = interim(a,b,sr[i],sr[i+1],pair,motion,j/3)
                target = hi[phase+3*i+j]
                yield x, raw, target


def patch(pool):
    x, pred, truth = pool[rng.integers(len(pool))]
    r, c = rng.integers([pred.shape[0]-47, pred.shape[1]-47])
    dims = [k for k in (1,2) if rng.random() < .5]
    crop = (slice(r,r+48),slice(c,c+48))
    images = torch.from_numpy(np.stack([pred[crop],truth[crop]]))/32
    return x[:, crop[0], crop[1]].flip(dims), images.flip(dims)


def predict(model, x):
    return .6*torch.tanh(model(x))


@torch.inference_mode()
def correction(model, x):
    h, w = x.shape[1:]
    padded = F.pad(x[None], (0,w%2,0,h%2), 'reflect')
    return (predict(model,padded)[0,0,:h,:w]*32).numpy()


def compare(pool, model, strength):
    truth = [y for _,_,y in pool]
    output = [plus_y(raw, strength*correction(model, x)) if strength else raw
              for x,raw,_ in pool]
    score = measure(output,truth)
    score['gradient_relative_mae'] = float(np.mean([
        abs(gradient(pred)-gradient(y))/(gradient(y)+1e-6) for pred,y in zip(output,truth)]))
    return score


def objective(s):
    return (s['ssim'] + .025*s['psnr_db'] - .002*s['edge_mae']
            - .06*s['gradient_relative_mae'])


def fit(seq, detail, motion, directory):
    train = list(make_examples(seq[:32], detail, motion))
    native = list(make_examples(seq[:32], detail, motion, True))
    val = list(make_examples(seq[32:40], detail, motion))
    print('training windows',len(train),len(native),'validation',len(val),flush=True)
    model = refiner()
    opt, scheduler = optimizer(model, 1600)
    initial = compare(val, model, 0)
    top, choice = -float('inf'), None
    path = directory/'refiner.npz'
    history = []
    for step in range(1,1601):
        x, images = map(torch.stack, zip(*(patch(native if rng.random() < .25 else train)
                                         for _ in range(12))))
        pred = (images[:,0:1]+predict(model,x))[:,:,6:-6,6:-6]
        truth = images[:,1:2,6:-6,6:-6]
        e = pred-truth
        loss = e.abs().mean() + .5*e.square().mean()
        # Match texture at patch scale while penalizing false edges.
        for dim in (2,3):
            dp, dy = pred.diff(dim=dim), truth.diff(dim=dim)
            texture = (dp.abs().mean((2,3))-dy.abs().mean((2,3))).abs().mean()
            loss = loss + .08*(dp-dy).abs().mean() + .24*texture
        update(model, opt, scheduler, loss)
        if step%400 == 0:
            for strength in (.5, 1.):
                stats = compare(val, model, strength)
                candidate = dict(step=step, strength=strength, metrics=stats)
                history.append(candidate)
                print(candidate,flush=True)
                if objective(stats)>top:
                    top,choice = objective(stats),candidate
                    save(model,path)
    load(model,path)
    result = dict(parameters=sum(p.numel() for p in model.parameters()),
                  validation_baseline=initial,history=history,chosen=choice,
                  better_on_validation=objective(choice['metrics'])>objective(initial))
    (directory/'selection.json').write_text(json.dumps(result,indent=2)+'\n')
    return model,choice['strength']


def enhanced(frames, detail, motion, model, strength):
    gray = list(map(luma, frames))
    hi = list(reconstruct_anchors(frames, gray, detail))
    for i, (a,b) in enumerate(zip(gray, gray[1:])):
        pair = fields(a,b)
        yield hi[i]
        for t in (1/3, 2/3):
            raw,x = interim(a,b,hi[i],hi[i+1],pair,motion,t)
            yield plus_y(raw,strength*correction(model,x))
    yield from [hi[-1]]*3


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--fit',action='store_true')
    mode.add_argument('--benchmark',action='store_true')
    args = parser.parse_args()
    out = args.output.parent
    out.mkdir(exist_ok=True, parents=True)
    frames = read(args.input)
    gray = list(map(luma, frames))
    detail, motion = detail_model(),motion_model()
    load(detail, HERE/'weights/detail.npz')
    load(motion, HERE/'weights/motion.npz')
    result = dict(source_sha256=digest(args.input),profile=PROFILE)
    if args.fit:
        assert result['source_sha256']=='aa1fa8e51c91c520c4907b28b28075617b2e1e45d7be43f456f09ae8714d411e'
        model,strength = fit(gray, detail, motion, out)
    else:
        model = refiner()
        load(model,HERE/'weights/refiner.npz')
        strength = json.loads((HERE/'weights/selection.json').read_text())['chosen']['strength']
    result['strength'] = strength
    if args.benchmark or args.fit:
        seq = gray[40:] if args.fit else gray
        pool = list(make_examples(seq, detail, motion))
        result['combined'] = compare(pool,model,strength)
        print(result,flush=True)
        del pool
        if args.benchmark:
            from finalize import assess
            result['metrics_before_refiner'] = assess(seq, baseline(), detail, motion, PROFILE)
    renderer = partial(enhanced, model=model, strength=strength)
    result['output'] = export(frames, args.output, detail, motion, renderer=renderer)
    args.output.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')


if __name__ == '__main__':
    main()
