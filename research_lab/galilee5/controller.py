"""Data-only state machine. The rendered artifacts do not contain executable instructions."""
import hashlib
import json
import math
import os
import re
import time
from pathlib import Path
from statistics import mean
from policy import BASE, FIT, HERE, MAX_SEARCH, MAX_STALE, average, decide, plan


def new(now):
    return dict(start=now,phase='search',leaders=dict(BASE),winners={},verified={},tasks={},
                attempts=[],timeline=[],stale=0,failures=0,reason='',observations=0)


def check_result(r,task):
    if r['task']!=task:
        raise ValueError('task mismatch')
    alpha=task['cfg']['alpha']
    w=r['weights']
    if w['base']!=FIT['initial_sha256'] or ((w['base']==w['active'])==bool(alpha)):
        raise ValueError('wrong weights')
    if alpha==1. and w['active']!=FIT['adapted_sha256']:
        raise ValueError('unverified head update')
    if not re.fullmatch('[0-9a-f]{64}',w['latent_sha256']):
        raise ValueError('missing latent reference')
    for name in ['native','stock'] if alpha else ['native']:
        v = r[name]
        b = BASE[task['scene']]
        for k in ('metrics','vision','raw'):
            if set(v[k])!=set(b[k]) or not all(math.isfinite(x) for x in v[k].values()):
                raise ValueError('invalid metrics')
        if not all(0<=x<=100 for x in v['metrics'].values()):
            raise ValueError('bad component')
        if not math.isfinite(v['score']) or abs(mean(v['metrics'].values())-v['score'])>.001:
            raise ValueError('invalid score')
        if not isinstance(v['flags'],list) or (v['unique']!=33 and not v['flags']):
            raise ValueError('invalid flags')
        if not re.fullmatch('[0-9a-f]{64}',v['sha256']):
            raise ValueError('invalid digest')
    if alpha and r['stock']['sha256']==r['native']['sha256']:
        raise ValueError('identical decoder files')


def done(st,reason):
    st.update(phase='done',reason=reason)


def advance(st,now,folder):
    stage=len(st['timeline'])
    phase=st['phase'] if stage else 'baseline'
    hits,measured=0,{}
    for k,t in st['tasks'].items():
        tag=f'v5-{stage}-{k}'
        path=folder/tag/'result.json'
        if not path.is_file(): # download-artifact v5 can flatten the last matching entry
            path=folder/'result.json'
        row=dict(tag=tag,task=t,stage=stage,mode=phase,verdict='missing result')
        try:
            r=json.loads(path.read_text())
            check_result(r,t)
        except (KeyError,TypeError,OSError,ValueError,ArithmeticError) as exc:
            print('Missing or invalid measurement',tag,type(exc).__name__)
        else:
            row.update({key:r[key] for key in ('native','stock','weights') if key in r})
            measured[k]=row
            s=t['scene']
            if phase=='search':
                # Require success against both the last champion and the fixed reference.
                row['verdict']=decide(st['leaders'][s],r['native'],r.get('stock'))
                if row['verdict']=='pass':
                    row['verdict']=decide(BASE[s],r['native'],r.get('stock'))
                if row['verdict']=='pass':
                    st['leaders'][s]=r['native']
                    st['winners'][s]=dict(tag=tag,cfg=t['cfg'])
                    hits+=1
            else:
                row['verdict']='paired check'
        st['attempts'].append(row)
    if phase=='search':
        st['failures']=st['failures']+1 if not measured else 0
        st['stale']=0 if hits else st['stale']+1
        stop = (stage>=MAX_SEARCH or st['stale']>=MAX_STALE or
                all(x['score']==100 and not x['flags'] for x in st['leaders'].values()))
        if st['failures']>=2:
            done(st,'Stopped after two batches without valid renders')
        elif stop:
            if st['winners']:
                st['phase']='verify'
            else:
                done(st,'No eligible gain before the search stopped')
    elif phase=='verify':
        for s in st['winners']:
            a,b=measured.get(s+'-control'), measured.get(s+'-test')
            verdict='incomplete comparison'
            if a and b:
                old=a['native']
                verdict=decide(old,b['native'],b.get('stock'))
                if any(f!='weak local action' for f in old['flags']):
                    verdict='unreliable control'
                if a['task']['seed']!=b['task']['seed'] or a['weights']['bf16']!=b['weights']['bf16']:
                    verdict='unmatched seed or precision'
            st['verified'][s]=verdict
        done(st,'Independent checks complete' if len(measured)==len(st['tasks']) else 'Independent checks incomplete')
    st['tasks']=plan(st)
    confirmed={s:(st['leaders'][s] if st['verified'].get(s)=='pass' else b) for s,b in BASE.items()}
    st['timeline'].append(dict(stage=stage,phase=phase,time=now,elapsed=now-st['start'],
                               readings=len(measured),accepted=hits,search=average(st['leaders']),
                               confirmed=average(confirmed)))
    if stage>=MAX_SEARCH+1 and st['tasks']:
        raise ValueError('budget exceeded')


def main():
    from board import publish
    stage=int(os.environ['STAGE'])
    now=int(time.time())
    st=json.loads(Path('input/state.json').read_text()) if stage else new(now)
    assert stage==len(st['timeline']) and (not stage or st['tasks'])
    assert FIT['eligible'] and FIT['changed_weights']>0
    assert hashlib.sha256((HERE.parent/'galilee_rsi/measure.py').read_bytes()).hexdigest()=='48b6e366430928840bae20f903529c6e9b7981b9f172e5a82e2cf1088105b20e'
    advance(st,now,Path('incoming'))
    out=Path('report')
    out.mkdir(exist_ok=True)
    (out/'state.json').write_text(json.dumps(st,indent=2,allow_nan=False)+'\n')
    url=publish(st,out,os.environ['GITHUB_REPOSITORY'],os.environ['GITHUB_RUN_ID'],os.environ['GITHUB_SHA'])
    with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as f:
        print(f'## [Open Galilee 5 chart]({url})\n\nConfirmed benchmark {st["timeline"][-1]["confirmed"]:.2f} / 100. '
              f'Next stage {st["phase"]}.',file=f)
    matrix={'include':[{'id':k} for k in st['tasks']] or [{'id':'skip'}]}
    with open(os.environ['GITHUB_OUTPUT'],'a') as f:
        print('matrix='+json.dumps(matrix,separators=(',',':')),file=f)
        print('again='+('true' if st['tasks'] else 'false'),file=f)
    print('Next',st['tasks'])


if __name__=='__main__':
    main()
