import json
import shutil
from pathlib import Path
import cv2 as cv
import numpy as np
import torch
from decoders import ASSETS,taehv,preview
from projection import apply

work=Path('work')
m=json.loads((work/'meta.json').read_text())
z=np.load(work/'scene.npy',allow_pickle=False)
assert z.size==48*9*(m['H']//16)*(m['W']//16) and np.isfinite(z).all()
z=torch.from_numpy(z.reshape(1,48,9,m['H']//16,m['W']//16))
net=taehv.TAEHV(str(ASSETS/'taew2_2_super.safetensors')).eval().requires_grad_(False)
apply(net,Path('research_lab/video4/weights/super.npz'))
frames=preview(net,z)
assert frames.shape==(33,m['H'],m['W'],3)
x,y,w,h=[m[k] for k in ('x','y','w','h')]
np.save(work/'rgb.npy',np.ascontiguousarray(frames[:31,y:y+h,x:x+w,::-1]))
