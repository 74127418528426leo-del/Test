"""Calibrate actual Wan 2.2 decoder parameters. No optimization on the final evaluation set."""
import base64
import hashlib
import json
import math
from pathlib import Path
import cv2 as cv
import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parent
TRACE = json.loads((ROOT/'history.json').read_text())
OUT = Path('fit')
# IDs are zero-based. Held-out paintings have no crops or frames in the training split.
SPLITS = {'train':[0,1,2,3,4,6,7,9,10,12,14,19], 'tune':[5,8,15], 'test':[11,13,16,17,18]}


def hash_tensor(a):
    return hashlib.sha256(a.detach().contiguous().cpu().float().numpy().tobytes()).hexdigest()


def read_trace(row):
    p = Path('archive') / row['trial'] / 'native.mp4'
    if hashlib.sha256(p.read_bytes()).hexdigest() != row['sha256']:
        raise ValueError('Prior clip failed integrity check')
    cap = cv.VideoCapture(str(p))
    frames = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(frame)
    cap.release()
    if len(frames)!=33:
        raise ValueError('Missing history frames')
    return frames


def examples(split):
    for i in SPLITS[split]:
        path = Path(f'research_lab/starfall60/ref{i:02}.jpg.b64')
        bgr = cv.imdecode(np.frombuffer(base64.b64decode(path.read_bytes(),validate=True),
                                        np.uint8),cv.IMREAD_COLOR)
        m = min(bgr.shape[:2])
        y, x = (bgr.shape[0]-m)//3, (bgr.shape[1]-m)//2
        im = cv.resize(bgr[y:y+m,x:x+m],(224,224),interpolation=cv.INTER_AREA)
        yield f'art-{i}', [im]
    for r in TRACE:
        # Never train on the winner or the independent pair. Replay errors in compression
        # of a rejected output, without treating the action it depicts as correct.
        if r['verdict']=='pass':
            continue
        group = ('test' if r['trial'].startswith('take-4-') else
                 'tune' if r['trial'] in ('take-3-Boat','take-3-Compass') else 'train')
        if group!=split:
            continue
        frames = read_trace(r)
        # Mine a contiguous 5-frame window in the high-change part of the action ROI.
        h,w = frames[0].shape[:2]
        center = {'Boat':(.46,.54),'Embrace':(.52,.37),'Compass':(.53,.45)}[r['scene']]
        x,y = int(w*center[0])-64,int(h*center[1])-64
        pieces = [im[y:y+128,x:x+128] for im in frames]
        change = [cv.absdiff(a,b).mean() for a,b in zip(pieces,pieces[1:])]
        start = max(range(3,29),key=lambda j:sum(change[j:j+4]))
        yield r['trial']+f'@{start}', pieces[start:start+5]


def features(x):
    # Basis for a constrained 3 x 3 x 3 convolution update. Current features,
    # 4-neighbour spatial differences and one-step causal differences.
    spatial = ((F.pad(x, (1,0,0,0))[...,:-1] + F.pad(x, (0,1,0,0))[...,1:] +
                F.pad(x, (0,0,1,0))[...,:-1,:] + F.pad(x, (0,0,0,1))[...,1:,:])*.25 - x)
    prev = F.pad(x,(0,0,0,0,1,0))[:,:,:-1]
    return torch.cat((x,spatial,prev-x),1)


def expand(coef, weight):
    # Exact linear map from basis coefficients into the pretrained kernel.
    delta = torch.zeros_like(weight,dtype=torch.float32)
    center, spatial, lag = coef.T.chunk(3,1)
    delta[:,:,2,1,1] = center-spatial-lag
    delta[:,:,1,1,1] = lag
    for i,j in [(0,1),(2,1),(1,0),(1,2)]:
        delta[:,:,2,i,j] = spatial*.25
    return delta


def flatten(t):
    return t[0].permute(1,2,3,0).contiguous().reshape(-1,t.shape[1])


def collect(net,scale,split):
    from wan_vae import patchify
    data = []
    head = net.decoder.head[-1]
    for name, frames in examples(split):
        value = np.ascontiguousarray(np.stack(frames)[:,:,:,::-1])
        target = torch.from_numpy(value).permute(3,0,1,2)[None].float()/127.5-1
        chunks = []
        handle = head.register_forward_pre_hook(lambda _,args: chunks.append(args[0].detach().float()))
        try:
            # Full precision feature extraction prevents quantization of small deltas.
            z = net.encode(target,scale)
            raw = net.decode(z,scale)
        finally:
            handle.remove()
        x = torch.cat(chunks,2)
        assert x.shape[2] == len(frames) and raw.shape == target.shape
        local = features(x)
        full_y = patchify(target,2)
        # Ignore the outer border of calibration crops.
        inside = (slice(None),slice(None),slice(None),slice(3,-3),slice(3,-3))
        a = flatten(local[inside])
        y = flatten(full_y[inside])
        y0 = flatten(patchify(raw,2)[inside])
        data.append((name,a,y0,y,z,target))
        print('Features',split,name,a.shape,flush=True)
    return data


