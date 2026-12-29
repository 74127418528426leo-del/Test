"""A synthetic control constructed from specified endpoints, with no art."""
import cmath
import math


def triangle(a, b, target):
    return [abs(target-a), abs(target-b)], (1 if ((b-a).conjugate()*(target-a)).imag>0 else -1)


def fixture():
    a=25+.4j
    b=25+3.6j
    c=25+math.sqrt(55**2-1.6**2)+2j
    p=a+32*(c-a)/55
    g=54+3.6j
    h=b+16*(c-b)/55
    d=19+2.2j
    e=99+2.8j
    f=115+2j
    direct,bs=triangle(p,g,d)
    p2=p+20*(d-p)/abs(d-p)
    follower,bu=triangle(p2,h,e)
    tip,bv=triangle(p2+.26*(e-p2),g+.17*(d-g),f)
    cfg=dict(q=32, g=54, side='back', qh=16, q2=20, D0=[19,2.2], E0=[99,2.8],
             bs=bs, bu=bu, lengths=direct+follower,
             third=dict(alpha=.26, beta=.17, F0=[115,2], lengths=tip, branch=bv, trim=3.5))
    lanes={key:[5+23*i,24+23*i] for i,key in enumerate('RB RF U1 S0 U0 S1 V0 V1'.split())}
    signs=dict(RF=-1,RB=1,S0=-1,S1=1,U0=1,U1=-1,V0=1,V1=-1)
    stock=dict(paper=.22, dryFlexureAndGlue=.10, coverComposite=.45, padComposite=.4,
               gap=4., spineWidth=1.2, spineHeight=3.5, bondWidth=6., hingeBridge=3.,
               tabLength=10., notchHalfLength=4., rootTrim=5.5, otherTrim=3., backingPly=.22,
               dryLaminateAdhesive=.02)
    patches={key:dict(start=20 if key.startswith('R') else 12,width=5.,plies=2,base=.46,added=.48)
             for key in ['RF','RB','S0','U0','V0']}
    return dict(id='loop-control', classification='Synthetic verification only', units='mm',
                coverWidth=190,coverDepth=120,config=cfg,signs=signs,lanes=lanes,assumptions=stock,
                laminatedLinks=list(patches),reinforcementPatches=patches)


def independently_solve(angle,d):
    def join(a,b,L,M,sign):
        w=b-a
        return a+cmath.rect(L,cmath.phase(w)+sign*math.acos((L*L+abs(w)**2-M*M)/(2*L*abs(w))))
    c=d['config']
    v=cmath.rect(1,math.radians(angle))
    A=25+.4j
    B=4j+v*(25-.4j)
    C=join(A,B,55,55,-1)
    P=A+c['q']*(C-A)/55
    G=4j+v*(c['g']-.4j)
    H=B+c['qh']*(C-B)/55
    s,t,u,w=c['lengths']
    D=join(P,G,s,t,c['bs'])
    P2=P+c['q2']*(D-P)/s
    E=join(P2,H,u,w,c['bu'])
    third=c['third']
    J3=P2+third['alpha']*(E-P2)
    K3=G+third['beta']*(D-G)
    F3=join(J3,K3,*third['lengths'],third['branch'])
    return dict(A=A,B=B,C=C,P=P,G=G,H=H,D=D,P2=P2,E=E,J3=J3,K3=K3,F3=F3)


if __name__=='__main__':
    import json
    print(json.dumps(fixture(),indent=2))
