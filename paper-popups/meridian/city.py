"""Meridian | Geometry. All coordinates are millimetres. The x origin is the west edge."""
import json,math,random,sys,os
from pathlib import Path
from itertools import combinations
from math import sin,cos,pi
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0,str(ROOT.parent/'field-studies'))
from contour import bezier, rectangle, poly, area
WIDTH=1008
DEPTH=364
PITCH=21
SUP=6
ARM=28
FOOT=6
TAB=4
TOP=5
ROWS='ABCDEFGHIJKLMNOPQRSTUV'
# Landmarks in half-bays. Intervals are left-closed and right-open. A dash leaves water open.
feature=[
[(0,6,'peak',134),(6,12,'peak',177),(12,18,'peak',155),(18,21,'spire',208),(21,27,'sun',247),(27,30,'spire',206),(30,36,'peak',161),(36,42,'peak',185),(42,48,'peak',147)],
[(2,5,'balloon',202),(10,13,'spire',211),(20,28,'halo',247),(34,37,'spire',207),(42,45,'balloon',194)],
[(5,8,'tower',152),(15,18,'spire',193),(20,28,'clock',230),(30,33,'spire',197),(40,43,'tower',157)],
[(0,3,'dome',110),(7,10,'campanile',184),(12,16,'dome',153),(18,21,'tower',172),(21,27,'palace',117),(27,30,'tower',172),(32,36,'dome',156),(38,41,'campanile',182),(45,48,'dome',122)],
[(3,7,'palace',104),(10,13,'spire',145),(15,18,'tower',132),(20,28,'gate',96),(30,33,'tower',134),(35,38,'spire',154),(41,45,'palace',97)],
[(0,2,'pine',89),(6,9,'dome',128),(14,17,'campanile',169),(19,22,'dome',116),(22,26,'gate',82),(26,29,'dome',116),(31,34,'campanile',165),(39,42,'dome',128)],
[(2,5,'dome',96),(9,14,'palace',102),(16,19,'tower',115),(21,27,'gate',76),(29,32,'tower',115),(34,39,'palace',99),(43,46,'dome',97)],
[(4,7,'campanile',146),(13,17,'dome',121),(18,21,'spire',147),(22,26,'fountain',83),(27,30,'spire',147),(31,35,'dome',121),(41,44,'campanile',146)],
[(1,4,'mill',106),(7,10,'palace',82),(15,18,'pine',88),(20,28,'stairs',47),(30,33,'pine',87),(38,41,'palace',83),(44,47,'mill',115)],
[(5,8,'court',75),(10,14,'court',66),(17,20,'lantern',89),(21,27,'bridge',59),(28,31,'lantern',85),(34,38,'court',69),(40,43,'court',74)],
[(0,3,'pine',73),(7,10,'mill',99),(13,16,'tower',85),(19,22,'bloom',66),(22,26,'bridge',51),(26,29,'bloom',68),(32,35,'tower',87),(38,41,'mill',102),(45,48,'pine',82)],
[(3,6,'lantern',89),(10,14,'dome',101),(17,20,'tower',95),(20,28,'bridge',52),(28,31,'tower',96),(34,38,'dome',101),(42,45,'lantern',87)],
[(1,4,'dome',81),(6,9,'pine',66),(14,17,'palace',84),(20,28,'bridge',52),(31,34,'palace',85),(39,42,'pine',68),(44,47,'dome',77)],
[(4,7,'court',65),(10,13,'mill',103),(16,19,'pine',89),(20,28,'-',0),(29,32,'pine',84),(35,38,'spire',106),(41,44,'court',61)],
[(0,3,'light',109),(5,9,'bridge',50),(13,16,'bloom',58),(19,29,'-',0),(32,35,'bloom',57),(39,43,'bridge',50),(45,48,'light',111)],
[(5,9,'bridge',49),(11,14,'lantern',67),(17,20,'light',104),(20,28,'-',0),(28,31,'light',106),(34,37,'lantern',63),(39,43,'bridge',49)],
[(2,5,'bloom',64),(6,9,'-',0),(13,16,'tower',62),(20,28,'-',0),(32,35,'tower',65),(39,42,'-',0),(43,46,'bloom',63)],
[(0,3,'lantern',67),(5,10,'boat',67),(14,17,'bloom',64),(20,28,'-',0),(31,34,'bloom',59),(38,43,'boat',75),(45,48,'lantern',69)],
[(4,10,'hull',35),(11,14,'pine',61),(17,20,'lantern',70),(20,28,'ship',90),(28,31,'lantern',69),(34,37,'pine',58),(38,44,'hull',34)],
[(0,4,'bridge',46),(5,9,'-',0),(12,15,'boat',59),(20,28,'sail',74),(33,36,'boat',63),(39,43,'-',0),(44,48,'bridge',46)],
[(0,4,'bridge',45),(6,10,'boat',57),(11,15,'hull',29),(18,20,'beacon',56),(20,28,'hull',35),(28,30,'beacon',56),(33,37,'hull',31),(38,42,'boat',60),(44,48,'bridge',45)],
[(0,4,'-',0),(5,10,'hull',27),(12,15,'-',0),(19,29,'-',0),(33,36,'-',0),(38,43,'hull',27),(44,48,'-',0)]]
# (preferred height range, family palette). Vistas descend toward the quay.
bands=[
(88,131,'spire tower house pine'),(99,161,'tower spire duomo house house'),
(91,151,'duomo house tower spire mast'),(78,125,'spire pine tower house'),
(68,129,'house house pine tower palm'),(65,103,'tower pine duomo house'),
(58,99,'house duomo tower pine palm'),(54,93,'pine house pine house'),
(43,91,'duomo palm house pine bloom'),(39,79,'pine house bloom house'),
(43,70,'bloom palm house pine'),(39,77,'house pine market bloom'),
(38,74,'pine market palm house'),(37,64,'market house bloom pine'),
(36,67,'pine house palm market'),(33,65,'market palm bloom house'),
(32,67,'market palm bloom pine'),(29,50,'bloom market palm light'),
(28,46,'quay market palm bloom'),(24,43,'bloom market beacon quay'),
(23,40,'quay beacon bloom palm'),(22,37,'quay lantern bloom beacon')]
def stage():
    rng=random.Random(664)
    allrows=[]
    for i,ls in enumerate(feature):
        row=[]
        def fillbay(a,b):
            # Running bond with two narrow piers at staggered ends.
            while b>a:
                step=1 if a%2!=i%2 or b==a+1 else 2
                lo,hi,deck=bands[i]
                k=rng.choice(deck.split())
                if step==1:k=rng.choice(('pine','mast','spire') if i<10 else ('pine','beacon','palm') if i<17 else ('beacon','palm'))
                row.append((a,a+step,k,rng.randint(lo,hi)))
                a+=step
        edge=0
        for a,b,f,h in ls:
            fillbay(edge,a)
            if f!='-':row.append((a,b,f,h))
            edge=b
        fillbay(edge,48)
        allrows.append(row)
    return allrows

