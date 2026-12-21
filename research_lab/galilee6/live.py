"""Publish only structured data from the current GitHub run. Run with python -I."""
import base64
import json
import math
import os
from pathlib import Path
import random
import re
import selectors
import subprocess as sp
import sys
import time

REPO='74127418528426leo-del/Test'
BRANCH='refs/heads/galilee6-live'
TOKEN=os.environ.pop('PULSE_TOKEN','')
RUN=int(os.getenv('GITHUB_RUN_ID',0))
ATTEMPT=int(os.getenv('GITHUB_RUN_ATTEMPT',1))
ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'work'


def git(args,stdin=None,env=None):
    return sp.run(['git',*args],input=stdin,stdout=sp.PIPE,stderr=sp.PIPE,cwd=ROOT,
                  env=env,timeout=15,check=True).stdout.decode().strip()


def read(p):
    return json.loads(p.read_text())


def compact(r):
    fields={'score':r['score'],'motion':r['raw']['local_px'],'heads':r['vision']['head_coverage'],
            'detail':r['metrics']['Detail'],'active':r['raw']['active'],'unique':r['unique']}
    if 'jepa' in r:
        fields['cosine']=r['jepa']['action_cos']
    if 'cue' in r:
        fields['cue']=r['cue']
    assert all(type(x) in (int,float) and math.isfinite(x) for x in fields.values())
    fields['flags']=[s for s in r['flags'] if s in {
        'repeat or freeze','weak local action','cut or severe discontinuity','first frame mismatch',
        'blur','lost head regions','weak water motion'}]
    return fields


def plan(st):
    stage=len(st['timeline'])
    latest=st['timeline'][-1]
    def apply(data):
        if stage==1:
            data.clear()
            data.update(schema=1,run=RUN,attempt=ATTEMPT,commit=os.getenv('GITHUB_SHA',''),start=st['start'],jobs={},
                        diagnostic=bool(st.get('diagnostic')))
        data.update(phase=st['phase'],stage=stage if st['tasks'] else stage-1,reason=st['reason'],
                    confirmed=latest['confirmed'],scores=latest['scores'],search=latest['search'])
        if 'studio' in st:
            data['studio']=st['studio']
        if 'lookahead' in st:
            q=st['lookahead']
            data['prediction']=dict(**q['forecast'],pairs=q['matched'],reused=q['cached'],
                                    observed=q.get('observed'))
        for a in st['attempts']:
            job=data['jobs'][a['tag']]
            job['verdict']=a['verdict']
            if 'warnings' in a:
                job.update(warnings=a['warnings'],geometry=a['geometry'],benchmark=a.get('benchmark',''))
                if 'motionError' in a:
                    job['motionError']=a['motionError']
            if 'native' in a:
                job['result']=compact(a['native'])
            if 'selection' in a:
                job['readings']=[compact(r) for r in a['selection']['drafts']]
            status='failed' if a['verdict']=='missing or invalid evidence' else 'finished'
            if job['phase']!=status:
                change(job,status,latest['time'])
        for name,t in st['tasks'].items():
            key=f'v6-{stage}-{name}'
            data['jobs'][key]=dict(phase='queued',mode=st['phase'],stage=stage,scene=t['scene'],
                drafts=len(t['pool']),index=0,total=0,completed=0,events=[],updated=latest['time'],
                at=latest['time'],started=None)
            if 'studio' in t:
                data['jobs'][key].update(arm=t['studio'],recipe=t['choice'],estimate=t.get('forecast'))
    return apply


def change(job,phase,now,index=0,total=0,completed=0):
    if (phase,index)!=(job['phase'],job['index']):
        job['events'].append([now,phase,index])
        job.update(at=now,index=index,phase=phase,total=total,completed=completed)
        job.pop('cpu',None)
        job.pop('ram',None)
    job['updated']=now
    if job.get('started') is None:
        job['started']=now


def mutate(data,fn,initial=False):
    prior=(data.get('run',0),data.get('attempt',0))
    if prior>(RUN,ATTEMPT) or (not initial and prior[0]!=RUN):
        return False
    if initial and prior==(RUN,ATTEMPT) and data.get('stage',0)>1:
        return False
    data['attempt']=ATTEMPT
    fn(data)
    data['updated']=int(time.time())
    return True


