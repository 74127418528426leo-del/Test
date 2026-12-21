"""Score real early denoising estimates. These frames are never final output."""
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import measure
from rank import select

W=Path('work')


def save(path,data):
    path.write_text(json.dumps(data,allow_nan=False,indent=2))


def scout(task):
    import torch
    from decoders import tiny_model, to_pixels
    import audit
    from motion import Motion
    decoder=tiny_model()
    predictor=Motion()
    clip=audit.Judge()
    scene=task['scene']
    m=json.loads((W/'action.json').read_text())
    assert task==m['trial']
    x,y,w,h=[m[k] for k in ('x','y','w','h')]
    rows=[]
    for i,cue in enumerate(task['pool']):
        path=W/f'draft{i}.npy'
        a=np.load(path,allow_pickle=False)
        assert np.isfinite(a).all()
        z=torch.from_numpy(a.reshape(1,48,9,m['H']//16,m['W']//16))
        with torch.inference_mode():
            rgb=to_pixels(decoder.decode_video(z.transpose(1,2),parallel=False,show_progress_bar=False)[0])
        assert rgb.shape==(33,m['H'],m['W'],3)
        frames=np.ascontiguousarray(rgb[:,y:y+h,x:x+w,::-1])
        assert frames.shape==(33,h,w,3)
        result=measure.evaluate(scene,frames)
        result.update(cue=cue,vision=clip.audit(scene,frames),jepa=predictor.evaluate(scene,frames),
                      latent_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        rows.append(result)
        save(W/'draft-readings.json',rows)
        print('Draft',cue,result['flags'],result['raw']['local_px'],result['jepa']['action_cos'],flush=True)
        del rgb,frames
    decision=select(task,rows)
    save(W/'selection.json',decision)
    print('Selection',decision['choice'],decision['reason'],flush=True)


def final(task):
    from motion import Motion
    path=W/'result.json'
    r=json.loads(path.read_text())
    assert r['task']==task
    s=task['scene']
    frames=measure.load(s,W/'native.mp4')
    r['native']['jepa']=Motion().evaluate(s,frames)
    if 'studio' in task:
        from geometry import sample,summarize,warnings
        evidence=sample(s,frames)
        r['native']['geometry']=evidence
        summary=summarize(s,evidence)
        print('Native geometry',summary,warnings(s,summary),flush=True)
    if task['pool']:
        r['selection']=json.loads((W/'selection.json').read_text())
    save(path,r)
    print('Full native clip',r['native']['jepa'])


if __name__=='__main__':
    task=json.loads(Path('input/state.json').read_text())['tasks'][sys.argv[2]]
    {'scout':scout,'final':final}[sys.argv[1]](task)
