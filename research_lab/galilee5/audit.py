"""Independent vision checks. These are proxies, never a claim of correct anatomy."""
import hashlib
import os
import json
import sys
from pathlib import Path
import cv2 as cv
import numpy as np
import torch
from torch.nn import functional as F
import measure

HERE = Path(__file__).resolve().parent
PROMPTS = {
    'Compass': ['a woman holding up a round gold compass for a man to examine',
                'a man pointing at the compass in a woman’s hands',
                'two people standing still looking in the distance',
                'two people with empty hands in a night market'],
    'Boat': ['a person rowing a small boat with a wooden paddle in turquoise water',
             'two people in a moving rowboat, a wooden oar in the water and a trail of ripples',
             'two people sitting idle at a dock',
             'an empty motionless boat floating on a still lake'],
    'Embrace': ['two people hugging each other with arms wrapped around one another',
                'a woman and a man holding each other close in an embrace',
                'a couple standing side by side, arms down',
                'two people standing apart without touching'],
}
SAMPLES = [0,4,8,12,16,20,24,28,32]


class Judge:
    def __init__(self):
        folder = Path(os.environ['CLIP_ASSETS'])
        sys.path.insert(0,str(folder))
        from model import build_model
        from simple_tokenizer import SimpleTokenizer
        torch.set_num_threads(4)
        # The pinned OpenAI archive has been verified against the official digest.
        checkpoint = torch.jit.load(str(folder/'clip.pt'),map_location='cpu')
        self.model = build_model(checkpoint.state_dict()).float().eval().requires_grad_(False)
        del checkpoint
        tok = SimpleTokenizer()
        text = torch.zeros(len(PROMPTS)*4,77,dtype=torch.long)
        for i,p in enumerate([q for prompts in PROMPTS.values() for q in prompts]):
            ids = [49406]+tok.encode('a frame of a hand drawn anime, '+p)+[49407]
            text[i,:len(ids)] = torch.tensor(ids)
        self.text = F.normalize(self.model.encode_text(text),dim=-1).view(3,4,-1)

    @torch.no_grad()
    def embed(self,frames):
        rgb = np.stack([cv.resize(f,(224,224),interpolation=cv.INTER_AREA)[:,:,::-1]
                        for f in frames])
        x = torch.from_numpy(rgb).permute(0,3,1,2).float()/255
        x = (x-torch.tensor([.48145466,.4578275,.40821073])[None,:,None,None])/torch.tensor(
            [.26862954,.26130258,.27577711])[None,:,None,None]
        return F.normalize(torch.cat([self.model.encode_image(t) for t in x.split(10)]),dim=-1)

    def audit(self,scene,frames):
        source = measure.source(scene)
        ref = self.embed([source])
        full = self.embed([frames[i] for i in SAMPLES])
        sims = (full@ref.T)[:,0].numpy()
        text = full@self.text[list(PROMPTS).index(scene)].T
        margin = (text[:,:2].mean(1)-text[:,2:].mean(1)).numpy()*100
        # Preserve lost tracks as explicit coverage gaps.
        cv.setRNGSeed(7)
        _,_,(W,H),initial,region = measure.SHOTS[scene]
        h,w = round(288*H/W),288
        heads = np.array(initial)*[w,h]
        crops, idx = [], []
        wiggle = []
        for i,frame in enumerate(frames):
            curr = cv.resize(cv.cvtColor(frame,cv.COLOR_BGR2GRAY),(w,h),interpolation=cv.INTER_AREA)
            if i:
                heads,_ = measure.follow(prev,curr,heads,15 if scene=='Boat' else 20)
                wiggle.append(float(measure.box(cv.absdiff(prev,curr), region).mean()))
            prev = curr
            if i in SAMPLES:
                for k,center in enumerate(heads):
                    if center is None:
                        continue
                    p = (float(center[0]*W/w),float(center[1]*H/h))
                    box = 108 if scene=='Boat' else 152
                    crops.append(cv.getRectSubPix(frame,(box,box),p))
                    idx.append((i,k))
        em = self.embed(crops)
        matches = [float(em[j]@em[k]) for j,(i,k) in enumerate(idx) if i>0]
        # Explicit endpoint and repeated-window checks catch loops missed by frame hashes.
        sample = np.stack([cv.resize(f,(96,96),interpolation=cv.INTER_AREA).astype(np.int16) for f in frames])
        loop = min(float(np.mean(np.abs(sample[a:a+4]-sample[b:b+4])))
                   for a in range(0,24,2) for b in range(a+6,30,2))
        values = dict(scene_similarity=float(np.percentile(sims[1:],15)),
                      head_similarity=float(np.percentile(matches,20)) if matches else 0.,
                      head_coverage=len(matches)/16, action_margin=float(margin[3:].mean()),
                      action_delta=float(margin[-3:].mean()-margin[0]), window_distance=loop,
                      late_change=float(np.mean(wiggle[12:])))
        return {k:round(v,5) for k,v in values.items()}


def calibration():
    base = json.loads(Path('research_lab/galilee_rsi/baseline.json').read_text())
    history = json.loads((HERE/'history.json').read_text())
    judge = Judge()
    root = Path('calibration')
    root.mkdir(exist_ok=True)
    records = {}
    for name,record in [(s,base[s]) for s in ('Compass','Boat')]+[
            (q['trial'],q) for q in history if q['verdict']!='paired test']:
        s = record['scene']
        folder = 'action-'+str(measure.SHOTS[s][0]) if name==s else name
        path = Path('archive')/folder/'native.mp4'
        assert hashlib.sha256(path.read_bytes()).hexdigest()==record['sha256']
        frames = measure.load(s,path)
        checked = measure.evaluate(s,frames)
        record.update(flags=checked['flags'],unique=checked['unique'])
        record['vision'] = judge.audit(s,frames)
        print(name,record['vision'],flush=True)
        records[name] = record
    # Shortcuts must be rejected on the locked tests.
    ctrls = {}
    frames = measure.load('Embrace',Path('archive/action-1/native.mp4'))
    a = frames[0]
    h,w = a.shape[:2]
    for k,clip in [
            ('freeze',[a]*33),
            ('pan',[cv.warpAffine(a,np.float32([[1,0,i],[0,1,0]]),(w,h),borderMode=cv.BORDER_REFLECT) for i in range(33)]),
            ('blur',[cv.GaussianBlur(x,(17,17),3) for x in frames]),
            ('shuffle',[frames[i] for i in [0,*np.random.default_rng(42).permutation(np.arange(1,33))]])]:
        ctrls[k] = measure.evaluate('Embrace',clip)['flags']
    assert 'repeat or freeze' in ctrls['freeze'] and 'weak local action' in ctrls['pan']
    assert 'blur' in ctrls['blur'] and 'cut or severe discontinuity' in ctrls['shuffle']
    print('Negative controls',ctrls)
    (root/'calibration.json').write_text(json.dumps(dict(records=records,controls=ctrls),indent=2,allow_nan=False))


if __name__=='__main__':
    calibration()
