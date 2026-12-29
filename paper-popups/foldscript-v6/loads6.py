"""Nominal equilibrium and direction-aware support reactions in mm,N. No load calibration."""
from common import *
import numpy as np
import itertools
import loads as parent

def trace(design,division=1):
    return vault.run_batch(vault.worker()[0],st.design_text(design),[],2,1,division)

def reactions(d,g,poses):
    """Rebuild equilibrium independently for the full vector reactions at the roots.
    Hinges are at world positions. Moment balance about each proximal pin.
    """
    rows=[p for p in poses if p['angle']*4==round(p['angle']*4)]
    require(len(rows)==721,'Expected standard load grid')
    a=np.deg2rad([p['angle'] for p in rows])
    pin={key:np.array([p['joints'][key] for p in rows]) for key in rows[0]['joints']}
    mesh={m['name']:m for m in g['meshes']}
    ori={'front':a*0,'back':a}
    origins={}
    matrix=np.zeros((len(a),24,24))
    rhs=np.zeros((len(a),24,3))
    for i,(start,end) in enumerate(parent.ENDS):
        name=st.LINKS[i]
        origins[name]=pin[start]
        xy=pin[end]-pin[start]
        ori[name]=np.unwrap(np.arctan2(xy[:,1],xy[:,0]))
        poly=mesh[name]['outline']
        area=moment=0.
        # Area and first moment by signed triangle fan.
        for (x,y),(u,v) in zip(poly,poly[1:]+poly[:1]):
            tri=.5*(x*v-y*u)
            area+=tri
            moment+=tri*(y+v)/3
        thick=.46 if name in d['laminatedLinks'] else .22
        length=g['linkLengths'][name]
        patch=d['reinforcementPatches'].get(name,{'start':0,'width':0})
        vol=abs(area)*thick
        extra=(length-2*patch['start'])*patch['width']*.48
        rhs[:,3*i+1,0]=(vol+extra)*9.81e-9
        rhs[:,3*i+2,0]=(vol*moment/area+extra*length/2)*np.cos(ori[name])*9.81e-9
    for j,(axis,one,two) in enumerate(parent.JOINTS):
        phi=np.unwrap(ori[one]-ori[two])
        for body,flip in [(one,1),(two,-1)]:
            if body in ['front','back']:continue
            k=3*st.LINKS.index(body)
            y,z=(pin[axis]-origins[body]).T
            matrix[:,k,2*j]=matrix[:,k+1,2*j+1]=flip
            matrix[:,k+2,2*j]=-flip*z
            matrix[:,k+2,2*j+1]=flip*y
            rhs[:,k+2,1]+=flip*(phi-phi[0])
            rhs[:,k+2,2]+=flip*np.sign(np.gradient(phi,a,edge_order=2))
    R=np.linalg.solve(matrix,rhs)
    residual=float(abs(matrix@R-rhs).max())
    require(residual<1e-7 and np.isfinite(R).all(),'Equilibrium failed')
    root=np.stack((-R[:,0],-np.cos(a[:,None])*R[:,2]-np.sin(a[:,None])*R[:,3]),1)
    normal=np.stack((-R[:,1],-np.sin(a[:,None])*R[:,2]+np.cos(a[:,None])*R[:,3]),1)
    return a,root,normal,residual

def compute(d,g):
    tr=trace(d)
    m=parent.mechanics(d,g,tr)
    a,R,N,err=reactions(d,g,tr)
    # Independent projection back onto the inherited axial cut equations.
    selected=[p['joints'] for p in tr if (p['angle']*4).is_integer()]
    cross=0.
    for i,(node,part) in enumerate([('A','RF'),('B','RB')]):
        uv=np.array([np.subtract(x['C'],x[node])/55 for x in selected])
        u,v=uv.T
        if i==0: fy,fz=-R[:,0],-N[:,0]
        else:
            c,s=np.cos(a)[:,None],np.sin(a)[:,None]
            fy,fz=-c*R[:,1]-s*N[:,1],-s*R[:,1]+c*N[:,1]
        projected=u[:,None]*fy+v[:,None]*fz
        projected[:,0]*=800
        cross=max(cross,float(abs(projected-m['cuts'][part][:,0]).max()))
    require(cross<1e-7,'Independent projection disagrees')
    settings=list(itertools.product([500,1000,2000],[0,.25,.5,.75,1],[.025,.05,.1],[.025,.05,.1],[650,800,950]))
    rows=parent.scenarios(m,settings)
    require(len(rows)==len(set(settings))==405,'Incomplete scenarios')
    # A lever sweep with both hinge friction signs. No independent calibration.
    modes=np.array(list(itertools.product([650,800,950],[.025,.05,.1],[-.10,-.05,-.025,.025,.05,.10])))
    values=R@modes.T
    normals=N@modes.T
    lo=values.min(axis=(0,2))
    hi=values.max(axis=(0,2))
    worst=max((x,k,i) for i,r in enumerate(rows) for k,x in r['compressionOverEuler'].items())
    report=dict(cutError=cross,cases=len(rows),over=sum(max(r['compressionOverEuler'].values())>1 for r in rows),
                worstRatio=worst[0],link=worst[1],scenario=settings[worst[2]],reactionResidual=err,
                maxAbsNormalN=np.abs(normals).max(axis=(0,2)).tolist(),axialBoundsN=np.stack((lo,hi),1).tolist(),
                maxCondition=m['maxCondition'],bond='Hypothetical values. Compression uses the original opening convention.',
                method='Rigid nominal reactions, uncalibrated. Includes both directions for axial reserve.')
    paths=np.array([R@[800,.05,f] for f in (.05,-.05)])
    return report,rows,paths,tr
