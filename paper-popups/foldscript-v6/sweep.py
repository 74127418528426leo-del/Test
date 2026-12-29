"""Interval inspection of the two equal root arms against both cover planes.
Every unproved cell stays open. No authority over the remainder of a card.
"""
from mpmath import iv
from common import *
from shoe import root_gap

def root_sweep(start=21.5,shift=.005,stack=.94,depth=17,budget=6000):
    number(shift,0.,.5);number(start,6.,27.4);number(stack,.2,2)
    require(type(depth) is int and 1<=depth<=24 and type(budget) is int and 0<budget<=50000,'Bad bounds')
    scope='Two nominal 55 mm arms, 4 mm spine and 0.4 mm pads. Patch vertices vs both inner half-spaces only.'
    # Exact closed-pose counterexample before subdividing.
    probe=root_gap(2*shift,start=start,stack=stack)
    if probe< -1.e-8:
        return dict(state='collision',angleDeg=0,shift=[-shift,shift],part='RF-patch',gapMm=probe,scope=scope)
    mp=iv.mpf
    a=mp(25)+mp([-shift,shift]);b=mp(25)+mp([-shift,shift])
    def clearance(lo,hi):
        t=mp([lo,hi])*iv.pi
        c=iv.cos(t);s=iv.sin(t)
        dy=b*c+mp('.4')*s-a
        dz=mp('3.6')+b*s-mp('.4')*c
        d2=dy**2+dz**2
        if d2.a<=0 or d2.b>=12100:return -1e9
        h=iv.sqrt(3025/d2-mp('.25'))
        gaps=[]
        for face in [1,-1]:
            # face = +1 at A, -1 at B. Direction is towards common C.
            u=(face*dy/2+h*dz)/55
            v=(face*dz/2-h*dy)/55
            y,z=(a,mp('.4')) if face==1 else (b*c+mp('.4')*s,4+b*s-mp('.4')*c)
            for length in (mp(start),55-mp(start)):
                for w in (mp('.46'),mp(stack)):
                    yy=y+length*u+face*v*w
                    zz=z+length*v-face*u*w
                    gaps.append(zz.a)
                    gaps.append((yy*s-(zz-4)*c).a)
        return float(min(gaps))
    queue=[(0.,1.,0)]
    lower=1e6;tested=ok=0;unresolved=[]
    while queue and tested<budget:
        a0,a1,k=queue.pop()
        margin=clearance(a0,a1);tested+=1
        if margin>1.e-8:
            lower=min(lower,margin);ok+=1
        elif k==depth:
            unresolved.append([180*a0,180*a1])
        else:
            center=(a0+a1)/2
            queue.extend([(center,a1,k+1),(a0,center,k+1)])
    return dict(state='unresolved' if queue or unresolved else 'bounded',intervals=tested,
                separated=ok,pending=len(queue)+len(unresolved),examples=unresolved[:3],
                shiftMm=shift,scope=scope,minimumLowerBoundMm=lower if not queue and not unresolved else None)

def affine_sweep(a,b,limit=18,budget=3000):
    """Continuous contact triage for two moving oriented rectangles.
    Input = [half width,half height,[x,y,radians] at 0,[x,y,radians] at 1].
    The model requires linear interpolation of the UNWRAPPED angle and center.
    A fixed midpoint separating plane is valid over a cell if support motion
    on both sides is smaller than the gap. Failure to separate is not a pass.
    """
    for item in (a,b):
        require(len(item)==4,'Expected two extents and two poses')
        for v in item[:2]:number(v,1e-5,1e4)
        for pt in item[2:]:st.sequence(pt,3,-1e5,1e5)
    require(1<=limit<=24 and 0<budget<=100000,'Check subdivision bounds')
    def pose(body,t):
        x,y,w=[l+(r-l)*t for l,r in zip(body[2],body[3])]
        return (x,y),((math.cos(w),math.sin(w)),(-math.sin(w),math.cos(w)))
    dot=lambda x,y:x[0]*y[0]+x[1]*y[1]
    omega=sum(abs(o[3][2]-o[2][2])*math.hypot(*o[:2]) for o in (a,b))
    v=[b[3][i]-b[2][i]-a[3][i]+a[2][i] for i in (0,1)]
    stack=[(0,1,0)]
    done=0;unknown=[]
    while stack and done<budget:
        l,r,d=stack.pop();done+=1
        t=(l+r)/2
        p,P=pose(a,t);q,Q=pose(b,t)
        diff=q[0]-p[0],q[1]-p[1]
        separated=False;worst=-math.inf
        for n in (*P,*Q):
            gap=abs(dot(diff,n))-sum(u*abs(dot(direction,n)) for body,axes in ((a,P),(b,Q))
                                      for u,direction in zip(body,axes))
            worst=max(worst,gap)
            if gap>1e-7+(omega+abs(dot(v,n)))*(r-l)/2:
                separated=True;break
        if separated:continue
        if worst< -1e-7:return dict(state='collision',time=t,depth=-worst,intervals=done)
        if d>=limit:unknown.append([l,r])
        else:stack.extend([(t,r,d+1),(l,t,d+1)])
    return dict(state='unresolved' if unknown or stack else 'bounded',intervals=done,
                pending=len(stack)+len(unknown),examples=unknown[:3])