def solve(data):
    n = data[0][1].shape[1]
    gram = torch.zeros(n,n,dtype=torch.float64)
    cross = torch.zeros(n,12,dtype=torch.float64)
    for tag,x,p,y,_,_ in data:
        # Hard pixel emphasis is capped. Art targets have larger influence than replays.
        residual = y-p
        difficulty = residual.abs().mean(1,keepdim=True)
        mass = 0.6 if tag.startswith('take-') else 1.
        w = ((.7+.3*(difficulty/(difficulty.mean()+1e-8)).clamp(0,2.5))*mass/len(x)).sqrt()
        a = x*w
        gram += (a.T@a).double()
        cross += (a.T@(residual*w)).double()
    unit = max(float(gram.diag().mean()),1e-8)
    for strength in [.01,.1,1.,5.]:
        penalty = torch.eye(n,dtype=gram.dtype)*strength*unit
        coef = torch.linalg.solve(gram+penalty,cross).float()
        yield strength,coef


def metrics(data,c):
    result = {}
    for name,x,p,y,_,_ in data:
        def mse(q):
            return float((q.clamp(-1,1)-y).square().mean())
        old, new = mse(p),mse(p + x@c)
        result[name] = dict(psnr_db_before=10*math.log10(4/old),
                            psnr_db_after=10*math.log10(4/new), gain_db=10*math.log10(old/new))
    return result


def mean_gain(m):
    return sum(r['gain_db'] for r in m.values())/len(m)


def verify_file(head, folder):
    info = json.loads((folder/'fit.json').read_text())
    if info['initial_sha256'] != hash_tensor(head.weight):
        raise ValueError('Checkpoint changed')
    delta = np.load(folder/'delta.npy',allow_pickle=False)
    if delta.shape != tuple(head.weight.shape) or not np.isfinite(delta).all():
        raise ValueError('Invalid adapter')
    t = torch.from_numpy(delta)
    if hash_tensor(t)!=info['delta_sha256'] or torch.norm(t)>torch.norm(head.weight)*.16:
        raise ValueError('Adapter outside limits')
    return t,info


@torch.no_grad()
def fit():
    from decoders import load_full
    from wan_vae import unpatchify
    OUT.mkdir(exist_ok=True)
    net,scale = load_full()
    head = net.decoder.head[-1]
    original = head.weight.detach().clone()
    assert original.shape[0]==12 and tuple(original.shape[-3:])==(3,3,3)
    training = collect(net,scale,'train')
    tuning = collect(net,scale,'tune')
    trials = []
    winner, best_gain = None, -math.inf
    for lam,coef in solve(training):
        step = expand(coef,original)
        coef *= min(1.,.15*float(original.norm())/max(float(step.norm()),1e-12))
        for fraction in (.25,.50,1.):
            c = coef*fraction
            perf = metrics(tuning,c)
            score = mean_gain(perf)
            trials.append(dict(ridge=lam,fraction=fraction,mean_gain_db=score))
            if score>best_gain:
                winner,best_gain = (c.clone(),trials[-1]),score
    c,config = winner
    delta = expand(c,original)
    assert delta.isfinite().all() and float(delta.norm()) > 0
    np.save(OUT/'delta.npy',delta.contiguous().numpy(),allow_pickle=False)
    record = dict(layer='decoder.head.2.weight',shape=list(delta.shape),
                  training=[s[0] for s in training], tuning=[s[0] for s in tuning],
                  train_samples=sum(len(s[1]) for s in training),
                  trials=trials,selected=config,initial_sha256=hash_tensor(original),
                  delta_sha256=hash_tensor(delta),relative_norm=float(delta.norm()/original.norm()),
                  changed_weights=int((original+delta!=original).sum()))
    # The choice is locked before the test partition is read.
    del training,tuning
    test = collect(net,scale,'test')
    head.weight.copy_(original+delta)
    record['adapted_sha256'] = hash_tensor(head.weight)
    results = metrics(test,c)
    for name,x,p,y,z,target in test:
        actual = net.decode(z,scale)
        from wan_vae import patchify
        q = flatten(patchify(actual,2)[:,:,:,3:-3,3:-3])
        err = float((q-(p+x@c)).abs().max())
        assert err < .002, (name,err)
        results[name]['max_replay_error'] = err
        before = float((p.clamp(-1,1)-y).square().mean())
        after = float((q.clamp(-1,1)-y).square().mean())
        results[name]['gain_db'] = 10*math.log10(before/after)
        results[name]['psnr_db_after'] = 10*math.log10(4/after)
    record['holdout'] = results
    record['gain_db'] = mean_gain(results)
    record['eligible'] = bool(best_gain>0 and record['gain_db']>0 and
                              min(r['gain_db'] for r in results.values()) > -.10 and
                              sum(r['gain_db']>0 for r in results.values()) >= 5)
    (OUT/'fit.json').write_text(json.dumps(record,indent=2,allow_nan=False)+'\n')
    head.weight.copy_(original)
    loaded,_ = verify_file(head,OUT)
    assert hash_tensor(head.weight+loaded)==record['adapted_sha256']
    print(json.dumps(record,indent=2))
    print('## Wan CPU decoder adaptation\n\nHeld-out reconstruction change **%+.4f dB**. '
          'Changed %d kernel coefficients. Eligible for generation tests **%s**. '
          'This measures reconstruction only.'%(record['gain_db'],record['changed_weights'],record['eligible']),
          file=open(__import__('os').environ.get('GITHUB_STEP_SUMMARY','/dev/null'),'a'))


if __name__=='__main__':
    fit()