def network(rows):
    # At most one transfer per pair, with a second bearer reserved for a genuine wide span.
    recent=[None]*48
    out=[]
    for i,row in enumerate(rows):
        for j,(a,b,*_) in enumerate(row):
            groups={}
            for n in range(a,b):groups.setdefault(recent[n],[]).append(n)
            for src,units in groups.items():
                assert i==0 or src
                for u in units:
                    if u-1 in units:continue
                    v=u+1
                    while v in units:v+=1
                    out.append((src,(i,j),u,v))
            recent[a:b]=[(i,j)]*(b-a)
    return out
if __name__=='__main__':
    r=stage()
    print(list(map(len,r)),sum(map(len,r)))
    z=network(r);print('UNIQUE',len(z),'wide',sum(v-u>=3 for k,j,u,v in z))
    for a,b,u,v in z:
        if a and b[0]-a[0]>1:print('gap',a,b,u,v)


def arch(x,y,w,h):
    return bezier([(x,y),(x,y+h*.56),(x,y+.8*h,x+.20*w,y+.82*h,x+w/2,y+h),
             (x+.8*w,y+.82*h,x+w,y+.8*h,x+w,y+h*.56),(x+w,y)],6)
def ellipse(cx,cy,rx,ry,n=32):return [(cx+rx*cos(2*pi*j/n),cy+ry*sin(2*pi*j/n)) for j in range(n)]
def cap(w,h,y,t):
    m=w/2
    return bezier([(0,y),(.025*w,y+.59*(h-y),.44*w,y+.56*(h-y),m-t,h-6),(m-t,h),(m+t,h),(m+t,h-6),(.56*w,y+.56*(h-y),.975*w,y+.59*(h-y),w,y)])
