"""Removable end panels, developed at the fully open angle."""
from design import *
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def scale(a,s):return tuple(x*s for x in a)
def norm(a):return math.sqrt(dot(a,a))
def openpoint(x,b,h):
    k=-DROOT/DRIVE
    return (x,b+k*h,math.sqrt(1-k*k)*h)
def develop(a0,a1,b0,b1):
    A=openpoint(*a0);Q=openpoint(*a1);B1=openpoint(*b0);C=openpoint(*b1)
    v=sub(Q,A);d=sub(B1,A);length=norm(v);v=scale(v,1/length)
    shear=dot(d,v);u=sub(d,scale(v,shear));width=norm(u)
    assert norm(sub(sub(C,B1),sub(Q,A)))<1e-6
    return dict(length=round(length,5),width=round(width,5),shear=round(shear,5),
                points=[A,B1,C,Q])
def makecaps():
    out=[]
    def pair(kind,b,c,a0,a1,c0,c1):
        for side,i in [('bow',0),('stern',1)]:
            p0=(a0[i],b,a0[2]);p1=(a1[i],b,a1[2])
            q0=(c0[i],c,c0[2]);q1=(c1[i],c,c1[2])
            g=develop(p0,p1,q0,q1)
            out.append(dict(id=f'E{len(out)+1:03d}',kind=kind,side=side,b=b,c=c,h0=a0[2],h1=a1[2],**g))
    for b,c in zip(B,B[1:]):
        l,r=hull(b);u,v=hull(c)
        pair('hull',b,c,(l+25,r-15,0),(l,r,40),(u+25,v-15,0),(u,v,40))
    for t,(left,right) in enumerate(SIDE):
        lanes=[b for b in B if left<=b<=right]
        for j in range(5):
            lo,hi=bounds(t,j)
            a=(lo,hi,T[t]+16*j);z=(lo,hi,T[t]+16*(j+1))
            for b,c in zip(lanes,lanes[1:]):
                pair('tier'+str(t+1),b,c,a,z,a,z)
    for lanes,lo,hi,bot,top,name in [
        ([66,90,102,114,138],350,575,360,384,'bridge'),
        ([90,102,114],990,1080,360,410,'funnel'),
        ([90,102,114],1240,1330,360,410,'funnel')]:
        for b,c in zip(lanes,lanes[1:]):
            a=(lo,hi,bot);z=(lo,hi,top)
            pair(name,b,c,a,z,a,z)
    return out
if __name__=='__main__':
    a=makecaps();print(len(a),max(x['width']+abs(x['shear']) for x in a))

