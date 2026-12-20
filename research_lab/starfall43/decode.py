import json
import shutil
from pathlib import Path
import cv2 as cv
import numpy as np
import torch
from decoders import load_full,USE_BF16,to_pixels
import gc

work=Path('work')
m=json.loads((work/'meta.json').read_text())
z=np.load(work/'scene.npy',allow_pickle=False)
assert z.size==48*9*(m['H']//16)*(m['W']//16) and np.isfinite(z).all()
z=torch.from_numpy(z.reshape(1,48,9,m['H']//16,m['W']//16))
net,scale=load_full()
del net.encoder,net.conv1
net.encoder=torch.nn.Identity()
gc.collect()
with torch.inference_mode(),torch.autocast('cpu',enabled=USE_BF16,dtype=torch.bfloat16):
    decoded=net.decode(z,scale).float()
    assert torch.isfinite(decoded).all()
    frames=to_pixels((decoded[0].transpose(0,1)+1)/2)
assert frames.shape==(33,m['H'],m['W'],3)
x,y,w,h=[m[k] for k in ('x','y','w','h')]
import subprocess
rgb=np.ascontiguousarray(frames[:,y:y+h,x:x+w])
assert rgb.shape==(33,h,w,3)
subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-s',f'{w}x{h}','-pix_fmt','rgb24','-r','11','-i','-','-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2,format=yuv420p','-c:v','libx264','-crf','11','-movflags','+faststart','work/native.mp4'],input=rgb.tobytes(),check=True)
