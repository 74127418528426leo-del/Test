from pathlib import Path
import sys
import cv2 as cv
import numpy as np
from decoders import ASSETS,taehv,read_latent,preview
from projection import apply
i=int(sys.argv[1])
net=taehv.TAEHV(str(ASSETS/'taew2_2_super.safetensors')).eval().requires_grad_(False)
apply(net,Path('research_lab/video4/weights/super.npz'))
frames=preview(net,read_latent('scene.npy'))
assert frames.shape==(33,800,448,3)
for n,frame in enumerate(frames):
    frame=frame[64:736]
    if n==0:
        frame=cv.cvtColor(cv.imread('reference.png')[64:736],cv.COLOR_BGR2RGB)
    cv.imwrite(f'frames/{n:03}.png',cv.cvtColor(frame,cv.COLOR_RGB2BGR))
