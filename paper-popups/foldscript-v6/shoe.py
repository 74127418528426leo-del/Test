"""One-axis unilateral stop, a folded leaf pair and independent support errors."""
import itertools, math
from common import *

def spec(p=HERE/'shoe.json'):
    return validate(read(p))
def validate(s):
    ref=read(HERE/'shoe.json')
    exact(s,set(ref))
    for key in ref:
        if key not in ('directions','units','schema'):
            number(s[key],0,1e6)
    require(s['schema']=='foldscript.return-shoe.1' and s['units']=='mm','Unsupported shoe')
    require(type(s['directions']) is list and len(s['directions'])==2 and
            all(type(v) is int and abs(v)==1 for v in s['directions']),'Bad bearing directions')
    # Geometry is constrained to the unmodified Vault pad and liner section.
    for k,lo,hi in [('E',10,50000),('retained',0.01,1),('seatK',1,10000),
                    ('web',.15,.8),('webError',0,.10),('preload',.01,1.6),('pull',.01,.5),('drag',0,1),
                    ('islandError',0,1),('stopError',0,.5),('strainLimit',.001,.05),
                    ('minSpace',.02,.3),('loadFactor',.25,5)]:
        number(s[k],lo,hi)
    for k in ['padWidth','padStart','padEnd','pivot','thickness','halfIsland','islandHalfHeight',
              'lower','upper','outer','turnWidth','guide','railBase','railHeight','tailGap',
              'keeperStart','keeperEnd','keeperThickness','toe','toeHeight']:
        require(s[k]==ref[k], 'Unreviewed interface dimension '+k)
    require(s['web']<=2*s['islandHalfHeight'] and s['outer']+s['turnWidth']<s['guide'],
            'Incompatible flexure')
    return s

def stiffness(s):
    # A fixed-guided blade has 12 E I / L^3, I=t*w^3/12 for in-plane bending.
    # Two blades in series per side, two identical sides in parallel.
    return s['E']*s['thickness']*(s['web']/(s['outer']-s['halfIsland']))**3*s['retained']

def response(s,i,anchor,seat,force):
    """Signed global mm and N, positive away from spine. Local positive leaves stop."""
    sign=s['directions'][i]
    k=stiffness(s)
    free=sign*anchor-s['preload']
    wall=sign*seat
    margin=k*(wall-free)-sign*force
    # Equilibrium k*(x-free) = applied + K*max(wall-x,0).
    x=wall-margin/(k+s['seatK']) if margin>=0 else free+sign*force/k
    return dict(shift=sign*x,preloadMarginN=margin,contactN=s['seatK']*max(wall-x,0),
                elasticTravel=abs(x-free),seated=margin>=0)

def clearance(s,anchor,shift,seat,sign):
    # y measured from spine. Check the full stroke, not just zero-load deflection.
    return min(s['lower']+anchor-s['islandHalfHeight']-8,
               s['upper']+shift-s['web']/2-s['lower']-anchor-s['islandHalfHeight'],
               s['guide']-s['outer']-s['turnWidth'],
               s['padStart']+shift-s['keeperEnd']-seat,
               s['padStart']+shift-(s['padStart']-s['tailGap']+seat) if sign<0 else 99)

def assess(s,forces):
    validate(s)
    require(len(forces)==2 and all(len(p)==2 and p[0]<=p[1] for p in forces),'Force ranges')
    k=stiffness(s)
    L=s['outer']-s['halfIsland']
    reserve=gap=1e6
    strain=pressure=shear=offset=0.
    perFoot=[0.,0.]
    for i,sign in enumerate(s['directions']):
        for a,b,f in itertools.product((-1,1),(-1,1),forces[i]):
            ea=a*s['islandError']
            es=b*s['stopError']
            for drag in (-s['drag'],s['drag']):
                r=response(s,i,ea,es,number(f,-100,100)*s['loadFactor']+drag)
                reserve=min(reserve,r['preloadMarginN'])
                offset=max(offset,abs(r['shift']))
                perFoot[i]=max(perFoot[i],abs(r['shift']))
                area=2*(s['padWidth']/2-s['guide'])*min(s['thickness'],s['toeHeight'])
                pressure=max(pressure,r['contactN']/area)
                for x in (r['shift'],es+sign*s['pull']):
                    travel=abs(x-ea+sign*s['preload'])
                    # Fixed-guided peak curvature = 6*(travel/2)/L^2.
                    strain=max(strain,1.5*s['web']*travel/L**2)
                    shear=max(shear,k*travel/(4*s['halfIsland']*s['islandHalfHeight']))
                    gap=min(gap,clearance(s,ea-sign*s['preload'],x,es,sign))
    checks={'return':reserve>0, 'strain':strain<=s['strainLimit'], 'pressure':pressure<=s['pressureLimit'],
            'islandShear':shear<=s['shearLimit'], 'space':gap>=s['minSpace']}
    return dict(springNperMm=k,minReseatN=reserve,maxStrain=strain,maxPressureMPa=pressure,
                maxIslandShearMPa=shear,maxAbsShiftMm=offset,footBoundsMm=perFoot,minimumSpaceMm=gap,
                rejected=[key for key,v in checks.items() if not v])

