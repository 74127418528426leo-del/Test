"""Paired stress replays. Models are immutable, results always go to a fresh directory."""
import copy, time, tempfile, random, collections, resource, subprocess, platform, sys
import numpy as np
from common import *
import shoe, loads6
import experiment as ex

def clip_area(poly,x0,y0,x1,y1):
    for k,sign,limit in [(0,1,x0),(0,-1,x1),(1,1,y0),(1,-1,y1)]:
        if not poly:return 0.
        out=[]
        for a,b in zip(poly[-1:]+poly[:-1],poly):
            ca=sign*(a[k]-limit)>=0
            cb=sign*(b[k]-limit)>=0
            if ca!=cb:
                t=(limit-a[k])/(b[k]-a[k])
                out.append([u+t*(v-u) for u,v in zip(a,b)])
            if cb:out.append(b)
        poly=out
    return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly[-1:]+poly[:-1],poly)))/2

def change(d,fit,g,start):
    """Relocate root strips at constant volume. Check the full support footprint."""
    nd,nf,ng=copy.deepcopy((d,fit,g))
    mesh={m['name']:m for m in ng['meshes']}
    for key in ('RF','RB'):
        a=d['reinforcementPatches'][key]
        require(a['start']==20 and a['width']==6,'Unexpected root patch')
        width=(55-2*a['start'])*a['width']/(55-2*start)
        xl,xr=d['lanes'][key]
        require(xr-xl==22 and 22-width-d['assumptions']['bondWidth']>=.5-1e-9,'Cut margin')
        mid=(xl+xr)/2
        patch=mesh[key+'-patch']
        for design in (nd,nf,ng['design']):design['reinforcementPatches'][key].update(start=start,width=width)
        center=mid+ex.patch_offsets(nd)[('RF','RB').index(key)]
        rect=center-width/2,start,center+width/2,55-start
        require(abs(clip_area(mesh[key]['outline'],*rect)-90)<1e-7,'Unsupported root reinforcement')
        for pt in patch['outline']+patch['vertices']:
            pt[0]=rect[0 if pt[0]<mid else 2]
            pt[1]=rect[1 if pt[1]<27.5 else 3]
    require(ng['design']==nf,'Fitted geometry mismatch')
    return nd,nf,ng

def choose(d,fit,g,reference,s):
    records=[]
    for start in (20,20.5,21.,21.25,21.5,22.,23.,24.,24.25,24.375):
        nd,nf,ng=change(d,fit,g,start)
        z=shoe.optimize(s,reference['axialBoundsN'],start)
        records.append(dict(start=start,**z))
    valid=[(max(t['score'] for t in r['trials'] if not t['rejected']),r['start'],r['candidate'])
           for r in records if r['candidate']]
    require(valid,'Infeasible within fixed stock and material limits. No proposed repair.')
    _,best,candidate=max(valid)
    return *change(d,fit,g,best),candidate,records

def mkholdout(seed,n):
    return ex.shift(ex.random_plan(seed,n,.5,True))

def jitter(seed,rows,scale):
    rng=random.Random(seed)
    return [[rng.uniform(-scale,scale) for i in range(2)] for x in rows]

def table(records):
    return [dict(id=r['id'],ok=r['ok'],reason=r['stage']) for r in records]

def feedback(exe,nd,nf,ng,candidate,newpaths):
    history=[]
    previous=newpaths
    for rep in range(12):
        trail=ex.frames(previous)
        proof,curve=ex.simulate(exe,nd,candidate,ex.shift([ex.nominal()]),[[0.,0.]],trail,1,True)
        require(proof[0]['ok'] and len(curve)==len(trail),'Nominal replay blocked '+str(proof))
        paths=[]
        for sign in [1,-1]:
            poses=[v for v in curve if v['direction']==sign][::sign]
            a,R,N,res=loads6.reactions(nf,ng,poses)
            paths.append(R@[800,.05,sign*.05])
        update=np.array(paths)
        error=float(abs(update-previous).max())
        history.append(error)
        if error<1e-8:
            return curve,trail,history
        previous=update
    raise ValueError('Unresolved load feedback '+str(history))

