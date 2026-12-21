"""V7 paired trials. Select from a small fixed action library using real failures."""
import hashlib
import json
import math
from pathlib import Path
from statistics import mean
import sys
from policy import BASE, SEEDS, ORIGINAL, LOCKED, utility
from geometry import summarize, warnings

FRESH=dict(Compass=832951,Boat=845173,Embrace=981377)
DB=Path(__file__).with_name('studio-history.json')
HISTORY=json.loads(DB.read_text())
GUIDE=(.10,.18,.26)
STORY={
    'Compass':(
        'The woman turns to the man and presents the small open compass sideways at chest level. He draws his right hand across his jacket and points down at the needle. Her eyes lift to meet his.',
        'She takes a step toward the man and tilts the little brass dial outward in both hands. He turns his head, stretches out one finger to indicate the needle and smiles. Their faces stay clear above the dial.',
        'Her wrists rotate the pocket compass in place near her waist. His forearm sweeps down to point beside her fingers. She nods and turns toward him. The open lid stays well below both chins.'),
    'Boat':(
        'Overhead view. The dark haired man in navy at lower left pulls the wooden handle firmly to his ribs. His elbows bend and his back rocks. A curved wake spreads from the submerged blade at bottom right. His seated passenger in white holds the bow rim and looks back.',
        'The nearer man in blue leans forward and drives a long stroke beside his hip. A fan of white foam trails the stern. He sits upright again. The woman at the bow turns her shoulders and looks over her shoulder at him, her right hand on the rail.',
        'At the bottom left the man in navy pulls back with both arms, levering the brown shaft beside the stern. It stays low in the lower half of the frame. The bow passenger keeps her palm flat on the rim as her hair trails in the breeze. Ripples radiate aft.'),
    'Embrace':(
        'She releases the railing and turns into his arms. Her hands slide around his shoulders while he draws her close around the waist. She rests her cheek on the lapel below his chin. Their profiles remain distinct.',
        'Both step together. She throws her arms around his shoulders in one fluid motion. He leans down and wraps her in a hug, his open hand settling against her back. The two relax in the embrace.',
        'She turns and brings her arms up to his shoulders. He draws her in gently, chin above her forehead, one palm resting on her back. They settle into a side embrace with her cheek on his dark coat.')}
DETAIL={
    'Compass':'A palm sized circular dial in the original hands, fixed brass hinge, unobstructed eyes and lips, steady market lanterns.',
    'Boat':'One low straight wooden paddle at the rear, turquoise water over submerged stone ruins, the same two passengers, dark blue behind white, rigid hull.',
    'Embrace':'Two separate profiles, white flower hairpin, navy jacket, white silk sleeves, stable gold trim and straight balcony rail.'}
NEG={
    'Compass':'a giant coin, a lid over a face, a growing disc, an object crossing the eyes, floating fingers',
    'Boat':'a second paddle, raised pole, house, floating roof, woman rowing, dry ground, broken handle',
    'Embrace':'merged heads, disappearing faces, crossed eyes, detached hands, stiff arms, tangled elbows'}
STYLE=' One continuous hand drawn anime shot, stationary camera, smooth natural follow through.'


def check_history():
    if len(HISTORY)!=17 or len({r['sha'] for r in HISTORY})!=17:
        raise ValueError('archive missing or duplicated')
    if set(FRESH)!=set(BASE) or set(FRESH.values()) & (set(SEEDS.values())|set(LOCKED.values())):
        raise ValueError('seed collision')
    for r in HISTORY:
        s=r['scene']
        if warnings(s,r['summary'])!=r['warnings'] or r['reference']!=(r['sha']==BASE[s]['sha256']):
            raise ValueError('geometry calibration mismatch')
    return dict(version=7,archive=hashlib.sha256(DB.read_bytes()).hexdigest(),records=len(HISTORY),
                warnings=sum(bool(r['warnings']) for r in HISTORY),seeds=FRESH)


def reading(scene,record):
    summary=summarize(scene,record['geometry'])
    return summary,warnings(scene,summary)


def gate(scene,record,benchmark):
    _,issues=reading(scene,record)
    return ' / '.join(issues) if issues else benchmark


def experience(scene,attempts):
    # Neither validation arm can change a prediction, even in a later stage.
    rows=[r for r in HISTORY if r['scene']==scene]
    for a in attempts:
        if a['mode']!='search' or a['task']['scene']!=scene or 'native' not in a:
            continue
        r=a['native']
        c=a['task']['cfg']
        _,issues=reading(scene,r)
        rows.append(dict(motion=r['raw']['local_px'],g=c['guidance'],schedule=c['schedule'],
                         utility=utility(scene,r),warnings=issues))
    return rows


def forecast(rows,g,schedule):
    # A local regression over numeric sampler controls. Shrink to the scene mean.
    # The prompt also varies, so these are hypotheses, not causal estimates.
    weights=[math.exp(-.5*((g-r['g'])/.19)**2)*(1 if schedule==r['schedule'] else .45) for r in rows]
    def estimate(values):
        return (2*mean(values)+sum(w*y for w,y in zip(weights,values)))/(2+sum(weights))
    speed=estimate([r['motion'] for r in rows])
    reward=estimate([r['utility']-4*bool(r['warnings']) for r in rows])
    return speed,reward


