"""Render 30fps video using saved weights. Run with --benchmark for new sources."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import cv2 as cv
import numpy as np

from evaluate import context, read, report
from models import (HERE, baseline, detail_model, fields, load, luma, mix,
                    motion_model, reconstruct)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def render(frames, detail, motion):
    gray = list(map(luma, frames))
    hi = [reconstruct(a, detail, *context(gray, i)) for i, a in enumerate(frames)]
    for i, (a, b) in enumerate(zip(gray, gray[1:])):
        pair = fields(a, b)
        yield hi[i]
        for t in (1/3, 2/3):
            yield mix(motion, a, b, pair, t, hi[i], hi[i+1])
    # 10 fps source has a final 100 ms sample without a right endpoint.
    for _ in range(3):
        yield hi[-1]


def export(frames, path, detail, motion, renderer=render):
    size = (720, 1280) if frames[0].shape[0] == 512 else (1080, 1920)
    w, h = size
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24',
           '-s', f'{w}x{h}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-threads', '3',
           '-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p', '-movflags',
           '+faststart', str(path)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for index, image in enumerate(renderer(frames, detail, motion)):
            y, x = (image.shape[0]-h)//2, (image.shape[1]-w)//2
            assert x >= 0 and y >= 0
            proc.stdin.write(image[y:y+h, x:x+w].tobytes())
            if index % 30 == 0:
                print('encoded', index, flush=True)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('encoder failed')
    check = cv.VideoCapture(str(path))
    assert check.isOpened() and check.get(cv.CAP_PROP_FPS) == 30
    recent = []
    while True:
        ok, image = check.read()
        if not ok:
            break
        assert image.shape == (h, w, 3)
        recent.append(cv.resize(luma(image), (90, 160), interpolation=cv.INTER_AREA))
    check.release()
    assert len(recent) == 3*len(frames)
    assert len({a.tobytes() for a in recent[::3]}) == len(frames)
    return dict(width=w, height=h, fps=30, frames=len(recent), sha256=digest(path),
                median_contrast=float(np.median([a.std() for a in recent])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--weights', type=Path, default=HERE/'weights')
    parser.add_argument('--benchmark', action='store_true')
    args = parser.parse_args()
    frames = read(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    detail, motion = detail_model(), motion_model()
    load(detail, args.weights/'detail.npz')
    load(motion, args.weights/'motion.npz')
    result = dict(source_sha256=digest(args.input),
                  output=export(frames, args.output, detail, motion))
    if args.benchmark:
        result['metrics'] = report(frames, baseline(), detail, motion)
    print(json.dumps(result, indent=2))
    args.output.with_suffix('.json').write_text(json.dumps(result, indent=2)+'\n')


if __name__ == '__main__':
    main()
