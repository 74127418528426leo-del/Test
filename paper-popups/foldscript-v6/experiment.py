"""Data-only comparison of existing Vault assemblies and permanent return shoes."""
import itertools, struct, subprocess, tempfile, shutil, collections, time, random, zipfile
import numpy as np
from common import *
from shoe import validate,stiffness

def compile_worker(folder):
    compiler=shutil.which('g++') or shutil.which('clang++')
    require(compiler,'C++17 compiler missing')
    dest=Path(folder)/'follow'
    subprocess.run([compiler,*vault.FLAGS,str(HERE/'follow.cpp'),'-o',str(dest)],check=True)
    return dest

def frames(paths,subdivision=2):
    require(subdivision in (1,2,4,8,16),'Bad grid')
    y=np.asarray(paths)
    require(y.shape==(2,721,2) and np.all(np.isfinite(y)),'Expected measured or calculated force histories')
    grid=np.unique(np.r_[np.linspace(0,180,720*subdivision+1),.001,.01,.05,.125,179.875,179.95,179.99,179.999])
    result=[]
    for k in range(2):
        x=grid if k==0 else grid[::-1]
        f=[np.interp(x,np.linspace(0,180,721),y[k,:,i]) for i in (0,1)]
        result.extend(zip(x,[1 if k==0 else -1]*len(x),*f))
    return result

def patch_offsets(d):
    offsets=[]
    for k,child in [('RF','S0'),('RB','U1')]:
        p=d['reinforcementPatches'][k]
        a,b=d['lanes'][k]
        station=d['config']['q' if k=='RF' else 'qh']
        if p['width']<=7.5 or station+4.25<p['start'] or station-4.25>55-p['start']:
            offsets.append(0.)
            continue
        # Occupy the centre of the continuous unpunched land.
        bond=d['assumptions']['bondWidth']
        require(p['width']<=b-a-bond-.5,'Insufficient edge margin')
        offsets.append((-1 if d['lanes'][child][0]>b else 1)*bond/2)
    return offsets

def simulate(exe,d,s,plan,seats,trajectory,workers=8,log=False,dragSign=1):
    validate(s)
    require(len(plan)==len(seats) and (not log or len(plan)==1),'Plan and seat counts')
    require(all(x['jig'] is True for x in plan),'The return shoe needs an assembly reference')
    require(all(d['lanes'][k][1]-d['lanes'][k][0]==s['padWidth'] for k in ('RF','RB')),
            'This part requires a 22 mm root lane')
    require(dragSign in (-1,1),'Drag direction')
    vals=[stiffness(s),s['seatK'],s['pull'],s['drag']*dragSign,*s['directions'],s['strainLimit'],
          1.5*s['web']/(s['outer']-s['halfIsland'])**2,
          s['pressureLimit']*(s['padWidth']-2*s['guide'])*min(s['thickness'],s['toeHeight']),
          s['shearLimit']*4*s['halfIsland']*s['islandHalfHeight']]
    vals.extend(s[k] for k in ('loadFactor','railBase','railHeight','keeperStart','keeperEnd','keeperThickness',
        'toe','toeHeight','tailGap','padWidth','guide','web','lower','upper','islandHalfHeight','minSpace','preload'))
    vals+=patch_offsets(d)
    header=st.line([len(plan),workers,len(trajectory),int(log)])+st.design_text(d)+st.line(vals)
    pack=struct.Struct('=39d').pack
    payload=(header+''.join(map(st.line,trajectory))).encode()+b''.join(
        pack(*v,*st.sequence(y,2,-1,1)) for (_,v),y in zip(st.custom(plan),seats))
    raw=subprocess.check_output([str(exe)],input=payload).decode().splitlines()
    nt=len(trajectory)
    trace=[]
    if log:
        for row in raw[:-1]:
            f=row.split()
            require(len(f)==29 and f[0]=='pose','Bad trace')
            j=np.array(f[5:],float).reshape(-1,2)
            trace.append(dict(direction=int(f[1]),angle=float(f[2]),offset=list(map(float,f[3:5])),
                joints=dict(zip('A B C P G H D P2 E J3 K3 F3'.split(),j.tolist()))))
        raw=raw[-1:]
    require(len(raw)==len(plan),'Partial output')
    records=[]
    for x,line in zip(plan,raw):
        stage,u,v,n,direction,angle,metric,move,force=line.split()
        require(stage!='clear' or int(n)==nt,'Partial clearance')
        records.append(dict(id=x['id'],ok=stage=='clear',stage=stage,parts=[k for k in [u,v] if k!='-'],
          evaluated=int(n),direction=int(direction),firstAngle=None if float(angle)<0 else float(angle),
          witness=float(metric),peakShiftMm=float(move),minReserveN=None if float(force)>1e50 else float(force)))
    return records,trace

def baseline(d,plan,workers=8):
    a=vault.run_batch(vault.worker()[0],st.design_text(d),st.custom(plan),1,workers,2)
    out=[]
    for x,r in zip(plan,a):
        b=r['result']
        if 4+2*x['stock'][3]>5.0000001:
            b=dict(ok=False,stage='thickness',part='covers')
        out.append(dict(id=r['id'],ok=b['ok'],stage=b['stage'],firstAngle=b.get('angle'),
                   parts=b.get('parts',[b['part']] if 'part' in b else []),witness=b.get('depth',0)))
    return out