def simple(xy):
    result=[]
    for a,b in xy:
        if result and abs(result[-1][0]-a)+abs(result[-1][1]-b)<.02:continue
        result.append((round(a,3),round(b,3)))
    return result
def design(f,w,h,r):
    # Local coordinates. All panel feet and the corresponding printed bases use these same x coordinates.
    m=w*.5
    holes=[];feet=[(1,w-1)]
    if w>=48:feet=[(1,min(32,.36*w)),(w-min(32,.36*w),w-1)]
    y=max(17,h*.68);opt={}
    if f in ('clock','halo','sun'):
        cy={'clock':153,'halo':168,'sun':178}[f]
        rx=m-1;ry=h-cy
        curve=[(m+rx*cos(math.radians(a)),cy+ry*sin(math.radians(a))) for a in range(221,-42,-2)]
        # Continuous wheel rim and outer supports. Open the spokes on the second wheel.
        top=[(0,79),(w*.12,83),*curve,(w*.88,83),(w,79)]
        if f=='halo':
            for j in range(16):
                def spt(i,x):
                    a=(j+i)*pi/8;return m+x*cos(a),cy+x*sin(a)
                holes.append([spt(.16,46),spt(.84,46),spt(.84,70),spt(.5,71),spt(.16,70)])
        if f=='clock':
            for j in range(12):
                def spt(i,x):
                    a=(j+i)*pi/6;return m+x*cos(a),cy+x*sin(a)
                holes.append([spt(.18,36),spt(.82,36),spt(.82,47),spt(.50,48),spt(.18,47)])
        opt=dict(cy=cy,rad=min(rx,ry))
    elif f=='peak':
        top=[(0,.45*h)]
        for j in range(1,15):
            peak=h*(1-.6*abs(j-7)/7)
            top.append((j*w/15,h if j==7 else peak*r.uniform(.72,.98)))
        top.append((w,h*.31))
    elif f=='balloon':
        cy=h-.59*w
        top=[(0,28),(.38*w,34),(.38*w,h-w*1.18),
             (.03*w,h-.88*w,-.166*w,h-.44*w,.21*w,h-.13*w),
             (.39*w,h+.0433*w,.61*w,h+.0433*w,.79*w,h-.13*w),
             (1.166*w,h-.44*w,.97*w,h-.88*w,.62*w,h-1.18*w),
             (.62*w,34),(w,28)]
        top=bezier(top)
        holes+=[rectangle(.44*w,45,.12*w,h-w*1.18-52)]
    elif f in ('spire','tower','campanile','mast','light','beacon','lantern'):
        body={'spire':.59,'tower':.77,'campanile':.73,'mast':.30,'beacon':.51,'light':.57,'lantern':.42}[f]
        roof=min(h-20,max(5,(h-17)*{'spire':.49,'tower':.32,'campanile':.31,'mast':.48,'beacon':.32,'light':.30,'lantern':.39}[f]))
        y=h-roof
        c=w*body*.5
        top=[(0,16),(m-c,17),(m-c,y-2),(m-c-1,y-2),(m-c-1,y)]
        if f=='tower':
            top+=cap(c*2+2,h,y,1.15)[1:];top[5:]=[(x+m-c-1,z) for x,z in top[5:]]
        else:
            top.extend([(m-1,h-3),(m-1,h),(m+1,h),(m+1,h-3),(m+c+1,y)])
        top.extend([(m+c+1,y-2),(m+c,y-2),(m+c,17),(w,16)])
        opt.update(y=y,c=c)
        if f=='campanile':holes.append(arch(m-.50*c,y-34,c,25))
    elif f in ('duomo','dome'):
        y=round(h*r.uniform(.45,.62))
        top=cap(w,h,y,1.55);opt.update(y=y)
    elif f=='house':
        y=h-r.uniform(.16,.28)*h
        top=[(0,y),(w*r.uniform(.35,.64),h),(.79*w,y+(h-y)*.43),(.79*w,h-2),(.89*w,h-2),(.89*w,y+.19*(h-y)),(w,y)]
        opt.update(y=y)
    elif f in ('court','palace','bridge','gate','stairs'):
        y=h-(7 if f=='bridge' else min(20,h*.21))
        top=[(0,h),(.095*w,h),(.095*w,y),(.32*w,y),(m,h-2),(.68*w,y),(.905*w,y),(.905*w,h),(w,h)]
        if f=='bridge':
            # Two open bottom arches with a real pier in the middle.
            n=1 if w<99 else 2
            feet=[(2,16),(w-16,w-2)]
            aw=(w-36-12*(n-1))/n
            bottom=[(w,0)]
            for j in reversed(range(n)):
                x=18+j*(aw+12)
                bottom.extend(reversed(arch(x,0,aw,round(.42*h))))
            if n==2:feet.insert(1,(m-5,m+5))
            opt.update(arches=n,y=y)
            return [simple([(0,0),*top,*bottom])],feet,opt
        if f!='stairs':
            n=3 if f=='gate' else (5 if f=='palace' and w>86 else 3)
            for j in range(n):
                ww=w*.86/n
                holes.append(arch(w*.07+(j+.13)*ww,18,.74*ww,y-23))
        opt.update(y=y)
    elif f=='bloom':
        top=bezier([(0,16),(.21*w,16),(.28*w,16),(-.08*w,.71*h,0,.83*h,.16*w,.82*h),
           (.21*w,h-.5,.37*w,h,.44*w,h-2),(.57*w,h+1,.76*w,h,.77*w,.84*h),
           (w,.9*h,w*1.05,.74*h,.80*w,16),(w,16)])
    elif f=='pine':
        top=[]
        for side in (0,1):
            tree=[]
            for j in range(5):
                x=.072*j*w;z=16+(h-16)*j/6
                tree+=[(x,z),(x+.128*w,z+(.095*(h-16)))]
            if side==0:top+=tree+[(m,h)]
            else:top+=[(w-x,z) for x,z in tree[::-1]]
    elif f=='palm':
        # Narrow shadows and terraces use a single cypress.
        top=bezier([(0,16),(m-.12*w,17),(m-.33*w,.75*h,m-.08*w,h,m,h),(m+.19*w,h,m+.30*w,.64*h,m+.14*w,17),(w,16)])
    elif f=='mill':
        top=[(0,18),(m-.26*w,.52*h),(.06*w,h-.28*w),(.18*w,h-.14*w),(m,h-.37*w),(.73*w,h),(.87*w,h-.08*w),(.67*w,h-.43*w),(.99*w,h-.60*w),(.86*w,h-.75*w),(.73*w,h-.65*w),(w,18)]
    elif f=='fountain':
        top=bezier([(0,22),(.12*w,32),(.28*w,37),(.2*w,55,.4*w,66,.49*w,h),(.52*w,h),(.61*w,53,.81*w,62,.72*w,37),(.89*w,32),(w,22)])
    elif f in ('ship','sail','boat'):
        n=3 if f=='ship' else 2
        top=[(0,24)];ss=[]
        for j in range(n):
            dx=(w-5)/n;u=2+j*dx;tip=h-[5,0,9][j] if n==3 else h-[0,7][j]
            mast=u+dx*.76
            top.extend([(u,24),(mast-1.55,tip-6),(mast-1.55,tip),(mast+1.55,tip),(mast+1.55,tip-3),(u+dx-2,tip-5),(mast+1.55,tip-10),(mast+1.55,24)])
            ss.append((u,mast,tip,dx))
        top.append((w,24));opt['sails']=ss
    elif f=='hull':
        top=[(0,h),(w*.25,h-5),(.3*w,h-5),(.30*w,h),(.43*w,h),(.43*w,h-6),(.82*w,h-6),(.84*w,h),(w,h)]
    elif f=='market':
        top=[(0,h-6),(.23*w,h-6),(.48*w,h),(.70*w,h-6),(w,h-6)]
    elif f=='quay':
        top=[(0,h),(.12*w,h),(.12*w,h-4),(.88*w,h-4),(.88*w,h),(w,h)]
    else:raise KeyError(f)
    return [simple([(0,0),*top,(w,0)])]+[simple(z) for z in holes],feet,opt

