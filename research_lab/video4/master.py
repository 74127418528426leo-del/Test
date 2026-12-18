"""Render the validated V4 branch from lossless RGB frames, then decode every frame."""
import json
from itertools import islice
from pathlib import Path
import subprocess
import sys

import cv2 as cv
import numpy as np

from adapt import load_frozen
from models import load
from precision import enhanced
from render import digest


def check(path, source, count):
    # Decode as RGB with explicit Rec.709 conversion before comparing colors.
    read = ['ffmpeg','-v','error','-xerror','-i',str(path),'-vf',
            'scale=in_color_matrix=bt709:in_range=tv:out_range=pc',
            '-f','rawvideo','-pix_fmt','rgb24','-']
    gradients, changes, drift = [], [], []
    last = None
    with subprocess.Popen(read,stdout=subprocess.PIPE) as proc:
        for i in range(count):
            buf = proc.stdout.read(1080*1920*3)
            rgb = np.frombuffer(buf,np.uint8).reshape(1920,1080,3)
            y = cv.cvtColor(rgb,cv.COLOR_RGB2GRAY).astype(np.float32)
            gradients.append(.5*(np.abs(np.diff(y,axis=0)).mean()+np.abs(np.diff(y,axis=1)).mean()))
            if last is not None:
                changes.append(float(np.abs(y-last).mean()))
            if i%3==0:
                # Center crop removes 20 output pixels at each side and
                # 40 top and bottom, corresponding to 8 and 16 source pixels.
                recovered = cv.resize(rgb,(432,768),interpolation=cv.INTER_AREA)
                truth = source[i//3,16:-16,8:-8]
                drift.append(float(abs(recovered.astype(np.float32)-truth).mean()))
            last=y
        assert not proc.stdout.read(1) and proc.wait()==0
    if min(changes) < .01 or min(gradients)<.1:
        raise ValueError('duplicate or flat frame in rendered sample')
    g=np.array(gradients)
    expected=np.interp(np.arange(count),np.arange(0,count,3),g[::3])
    mask=np.arange(count)%3!=0
    step=np.array(changes).reshape(-1,3)
    info=json.loads(subprocess.check_output([
        'ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'stream=width,height,nb_frames,duration,codec_name,avg_frame_rate,color_space,pix_fmt',
        '-of','json',str(path)]))['streams'][0]
    assert (int(info['nb_frames']),info['avg_frame_rate'],info['color_space'])==(count,'30/1','bt709')
    return dict(stream=info,sha256=digest(path),mean_anchor_gradient=float(g[::3].mean()),
                mean_triple_step_cv=float((step.std(1)/step.mean(1)).mean()),
                median_intermediate_gradient_deviation=float(np.median(abs(g[mask]/expected[mask]-1))),
                anchor_roundtrip_rgb_mae=float(np.mean(drift)),minimum_luma_change=min(changes))


def main():
    src,weights,dest=map(Path,sys.argv[1:])
    report=json.loads((weights/'adaptation.json').read_text())
    if digest(src)!=report['source_sha256']:
        raise ValueError('wrong scene for this adaptation')
    source=np.load(src,allow_pickle=False)
    assert source.shape==(33,800,448,3) and source.dtype==np.uint8
    frames=[cv.cvtColor(y,cv.COLOR_RGB2BGR) for y in source]
    detail,motion,head=load_frozen()
    load(detail,weights/'detail.npz')
    load(head,weights/'refiner.npz')
    count=3*(len(frames)-1)+1
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24',
         '-s','1080x1920','-r','30','-i','-','-an','-vf',
         'scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
         '-c:v','libx264','-threads','3','-preset','medium','-crf','12',
         '-movflags','+faststart',str(dest)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i, frame in enumerate(islice(enhanced(frames,detail,motion,head,1.),count)):
            assert frame.shape==(2000,1120,3)
            proc.stdin.write(frame[40:-40,20:-20].tobytes())
            if i%12==0:
                print('frame', i+1, flush=True)
        proc.stdin.close()
        assert proc.wait()==0
    proof=check(dest,source,count)
    print(proof,flush=True)
    dest.with_suffix('.json').write_text(json.dumps(proof,indent=2)+'\n')


if __name__=='__main__':
    main()
