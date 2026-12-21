"""Bounded search with one fresh-seed confirmation. No mutation of reference scores."""
from pathlib import Path
from statistics import mean
import hashlib
import json
import math
import os
import time
from controller import check_result
from policy import SEEDS, LOCKED, ORIGINAL, BASE, average
from rank import bounds, learn, select, verdict, CAL, FIX, HERE
import lookahead
import studio

REFERENCE={s:dict(b,jepa=CAL[s]) for s,b in BASE.items()}


def start(now):
    if set(CAL)!=set(FIX) or any(FIX[s]['sha']!=BASE[s]['sha256'] for s in BASE):
        raise ValueError('calibration mismatch')
    if hashlib.sha256((HERE.parent/'galilee_rsi/measure.py').read_bytes()).hexdigest()!='48b6e366430928840bae20f903529c6e9b7981b9f172e5a82e2cf1088105b20e':
        raise ValueError('benchmark changed')
    return dict(start=now,phase='search',leaders=dict(BASE),winners={},verified={},tasks={},
                attempts=[],timeline=[],reason='',calibration={s:bounds(s) for s in BASE})


def plan(st,stage):
    if 'studio' in st:
        return studio.plan(st)
    tasks={}
    if st['phase']=='search' and 'lookahead' in st:
        f=st['lookahead']['forecast']
        s=f['scene']
        return {s:dict(scene=s,seed=SEEDS[s],cfg=ORIGINAL,pool=[],choice=f['cue'])}
    if st['phase']=='diagnostic':
        # Test the most active rejected Compass preview. Never use the holdout seed.
        return {'Compass':dict(scene='Compass',seed=SEEDS['Compass'],cfg=ORIGINAL,pool=[],choice=1)}
    if st['phase']=='search':
        for s,seed in SEEDS.items():
            if s in st['winners']:
                continue
            pool=[0,1,2] if stage==0 else [3,4]
            tasks[s]=dict(scene=s,seed=seed,cfg=ORIGINAL,pool=pool,memory=learn(s,st['attempts']))
    if st['phase']=='verify':
        for s,winner in st['winners'].items():
            for arm,cue in [('control',-1),('test',winner['cue'])]:
                tasks[s+'-'+arm]=dict(scene=s,seed=LOCKED[s],cfg=ORIGINAL,pool=[],choice=cue)
    return tasks


def validate_forecast(data):
    rows=data['windows']
    if [r[0] for r in rows]!=[0,8,17] or not all(len(r)==3 and all(-1<=x<=1 for x in r[1:]) for r in rows):
        raise ValueError('bad forecast')
    for i,key in enumerate(('global_cos','action_cos'),1):
        if not math.isclose(data[key],mean(r[i] for r in rows),abs_tol=1e-6):
            raise ValueError('bad forecast mean')


def receive(folder,tag,task):
    path=folder/tag
    if not path.is_dir():
        path=folder
    info={}
    if task['pool']:
        choice=json.loads((path/'selection.json').read_text())
        for r in choice['drafts']:
            validate_forecast(r['jepa'])
        if choice!=select(task,choice['drafts']):
            raise ValueError('selection mismatch')
        info['selection']=choice
        if choice['choice'] is None:
            return info
    r=json.loads((path/'result.json').read_text())
    check_result(r,task)
    if r.get('selection')!=info.get('selection') or hashlib.sha256((path/'native.mp4').read_bytes()).hexdigest()!=r['native']['sha256']:
        raise ValueError('evidence mismatch')
    validate_forecast(r['native']['jepa'])
    if 'studio' in task:
        studio.reading(task['scene'],r['native'])
        meta=json.loads((path/'action.json').read_text())
        program=(path/'sample.dgl').read_bytes()
        if meta['trial']!=task or meta['seed']!=task['seed']:
            raise ValueError('wrong sampler job')
        if task['studio']!='control':
            if (hashlib.sha256(program).hexdigest()!=meta['program'] or
                    meta['guidance']!=[round(1+task['cfg']['guidance'],2),1.,1.] or
                    b'switch_predictor(guided, detail, after_steps = 1)' not in program):
                raise ValueError('unverified sampler')
        elif b'predict = conditioned' not in program or b'guided =' in program:
            raise ValueError('changed control')
    info.update(native=r['native'],weights=r['weights'])
    return info


