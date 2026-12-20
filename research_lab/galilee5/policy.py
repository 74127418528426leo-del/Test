"""Small kernel regression model trained on observed failures and paired decoder tests."""
from itertools import product
import json
import math
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
HISTORY = json.loads((HERE/'calibration.json').read_text())['records']
FIT = json.loads((HERE/'weights/fit.json').read_text())
SEEDS = dict(Compass=1239,Boat=124,Embrace=7134)
# Precommitted fresh seeds. Never used by the search policy, even after verification.
LOCKED = dict(Compass=61403,Boat=66247,Embrace=19037)
BASE = dict(Compass=HISTORY['Compass'], Boat=HISTORY['Boat'], Embrace=HISTORY['take-1-Embrace'])
ORIGINAL = dict(cue=-1,alpha=0.,schedule=0,guidance=0.)
MAX_SEARCH = 4
MAX_STALE = 3


def veto(old,new):
    # Preserve original rules and add independent semantic, gesture and repetition guards.
    if new['flags']:
        return ', '.join(new['flags'])
    if new['unique']!=33 or new['vision']['window_distance']<1.1:
        return 'repeated sequence'
    if new['raw']['local_px'] < .70 * old['raw']['local_px']:
        return 'weaker local movement'
    for k,v in old['metrics'].items():
        if v-new['metrics'][k] > (10 if k in ('Detail','Head tracks','Motion') else 15):
            return k.lower()+' regression'
    a,b = old['vision'],new['vision']
    if b['late_change']<.58*a['late_change']:
        return 'weak late movement'
    if b['head_coverage']<max(.25,a['head_coverage']-.25):
        return 'lost head regions'
    if b['head_similarity'] < a['head_similarity']-.055:
        return 'changed head appearance'
    if b['scene_similarity']<a['scene_similarity']-.05:
        return 'scene drift'
    if b['action_margin']<a['action_margin']-.45 or b['action_delta']<a['action_delta']-.9:
        return 'weaker action evidence'
    return ''


def decide(old,new,stock):
    problem = veto(old,new)
    if problem:
        return problem
    if stock:
        if new['score']<stock['score']-1 or new['metrics']['Detail']<stock['metrics']['Detail']-3:
            return 'decoder regression'
        if new['vision']['head_similarity']<stock['vision']['head_similarity']-.035:
            return 'decoder appearance loss'
    if new['score']-old['score']<1:
        return 'gain under 1 point'
    return 'pass'


def utility(scene,r):
    # Used only to choose what to test next. It never changes a published score.
    b=BASE[scene]
    deficit = max(0.,.70*b['raw']['local_px']-r['raw']['local_px'])
    semantic = max(-2.,min(2.,r['vision']['action_margin']-b['vision']['action_margin']))
    movement = r['metrics']['Motion']-b['metrics']['Motion']
    return max(-22.,min(15.,r['score']-b['score'] + 1.6*semantic + .06*movement
                        - 6*deficit - (5 if veto(b,r) else 0)))


def memory(st):
    seen = []
    for key,r in HISTORY.items():
        if key=='take-1-Embrace':
            continue
        s=r['scene']
        if key==s:
            seen.append((s,ORIGINAL,0.))
            continue
        # Historical cue family is distinct from the new ones. Retain measured sigma positions.
        cfg = dict(cue=-2,alpha=0.,schedule=r['config']['schedule'],guidance=0.,legacy=True)
        seen.append((s,cfg,utility(s,r)))
    seen.append(('Embrace',ORIGINAL,0.))
    for row in st['attempts']:
        if row['mode']!='search' or 'native' not in row:
            continue
        t = row['task']
        s,c = t['scene'],t['cfg']
        seen.append((s,c,utility(s,row['native'])))
        if 'stock' in row:
            seen.append((s,dict(c,alpha=0.),utility(s,row['stock'])))
    return seen


def kernel(a,b):
    sa,x = a[:2]
    sb,y = b[:2]
    def sigma(c):
        if c.get('legacy'):
            return [(0.757,.522),(.79,.56),(.73,.47)][c['schedule']]
        return [(.757,.522),(.78,.49),(.735,.548)][c['schedule']]
    dist = sum(((p-q)/.055)**2 for p,q in zip(sigma(x),sigma(y)))
    dist += ((x['alpha']-y['alpha'])/.90)**2+((x['guidance']-y['guidance'])/.24)**2
    return (.22+.78*(sa==sb))*(.45+.55*(x['cue']==y['cue']))*(.1+.9*math.exp(-.5*dist))


def learn(samples):
    # Cholesky decomposition of K + noise variance. Only a few dozen observations.
    L=[]
    for i,a in enumerate(samples):
        line=[]
        for j,b in enumerate(samples[:i+1]):
            v=kernel(a,b)-sum(p*q for p,q in zip(line,line if j==i else L[j]))
            line.append(math.sqrt(v+.095) if j==i else v/L[j][j])
        L.append(line)
    def solve(values):
        z=[]
        for r,v in zip(L,values):
            z.append((v-sum(p*q for p,q in zip(r,z)))/r[-1])
        return z
    obs=solve([t[2] for t in samples])
    def predict(s,c):
        z=solve([kernel((s,c),t) for t in samples])
        return sum(a*b for a,b in zip(obs,z)), math.sqrt(max(0.,1.-sum(p*p for p in z)))
    return predict


def propose(st,s,model):
    past=[r for r in st['attempts'] if r['mode']=='search' and r['task']['scene']==s]
    tried=[r['task']['cfg'] for r in past]
    # Keep the scene's actual cue semantics and guidance distinct. Penalize approaches
    # that just failed, including stalls and head losses, independently of mean score.
    avoid = [c['cue'] for c in tried[-2:]]
    last = past[-1] if past else None
    stalled = any('movement' in r['verdict'] or 'weak local' in r['verdict'] for r in past[-2:])
    best=None
    for cue,schedule,alpha,g in product(range(3),range(3),(.4,.7,1.),(0.,.16,.31,.45)):
        cfg=dict(cue=cue,alpha=alpha,schedule=schedule,guidance=g)
        if cfg in tried or (last and last['verdict']=='missing result' and g>0):
            continue
        mu,sd=model(s,cfg)
        prior = (1.0 if cue==0 else .0) + (.9 if schedule==0 else 0.)
        prior += .9*alpha - (.85 if cue in avoid else 0.)
        target = .38 if stalled else (.29 if s!='Embrace' else .15)
        prior -= abs(g-target)*4
        acq=mu+(4.0 if len(past)<2 else 2.3)*sd+prior
        if best is None or acq>best[0]:
            best=acq,cfg
    return best[1]


def plan(st):
    tasks={}
    if st['phase']=='search':
        data=memory(st)
        model=learn(data)
        st['observations']=len(data)
        for s,seed in SEEDS.items():
            if st['leaders'][s]['score']>=100 and not st['leaders'][s]['flags']:
                continue
            tasks[s]=dict(scene=s,seed=seed,cfg=propose(st,s,model))
    if st['phase']=='verify':
        for s,win in st['winners'].items():
            for arm,cfg in [('control',ORIGINAL),('test',win['cfg'])]:
                tasks[s+'-'+arm]=dict(scene=s,seed=LOCKED[s],cfg=cfg)
    return tasks


def average(records):
    return mean(r['score'] for r in records.values())
