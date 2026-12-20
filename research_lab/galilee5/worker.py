"""One paired native generation. The two decoders see the exact same diffusion latent."""
import gc
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = Path('work')
# No generated code. Only these static action variants enter the sampler.
CUES = {
    'Boat': [
        'A single long rowing stroke. The seated man in the stern swings his oar forward above the water, dips the blade, pulls hard with both hands and leans back. The woman turns at the bow. Foam trails behind the moving boat.',
        'Tracking the rowboat from overhead. The dark-haired man reaches forward, plants the broad wooden blade on the right and draws it in a wide arc past his hip. Water curls off the oar. The woman leans forward. Open turquoise water and submerged stone columns.',
        'The rower bends his elbows and pulls the oar toward his chest, straightens his back and raises the dripping blade clear of the sea. Both passengers ride the swell as the bow cuts a V wake. Sunken ruins remain visible underneath.'],
    'Compass': [
        'The woman sweeps her hands up from her waist to eye level, presenting the open compass close to her companion. He bends low over the gold dial, points, then looks back at her with surprise.',
        'She turns her shoulders toward the man and stretches her arms across the table to offer the compass. He reaches out with his palm, both of them holding the round compass together. Their eyes follow it.',
        'The woman tilts the compass toward him. His face and upper body move much closer as he leans down. He touches the rim with one fingertip and withdraws his hand. She draws the compass back toward her heart.'],
    'Embrace': [
        'She turns to face him, her arms reaching around his shoulders. He bends closer and embraces her around the waist. They close their eyes together. Their hair settles after the movement.',
        'He opens his arms and leans forward. She pivots sideways and rests her cheek against his shoulder as his hands settle high on her back. They breathe out together.',
        'Both characters take a half step closer and wrap their arms around each other in one gentle hug. Their bodies lean together, then come to rest. A breeze lifts her long hair.'],
}
NEG = {
    'Boat':'still boat at a dock, motionless passengers, empty hands, broken paddle, extra oars, a second boat, disappearing passenger',
    'Compass':'stiff portrait, motionless people, empty hands, floating compass, extra fingers, changing faces, people looking away',
    'Embrace':'a stiff unmoving couple standing apart, fused faces, interpenetrating hands, misplaced arms, changing costumes',
}
SCHEDULES = [[1.0,.757,.522,0.0],[1.0,.78,.49,0.0],[1.0,.735,.548,0.0]]


def prepare(task):
    import search
    scene, seed, cfg = task['scene'],task['seed'],task['cfg']
    # Start from the last confirmed setting, including the winning V4.3 embrace revision.
    base_cfg = {'focus':['Continuity'],'schedule':0} if scene=='Embrace' else search.EMPTY
    search.prepare(dict(scene=scene,seed=seed,config=base_cfg))
    meta,script = ROOT/'action.json',ROOT/'sample.dgl'
    info = json.loads(meta.read_text())
    code = script.read_text()
    if cfg['cue']>=0:
        prompt = (CUES[scene][cfg['cue']]+' Continuous fluid cel animation, stable facial features, precise line work. '
                  'Locked framing, natural body mechanics, unchanged setting, consistent clothes and props.')
        assert code.count(json.dumps(info['prompt']))==1
        code = code.replace(json.dumps(info['prompt']),json.dumps(prompt))
        info['prompt'] = prompt
    assert code.count(json.dumps(SCHEDULES[0]))==1
    code = code.replace(json.dumps(SCHEDULES[0]),json.dumps(SCHEDULES[cfg['schedule']]))
    g = cfg['guidance']
    if g:
        # Classifier-free guidance is applied inside the diffusion trajectory.
        negative = NEG[scene]+', blur, static photograph, sudden cut, shaky camera, warped geometry'
        line = next(t for t in code.splitlines() if 'context = encode_prompt' in t)
        neg = line.replace(json.dumps(info['prompt']),json.dumps(negative)).replace('context = ','negative_context = ')
        anchor = '    conditioned = predictor(model, context)'
        assert code.count(anchor)==1 and code.count('predict = conditioned')==1
        guide = [round(1+u*g,4) for u in (1.,.68,.28)]
        code = code.replace(anchor,anchor+'\n'+neg+'\n    negative = predictor(model, negative_context)\n'
                            +f'    guided = cfg(conditioned, negative, scale = 1.0, schedule = {guide})')
        code = code.replace('predict = conditioned','predict = guided')
        info.update(negative=negative,guidance=guide)
    assert 'frames = 33' in code and code.count('seed = ')==1
    script.write_text(code)
    meta.write_text(json.dumps(dict(info,trial=task),indent=2))


