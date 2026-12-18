"""Compare decoder outputs on one frozen diffusion latent, then retain lossless RGB."""
import gc
import json
from pathlib import Path
import subprocess
import sys
import time

import cv2 as cv
import numpy as np

from decoders import ASSETS, full_decode, load_probe, tiny_model, preview, read_latent, taehv
from projection import apply, fingerprint, score


def diagnostics(frames):
    y = np.stack([cv.cvtColor(a, cv.COLOR_RGB2GRAY) for a in frames]).astype(np.float32)
    def spatial(x):
        return .5*(abs(np.diff(x,axis=1)).mean((1,2))+abs(np.diff(x,axis=2)).mean((1,2)))
    edges = spatial(y)
    return dict(rgb_mean=frames.mean((0,1,2)).tolist(),
                opening_contrast_ratio=float(y[0].std()/np.median(y[3:].std((1,2)))),
                mean_absolute_frame_change=float(abs(np.diff(y,axis=0)).mean()),
                mean_gradient=float(edges.mean()),
                clipped_luma_fraction=float(((y<2)|(y>253)).mean()))


def encode(frames,path):
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24',
                    '-s','448x800','-r','10','-i','-','-an','-c:v','libx264','-threads','3',
                    '-crf','11','-pix_fmt','yuv420p','-movflags','+faststart',str(path)],
                   input=frames.tobytes(),check=True)



def previews(z):
    root = Path(__file__).resolve().parent
    for name in ('tiny','super'):
        if name=='tiny':
            net=tiny_model()
            delta=root/'weights/projection.npz'
        else:
            net=taehv.TAEHV(str(ASSETS/'taew2_2_super.safetensors')).eval().requires_grad_(False)
            delta=root/'weights/super.npz'
        for label in (name, name+'_adapted'):
            if label.endswith('_adapted'):
                apply(net,delta)
            start = time.monotonic()
            result=preview(net,z)
            elapsed=time.monotonic()-start
            print(label, result.shape, elapsed,flush=True)
            assert result.shape==(33,800,448,3)
            yield label,result,elapsed
        del net
        gc.collect()


def main():
    src, folder, mode = sys.argv[1:]
    src, out = Path(src),Path(folder)
    out.mkdir(exist_ok=True,parents=True)
    root = Path(__file__).resolve().parent
    original = load_probe(root.parent/'video3/fixtures/Boat_448.mp4', count=33)
    if mode=='full':
        z,target,elapsed,_=full_decode(src)
        print('full decode',elapsed,flush=True)
        gc.collect()
    elif mode=='preview':
        z=read_latent(src)
        target=None
    else:
        raise ValueError(mode)
    stats=dict(mode=mode, source_sha256=fingerprint(src), comparisons={})
    for name,frames,seconds in previews(z):
        info=dict(seconds=seconds,**diagnostics(frames))
        if name=='tiny':
            info['vs_archived_source']=score(frames,original)
        if mode=='preview':
            encode(frames,out/(name+'.mp4'))
            if name=='super_adapted':
                target=frames
                elapsed=seconds
        else:
            info['vs_full']=score(frames,target)
        stats['comparisons'][name]=info
    # teacher.npy is the lossless input for the subsequent shot-specific fit.
    # In preview mode this input is explicitly the adapted Super output.
    assert target is not None and target.shape==(33,800,448,3)
    np.save(out/'teacher.npy',target,allow_pickle=False)
    if mode=='full':
        encode(target,out/'Full_Wan.mp4')
    stats.update(teacher_sha256=fingerprint(out/'teacher.npy'),decode_seconds=elapsed,
                 selected_diagnostics=diagnostics(target))
    print(json.dumps(stats,indent=2),flush=True)
    (out/'decode.json').write_text(json.dumps(stats,indent=2)+chr(10))


if __name__=='__main__':
    main()
