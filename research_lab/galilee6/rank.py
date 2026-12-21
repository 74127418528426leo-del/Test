"""A bounded, trainable selection policy. It never writes the benchmark score."""
import json
from math import exp, log, tanh
from pathlib import Path
from statistics import pstdev
from policy import BASE, decide, utility

HERE=Path(__file__).resolve().parent
FIX=json.loads((HERE/'fixtures.json').read_text())
CAL=json.loads((HERE/'calibration.json').read_text())


def bounds(scene):
    c=CAL[scene]
    separation=c['action_cos']-c['shuffle']['action_cos']
    spread=pstdev([w[2] for w in c['windows']])
    scale=max(.01,spread,abs(separation)*.5)
    return dict(enabled=separation>.002,scale=scale,gap=separation,
                still_bias=c['freeze']['action_cos']>=c['windows'][0][2])


def features(s,px,cos,head,margin):
    # A single calibration control is weak evidence. Confine forecast effects.
    b=bounds(s)
    speed=log(max(.05,px)/max(.65,BASE[s]['raw']['local_px']))
    consistency=(cos-CAL[s]['action_cos'])/b['scale'] if b['enabled'] else 0.
    if b['still_bias']:
        consistency=min(0.,consistency)
    baseline=BASE[s]['vision']
    identity=(head-baseline['head_similarity'])/.055
    action=(margin-baseline['action_margin'])/.9
    return [round(max(-2.,min(2.,a)),5) for a in (speed,consistency,identity,action)]


def learn(s,attempts):
    # Refit kernel regression on matching stock runs and failed full trials only.
    # No preview scores as labels, no access to any held-out pair.
    history=[]
    def add(px,cos,head,margin,y):
        history.append([features(s,px,cos,head,margin),round(max(-9.,min(5.,y)),5)])
    for key,f in FIX.items():
        if f['scene']==s and 'px' in f:
            add(f['px'],CAL[key]['action_cos'],f['head'],f['margin'],f['utility'])
    last=''
    for row in attempts:
        if row['task']['scene']!=s or row['mode']!='search' or 'native' not in row:
            continue
        r=row['native']
        last=row['verdict']
        v=r['vision']
        add(r['raw']['local_px'],r['jepa']['action_cos'],v['head_similarity'],v['action_margin'],
            utility(s,r)-(3 if last=='forecast regression' else 0))
    return dict(observations=history,feedback=last)


def predict(history,x):
    total,weight=0.,1.
    for center,y in history:
        k=exp(-sum(((p-q)/width)**2 for p,q,width in zip(x,center,(.55,1.2,1.3,1.3)))/2)
        total+=k*y
        weight+=k
    return total/weight


def evaluate(s,r,memory):
    v,a,b=r['vision'],r['raw'],BASE[s]
    last=memory['feedback'].lower()
    def boost(*keys):
        return 1.6 if any(key in last for key in keys) else 1.
    # Exclude static, repeated and cut-like drafts before comparing prediction.
    if (r['unique']!=33 or v['window_distance']<1.1 or a['min_change']<.32
            or a['local_px']<.30 or a['active']<.12 or a['max_change']>45
            or 'cut or severe discontinuity' in r['flags']):
        return None
    x=features(s,a['local_px'],r['jepa']['action_cos'],v['head_similarity'],v['action_margin'])
    motion=10*min(1.,a['local_px']/max(.90,.88*b['raw']['local_px']),a['active']/.50)
    action=4*tanh(v['action_margin']-b['vision']['action_margin'])+2*tanh(v['action_delta'])
    framing=5*tanh(10*(v['scene_similarity']-b['vision']['scene_similarity']))
    face=4*tanh(12*(v['head_similarity']-b['vision']['head_similarity']))+3*v['head_coverage']
    shape=.05*(r['metrics']['Detail']+r['metrics']['Line stability'])
    coherence=.06*r['metrics']['Continuity']+.04*r['metrics']['Timing']
    # Predictability never gets more than two points. Clamp excess stillness.
    forecast=2*tanh(x[1])*min(1.,motion/9.)
    return round(motion*boost('motion','movement','local')+action*boost('action')+framing+
        face*boost('head','face')+shape*boost('line','detail','blur')+
        coherence*boost('continuity','timing','forecast')+forecast+
        predict(memory['observations'],x)-1.25*len(r['flags']),5)


def select(task,rows):
    if [r['cue'] for r in rows]!=task['pool'] or not rows:
        raise ValueError('incomplete draft set')
    s=task['scene']
    grades=[evaluate(s,r,task['memory']) for r in rows]
    good=[i for i,g in enumerate(grades) if g is not None]
    idx=max(good,key=grades.__getitem__) if good else None
    if idx is None:
        from lookahead import reserve
        pick=reserve(s,rows)
        if pick:
            return dict(choice=pick['cue'],ranks=grades,drafts=rows,
                        reason='check uncertain early motion',forecast=pick)
    return dict(choice=rows[idx]['cue'] if good else None,ranks=grades,drafts=rows,
        reason='moving preview' if good else 'no usable motion')


def verdict(s,old,new):
    issue=decide(old,new,None)
    if issue!='pass':
        return issue
    guard=bounds(s)
    if guard['enabled'] and new['jepa']['action_cos']<old['jepa']['action_cos']-2*guard['scale']:
        return 'forecast regression'
    return 'pass'