def save(x,meta,name):
    from decoders import to_pixels
    import torch
    assert x.isfinite().all()
    frames = to_pixels((x[0].transpose(0,1).float()+1)/2)
    l,t,w,h = (meta[k] for k in ('x','y','w','h'))
    assert frames.shape == (33,meta['H'],meta['W'],3)
    rgb = np.ascontiguousarray(frames[:,t:t+h,l:l+w])
    subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-s',f'{w}x{h}','-pix_fmt','rgb24','-r','11',
                    '-i','-','-vf','format=yuv420p','-c:v','libx264','-crf','11','-movflags','+faststart',
                    str(ROOT/name)],input=rgb.tobytes(),check=True)


def decode(task):
    import copy
    import torch
    import adapt
    from decoders import load_full,USE_BF16
    from wan_vae import unpatchify
    from policy import LOCKED
    bf16 = USE_BF16 and task["seed"] != LOCKED[task["scene"]]
    m = json.loads((ROOT/'action.json').read_text())
    assert m['trial']==task
    z = np.load(ROOT/'scene.npy',allow_pickle=False)
    assert z.size==48*9*(m['H']//16)*(m['W']//16) and np.isfinite(z).all()
    z = torch.from_numpy(z.reshape(1,48,9,m['H']//16,m['W']//16))
    net,scale = load_full()
    del net.encoder,net.conv1
    net.encoder = torch.nn.Identity()
    gc.collect()
    head = net.decoder.head[-1]
    alpha = task['cfg']['alpha']
    untouched = []
    before = adapt.hash_tensor(head.weight)
    if alpha:
        assert 0<alpha<=1
        d,rec = adapt.verify_file(head,Path('fit'))
        assert rec['eligible']
        base = copy.deepcopy(head)
        with torch.no_grad():
            head.weight.add_(d*alpha)
        assert before!=adapt.hash_tensor(head.weight)
        # Independent stock readout on the identical cached causal features.
        def compare(_,args):
            untouched.append(base(*args).float())
        handle = head.register_forward_pre_hook(compare)
    with torch.inference_mode(),torch.autocast('cpu',enabled=bf16,dtype=torch.bfloat16):
        native = net.decode(z,scale).float()
    save(native,m,'native.mp4')
    if alpha:
        handle.remove()
        stock = unpatchify(torch.cat(untouched,dim=2),patch_size=2)
        assert stock.shape==native.shape and float((stock-native).abs().mean())>0
        save(stock,m,'stock.mp4')
    evidence = dict(base=before,active=adapt.hash_tensor(head.weight),bf16=bf16,
                    latent_sha256=hashlib.sha256((ROOT/'scene.npy').read_bytes()).hexdigest())
    (ROOT/'weights.json').write_text(json.dumps(evidence))


def evaluate(task):
    import audit
    import measure
    judge = audit.Judge()
    results = {}
    s = task['scene']
    for arm in ['native','stock'] if task['cfg']['alpha'] else ['native']:
        path = ROOT/(arm+'.mp4')
        frames = measure.load(s,path)
        r = measure.evaluate(s,frames)
        r.update(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),vision=judge.audit(s,frames))
        results[arm] = r
    payload = dict(task=task,**results,weights=json.loads((ROOT/'weights.json').read_text()))
    (ROOT/'result.json').write_text(json.dumps(payload,indent=2,allow_nan=False))
    print(json.dumps(payload,indent=2))


if __name__=='__main__':
    task = json.loads(Path('input/state.json').read_text())['tasks'][sys.argv[2]]
    {'prepare':prepare,'decode':decode,'measure':evaluate}[sys.argv[1]](task)
