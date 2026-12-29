"""Small planar constraint IR, local coordinates in mm and radians. No executable input."""
import math, itertools, collections
from common import *
import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import structural_rank

def rot(t):
    c,s=math.cos(t),math.sin(t)
    return np.array([[c,-s],[s,c]])
def normal(v):
    return np.array([-v[1],v[0]])

FIELDS={'pin':'','distance':'length','weld':'angle','drive':'angle','slider':'axis angle',
        'slot':'axis','parallel':'angle','stop':'axis minimum maximum'}
class Graph:
    """Ground is implicit. Every pose is [y,z,angle]. The graph can contain cycles."""
    def __init__(self,g):
        exact(g,'bodies constraints')
        b=g['bodies']
        require(isinstance(b,dict) and 0<len(b)<=2048 and 'ground' not in b,'Expected moving bodies')
        self.names=list(b)
        self.ix={key:3*i for i,key in enumerate(b)}
        self.q=np.array([st.sequence(x,3,-10000,10000) for x in b.values()]).ravel()
        self.edges=g['constraints']
        require(type(self.edges)==list and len(self.edges)<=8192,'Constraint limit')
        self.adj={n:[] for n in [*b,'ground']}
        for e in self.edges:
            require(type(e)==dict and e.get('type') in FIELDS,'Unknown constraint')
            typ=e['type']
            exact(e,'type a b p q '+FIELDS[typ])
            a,b=e['a'],e['b']
            require(a in self.adj and b in self.adj and a!=b,'Unknown body or self constraint')
            for key in ['p','q']:st.sequence(e[key],2,-10000,10000)
            for key in FIELDS[typ].split():number(e[key],.00001 if key=='length' else -10000,10000)
            if typ=='stop':require(e['minimum']<=e['maximum'],'Reversed stop')
            if typ!='stop':
                self.adj[a].append((typ+':a',b))
                self.adj[b].append((typ+':b',a))
        seen={'ground'}
        queue=['ground']
        while queue:
            for kind,n in self.adj[queue.pop()]:
                if n not in seen:seen.add(n);queue.append(n)
        self.detached=sorted(set(self.names)-seen)

    def signature(self):
        # Weisfeiler-Lehman style filter. Equal fingerprints require further inspection.
        colors={k:('fixed' if k=='ground' else 'body') for k in self.adj}
        for _ in range(min(16,len(colors))):
            colors={k:fingerprint([colors[k],sorted((t.split(':')[0] if t.split(':')[0] in
                ('pin','distance','parallel','weld') else t,colors[v]) for t,v in edges)])
                for k,edges in self.adj.items()}
        return fingerprint(sorted(colors.values()))

    def equations(self,x):
        def pt(k,p):
            if k=='ground':return np.asarray(p),0.,np.zeros((2,3))
            i=self.ix[k]
            y,z,t=x[i:i+3]
            h=rot(t)@p
            return h+[y,z],t,np.array([[1.,0,-h[1]],[0,1,h[0]]])
        data=[];rows=[];cols=[];out=[];stops=[]
        for j,e in enumerate(self.edges):
            a,b=e['a'],e['b'];kind=e['type']
            A,ta,M=pt(a,e['p']);B,tb,N=pt(b,e['q'])
            delta=B-A
            def emit(value,left,right):
                for key,part in ((a,left),(b,right)):
                    if key=='ground':continue
                    for k,z in enumerate(part):
                        if z:
                            data.append(z);rows.append(len(out));cols.append(self.ix[key]+k)
                out.append(value)
            if kind in ('pin','weld'):
                for i in (0,1):emit(delta[i],-M[i],N[i])
            if kind=='distance':
                l=np.linalg.norm(delta)
                n=delta/max(l,1e-14)
                emit(l-e['length'],-n@M,n@N)
            if kind in ('slider','slot','stop'):
                u=rot(ta+e['axis'])[:,0]
                v=normal(u)
                if kind=='stop':
                    s0=float(u@delta)
                    if s0<e['minimum']-1e-8 or s0>e['maximum']+1e-8:
                        stops.append(dict(index=j,position=s0))
                else:
                    l=-v@M
                    l[2]-=u@delta
                    emit(v@delta,l,v@N)
            if kind in ('weld','parallel','drive','slider'):
                emit(tb-ta-e['angle'],[0,0,-1],[0,0,1])
        jac=coo_matrix((data,(rows,cols)),shape=(len(out),len(x))).tocsr()
        return np.array(out),jac,stops

    def inspect(self,solve=False):
        x=self.q
        def residual(a):return self.equations(a)[0]
        if solve and self.edges:
            require(x.size<=900,'Solve smaller connected subassemblies first')
            if residual(x).size:
                result=least_squares(residual,x,jac=lambda a:self.equations(a)[1].toarray(),
                    max_nfev=200,xtol=1e-12,ftol=1e-12,gtol=1e-12)
                x=result.x
        r,J,stops=self.equations(x)
        maximum=float(abs(r).max(initial=0))
        known=x.size<=900 and len(r)<=2400
        singular=None;rank=None;free=None;redundant=None
        if known:
            v=np.linalg.svd(J.toarray(),compute_uv=False)
            rank=int(sum(v>max(1e-10,v.max(initial=0)*1e-10)))
            free=x.size-rank;redundant=len(r)-rank
            singular=float(v[-1]) if v.size else 0.
        label=('disconnected' if self.detached else 'inconsistent' if maximum>1e-7 else
               'stop-exceeded' if stops else 'rank-unresolved' if not known else
               'singular-or-redundant' if redundant else 'free' if free else 'locally-determined')
        return dict(status=label,maxResidual=maximum,rank=rank,variables=x.size,rows=len(r),
                    sparseNonzeros=J.nnz,structuralRank=int(structural_rank(J)) if J.shape[0] else 0,
                    localFree=free,redundant=redundant,smallestSingularValue=singular,
                    detached=self.detached,violatedStops=stops,topology=self.signature(),
                    poses={n:x[i:i+3].tolist() for n,i in self.ix.items()})