def construct():
    rows=stage();idx={};rng=random.Random(1812);panels={}
    for i,row in enumerate(rows):
        for j,(a,b,f,h) in enumerate(row):
            key=ROWS[i]+str(j+1).zfill(2);idx[(i,j)]=key
            margin=rng.choice([1.1,1.4,1.7,2.1,2.5,2.8]) if b-a>1 else 1.25
            x=a*PITCH+margin;w=(b-a)*PITCH-2*margin
            if f in ('palace','bridge','stairs','gate'):x=a*PITCH+.8;w=(b-a)*PITCH-1.6
            rings,ft,opt=design(f,w,h,rng)
            panels[key]=dict(id=key,kind=f,row=i,x=x,w=w,h=h,b=SUP+14*i,feet=ft,rings=rings,opt=opt,seed=871*i+j)
    return idx,panels,rows
if __name__=='__main__':
    ix,pp,rr=construct()
    from contour import area
    for k,q in pp.items():
        p=q['rings'];v=poly(p[0])
        if len(v.polys())!=1 or abs(area(p[0])-area(v.polys(0)[0][0]))>.1: print('shape',k,q['kind'])
        for hole in p[1:]:v=v.minus(poly(hole))
        if len(v.buffer(-.53).polys())!=1:print('neck',k,q['kind'])
        if min(x for x,y in p[0])<-.01 or max(x for x,y in p[0])>q['w']+.01 or max(y for x,y in p[0])>q['h']+.01: print('edge',k,q['kind'],max(y for x,y in p[0]))