def compare(a,b):
    require(len(a)==len(b)>0 and len({x['id'] for x in a})==len(a),'Counts or IDs')
    n=collections.Counter()
    first={}
    causes=collections.Counter()
    for r,t in zip(a,b):
        require(r['id']==t['id'],'Order mismatch')
        key=('retained' if t['ok'] else 'lost') if r['ok'] else ('recovered' if t['ok'] else 'stillFailed')
        n[key]+=1
        if not t['ok']:causes[t['stage']+'/'+'/'.join(t['parts'])]+=1
        first.setdefault(key,dict(before=r,after=t))
    return dict(pairs=len(a),before=n['retained']+n['lost'],after=n['retained']+n['recovered'],
            recovered=n['recovered'],lost=n['lost'],first=first,failures=causes)

def source_check(d,f,g):
    require(f==g['design'] and d['id']==f['id'] and g['padDirs']['A']==g['padDirs']['B']==-1
            and g['padSides']['A']=='front' and g['padSides']['B']=='back','Incompatible mounting pads')
    require(g['assembly']['fixtureFzBiasMm']==.08,'Different F3 fitting instruction')
    c=f['config'];t=c['third'];lens=[55.,55.,*c['lengths'],*t['lengths']]
    require(all(abs(g['linkLengths'][k]-l)<1e-8 for k,l in zip(st.LINKS,lens)),'Stale lengths')
    feet=[25,25,c['q'],c['g'],c['qh'],c['q2'],t['alpha']*lens[4],t['beta']*lens[3]]
    require(math.dist(feet,st.sequence(g['assembly']['feet'],8,-150,150))<1e-8,'Station mismatch')
    require(d['lanes']==f['lanes'] and d['signs']==f['signs'] and
            d['reinforcementPatches']==f['reinforcementPatches'] and d['assumptions']==f['assumptions']
            and d['laminatedLinks']==f['laminatedLinks'],'Stock mismatch')
    for k in st.LINKS:
        m,=[r for r in g['meshes'] if r['name']==k]
        x=[p[0] for p in m['outline']]
        require([min(x),max(x)]==d['lanes'][k] and m['frame']==k,'Misregistered link '+k)
    for k in ('RF','RB'):
        p=d['reinforcementPatches'][k]
        m,=[r for r in g['meshes'] if r['name']==k+'-patch']
        mid=sum(d['lanes'][k])/2+patch_offsets(d)[('RF','RB').index(k)]
        require(m['frame']==k and len(m['vertices'])==8 and len(m['outline'])==4,'Root strip topology')
        want=set(itertools.product((mid-p['width']/2,mid+p['width']/2),(p['start'],55-p['start'])))
        require(all(min(math.dist(pt[:2],q) for pt in m['vertices'])<1e-8 and
                    min(math.dist(pt,q) for pt in m['outline'])<1e-8 for q in want),'Strip mismatch')
        require(all(min(math.dist(q,pt) for pt in m['vertices'])<1e-8 for q in
                    [(*pt,z) for pt in want for z in (.46,.94)]),'Strip thickness mismatch')

def load_study(path):
    # Read only JSON. Never extract or execute a source supplied in a study.
    from contextlib import nullcontext
    p=Path(path)
    with (zipfile.ZipFile(p) if p.is_file() else nullcontext()) as archive:
        if archive:
            names=[x for x in archive.namelist() if x.endswith('/candidate-kit/printed-design.json')
                   or x=='candidate-kit/printed-design.json']
            require(len(names)==1,'Expected exactly one Phase 4 candidate kit')
            prefix=names[0][:-len('candidate-kit/printed-design.json')]
        def get(key):
            if not archive:return read(p/key)
            name=prefix+key
            require(archive.namelist().count(name)==1 and archive.getinfo(name).file_size<32000000,'Missing or large data')
            return st.parse(archive.read(name))[0]
        d=get('candidate-kit/printed-design.json')
        fitted=get('candidate-kit/design.json')
        st.design_text(d);st.design_text(fitted)
        g=get('candidate-kit/geometry.json')
        source_check(d,fitted,g)
        return d,fitted,g,{n:get('reference/'+n+'.json') for n in ('corners','holdout')}|{
            'locked':get('experiments/full/locked-plan.json')}

def nominal():
    return dict(id='nominal',jig=True,errors={},slip={},stops={},stock=list(st.STOCK))

def shift(rows):
    return [dict(r,stops=dict(r['stops'],Fz=r['stops'].get('Fz',0)+.08)) for r in rows]

def independent(rows):
    require(len(rows)==16384,'Missing original corners')
    for i in range(64):
        p=rows[256*i]
        require(all(z['errors']==p['errors'] and z['stops']==p['stops'] for z in rows[i*256:i*256+256]),'Group differs')
        for mask in range(256):
            yield dict(p,id=f'free-{i:02d}-{mask:03d}',slip={k:(.01 if mask>>j&1 else -.01) for j,k in enumerate(st.FEET)})

def controls():
    pts=[(0.,0.)]+[(m*a,m*b) for m in (.001,.002,.0025,.003,.004,.005,.01)
                           for a,b in ((1,1),(-1,-1),(-1,1),(1,-1))]
    return [dict(nominal(),id=f'{x}/{y}',slip={'a':x,'b':y}) for x,y in pts]

def random_plan(seed,n,scale,standard):
    gen=random.Random(seed)
    def sample(keys,span):return {k:gen.uniform(-span,span) for k in keys}
    return [dict(nominal(),id=f'draw-{j:05d}',errors=sample(st.FIELDS,.025 if standard else 0.),
            stops=sample(st.STOPS,.025 if standard else 0.),slip=sample(st.FEET[2:],.010 if standard else 0.)|
            sample(st.FEET[:2],scale)) for j in range(n)]

def grid(levels):
    return [dict(nominal(),id=f'{x}/{y}',slip={'a':x,'b':y}) for x,y in itertools.product(levels,repeat=2)]
