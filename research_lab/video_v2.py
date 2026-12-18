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
old=net
with np.load(Path(__file__).parent/'video_example/detail_weights.npz') as data:
    old.load_state_dict({k:torch.from_numpy(data[k]) for k in data.files})
def hp(y,s):
    y=y.astype('float32')
    return y-cv.GaussianBlur(y,(9,9),s)
def features(y):
    return torch.from_numpy(np.stack([hp(y,.8),hp(y,2)])).float()/32
def pair(y):
    y=y[:510,:285]
    low=resize(y,(114,204),cv.INTER_AREA)
    base=resize(low,(285,510))
    return features(low),torch.from_numpy(y.astype('float32')-base)[None]/32,base
pairs=[pair(y) for y in Y]
n=len(Y)
train=pairs[:n*2//3]
valid=pairs[len(train):n*5//6]
test=pairs[n*5//6:]
def conv(i,o):
    return nn.Conv2d(i,o,3,padding=1,padding_mode='reflect')
net=nn.Sequential(nn.PixelUnshuffle(2),conv(8,32),nn.LeakyReLU(.1),
    conv(32,32),nn.LeakyReLU(.1),conv(32,32),nn.LeakyReLU(.1),
    conv(32,25),nn.PixelShuffle(5))
opt=torch.optim.AdamW(net.parameters(),lr=.002)
schedule=torch.optim.lr_scheduler.CosineAnnealingLR(opt,1600,eta_min=.00008)
@torch.no_grad()
def score(part):
    err=[]
    for x,y,b in part:
        a=old(ten(hp(b,1.6)[None]))[0]*255
        v=torch.stack([net(x.flip(d)[None])[0].flip(d) for d in [[],[1],[2],[1,2]]]).mean(0)*32
        err.append([float(((y*32-z)**2).mean()) for z in
            [0,a,a.clamp(-14,14),v.clamp(-24,24),v.clamp(-48,48),v]])
    return (10*np.log10(255**2/np.mean(err,axis=0))).tolist()
best=-1
if len(sys.argv)>3:
    with np.load(sys.argv[3]) as d:
        state={k:torch.from_numpy(d[k]) for k in d.files}
    epoch=0
else:
    for step in range(1,1601):
        batch=[]
        for _ in range(12):
            x,y,_=train[rng.integers(len(train))]
            r,c=rng.integers([87,42])
            a=x[:,2*r:2*r+32,2*c:2*c+32]
            b=y[:,5*r:5*r+80,5*c:5*c+80]
            dims=[i for i in (1,2) if rng.random()<.5]
            batch.append((a.flip(dims),b.flip(dims)))
        x,y=map(torch.stack,zip(*batch))
        loss=(net(x)-y)[:,:,10:-10,10:-10].square().mean()
        opt.zero_grad();loss.backward();opt.step();schedule.step()
        if step%200==0:
            s=score(valid)
            print(step,s,flush=True)
            if max(s[3:5])>best:
                best=max(s[3:5]);epoch=step
                state={k:v.detach().clone() for k,v in net.state_dict().items()}
net.load_state_dict(state)
v=score(valid)
idx=3+int(v[4]>v[3])
limit=[24,48][idx-3]
s=score(test)
print(s,flush=True)
assert s[idx]>max(s[1:3])
np.savez(out/'v2.npz',**{k:t.numpy() for k,t in state.items()})
flow=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
xx,yy=np.meshgrid(np.arange(288,dtype=np.float32),np.arange(512,dtype=np.float32))
def warp(a,f,t):return cv.remap(a,xx-t*f[:,:,0],yy-t*f[:,:,1],cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
def motion(i,j):
    return flow.calc(Y[i],Y[j],None),flow.calc(Y[j],Y[i],None)
def mix(a,b,flows,t):
    return cv.addWeighted(warp(a,flows[0],t),1-t,warp(b,flows[1],1-t),t,0)
def psnr(a,b):return cv.PSNR(a,b)
options=[(1,8,4),(0,8,4),(0,12,4),(0,16,5)]
def setup(cfg):
    flow.setFinestScale(cfg[0]);flow.setPatchSize(cfg[1]);flow.setPatchStride(cfg[2])
def midpoints(cfg):
    setup(cfg)
    return [psnr(Y[i],mix(Y[i-1],Y[i+1],motion(i-1,i+1),.5)) for i in range(1,n-1,2)]
q=np.array([midpoints(c) for c in options])
cut=q.shape[1]*2//3
pick=int(q[:,:cut].mean(1).argmax())
setup(options[pick])
@torch.no_grad()
def upscale(im):
    base=resize(im,(720,1280))
    gray=cv.cvtColor(im,cv.COLOR_BGR2GRAY)
    x=features(gray)
    def predict(dims):
        return net(x.flip(dims)[None])[0].flip(dims)
    corr=torch.stack([predict(d) for d in [[],[1],[2],[1,2]]]).mean(0)[0]*32
    return np.clip(np.rint(base+corr.clamp(-limit,limit).numpy()[:,:,None]),0,255).astype('uint8')
dest=out/'Galilee_V2.mp4'
proc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','720x1280','-r','30','-i','-','-c:v','libx264','-threads','3','-crf','14','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],stdin=subprocess.PIPE)
last=-1
count=round(n*30/fps)
for k in range(count):
    x=min(n-1,k*fps/30);i=min(int(x),n-2);t=x-i
    if i!=last:fields=motion(i,i+1);last=i
    im=mix(frames[i],frames[i+1],fields,t)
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
assert len(decoded)==count and check.get(cv.CAP_PROP_FPS)==30
stats=dict(parameters=sum(p.numel() for p in net.parameters()),epoch=epoch,limit=limit,
    validation=v,test=s,selected_db=s[idx],v1_db=s[2],heldout=len(test),
    flow_config=options[pick],motion_test_db=q[:,cut:].mean(1).tolist(),
    sha256=hashlib.sha256(dest.read_bytes()).hexdigest())
print(stats)
(out/'v2.json').write_text(json.dumps(stats,indent=2)+'\n')
