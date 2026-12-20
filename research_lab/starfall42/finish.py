"""V4.1. Interpolate inside a shot only, with bidirectional consistency checks."""
import cv2 as cv
import numpy as np
import sys
from pathlib import Path
cv.setNumThreads(2)

def smooth(frames):
    h,w=frames[0].shape[:2]
    y,x=np.indices((h,w),dtype=np.float32)
    engine=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
    def warp(a,f,t):
        return cv.remap(a,x+t*f[:,:,0],y+t*f[:,:,1],cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT_101)
    def reliable(f,g):
        err=np.linalg.norm(f+warp(g,f,1),axis=2)
        return cv.GaussianBlur(np.clip(1-err/(2+.08*np.linalg.norm(f,axis=2)),0,1),(7,7),1.5)
    for a,b in zip(frames,frames[1:]):
        yield a
        l,r=[cv.cvtColor(i,cv.COLOR_BGR2GRAY) for i in (a,b)]
        if cv.absdiff(l,r).mean()>46:
            yield a
            yield b
            continue
        f,g=engine.calc(l,r,None),engine.calc(r,l,None)
        ca,cb=reliable(f,g),reliable(g,f)
        for t in (1/3,2/3):
            u=warp(a,f,-t)
            v=warp(b,g,t-1)
            # Prefer the nearer sample in occlusions or mismatched line art.
            err=cv.cvtColor(cv.absdiff(u,v),cv.COLOR_BGR2GRAY)
            trust=np.minimum(warp(ca,f,-t),warp(cb,g,t-1))*np.clip(1-err.astype(np.float32)/55,0,1)
            weight=trust*t+(1-trust)*float(t>.5)
            yield cv.convertScaleAbs(u+(v.astype(np.float32)-u)*weight[:,:,None])

def grade(frames,ref):
    # Limit cumulative saturation and contrast drift with a bounded, shot-wide correction.
    src=np.concatenate([a[::6,::6] for a in frames[1:]],axis=0)
    def stats(a):
        lab=cv.cvtColor(a,cv.COLOR_BGR2LAB).astype(np.float32)
        return lab.reshape(-1,3).mean(0),lab.reshape(-1,3).std(0)
    mean,std=stats(src)
    target,spread=stats(ref)
    gain=np.clip(spread/(std+1e-4),[.86,.80,.80],[1.08,1.02,1.02])
    offset=np.clip(target-mean,-9,9)
    lut=np.clip((np.arange(256)[:,None]-mean)*gain+mean+offset,0,255).round().astype(np.uint8)
    for i,a in enumerate(frames):
        if i==0:
            yield ref
            continue
        lab=cv.cvtColor(a,cv.COLOR_BGR2LAB)
        corrected=cv.cvtColor(cv.LUT(lab,lut.reshape(256,1,3)),cv.COLOR_LAB2BGR)
        yield cv.addWeighted(a,.3,corrected,.7,0)

if __name__=='__main__':
    import json
    root=Path('work')
    m=json.loads((root/'meta.json').read_text())
    x,y,w,h=[m[k] for k in ('x','y','w','h')]
    ref=cv.imread(str(root/'reference.png'))[y:y+h,x:x+w]
    frames=np.load(root/'rgb.npy',allow_pickle=False)
    assert frames.shape==(31,h,w,3)
    graded=list(grade(frames,ref))
    pad=cv.copyMakeBorder(graded[-1],y,m['H']-h-y,x,m['W']-w-x,cv.BORDER_REFLECT_101)
    assert cv.imwrite(str(root/'reference.png'),pad)
    from identity import Guard
    shot=int(sys.argv[1])
    original=cv.imread(str(root/'original.png'))[y:y+h,x:x+w]
    anchor=int((root/'anchor').read_text())
    guard=Guard(original,shot,[1,1.04,1.12,1.14,1.03,1.06,1.10,1.15,1.02,1][anchor])
    scores=[]
    for a in smooth(graded):
        im,q=guard.apply(a.copy())
        if q: scores.append(min(q))
        sys.stdout.buffer.write(im.tobytes())
    flag=root/'reject'
    flag.unlink(missing_ok=True)
    if scores and np.median(scores[-15:])<.81:
        flag.touch()
    print('shot',shot,'tracked regions',len(guard.points),'reset',flag.exists(),file=sys.stderr)
