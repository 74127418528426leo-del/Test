"""Inspect encoded video using FFmpeg and NumPy, independently of the ML code."""
import json
import hashlib
import subprocess
import sys
from pathlib import Path
import numpy as np


def decode(path, w, h):
    raw = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-xerror', '-i', str(path),
        '-vf', f'scale={w}:{h}:flags=area,format=gray', '-f', 'rawvideo', '-'
    ])
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w)


def probe(path):
    return json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_streams',
        '-of', 'json', str(path)
    ]))['streams'][0]


def inspect(source, encoded):
    original, stream = probe(source), probe(encoded)
    w, h = original['width'], original['height']
    width, height = stream['width'], stream['height']
    assert original['avg_frame_rate'] == '10/1' and stream['avg_frame_rate'] == '30/1'
    assert (width, height) in ((720, 1280), (1080, 1920))
    ref, rendered = decode(source, w, h), decode(encoded, width, height)
    assert len(rendered) == 3*len(ref)
    # Compute each frame independently to bound memory at 1080p.
    gradients, change, values = [], [], []
    prev = None
    for frame in rendered:
        x = frame.astype(np.float32)
        gradients.append(float((np.abs(np.diff(x, axis=0)).mean() +
                                np.abs(np.diff(x, axis=1)).mean())/2))
        if prev is not None:
            change.append(float(np.abs(x-prev).mean()))
        prev = x
        values.append(float(x.mean()))
    # Compare interpolated high-frequency energy with the expected linear
    # trend from its two endpoints. Deliberately omit the final held sample.
    g = np.array(gradients)
    expected = np.interp(np.arange(len(g)-2), np.arange(0,len(g),3), g[::3])
    mask = np.arange(len(expected)) % 3 != 0
    ratio = g[:-2][mask] / np.maximum(expected[mask], .01)
    step = np.array(change[:-2]).reshape(-1,3)
    results = dict(sha256=hashlib.sha256(encoded.read_bytes()).hexdigest(),
                   seconds=float(stream['duration']), width=width, height=height,
                   fps=stream['avg_frame_rate'], frames=len(rendered),
                   mean_anchor_gradient=float(g[::3].mean()),
                   mean_intermediate_gradient_ratio=float(ratio.mean()),
                   median_intermediate_gradient_deviation=float(np.median(abs(ratio-1))),
                   mean_triple_step_cv=float((step.std(1)/np.maximum(step.mean(1),.01)).mean()),
                   maximum_luma_step=float(abs(np.diff(values)).max()))
    assert min(gradients) > .1
    # The second source is center cropped. Compare geometry only in the
    # uncropped experiment, where area resizing maps to exact source pixels.
    if width*2 == w*5 and height*2 == h*5:
        recovered = decode(encoded, w, h)[::3].astype(np.float32)
        error = recovered-ref
        results['anchor_roundtrip_db'] = float(10*np.log10(255**2/np.square(error).mean()))
        results['anchor_roundtrip_mae'] = float(np.abs(error).mean())
        results['anchor_roundtrip_bias'] = float(error.mean())
    return results


if __name__ == '__main__':
    src, *outputs = map(Path, sys.argv[1:])
    print(json.dumps({p.name: inspect(src, p) for p in outputs}, indent=2))