def material(q):
    v=poly(q['rings'][0])
    for hole in q['rings'][1:]:v=v.minus(poly(hole))
    return v

from contour import bind,P,I
from ctypes import c_byte
covers=bind('GEOSCovers',c_byte,P,P)
def onpart(q,v,x,w,a,b,margin=.3):
    test=poly(rectangle(x-q['x']-margin,a-margin,w+2*margin,b-a+2*margin))
    return covers(v.k,test.k)==1
def build():
    idx,parts,rows=construct()
    ms={k:material(p) for k,p in parts.items()}
    legs=[];links=[]
    for src,to,u,v in network(rows):
        dst=idx[to];b=parts[dst]
        if not src:
            for j,x in enumerate((u*PITCH+15,v*PITCH-30) if b['kind']=='spire' else (u*PITCH+6,v*PITCH-21)):
                assert onpart(b,ms[dst],x,15,ARM,ARM+TOP),(dst,x,b["kind"],b["opt"])
                legs.append(dict(id='Z'+str(len(legs)+1).zfill(2),q=dst,x=x,w=15))
            continue
        prev=idx[src];a=parts[prev];length=b['b']-a['b']
        assert u<v
        # Broad gate pairs need a bearer at each pier. Never slice a single bearer to increase the count.
        if v-u>=3:regions=[(u*PITCH+4,14), (v*PITCH-18,14)]
        elif v-u==2:regions=[(u*PITCH+6,30)]
        else:regions=[(u*PITCH+4,13)]
        for x,w in regions:
            hmax=min(a['h']-2,b['h']-5)
            def feasible(h):
                return onpart(a,ms[prev],x,w,h-TAB,h) and onpart(b,ms[dst],x,w,h,h+TAB)
            choices=[]
            if length>28:choices=[12,13,14,15]
            elif a['kind']==b['kind']=='bridge':choices=[25,26,27,28]
            else:
                # Place a covered passage, quay, or roof tie at useful elevations, accessible to both faces.
                for ratio in [.73,.61,.48,.34,.21]:
                    choices.append(max(11,round(hmax*ratio)))
            h=next((h for h in choices+list(range(11,hmax+1)) if h<=hmax and feasible(h)),None)
            if h is None and w>14:
                for x in (u*PITCH+4, v*PITCH-17, (u+v)*PITCH*.5-6.5):
                    w=13
                    h=next((level for level in range(11,hmax+1) if feasible(level)),None)
                    if h is not None:break
            if h is None:raise ValueError((prev,dst,x,w,hmax))
            skin='wake' if length>=42 else 'timber' if a['kind'] in ['bridge','hull','ship','boat','sail'] or b['kind'] in ['bridge','hull','ship','boat','sail'] else 'roof' if h>40 else 'garden' if b['kind'] in ['bloom','palm','pine'] else 'stone'
            links.append(dict(id=str(len(links)+1).zfill(3),src=prev,dst=dst,x=x,w=w,h=h,l=length,skin=skin))
    return dict(width=WIDTH,depth=DEPTH,foot=FOOT,tab=TAB,top=TOP,d=SUP,arm=ARM,panels=parts,links=links,legs=legs)
if __name__=='__main__':
    m=build()
    print(len(m['panels']),len(m['links']),len(m['legs']),len({(l['src'],l['dst']) for l in m['links']}))

