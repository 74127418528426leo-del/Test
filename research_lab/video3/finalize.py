"""Calibrate once on frames 33-40, then use a fixed profile for replay."""
import argparse
import functools
import json
from pathlib import Path

import numpy as np

from evaluate import (context, degrade, detail_test, detail_data, measure, motion_test,
                      read, report)
from models import (HERE, baseline, detail_model, fields, load, luma, motion_model, resize,
                    reconstruct, v2_mix)
from render import digest, export
from tuning.finish import CANDIDATES, alternatives, anchor, finished, reconstruct_anchors


def gradient(y):
    y = y.astype(np.float32)
    return float((np.abs(np.diff(y, axis=0)).mean() + np.abs(np.diff(y, axis=1)).mean())/2)


def compare(seq, old, detail, motion, profiles):
    hi, lo = degrade(seq)
    predictions = [[] for _ in range(len(profiles)+1)]
    target = []
    for phase in range(3):
        keep = lo[phase::3]
        large = list(reconstruct_anchors(keep, keep, detail))
        for i, (a, b) in enumerate(zip(keep, keep[1:])):
            pair = fields(a, b)
            for step in (1, 2):
                t = step/3
                target.append(hi[phase+3*i+step])
                predictions[0].append(reconstruct(v2_mix(a, b, pair, t), old, mode='v2'))
                for bucket, frame in zip(predictions[1:], alternatives(
                        a, b, pair, large[i], large[i+1], motion, t, profiles)):
                    bucket.append(frame)
    expected = np.array([gradient(x) for x in target])
    scores = []
    for bucket in predictions:
        q = measure(bucket, target)
        g = np.array([gradient(x) for x in bucket])
        q['gradient_relative_mae'] = float(np.mean(abs(g-expected)/(expected+1.e-6)))
        scores.append(q)
    return scores


def select(validation, old, detail, motion):
    scores = compare(validation, old, detail, motion, CANDIDATES)
    options = scores[1:]
    # Preserve structural similarity and PSNR while matching true gradients.
    peak = max(s['psnr_db'] for s in options)
    eligible = [i for i, s in enumerate(options) if s['psnr_db'] >= peak-.30]
    chosen = max(eligible, key=lambda i: options[i]['ssim']
                 - .12*options[i]['gradient_relative_mae'] - .0015*options[i]['edge_mae'])
    return dict(selected=CANDIDATES[chosen], v2=scores[0],
                alternatives=[dict(profile=p, **q) for p, q in zip(CANDIDATES, options)])


def assess(seq, old, detail, motion, profile):
    gt, low = degrade(seq)
    d = detail_test(list(detail_data(seq)), old, detail)
    projected = [anchor(y, *context(low, i), detail) for i,y in enumerate(low)]
    d['v3_projected'] = measure(projected, gt)
    err = np.stack(projected) - np.stack(gt)
    d['v3_projected']['temporal_difference_mae'] = float(np.abs(np.diff(err, axis=0)).mean())
    base, selected = compare(seq, old, detail, motion, [profile])
    return dict(detail=d, motion_only_before_finishing=motion_test(seq, motion, 3),
                combined=dict(v2=base, v3=selected))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--calibrate', action='store_true')
    mode.add_argument('--benchmark', action='store_true')
    args = parser.parse_args()
    frames = read(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    detail, motion = detail_model(), motion_model()
    load(detail, HERE/'weights/detail.npz')
    load(motion, HERE/'weights/motion.npz')
    result = dict(source_sha256=digest(args.input))
    if args.calibrate:
        assert result['source_sha256'] == 'aa1fa8e51c91c520c4907b28b28075617b2e1e45d7be43f456f09ae8714d411e'
        validation = select(list(map(luma,frames[32:40])), baseline(), detail, motion)
        result['validation'] = validation
        profile = validation['selected']
        print(validation, flush=True)
    else:
        profile = json.loads((HERE/'weights/profile.json').read_text())['selected']
    result['profile'] = profile
    engine = functools.partial(finished, profile=profile)
    result['output'] = export(frames, args.output, detail, motion, renderer=engine)
    if args.benchmark or args.calibrate:
        seq = list(map(luma, frames[40:] if args.calibrate else frames))
        result['metrics'] = assess(seq, baseline(), detail, motion, profile)
    print(json.dumps(result, indent=2))
    args.output.with_suffix('.json').write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    main()
