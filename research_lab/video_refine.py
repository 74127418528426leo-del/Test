"""Self-supervised CPU refinement. Usage: python video_refine.py input.mp4 output_dir"""
import cv2 as cv, numpy as np, torch, sys, subprocess, json, hashlib
from torch import nn
from pathlib import Path
torch.manual_seed(17)
torch.set_num_threads(4)
cv.setNumThreads(3)
rng=np.random.default_rng(17)
src=Path(sys.argv[1])
out=Path(sys.argv[2])
out.mkdir(exist_ok=True,parents=True)
cap=cv.VideoCapture(str(src))
fps=cap.get(cv.CAP_PROP_FPS)
frames=[]
while True:
    ok,a=cap.read()
    if not ok: break
    frames.append(a)
assert 25<=len(frames)<=81 and frames[0].shape==(512,288,3) and 5<=fps<=24
Y=np.array([cv.cvtColor(a,cv.COLOR_BGR2GRAY) for a in frames])
def resize(a,wh,method=cv.INTER_CUBIC):return cv.resize(a,wh,interpolation=method)
def ten(a):return torch.from_numpy(np.ascontiguousarray(a)).float()[:,None]/255
def model():
    return nn.Sequential(nn.Conv2d(1,16,5,padding=2,padding_mode='reflect'),nn.ReLU(),
       nn.Conv2d(16,12,3,padding=1,padding_mode='reflect'),nn.ReLU(),
       nn.Conv2d(12,1,3,padding=1,padding_mode='reflect',bias=False))
net=model()
opt=torch.optim.Adam(net.parameters(),lr=.002)
def split(a):
    blur=cv.GaussianBlur(a.astype('float32'),(9,9),1.6)
    return a-blur
def pairs(y):
    x=resize(resize(y,(115,205),cv.INTER_AREA),(288,512))
    return np.stack((split(x),y.astype('float32')-x))
n=len(Y)
pairs_all=np.stack([pairs(y) for y in Y])
train=pairs_all[:n*2//3]
def evaluate(part):
    x,y=ten(part[:,0]),ten(part[:,1])
    with torch.no_grad():
        pred=torch.cat([net(b) for b in x.split(3)])
        return [round(float(-10*torch.log10(((y-pred*t)**2).mean())),4) for t in [0,.35,.65,1]]
best=-1
for step in range(401):
    p=[]
    for _ in range(12):
        i=rng.integers(len(train));r=rng.integers(464);c=rng.integers(240)
        p.append(train[i,:,r:r+48,c:c+48])
    p=np.stack(p)
    a,b=ten(p[:,0]),ten(p[:,1])
    loss=(net(a)[:,:,4:-4,4:-4]-b[:,:,4:-4,4:-4]).square().mean()
    opt.zero_grad();loss.backward();opt.step()
    if step in [49,149,299,400]:
        metrics=evaluate(pairs_all[n*2//3:n*5//6])
        if max(metrics)>best:
            best=max(metrics);strength=[0,.35,.65,1][metrics.index(best)]
            state={k:v.detach().clone() for k,v in net.state_dict().items()}
            epoch=step+1
        print(step,metrics,flush=True)
net.load_state_dict(state)
scores=evaluate(pairs_all[n*5//6:])
chosen=scores[[0,.35,.65,1].index(strength)]
if chosen<=scores[0]:strength=0
np.savez(out/'detail_weights.npz',**{k:v.numpy() for k,v in state.items()})
flow=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
xx,yy=np.meshgrid(np.arange(288,dtype=np.float32),np.arange(512,dtype=np.float32))
def warp(a,f,t):return cv.remap(a,xx-t*f[:,:,0],yy-t*f[:,:,1],cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
def motion(i,j):
    return flow.calc(Y[i],Y[j],None),flow.calc(Y[j],Y[i],None)
def mix(a,b,flows,t):
    return cv.addWeighted(warp(a,flows[0],t),1-t,warp(b,flows[1],1-t),t,0)
def psnr(a,b):return cv.PSNR(a,b)
# Withhold every other frame to select motion compensation vs simple blending.
quality=[]
for i in range(1,n-1,2):
    a,b=Y[i-1],Y[i+1]
    quality.append([psnr(Y[i],p) for p in [cv.addWeighted(a,.5,b,.5,0),mix(a,b,motion(i-1,i+1),.5)]])
q=np.mean(quality,axis=0)
@torch.no_grad()
def upscale(im):
    base=resize(im,(720,1280))
    gray=cv.cvtColor(base,cv.COLOR_BGR2GRAY)
    diff=net(ten(split(gray)[None]))[0,0].numpy()*255
    corr=np.clip(diff*strength,-14,14)
    return np.clip(np.rint(base+corr[:,:,None]),0,255).astype('uint8')
dest=out/'Galilee_720p24.mp4'
proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','720x1280','-r','24','-i','-','-c:v','libx264','-threads','3','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],stdin=subprocess.PIPE)
last=-1
count=round(n*24/fps)
for k in range(count):
    x=min(n-1,k*fps/24);i=min(int(x),n-2);t=x-i
    if i!=last:fields=motion(i,i+1);last=i
    im=mix(frames[i],frames[i+1],fields,t) if q[1]>q[0] else cv.addWeighted(frames[i],1-t,frames[i+1],t,0)
    proc.stdin.write(upscale(im).tobytes())
proc.stdin.close()
assert proc.wait()==0
check=cv.VideoCapture(str(dest))
decoded=[]
while True:
    ok,a=check.read()
    if not ok:break
    assert a.shape==(1280,720,3)
    decoded.append(resize(cv.cvtColor(a,cv.COLOR_BGR2GRAY),(72,128),cv.INTER_AREA))
assert len(decoded)==count and check.get(cv.CAP_PROP_FPS)==24
def delta(x):return float(np.median(np.abs(np.diff(np.asarray(x,dtype=float),axis=0)).mean((1,2))))
stats=dict(input_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),output_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
 parameters=sum(p.numel() for p in net.parameters()),updates=epoch,applied_strength=strength,heldout_frames=len(Y[n*5//6:]),
 bicubic_psnr_db=scores[0],candidate_psnr_db=chosen,blend_midpoint_db=q[0],flow_midpoint_db=q[1],frames=count,
 original_delta=delta([resize(y,(72,128),cv.INTER_AREA) for y in Y]),output_delta=delta(decoded))
print(stats)
(out/'metrics.json').write_text(json.dumps(stats,indent=2)+'\n')
