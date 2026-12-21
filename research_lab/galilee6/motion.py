"""Causal V-JEPA 2 prediction followed by independent full-window observation."""
import hashlib
import json
import os
from pathlib import Path
import time
import cv2 as cv
import numpy as np
import torch
import torch.nn.functional as F

ROOT=Path(__file__).resolve().parent
WINDOWS=(0,8,17)
REGIONS={'Boat':(.05,.25,.83,.91),'Compass':(.14,.1,.85,.75),'Embrace':(.13,.08,.88,.85)}


class Motion:
    def __init__(self):
        from transformers import VJEPA2Model
        torch.set_num_threads(4)
        cv.setNumThreads(1)
        self.net,info=VJEPA2Model.from_pretrained(os.environ['JEPA_DIR'],local_files_only=True,
                       use_safetensors=True,output_loading_info=True,attn_implementation='sdpa')
        if info['missing_keys'] or info['mismatched_keys']:
            raise ValueError(str(info)[:500])
        self.net.eval().requires_grad_(False)
        c=self.net.config
        assert c.crop_size==256 and c.patch_size==16 and c.tubelet_size==2
        self.ctx=torch.arange(1024)[None]
        self.future=torch.arange(1024,2048)[None]

    def forecast(self,context):
        assert context.shape==(1,8,3,256,256)
        states=self.net.get_vision_features(context)
        return self.net.predictor(encoder_hidden_states=states,context_mask=[self.ctx],
                                  target_mask=[self.future]).last_hidden_state

    @torch.inference_mode()
    def evaluate(self,scene,bgr,starts=WINDOWS):
        assert len(bgr)==33
        frames=np.stack([cv.resize(f,(256,256),interpolation=cv.INTER_AREA)[:,:,::-1] for f in bgr])
        x=torch.from_numpy(frames).float()/255.
        x=((x-torch.tensor([.485,.456,.406]))/torch.tensor([.229,.224,.225])).permute(0,3,1,2).contiguous()
        left,top,right,bottom=[round(16*a) for a in REGIONS[scene]]
        rows=[]
        for i in starts:
            # No bidirectional leakage. The forecast call receives only eight real frames.
            pred=self.forecast(x[None,i:i+8])
            truth=self.net.get_vision_features(x[None,i:i+16])[:,1024:]
            assert truth.shape==pred.shape==(1,1024,1024)
            sims=F.cosine_similarity(pred.float(),truth.float(),dim=-1).reshape(4,16,16)
            assert torch.isfinite(sims).all()
            rows.append([int(i),round(float(sims.mean()),7),
                         round(float(sims[:,top:bottom,left:right].mean()),7)])
        return dict(windows=rows,global_cos=round(float(np.mean([r[1] for r in rows])),7),
                    action_cos=round(float(np.mean([r[2] for r in rows])),7))


def calibration():
    import measure
    meta=json.loads((ROOT/'fixtures.json').read_text())
    judge=Motion()
    root=Path('results')
    root.mkdir(exist_ok=True)
    data={}
    for name,f in meta.items():
        p=Path('archive')/f['src']/f['file']
        assert hashlib.sha256(p.read_bytes()).hexdigest()==f['sha']
        scene=f['scene']
        frames=measure.load(scene,p)
        t=time.time()
        item=judge.evaluate(scene,frames)
        if name==scene:
            for kind,clip in [('shuffle',[frames[i] for i in np.random.default_rng(42).permutation(33)]),
                              ('freeze',[frames[0]]*33)]:
                item[kind]=judge.evaluate(scene,clip,starts=(0,) if kind=='freeze' else WINDOWS)
            item['reject_freeze']=measure.evaluate(scene,[frames[0]]*33)['flags']
            assert 'repeat or freeze' in item['reject_freeze']
        item['seconds']=round(time.time()-t,2)
        data[name]=item
        print(name,item,flush=True)
        (root/'calibration.json').write_text(json.dumps(data,indent=1,allow_nan=False))
    wins=sum(data[s]['action_cos']>data[s]['shuffle']['action_cos'] for s in REGIONS)
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as out:
        print('## V-JEPA 2 CPU calibration\n\nOrdered beats shuffled on',wins,'of 3 reference clips. Freeze guard rejects all stills. This measures predictability only.',file=out)


if __name__=='__main__':
    calibration()