def advance(st,now,folder):
    stage=len(st['timeline'])
    mode=st['phase'] if stage else 'baseline'
    measured={}
    valid=0
    for key,t in st['tasks'].items():
        tag=f'v6-{stage}-{key}'
        row=dict(tag=tag,task=t,stage=stage,mode=mode,verdict='missing or invalid evidence')
        st['attempts'].append(row)
        try:
            row.update(receive(folder,tag,t))
        except (KeyError,IndexError,TypeError,OSError,ValueError,ArithmeticError) as e:
            print(tag,'incomplete',type(e).__name__,str(e)[:90])
            continue
        valid+=1
        if 'native' not in row:
            row['verdict']='all previews rejected'
            continue
        measured[key]=row
        if 'studio' in st:
            row['geometry'],row['warnings']=studio.reading(t['scene'],row['native'])
        if mode=='search':
            s=t['scene']
            if 'lookahead' in st:
                st['lookahead']['observed']=lookahead.check(st['lookahead']['forecast'],row['native'])
            row['verdict']=verdict(s,REFERENCE[s],row['native'])
            if 'studio' in st:
                row['benchmark']=row['verdict']
                row['verdict']=studio.gate(s,row['native'],row['benchmark'])
                row['motionError']=round(abs(t['forecast']['predicted']-row['native']['raw']['local_px']),5)
            if row['verdict']=='pass':
                st['leaders'][s]=row['native']
                cue=row['selection']['choice'] if t['pool'] else t['choice']
                st['winners'][s]=dict(cue=cue,tag=tag)
                if 'studio' in st:
                    st['winners'][s]['cfg']=t['cfg']
        elif mode=='diagnostic':
            row['verdict']='diagnostic only · '+verdict(t['scene'],REFERENCE[t['scene']],row['native'])
        else:
            row['verdict']='paired comparison'
    if mode=='diagnostic':
        st.update(phase='done',reason='Compass diagnostic complete' if valid else 'Incomplete diagnostic')
    exhausted='studio' in st and mode=='search' and not studio.plan(st)
    if mode=='search' and ('lookahead' in st or stage>=2 or len(st['winners'])==len(BASE) or valid==0 or exhausted):
        if st['winners']:
            st['phase']='verify'
        else:
            incomplete=any(r['verdict']=='missing or invalid evidence' for r in st['attempts'])
            st.update(phase='done',reason='Stopped with missing evidence' if incomplete else 'No qualifying candidate')
    if mode=='verify':
        for s in st['winners']:
            a,b=measured.get(s+'-control'),measured.get(s+'-test')
            result='incomplete pair'
            if a and b:
                result=verdict(s,a['native'],b['native'])
                if 'studio' in st:
                    b['benchmark']=result
                    result=studio.gate(s,b['native'],result)
                    if (a['task']['seed']!=studio.FRESH[s] or b['task']['cfg']!=st['winners'][s]['cfg']
                            or b['task']['choice']!=st['winners'][s]['cue'] or a['task']['cfg']!=ORIGINAL
                            or a['native']['sha256']==b['native']['sha256']):
                        result='mismatched recipe or duplicate clip'
                if any(x!='weak local action' for x in a['native']['flags']):
                    result='unreliable control'
                if a['task']['seed']!=b['task']['seed'] or a['weights']['bf16'] or b['weights']['bf16']:
                    result='unmatched verification'
                if a['weights']['latent_sha256']==b['weights']['latent_sha256']:
                    result='identical latent'
                b['verdict']=result
                a['verdict']='fresh control'
            st['verified'][s]=result
        st.update(phase='done',reason='Fresh-seed checks complete' if valid==len(st['tasks']) else 'Incomplete verification')
    confirmed={s:st['leaders'][s] if st['verified'].get(s)=='pass' else b for s,b in BASE.items()}
    st['tasks']=plan(st,stage)
    if stage>=3 and st['tasks']:
        raise ValueError('budget exceeded')
    st['timeline'].append(dict(stage=stage,phase=mode,time=now,elapsed=now-st['start'],
             readings=len(measured),search=average(st['leaders']),confirmed=average(confirmed),
             scores={s:r['score'] for s,r in confirmed.items()}))


def main():
    from dashboard import publish
    stage=int(os.environ['STAGE'])
    now=int(time.time())
    st=json.loads(Path('input/state.json').read_text()) if stage else start(now)
    if not stage and os.getenv('STUDIO_TRIAL')=='true':
        lookahead.verify_inputs()
        st['studio']=studio.check_history()
    elif not stage and os.getenv('MONITOR_PROBE')=='true':
        st.update(phase='diagnostic',diagnostic=True)
    elif not stage and os.getenv('FORECAST_TRIAL')=='true':
        st['lookahead']=lookahead.prepare()
    if 'studio' in st and stage and (st['studio']!=studio.check_history() or st['tasks']!=studio.plan(st)):
        raise ValueError('experiment plan changed')
    if len(st['timeline'])!=stage or (stage and not st['tasks']):
        raise ValueError('stale checkpoint')
    advance(st,now,Path('incoming'))
    out=Path('report')
    out.mkdir(exist_ok=True)
    (out/'state.json').write_text(json.dumps(st,indent=2,allow_nan=False)+'\n')
    url=publish(st,out,os.environ['GITHUB_REPOSITORY'],os.environ['GITHUB_RUN_ID'],os.environ['GITHUB_SHA'])
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
        print(f'## [Open Galilee chart]({url})\n\nConfirmed benchmark {st["timeline"][-1]["confirmed"]:.2f} / 100. '
              f'Status {st["phase"]}.',file=f)
    matrix={'include':[{'id':k,'screen':bool(t['pool'])} for k,t in st['tasks'].items()] or [{'id':'skip','screen':False}]}
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:
        print('matrix='+json.dumps(matrix,separators=(',',':')),file=f)
        print('again='+('true' if st['tasks'] else 'false'),file=f)


if __name__=='__main__':
    main()