def audit(source,out,full=True,workers=8,seed=428630973):
    require(1<=workers<=16 and type(seed)==int,'Workers or seed')
    start=time.perf_counter()
    d,fit,g,plans=ex.load_study(source)
    s=shoe.spec()
    planHashes={key:fingerprint(rows) for key,rows in plans.items()}
    require({k:len(rows) for k,rows in plans.items()}==dict(locked=5120,holdout=6144,corners=16384),
            'Incomplete reference set')
    # Freeze draws before scoring. This is public reproducibility, not secret validation.
    draws=mkholdout(seed,1024)
    ids=[x['id'] for x in draws]
    seats=jitter(seed+1,ids,s['stopError'])
    frozen=dict(seed=seed,plan=draws,errors=seats)
    save(out/'frozen.json',frozen)
    old,old_loads,paths,tr=loads6.compute(fit,g)
    nd,nf,ng,candidate,search=choose(d,fit,g,old,s)
    load,scenarios,newpaths,trace=loads6.compute(nf,ng)
    ex.source_check(nd,nf,ng)
    a=shoe.variation(candidate,load['axialBoundsN'])
    chosen=nd['reinforcementPatches']['RF']['start']
    require(sum(a['footBoundsMm'])<shoe.threshold(chosen),'Insufficient root clearance')
    require(not a['rejected'],'New reaction envelope invalidates shoe')
    source_record=dict(printed=nd,fitted=nf,geometry=ng,shoe=candidate,f3Offset=.08,rootOffsetsMm=ex.patch_offsets(nd),
        planHashes=planHashes,inputGeometry=fingerprint(g),historicalBase=fingerprint(d),units='mm',loadModel=load,code=versions())
    code=fingerprint(source_record)
    save(out/'master.json',source_record)
    save(out/'search.json',search)
    save(out/'loads.json',dict(control=old_loads,candidate=scenarios))
    t=time.perf_counter()
    exe=ex.compile_worker(out)
    compile_elapsed=time.perf_counter()-t
    curve,trail,iterations=feedback(exe,nd,nf,ng,candidate,newpaths)
    from graph import verify_motion
    from sweep import root_sweep
    independent=verify_motion(nf,curve)
    sweep=root_sweep(chosen,max(a['footBoundsMm']))
    require(sweep['state']=='bounded','Root plane sweep '+sweep['state'])
    save(out/'feedback.json',dict(model=code,residualsN=iterations,trail=trail))
    save(out/'motion.json',dict(model=code,trace=curve))
    differences=[max(math.dist(x['joints'][k],y['joints'][k]) for k in x['joints']) for x,y in zip(curve,curve[::-1])]
    # This isolates contact sensitivity. Load paths are prescribed, not iteratively refitted.
    travel=[x['joints']['F3'][1] for x in curve]
    gage=dict(parts=['RF','RB'],poses=len(curve),highestF3=max(travel),lowestF3=min(travel),
              maxDirectionalDifference=max(differences),closedF3=[travel[0],travel[-1]])
    summary=dict(**scope(),source=code,seed=seed,frozen=fingerprint(frozen),
        thresholdBefore=shoe.threshold(),thresholdAfter=shoe.threshold(chosen),
        tried=sum(r['screened'] for r in search),eligible=sum(r['eligible'] for r in search),shoe=candidate,
        contact=a,patch=nd['reinforcementPatches']['RF'],oldLoad=old,newLoad=load,
        loadWorse={key:sum(x['compressionOverEuler'][key]<y['compressionOverEuler'][key]
                 for x,y in zip(old_loads,scenarios)) for key in st.LINKS},
        curve=gage,independent=independent,rootInterval=sweep,feedbackResidualsN=iterations,tests={},scopeNote='No physical verification. Conditional geometry with nominal fitted forces. No yield estimate.')
    costs=[]
    def case(name,plan,err=None,config=None,design=None,ref=None,drag=1):
        begin=time.perf_counter()
        if err is None:err=[[0.,0.]]*len(plan)
        reused=ref is not None
        if ref is None:ref=ex.baseline(d,plan,workers)
        dt=time.perf_counter()
        new,_=ex.simulate(exe,design or nd,config or candidate,plan,err,trail,workers,dragSign=drag)
        elapsed=time.perf_counter()-dt
        report=ex.compare(ref,new)
        report['actualPoseChecks']=sum(x['evaluated'] for x in new)
        report['maxSeatError']=max(max(map(abs,e)) for e in err)
        report['controlReused']=reused
        summary['tests'][name]=report
        costs.append(dict(name=name,controlSeconds=dt-begin,solveSeconds=elapsed,
                          rowsPerSecond=len(plan)/elapsed,posesPerSecond=report['actualPoseChecks']/elapsed))
        save(out/(name+'.json'),dict(model=code,plan=plan,stopErrors=err,dragSign=drag,control=ref,candidate=new,
                                shoe=config or candidate,printedDesign=design or nd))
        print(name,report['pairs'],report['before'],report['after'],report['recovered'],report['lost'],flush=True)
        return ref,new
    control=ex.shift(ex.controls())
    ref,raw=case('small',control)
    case('same-direction',control,config=dict(candidate,directions=[1,1]),ref=ref)
    wide=ex.shift(ex.grid([round(i*.05,3) for i in range(-10,11)]))
    ref,vals=case('island',wide)
    for e in (.005,.0095,.010,.011,.050,.50):
        for sign in (-1,1):
            name='seats-'+str(e)+('-ab' if sign==1 else '-ba')
            case(name,wide,[[sign*e,-sign*e]]*len(wide),ref=ref)
    for sign in (-1,1):
        for side in (-1,1):
            case('blade-'+('thin' if sign<0 else 'wide')+('-ba' if side<0 else '-ab'),
                wide,[[side*.0095,-side*.0095]]*len(wide),
                config=dict(candidate,web=candidate['web']+sign*s['webError']),ref=ref)
    # Hold the printed patch at its old location to isolate the shoe.
    case('shoe-only',wide,[[.0095,-.0095]]*len(wide),design=d,ref=ref)
    case('low-stiffness',wide,config=dict(candidate,E=500,retained=.45),ref=ref)
    case('high-friction',wide,config=dict(candidate,drag=.075),ref=ref)
    case('creep',wide,config=dict(candidate,retained=.35,seatK=40),ref=ref)
    case('reverse-drag',wide,config=candidate,ref=ref,drag=-1)
    case('stock',ex.shift([dict(ex.nominal(),id=str(i),stock=list(row[-4:])) for i,(_,row) in enumerate(st.materials())]))
    case('blind-draw',draws,seats)
    if full:
        for name in ['locked','holdout','corners','free']:
            sourceplan=plans[name] if name!='free' else list(ex.independent(plans['corners']))
            plan=ex.shift(sourceplan)
            ref,new=case(name,plan)
            case(name+'-shift',plan,jitter(seed+2,plan,s['stopError']),ref=ref)
            if name=='free':
                case('transfer-to-stops',[dict(r,slip=dict(r['slip'],a=0.,b=0.)) for r in plan],
                     [[r['slip']['a'],r['slip']['b']] for r in plan],ref=ref)
            if name=='holdout':
                seven=['mixed-004','mixed-066','mixed-162','mixed-243','mixed-411','mixed-416','mixed-494']
                summary['priorSeven']=[r for r in new if r['id'] in [x+'-shareAB' for x in seven]]
    summary['decision']='HOLD. Assess all losses, permanent stop drift, force feedback, material tests and two physical builds.'
    save(out/'summary.json',summary)
    save(out/'performance.json',dict(seconds=time.perf_counter()-start,workers=workers,compileSeconds=compile_elapsed,
        host=platform.platform(),peakChildKiB=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
        peakPythonKiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,cases=costs,
        limits='Linux peak RSS includes compiler as child. Rates include data conversion. No AI inference or fabrication measured.'))
    exe.unlink()
    return summary
