"""Paired, scene-local benchmarks. Fit and evaluation windows must be disjoint."""
import numpy as np
import cv2 as cv
from models import (features, correction, resize, fields, v2_mix, mix,
                    reconstruct, luma)


def read(path):
    cap = cv.VideoCapture(str(path))
    assert cap.isOpened() and abs(cap.get(cv.CAP_PROP_FPS) - 10) < .001
    frames = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if frame.shape[:2] not in ((512, 288), (800, 448)):
            raise ValueError("Unsupported source dimensions")
        frames.append(frame)
    cap.release()
    if not 8 <= len(frames) <= 81:
        raise ValueError("Expected a single 8-81 frame shot")
    return frames


def degrade(seq):
    # Same exact 5:2 crop as the V2 benchmark. No target data enter flow.
    h, w = seq[0].shape
    h, w = h // 5 * 5, w // 5 * 5
    hi = [np.ascontiguousarray(y[:h, :w]) for y in seq]
    lo = [resize(y, (w*2//5, h*2//5), cv.INTER_AREA) for y in hi]
    return hi, lo


def context(seq, i):
    return seq[i-1] if i else None, seq[i+1] if i+1 < len(seq) else None


def detail_data(seq):
    hi, lo = degrade(seq)
    for i, (y, x) in enumerate(zip(hi, lo)):
        base = resize(x, y.shape[::-1])
        yield features(x, *context(lo, i)), y, base


def ssim(a, b):
    def smooth(x):
        return cv.GaussianBlur(x, (11, 11), 1.5)
    u, v = smooth(a), smooth(b)
    c1, c2 = 2.55**2, 7.65**2
    contrast = (2*(smooth(a*b)-u*v)+c2) / (smooth(a*a)+smooth(b*b)-u*u-v*v+c2)
    return float(np.mean(((2*u*v + c1) / (u*u+v*v+c1) * contrast)[5:-5, 5:-5]))


def measure(predictions, truths):
    # Pooled luma error, mean frame SSIM, and MAE on strong reference edges.
    assert len(predictions) == len(truths) and len(truths)
    results = []

    for prediction, truth in zip(predictions, truths):
        a, b = prediction.astype(np.float32), truth.astype(np.float32)
        err = a-b
        gx, gy = (cv.Sobel(b, cv.CV_32F, i, 1-i, ksize=3) for i in (0, 1))
        edge = cv.magnitude(gx, gy) >= 96
        results.append([np.square(err).mean(), np.abs(err).mean(), ssim(a, b),
                        np.abs(err[edge]).mean() if edge.any() else 0])
    mse, mae, structural, edge_mae = np.mean(results, axis=0, dtype=np.float64)
    return dict(n=len(results), psnr_db=float(10*np.log10(255**2 / max(1.e-10, mse))),
                mae=float(mae), ssim=float(structural), edge_mae=float(edge_mae))


def detail_test(data, old, detail):
    signals = {k: [] for k in ('bicubic', 'v2', 'v3_center_only', 'v3')}
    gt = []
    for x, y, base in data:
        gt.append(y)
        signals['bicubic'].append(base.astype(np.float32))
        for label, net, mode in [('v2', old, 'v2'), ('v3_center_only', detail, 'no_neighbors'),
                                 ('v3', detail, 'v3')]:
            signals[label].append(base + correction(net, x, mode))
    result = {}
    for label, frames in signals.items():
        result[label] = measure(frames, gt)
        residuals = np.stack(frames)-np.stack(gt)
        result[label]['temporal_difference_mae'] = float(np.abs(np.diff(residuals, axis=0)).mean())
    return result


def intervals(length, gap):
    for i in range(length - gap):
        for j in range(1, gap):
            yield i, i+gap, i+j, j/gap


def motion_test(seq, motion, gap):
    last = None
    base, pred, gt = [], [], []
    for i, k, j, t in intervals(len(seq), gap):
        a, b = seq[i], seq[k]
        if last != i:
            pair = fields(a, b)
            last = i
        gt.append(seq[j])
        base.append(v2_mix(a, b, pair, t))
        pred.append(mix(motion, a, b, pair, t))
    return dict(v2=measure(base, gt), v3=measure(pred, gt))


def end_to_end(seq, old, detail, motion):
    # Simulate the actual 10 -> 30 fps task. Only every third low frame is
    # visible within each phase. All estimates of a missing target exclude it.
    hi, lo = degrade(seq)
    base, pred, gt = [], [], []
    for phase in range(3):
        keep = lo[phase::3]
        sr = [reconstruct(a, detail, *context(keep, j)) for j, a in enumerate(keep)]
        for j in range(len(keep)-1):
            i = phase+3*j
            a, b = keep[j], keep[j+1]
            pair = fields(a, b)
            for step in (1, 2):
                t = step / 3
                base.append(reconstruct(v2_mix(a, b, pair, t), old, mode="v2"))
                pred.append(mix(motion, a, b, pair, t, sr[j], sr[j+1]))
                gt.append(hi[i+step])
    return dict(v2=measure(base, gt), v3=measure(pred, gt))


def report(frames, old, detail, motion):
    seq = [luma(x) for x in frames]
    return dict(detail=detail_test(list(detail_data(seq)), old, detail),
                halves=motion_test(seq, motion, 2),
                thirds=motion_test(seq, motion, 3),
                combined=end_to_end(seq, old, detail, motion))
