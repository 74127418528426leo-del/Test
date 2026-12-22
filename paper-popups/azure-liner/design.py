"""Azure Meridian. All coordinates in mm. x runs bow to stern; b is distance from spine."""
import math,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'vendor'))
from contour import poly,rectangle,merge,bind,P,Geo,area
intersect=bind('GEOSIntersection',P,P,P)
def intersection(a,b):return Geo(intersect(a.k,b.k))
L=1800
D=530
B=[2,18,34,50,66,90,102,114,138,154,170,186,202]
T=[40,120,200,280,360]
X0=[170,220,270,320]
X1=[1660,1610,1560,1510]
SIDE=[(18,186),(34,170),(50,154),(66,138)]
TAB=3
SPAN=6
RAIL=11
N=130
H=410
DRIVE=28
DROOT=2
def hull(b):
    r=abs(b-102)/100
    return round(110*r**0.65), L-round(60*r**5)
def topdepth(b):
    z=abs(b-102)
    if z>84:return 0
    if z>68:return 1
    if z>52:return 2
    if z>36:return 3
    return 4
def bounds(t,j):return X0[t]+8*j,X1[t]-5*j
def bands(b):
    """Solid longitudinal wall by height. End points at bottom and top of each band."""
    lo,hi=hull(b);t=topdepth(b)
    out=[(0,40,lo+25,hi-15,lo,hi)]
    for j in range(t):
        for k in range(5):
            lo1,hi1=bounds(j,k)
            out.append((T[j]+16*k,T[j]+16*(k+1),lo1,hi1,lo1,hi1))
    if b in (66,90,102,114,138):
        out.append((360,384,350,575,350,575))
    if b in (90,102,114):
        for lo,hi in [(990,1080),(1240,1330)]:
            out.append((360,410,lo,hi,lo,hi))
    return out
def spans(b,h):
    ans=[]
    for a,z,l,r,L1,R1 in bands(b):
        if a-1e-7<=h<=z+1e-7:
            t=(h-a)/(z-a)
            ans.append((l+(L1-l)*t,r+(R1-r)*t))
    return ans
def intersect_intervals(a,b):
    return union_intervals([(max(l,u),min(r,v)) for l,r in a for u,v in b if min(r,v)-max(l,u)>8])
def union_intervals(p):
    out=[]
    for l,r in sorted(p):
        if out and l<=out[-1][1]+1e-6:out[-1]=(out[-1][0],max(r,out[-1][1]))
        else:out.append((l,r))
    return out
def safe(b,h):
    return intersect_intervals(spans(b,h-TAB),spans(b,h))
def wallpoly(b):
    p=[]
    for a,z,l,r,L1,R1 in bands(b):
        p.append([(l,a),(r,a),(R1,z),(L1,z)])
    return merge(p)
def polygons(geo):
    return [r[0] for r in geo.polys(0) if area(r[0])>1]
def clipbox(g,x,y,w,h):
    return polygons(intersection(g,poly(rectangle(x,y,w,h))).buffer(0))
def panel_tiles():
    out=[]
    for n,b in enumerate(B):
        g=wallpoly(b)
        for ix,x in enumerate(range(0,L,120)):
            for iy,y in enumerate(range(0,H,100)):
                for k,p in enumerate(clipbox(g,x,y,120,100)):
                    if area(p)<4:continue
                    out.append(dict(id=f'W{n:02d}-{ix:02d}-{iy}-{k}',b=b,poly=p,foot=[]))
    for q in out:
        p=q['poly'];ymin=min(y for x,y in p)
        if ymin<.01:
            xs=[x for x,y in p if y<.01];lo,hi=min(xs),max(xs)
            if hi-lo>25:q['foot']=[(lo+3,lo+13),(hi-13,hi-3)]
    return out
def galleries():
    out=[]
    for tier in range(4):
        for side,b in enumerate(SIDE[tier]):
            sign=(-1,1)[side]
            for level in range(4):
                h=T[tier]+16*(level+1)
                for j in range(N):
                    lo,hi=bounds(tier,level+1);lo+=12;hi-=12
                    pitch=(hi-lo)/N
                    x=lo+j*pitch+.45;w=pitch-.9
                    out.append(dict(id=f'{len(out)+1:04d}',tier=tier,side=side,level=level,b=b,sign=sign,h=h,x=round(x,4),w=round(w,4)))
    return out
def decks():
    out=[]
    levels=[32,40,80,120,160,200,240,280,320,360,384,410]
    for h in levels:
        for b,c in zip(B,B[1:]):
            ss=safe(b,h);tt=safe(c,h)
            # Each endpoint lies inside the same connected overlap of wall stock.
            for l,r in ss:
                for u,v in tt:
                    if min(r,v)-max(l,u)<12:continue
                    # At the hull the deck follows the bow in plan.
                    m=max(1,math.ceil(max(r-l,v-u)/235))
                    for j in range(m):
                        a=l+1+(r-l-2)*j/m;aa=l+1+(r-l-2)*(j+1)/m
                        d=u+1+(v-u-2)*j/m;dd=u+1+(v-u-2)*(j+1)/m
                        out.append(dict(id=f'D{len(out)+1:04d}',b=b,c=c,h=h,poly=[(a,b),(aa,b),(dd,c),(d,c)]))
    return out
def drives():
    return [dict(id=f'Z{j+1:02d}',x=155+j*(1510/11),w=12) for j in range(12)]
def boats():
    return [dict(id=f'L{j+1:02d}',x=345+j*48,w=32,b=202,sign=1,h=21,tier=-1,side=1,level=0) for j in range(24)]
def map2(b,h,theta):
    s=math.sin(math.radians(theta/2));c=math.cos(math.radians(theta/2))
    ny=-DROOT/DRIVE*s;nz=math.sqrt(1-ny*ny)
    return (b+h*(s*ny+c*nz),h*(s*nz-c*ny))
def rear2(b,theta):
    a=math.radians(theta);return (b*math.cos(a),b*math.sin(a))
def make():
    return dict(length=L,depth=D,height=H,b=B,tab=TAB,span=SPAN,rail=RAIL,walls=panel_tiles(),decks=decks(),galleries=galleries(),drives=drives(),boats=boats())
if __name__=='__main__':
    m=make()
    for k in ['walls','decks','galleries','drives','boats']:print(k,len(m[k]))
    Path('model.json').write_text(json.dumps(m,separators=(',',':')))