def upload(fn,initial=False):
    # Pull and merge on each update. Fast-forward pushes alone can change the feed.
    if not TOKEN or os.getenv('GITHUB_REPOSITORY')!=REPO or not RUN:
        print('::warning::No live publisher for this environment',flush=True)
        return False
    env=os.environ.copy()
    value=base64.b64encode(('x-access-token:'+TOKEN).encode()).decode()
    env.update(GIT_CONFIG_COUNT='1',GIT_CONFIG_KEY_0='http.https://github.com/.extraheader',
               GIT_CONFIG_VALUE_0='AUTHORIZATION: basic '+value,GIT_TERMINAL_PROMPT='0',
               GIT_AUTHOR_NAME='github-actions[bot]',GIT_COMMITTER_NAME='github-actions[bot]',
               GIT_AUTHOR_EMAIL='41898282+github-actions[bot]@users.noreply.github.com',
               GIT_COMMITTER_EMAIL='41898282+github-actions[bot]@users.noreply.github.com')
    if 'LIVE_STAGE' not in env:
        # The trusted board already has checkout credentials for its chart.
        for key in ('GIT_CONFIG_COUNT','GIT_CONFIG_KEY_0','GIT_CONFIG_VALUE_0'):
            env.pop(key,None)
    url='origin' if 'LIVE_STAGE' not in env else 'https://github.com/'+REPO+'.git'
    for i in range(5):
        try:
            parent=[]
            data={}
            if not initial or git(['ls-remote','--heads',url,BRANCH],env=env):
                git(['fetch','--depth=1','--no-tags','--quiet',url,BRANCH],env=env)
                head=git(['rev-parse','FETCH_HEAD'])
                if git(['ls-tree','--name-only',head])!='live.json':
                    raise ValueError('Unexpected files in the live branch')
                parent=['-p',head]
                data=json.loads(git(['show',head+':live.json']))
            if not mutate(data,fn,initial):
                return False
            body=(json.dumps(data,ensure_ascii=True,allow_nan=False,indent=1)+'\n').encode()
            assert len(body)<100000
            blob=git(['hash-object','-w','--stdin'],body)
            tree=git(['mktree'],f'100644 blob {blob}\tlive.json\n'.encode())
            commit=git(['commit-tree',tree,*parent,'-m',f'Galilee render measurements {RUN}'],env=env)
            git(['push','--quiet',url,commit+':'+BRANCH],env=env)
            return True
        except (sp.CalledProcessError,sp.TimeoutExpired) as e:
            if i==4:
                print('::warning::Live snapshot unavailable during git '+str(e.cmd[1]),flush=True)
                return False
            time.sleep(random.uniform(.4,1.5)*(i+1))
        except Exception as e:
            print('::warning::Invalid telemetry '+type(e).__name__,flush=True)
            return False


def usage(group):
    ticks=rss=0
    for stat in Path('/proc').glob('[0-9]*/stat'):
        try:
            fields=stat.read_text().rsplit(')',1)[1].split()
            if int(fields[2])==group:
                ticks+=sum(map(int,fields[11:15]))
                rss+=int(fields[21])
        except (OSError,ValueError,IndexError):
            continue
    return dict(cpu=round(ticks/os.sysconf('SC_CLK_TCK'),1),ram=round(rss*os.sysconf('SC_PAGE_SIZE')/1048576))


def mark(phase,index=0,total=0,completed=0,stats=None):
    name='v6-'+os.environ['LIVE_STAGE']+'-'+os.environ['TASK']
    now=int(time.time())
    def apply(data):
        j=data['jobs'][name]
        if j['stage']!=data['stage'] or data['phase']=='done':
            raise ValueError('old stage')
        change(j,phase,now,index,total,completed)
        if stats:
            j.update(stats)
        if total:
            j['completed']=max(j['completed'],min(total,completed))
        drafts=WORK/'draft-readings.json'
        if drafts.exists():
            j['readings']=[compact(r) for r in read(drafts)]
        sel=WORK/'selection.json'
        if sel.exists():
            j['choice']=read(sel)['choice']
        res=WORK/'result.json'
        if res.exists():
            j['result']=compact(read(res)['native'])
    upload(apply)


def progress(text,n):
    # Count only completed iterations printed by the native sampler.
    values=re.findall(r'\|\s*(\d+)/(\d+)\s+-\s+[\d.]+s/it',text)
    return max([int(a) for a,b in values if int(b)==n and 0<int(a)<=n] or [0])


def run(phase,index,total,args):
    mark(phase,index,total)
    # Credentials remain in the isolated supervisor. Pass through the original exit code.
    proc=sp.Popen(args,stdout=sp.PIPE,stderr=sp.STDOUT,start_new_session=True,bufsize=0)
    chunks=selectors.DefaultSelector()
    chunks.register(proc.stdout,selectors.EVENT_READ)
    tick=time.monotonic()
    count=0
    tail=''
    try:
        while True:
            send=False
            if chunks.select(timeout=2):
                block=os.read(proc.stdout.fileno(),16384)
                if not block:
                    break
                sys.stdout.buffer.write(block)
                sys.stdout.buffer.flush()
                tail=(tail+block.decode(errors='replace'))[-4096:]
                p=progress(tail,total) if total else 0
                if p>count:
                    count=p
                    send=True
                if phase=='screen' and b'Draft ' in block:
                    send=True
            if send or time.monotonic()-tick>90:
                mark(phase,index,total,count,usage(proc.pid))
                tick=time.monotonic()
    finally:
        chunks.close()
    code=proc.wait()
    if code:
        mark('failed')
        raise SystemExit(code)


if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='plan':
        state=read(ROOT/'report/state.json')
        upload(plan(state),initial=len(state['timeline'])==1)
    elif mode=='run':
        run(sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5:])
    else:
        mark(mode)
