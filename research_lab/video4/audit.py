"""Matched dynamic quality checks, specific to the fixed Galilee camera view."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path
import numpy as np


def audit(path):
    info = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=width,height,avg_frame_rate,color_space,nb_frames',
        '-of','json',str(path)]))['streams'][0]
    assert (info['width'],info['height'],info['avg_frame_rate'])==(1080,1920,'30/1')
    count = int(info['nb_frames'])
    if count not in (90,97,99):
        raise ValueError('expected a Galilee master or the 90-frame viewing copy')
    # All versions are compared from the seventh zero-based tick to tick 96.
    start = 0 if count == 90 else 7
    cmd = ['ffmpeg','-v','error','-xerror','-i',str(path),'-vf',
           f'trim=start_frame={start}:end_frame={start+90},scale=540:960:flags=area,format=rgb24',
           '-fps_mode','passthrough','-f','rawvideo','-']
    raw = subprocess.check_output(cmd)
    rgb = np.frombuffer(raw,np.uint8).reshape(90,960,540,3)
    steps, slopes = [], []
    last = None
    for image in rgb:
        y = image.astype(np.float32) @ np.array([.299,.587,.114],np.float32)
        slopes.append((abs(np.diff(y,axis=0)).mean()+abs(np.diff(y,axis=1)).mean())*.5)
        if last is not None:
            steps.append(float(abs(y-last).mean()))
        last=y
    # First visible anchor is at tick 9. Only complete triplets are scored.
    steps = np.array(steps)[2:].reshape(-1,3)
    g = np.array(slopes)[2:]
    idx = np.arange(0,len(g),3)
    goal = np.interp(np.arange(len(g)),idx,g[idx])
    mid = np.arange(len(g))%3!=0
    # Two unobstructed low-motion rectangles on the hills. Average absolute
    # RGB change between source times includes camera movement and lighting.
    hills = np.concatenate((rgb[2::3,158:262,20:90],
                            rgb[2::3,158:262,450:520]),axis=2).astype(np.float32)
    # Temporal color variation in the water is legitimate, so report luma
    # and red/blue versus green separately without labeling it a defect.
    sea = rgb[2::3,755:907,25:515].astype(np.float32)
    chroma = sea[:,:,:,[0,2]]-sea[:,:,:,1:2]
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),common_frames=90,
                anchor_count=len(idx), mean_anchor_gradient=float(g[idx].mean()),
                inserted_gradient_deviation=float(np.median(abs(g[mid]/goal[mid]-1))),
                mean_step_cv=float((steps.std(1)/steps.mean(1)).mean()),
                hill_rgb_change=float(abs(np.diff(hills,axis=0)).mean()),
                water_chroma_change=float(abs(np.diff(chroma,axis=0)).mean()),
                water_luma_change=float(abs(np.diff(sea.mean(3),axis=0)).mean()))


if __name__=='__main__':
    print(json.dumps({str(path):audit(path) for path in map(Path,sys.argv[1:])}, indent=2))