def joint(kind,a,b,p=(0,0),q=(0,0),**kw):
    return dict(type=kind,a=a,b=b,p=list(p),q=list(q),**kw)

def examples(angle=.45):
    """Small independent controls, including linkage loops without parent ordering."""
    C,S=math.cos(angle),math.sin(angle)
    pin=lambda a,b,p=(0,0),q=(0,0):joint('pin',a,b,p,q)
    drive=lambda b:joint('drive','ground',b,angle=angle)
    P=[20*C,20*S]
    link=math.asin(-P[1]/55)
    return {
      'slider-crank':dict(bodies={'crank':[0,0,angle],'rod':[*P,link],'shoe':[P[0]+55*math.cos(link),0,0]},
        constraints=[drive('crank'),pin('ground','crank'),pin('crank','rod',(20,0)),
            pin('rod','shoe',(55,0)),joint('slider','ground','shoe',axis=0,angle=0),
            joint('stop','ground','shoe',axis=0,minimum=34,maximum=76)]),
      'parallel':dict(bodies={'left':[0,0,angle],'right':[50,0,angle],'stage':[*P,0]},
        constraints=[pin('ground','left'),pin('ground','right',(50,0)),drive('left'),
            pin('left','stage',(20,0)),pin('right','stage',(20,0),(50,0))]),
      'scissor':dict(bodies={'up':[0,0,angle],'down':[2*P[0],0,math.pi-angle],'stage':[0,2*P[1],0]},
        constraints=[drive('up'),pin('ground','up'),joint('slot','ground','down',axis=0),
            pin('up','down',(20,0),(20,0)),pin('down','stage',(40,0)),
            joint('slot','stage','up',q=(40,0),axis=0)]),
      'wheel':dict(bodies={'disk':[10,8,angle]},constraints=[pin('ground','disk',(10,8)),drive('disk')])}

def vault_graph(d,row):
    # Cross-check a computed state against the fitted material stations, rather than
    # inferring link lengths from the rendered vertices.
    c=d['config'];t=c['third'];x,y=row['offset']
    require(c['side']=='back','Unsupported guide')
    th=math.radians(row['angle']);j=row['joints']
    bodies={'back':[0,4,th]}
    edges=[joint('pin','ground','back',[0,4]),joint('drive','ground','back',angle=th)]
    ends=[('A','C'),('B','C'),('P','D'),('G','D'),('P2','E'),('H','E'),('J3','F3'),('K3','F3')]
    lens=[55,55,*c['lengths'],*t['lengths']]
    for name,(a,b) in zip(st.LINKS,ends):
        bodies[name]=[*j[a],math.atan2(j[b][1]-j[a][1],j[b][0]-j[a][0])]
    for name,host,pt in [('RF','ground',[25+x,.4]),('RB','back',[25+y,-.4]),
                         ('S0','RF',[c['q'],0]),('S1','back',[c['g'],-.4]),
                         ('U0','S0',[c['q2'],0]),('U1','RB',[c['qh'],0]),
                         ('V0','U0',[t['alpha']*lens[4],0]),('V1','S1',[t['beta']*lens[3],0])]:
        edges.append(joint('pin',host,name,pt))
    for k in range(0,8,2):
        edges.append(joint('pin',st.LINKS[k],st.LINKS[k+1],[lens[k],0],[lens[k+1],0]))
    return dict(bodies=bodies,constraints=edges)

def verify_motion(d,trace):
    """Independent complex triangle branch plus all material station equations."""
    import cmath
    c=d['config'];t=c['third'];L,M,R,S=c['lengths']
    largest=0.;minsv=1e99;checked=[]
    def pivot(A,B,l,m,s):
        u=B-A
        return A+l*cmath.exp(1j*(cmath.phase(u)+s*math.acos((l*l+abs(u)**2-m*m)/(2*l*abs(u)))))
    for index,r in enumerate(trace):
        th=math.radians(r['angle']);rotor=cmath.exp(1j*th)
        a,b=r['offset'];A=25+a+.4j;B=4j+(25+b-.4j)*rotor
        C=pivot(A,B,55,55,-1);P=A+c['q']*(C-A)/55
        H=B+c['qh']*(C-B)/55;G=4j+(c['g']-.4j)*rotor
        D=pivot(P,G,L,M,c['bs']);P2=P+c['q2']*(D-P)/L
        E=pivot(P2,H,R,S,c['bu']);J3=P2+t['alpha']*(E-P2);K3=G+t['beta']*(D-G)
        F3=pivot(J3,K3,*t['lengths'],t['branch'])
        points=dict(A=A,B=B,C=C,P=P,G=G,H=H,D=D,P2=P2,E=E,J3=J3,K3=K3,F3=F3)
        largest=max(largest,max(abs(points[n]-complex(*r['joints'][n])) for n in points))
        if index%40==0 or r['angle'] in (0,180,90):
            v=Graph(vault_graph(d,r)).inspect()
            require(v['status']=='locally-determined','Rank or residual at '+str(r['angle']))
            checked.append(index)
            minsv=min(minsv,v['smallestSingularValue'])
    require(largest<1e-8,'Independent pose disagreement')
    return dict(jointErrorMm=largest,poses=len(trace),rankSamples=len(checked),sampleIndices=checked,
                minSingularValue=minsv,annotation='Rank is local to prescribed shoe offsets. No global regularity claim.')