def root_gap(delta,part='RF',start=20,stack=.94):
    """Exact closed root patch on equal nominal 55 mm links. delta = B minus A."""
    require(part in ('RF','RB'),'Bad root')
    d=math.hypot(3.2,delta)
    require(d<110,'Unreachable root')
    h=math.sqrt(55**2-(d/2)**2)
    delta=delta if part=='RF' else -delta
    uy=(delta/2+3.2*h/d)/55
    uz=(1.6-delta*h/d)/55
    return .4+min(start*uz,(55-start)*uz)-stack*uy

def threshold(start=20):
    lo,hi=0.,.1
    for _ in range(60):
        mid=(lo+hi)/2
        if root_gap(mid,start=start)>0:lo=mid
        else:hi=mid
    return lo

def variation(s,forces):
    values=[assess(dict(s,web=s['web']+w),forces)
            for w in [-s['webError'],0,s['webError']]]
    result=values[1].copy()
    for key in ('minReseatN','minimumSpaceMm','maxStrain','maxPressureMPa','maxIslandShearMPa','maxAbsShiftMm'):
        result[key]=(min if key.startswith('min') else max)(a[key] for a in values)
    result['footBoundsMm']=[max(a['footBoundsMm'][i] for a in values) for i in (0,1)]
    result['rejected']=sorted({z for a in values for z in a['rejected']})
    return result

def optimize(s,forces,start=20):
    """Bounded inverse search, no change to error budgets, loads, limits or stock."""
    limit=threshold(start)
    rows=[]
    for signs,w,p in itertools.product(([1,1],[1,-1],[-1,1],[-1,-1]),
                                      (.28,.32,.36,.40,.44,.48,.52,.56,.60),
                                      (.55,.60,.65,.70,.75,.80,.85,.90,.95,1.0)):
        t=dict(s,directions=signs,web=w,preload=p)
        a=variation(t,forces)
        gap=limit-sum(a['footBoundsMm'])
        if gap<=0:a['rejected'].append('root')
        score=min(a['minReseatN']/max(.001,s['drag']),gap/(.1*limit),
                  1-a['maxStrain']/s['strainLimit'],1-a['maxPressureMPa']/s['pressureLimit'],
                  1-a['maxIslandShearMPa']/s['shearLimit'],1-s['minSpace']/max(.0001,a['minimumSpaceMm']))
        rows.append(dict(directions=signs,web=w,preload=p,score=score,**a))
    eligible=[a for a in rows if not a['rejected']]
    best=max(eligible,key=lambda x:x['score']) if eligible else None
    candidate=None if not best else dict(s,**{k:best[k] for k in ['directions','web','preload']})
    return dict(candidate=candidate,screened=len(rows),eligible=len(eligible),trials=rows)

def outline(s,sign,anchor=0.,shoe=0.,steps=16):
    """Boundary of one U-return pair. At anchor=shoe=0 this is the unstrained cut.
    For installation, anchor is the actual absolute island translation, including preload.
    """
    l,u=s['lower'],s['upper']
    a,b,c=s['halfIsland'],s['outer'],s['outer']+s['turnWidth']
    r=s['web']/2
    mid=(anchor+shoe)/2
    def curve(y,direction,dy):
        pts=[]
        for k in range(steps+1):
            t=k/steps
            disp=direction+(mid-direction)*t*t*(3-2*t)
            pts.append((a+(b-a)*t,y+disp+dy))
        return pts
    # Right outer return, inside slot and neck, then mirror.
    h=s['islandHalfHeight']
    arm=[(a,l-h+anchor)]+curve(l,anchor,-r)+[(c,l+mid-r),(c,u+mid+r)]
    # The outer path follows the bottom of the lower arm and the top of the upper arm.
    arm+=curve(u,shoe,r)[::-1]+[(a,s['padStart']+shoe),(11,s['padStart']+shoe),(11,s['padEnd']+shoe)]
    outer=arm+[(-x,y) for x,y in reversed(arm)]
    right=[(a,l+h+anchor)]+curve(l,anchor,r)+curve(u,shoe,-r)[::-1]
    inner=right+[(-x,y) for x,y in reversed(right)]
    return [outer,inner]
