#!/usr/bin/env python3
"""Optional batched quasi-static load replay. Requires NumPy 2+ and SciPy."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='1'
import argparse
from functools import lru_cache
from pathlib import Path
import json
import time
import tempfile
import numpy as np
from scipy.linalg import eigvalsh
import run
from studies import LINKS,require,design_text,sha

ENDS = [('A','C'),('B','C'),('P','D'),('G','D'),('P2','E'),('H','E'),('J3','F3'),('K3','F3')]
JOINTS = [('A','RF','front'),('B','RB','back'),('C','RF','RB'),('P','S0','RF'),
          ('G','S1','back'),('D','S0','S1'),('P2','U0','S0'),('H','U1','RB'),
          ('E','U0','U1'),('J3','V0','U0'),('K3','V1','S1'),('F3','V0','V1')]
GRID = np.linspace(0,180,721)
RAD = np.deg2rad(GRID)


@lru_cache(maxsize=256)
def beam(length,width,plies,start,patch_width,bond):
    """Stepped pinned beam. Return the first critical load for E = 1 MPa."""
    def section(w):
        widths=np.array([width]*plies+([w,w] if w else []))
        z=.11+np.arange(len(widths))*.24
        neutral=(widths@z)/widths.sum()
        return widths.sum()*.22**3/12 + bond*.22*(widths@((z-neutral)**2))
    pieces=[(length,section(0))]
    if patch_width:
        pieces=[(start,section(0)),(length-2*start,section(patch_width)),(start,section(0))]
    count=32*len(pieces)+2
    stiff=np.zeros((count,count))
    geo=np.zeros_like(stiff)
    for i,(step,inertia) in enumerate(pieces):
        l=step/16
        k=inertia/l**3*np.array([[12,6*l,-12,6*l],[6*l,4*l*l,-6*l,2*l*l],
                                [-12,-6*l,12,-6*l],[6*l,2*l*l,-6*l,4*l*l]])
        g=np.array([[36,3*l,-36,3*l],[3*l,4*l*l,-3*l,-l*l],
                    [-36,-3*l,36,-3*l],[3*l,-l*l,-3*l,4*l*l]])/(30*l)
        for j in range(32*i,32*(i+1),2):
            stiff[j:j+4,j:j+4]+=k
            geo[j:j+4,j:j+4]+=g
    keep=np.arange(1,count)
    keep=keep[keep!=count-2]
    ix=np.ix_(keep,keep)
    result=float(eigvalsh(stiff[ix],geo[ix],subset_by_index=(0,0))[0])
    require(result>0,'Invalid capacity')
    return result


def mechanics(design,geometry,trace):
    require(geometry['design']==design,'Mesh source and design differ')
    require(design['config']['side']=='back','This load model requires the rear guide')
    records=[p for p in trace if (p['angle']*4).is_integer()]
    require(np.array_equal([v['angle'] for v in records],GRID),'Incorrect motion grid')
    require(not any(x['firstContact'] for x in trace),'Nominal contact requires resolution first')
    joint={k:np.array([v['joints'][k] for v in records]) for k in records[0]['joints']}
    shapes={m['name']:m for m in geometry['meshes']}
    require(len(shapes)==len(geometry['meshes']),'Repeated mesh name')
    n=len(records)
    angles={'front':np.zeros(n),'back':RAD}
    origin,dirn,lengths,mass,params={},{},{},{},{}
    potential=np.zeros(n)
    # Each configuration solves three independent right hand sides at once.
    # They represent the weight, spring and friction contributions.
    M=np.zeros((n,24,24))
    rhs=np.zeros((n,24,3))
    for i,(name,(s,t)) in enumerate(zip(LINKS,ENDS)):
        u=joint[t]-joint[s]
        lengths[name]=float(np.linalg.norm(u[0]))
        length=lengths[name]
        require(abs(geometry['linkLengths'][name]-length)<1e-8,'Stale length '+name)
        origin[name]=joint[s]
        dirn[name]=u/np.linalg.norm(u,axis=1)[:,None]
        angles[name]=np.unwrap(np.arctan2(u[:,1],u[:,0]))
        xy=np.asarray(shapes[name]['outline'],dtype=float)
        require(xy.ndim==2 and xy.shape[1]==2 and 3<=len(xy)<=2048 and np.isfinite(xy).all(),'Invalid outline')
        xlo,xhi=design['lanes'][name]
        require(xy[:,0].min()>=xlo-1e-7 and xy[:,0].max()<=xhi+1e-7 and
                xy[:,1].min()>=-1e-7 and xy[:,1].max()<=length+1e-7,'Outline outside body')
        q=np.roll(xy,-1,0)
        cross=xy[:,0]*q[:,1]-xy[:,1]*q[:,0]
        twice=cross.sum()
        require(abs(twice)>1e-8,'Degenerate outline')
        center=(cross@(xy[:,1]+q[:,1]))/(3*twice)
        plies=1+int(name in design['laminatedLinks'])
        body=abs(twice)*.5*(.46 if plies==2 else .22)*800e-9
        patch=design['reinforcementPatches'].get(name,dict(start=0,width=0))
        a,w=patch['start'],patch['width']
        extra=(length-2*a)*w*.48*800e-9
        params[name]=(length,xhi-xlo,plies,a,w)
        mass[name]=float(body+extra)
        com=origin[name]+dirn[name]*((body*center+extra*length/2)/mass[name])
        weight=mass[name]*9.81
        potential+=weight*com[:,1]
        rhs[:,3*i+1,0]=weight
        rhs[:,3*i+2,0]=weight*(com[:,0]-origin[name][:,0])
    torque=np.zeros((n,3))
    torque[:,0]=np.gradient(potential,RAD,edge_order=2)
    events={k:[] for k in LINKS}
    for ji,(key,a,b) in enumerate(JOINTS):
        phi=np.unwrap(angles[a]-angles[b])
        omega=np.gradient(phi,RAD,edge_order=2)
        torque[:,1]+=(phi-phi[0])*omega
        torque[:,2]+=abs(omega)
        for label,sign in ((a,1),(b,-1)):
            if label not in LINKS:
                continue
            base=3*LINKS.index(label)
            delta=joint[key]-origin[label]
            M[:,base,2*ji]=sign
            M[:,base+1,2*ji+1]=sign
            M[:,base+2,2*ji:2*ji+2]=sign*np.column_stack((-delta[:,1],delta[:,0]))
            rhs[:,base+2,1]+=sign*(phi-phi[0])
            rhs[:,base+2,2]+=sign*np.sign(omega)
            location=(dirn[label]*delta).sum(axis=1)
            events[label].append((location,ji,sign))
    # The material scenario changes only the forces or the beam capacity.
    # There is one 24 by 24 matrix per pose, irrespective of scenario count.
    basis=np.linalg.solve(M,rhs)
    condition=np.linalg.cond(M).max()
    require(np.isfinite(condition) and np.isfinite(basis).all(),'Singular equilibrium')
    residual=M@basis-rhs
    cuts={}
    for label,items in events.items():
        items.sort(key=lambda t:t[0][0])
        actions=np.stack([sign*(basis[:,2*i:2*i+2,:]*dirn[label][:,:,None]).sum(axis=1)
                          for _,i,sign in items],axis=1)
        cuts[label]=actions.cumsum(axis=1)[:,:-1,:]
    return dict(cuts=cuts,params=params,torque=torque,residual=residual,
                maxCondition=float(condition),mass=mass)


def scenarios(model,settings):
    rows=[]
    for E,bond,stiff,friction,density in settings:
        weights=np.array([density/800,stiff,friction])
        torque=model['torque']@weights
        result=dict(compositeFraction=bond,stiffNmmPerRad=stiff,frictionNmm=friction,
                    assumedENperMm2=E,densityKgM3=density,
                    inputTorqueRangeNmm=[float(torque.min()),float(torque.max())],
                    maxCondition=model['maxCondition'],
                    maxBasisResidual=float(abs(model['residual']@weights).max()),
                    maxCompressionN={},idealPinnedEulerN={},compressionOverEuler={},
                    peakAngleDegrees={},firstEulerExceedanceDegrees={})
        for link in LINKS:
            load=np.maximum(0,(model['cuts'][link]@weights).max(axis=1))
            limit=E*beam(*model['params'][link],bond)
            failure=np.where(load>limit)[0]
            result['maxCompressionN'][link]=float(load.max())
            result['idealPinnedEulerN'][link]=limit
            result['compressionOverEuler'][link]=float(load.max()/limit)
            result['peakAngleDegrees'][link]=float(GRID[load.argmax()])
            result['firstEulerExceedanceDegrees'][link]=float(GRID[failure[0]]) if failure.size else None
        rows.append(result)
    return rows


def compare(actual,reference):
    require(len(reference)==len(actual)==9,'Expected nine scenarios')
    diff=0.
    for row,ref in zip(actual,reference):
        for k in ('compositeFraction','stiffNmmPerRad','frictionNmm','assumedENperMm2','firstEulerExceedanceDegrees'):
            require(row[k]==ref[k],'Differing '+k)
        for k in ('idealPinnedEulerN','maxCompressionN','compressionOverEuler'):
            for label in LINKS:
                err=abs(row[k][label]-ref[k][label])
                require(err<=1e-7,'Different '+k+' on '+label)
                diff=max(err,diff)
        require(max(abs(a-b) for a,b in zip(row['inputTorqueRangeNmm'],ref['inputTorqueRangeNmm']))<=1e-7,
                'Differing torque')
    return diff


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('design')
    parser.add_argument('--compare',action='store_true')
    parser.add_argument('--sweep',action='store_true')
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    src=run.Inputs(args.design)
    d=src.load('design.json')
    g=src.load('geometry.json')
    exe,manifest=run.worker()
    start=time.perf_counter()
    trace=run.run_batch(exe,design_text(d),[],2,1)
    model=mechanics(d,g,trace)
    base=[(e,c,.05,.05,800) for e in (500,1000,2000) for c in (0,.5,1)]
    rows=scenarios(model,base)
    worst=max(rows,key=lambda r:max(r['compressionOverEuler'].values()))
    summary=dict(**run.STATUS,poses=721,computedEquilibriumSystems=721,
                 largestCompressionRatio=max(worst['compressionOverEuler'].values()),
                 limitingLink=max(worst['compressionOverEuler'],key=worst['compressionOverEuler'].get),
                 limits='Hypothetical loads. Slipping plies, lateral failure, creasing and fabrication need bench validation.')
    if args.compare:
        summary['referenceMaxAbsError']=compare(rows,src.load('evidence/forces.json')['scenarios'])
    if args.sweep:
        extra=[(e,c,s,f,rho) for e in (500,1000,2000) for c in (0,.25,.5,.75,1)
               for s in (.025,.05,.1) for f in (.025,.05,.1) for rho in (650,800,950)]
        rows.extend(scenarios(model,[x for x in extra if x not in base]))
    summary.update(seconds=time.perf_counter()-start, combinations=len(rows),
                   aboveOne=sum(max(r['compressionOverEuler'].values())>1 for r in rows))
    out=Path(tempfile.mkdtemp(prefix='vault-loads-',dir=args.out)).resolve()
    data=run.dump(dict(summary=summary,scenarios=rows))
    (out/'loads.json').write_bytes(data)
    (out/'manifest.json').write_bytes(run.dump(dict(**manifest,model=sha(Path(__file__).read_bytes()),
        numpy=np.__version__,inputs=src.hashes,outputSHA256=sha(data))))
    print(json.dumps(dict(directory=str(out),**summary)))


if __name__=='__main__':
    main()