def calibrate(rows):
    local,plain=[],[]
    for i,r in enumerate(rows):
        other=rows[:i]+rows[i+1:]
        local.append(abs(r['motion']-forecast(other,r['g'],r['schedule'])[0]))
        plain.append(abs(r['motion']-mean(a['motion'] for a in other)))
    return dict(localMAE=round(mean(local),5),meanMAE=round(mean(plain),5),
                method='local' if sum(local)<sum(plain) else 'mean')


def options(scene,attempts):
    rows=experience(scene,attempts)
    prev=[a for a in attempts if a['mode']=='search' and a['task']['scene']==scene]
    if prev and 'native' not in prev[-1]:
        return []  # a failed job is not evidence for changing the model
    last=prev[-1] if prev else None
    blocked=last and reading(scene,last['native'])[1]
    # Change the choreography in response to a real geometry or motion failure.
    variant=(2 if blocked else 1) if last else 0
    target=max(.95,BASE[scene]['raw']['local_px']*.86)
    check=calibrate(rows)
    picks=[]
    for schedule in (0,1,2):
        for g in GUIDE:
            if any(a['task']['cfg']['guidance']==g and a['task']['cfg']['schedule']==schedule for a in prev):
                continue
            speed,reward=forecast(rows,g,schedule)
            if check['method']=='mean':
                speed=mean(r['motion'] for r in rows)
            risk=max(0.,target-speed)+max(0.,speed-3.9)
            # Minor tie breaks keep the first trial near the trained schedule.
            priority=reward-2*risk-.22*(schedule!=0)-.1*abs(g-.18)
            if last:
                c=last['task']['cfg']
                priority-=.5*(c['schedule']==schedule)+.3*(c['guidance']==g)
            picks.append(dict(variant=variant,g=g,schedule=schedule,predicted=round(speed,5),
                              rank=round(priority,5),observations=len(rows),check=check))
    return sorted(picks,key=lambda x:-x['rank'])


def plan(st):
    tasks={}
    if st['phase']=='search':
        for s in SEEDS:
            if s in st['winners']:
                continue
            choices=options(s,st['attempts'])
            if choices:
                pick=choices[0]
                cfg=dict(ORIGINAL,schedule=pick['schedule'],guidance=pick['g'])
                tasks[s]=dict(scene=s,seed=SEEDS[s],cfg=cfg,pool=[],choice=pick['variant'],
                              studio='search',forecast=pick)
    if st['phase']=='verify':
        for s,winner in st['winners'].items():
            for arm in ('control','test'):
                cfg=ORIGINAL if arm=='control' else winner['cfg']
                tasks[s+'-'+arm]=dict(scene=s,seed=FRESH[s],cfg=cfg,pool=[],
                                       choice=-1 if arm=='control' else winner['cue'],studio=arm)
    return tasks


def prepare(t):
    import worker
    if 'studio' not in t:
        import script
        return script.prepare(t,'full')
    s=t['scene']
    if t['seed']!=(SEEDS[s] if t['studio']=='search' else FRESH[s]):
        raise ValueError('wrong seed')
    worker.prepare(t)
    if t['studio']=='control':
        if t['choice']!=-1 or t['cfg']!=ORIGINAL:
            raise ValueError('invalid control')
        return
    i=t['choice']
    g=t['cfg']['guidance']
    if g not in GUIDE or i not in range(3) or t['cfg']['alpha'] or t['cfg']['cue']!=-1:
        raise ValueError('invalid recipe')
    path=Path('work/sample.dgl')
    meta=Path('work/action.json')
    m=json.loads(meta.read_text())
    d=path.read_text()
    def edit(old,new):
        nonlocal d
        if d.count(old)!=1:
            raise ValueError('unexpected DGL program')
        d=d.replace(old,new)
    main=STORY[s][i]+STYLE
    late=main+' '+DETAIL[s]+' Crisp consistent ink contours.'
    avoid=NEG[s]+', changing identity, distorted anatomy, frozen pose, blurred edges, camera movement'
    edit(json.dumps(m['prompt']),json.dumps(main))
    edit(json.dumps(m['negative']),json.dumps(avoid))
    line=next(x for x in d.splitlines() if x.startswith('    context = encode_prompt'))
    detail=line.replace('context = ','detail_context = ').replace(json.dumps(main),json.dumps(late))
    # One extra negative prediction in the first high-noise step. The two
    # subsequent evaluations use ordinary conditional predictions.
    guide=next(x for x in d.splitlines() if x.startswith('    guided = cfg('))
    edit(guide,f'    guided = cfg(conditioned, negative, scale = {1+g:.2f})\n'+detail+
        '\n    detail = predictor(model, detail_context)'+
        '\n    staged = switch_predictor(guided, detail, after_steps = 1)')
    edit('predict = guided','predict = staged')
    path.write_text(d)
    m.update(prompt=main,final_prompt=late,negative=avoid,guidance=[round(1+g,2),1.,1.],
             sigmas=worker.SCHEDULES[t['cfg']['schedule']],program=hashlib.sha256(d.encode()).hexdigest())
    meta.write_text(json.dumps(m,indent=2))


def decode(t):
    import worker
    if t.get('studio') in ('control','test'):
        import decoders
        decoders.USE_BF16=False  # force matched FP32 even on mixed runner families
    worker.decode(t)


if __name__=='__main__':
    task=json.loads(Path('input/state.json').read_text())['tasks'][sys.argv[2]]
    {'full':prepare,'decode':decode}[sys.argv[1]](task)
