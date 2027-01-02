"""Section a volume along both sets of driven walls, without deforming a panel."""
from math import cos, sin, pi, sqrt
import numpy as np
from shapely import Polygon, box, union_all
from design import PROFILES
from river import L, oval, star, line, poly, leaf, gold, lemon, white, ink, teal, navy, blue, jade, light


def sections(profile, offset, center):
    # Include exact crossings of the slicing plane. Sample the convex curves
    # between knots so a rapidly tapered piece keeps its characteristic shape.
    z,r=map(np.array,zip(*profile))
    samples=set(z)
    for lo,hi,a,b in zip(z,z[1:],r,r[1:]):
        samples.update(np.linspace(lo,hi,max(3,int((hi-lo)/1.7)+1)))
        if min(a,b)<offset<max(a,b):
            samples.add(lo+(offset-a)*(hi-lo)/(b-a))
    shape=[]
    last=None
    for h in sorted(samples):
        radius=float(np.interp(h,z,r))
        width=sqrt(max(0,radius**2-offset**2))
        if last:
            bottom,U=last
            if max(U,width)>1e-5 and h-bottom>1e-6:
                shape.append(poly((center-U,bottom),(center+U,bottom),(center+width,h),(center-width,h)))
        last=h,width
    return union_all(shape,grid_size=.00001)


def sculpture(a,b,cfg):
    if b not in range(3,8):
        return
    name=cfg['subject']
    if name=='sculpture':
        import volumes
        volumes.draw(a,b,cfg)
        return
    prof=cfg.get('profile',PROFILES.get(name))
    x=5*L
    g=sections(prof,abs(5-b)*L,x)
    if g.is_empty: return
    high=g.bounds[3]
    # Raised sections have to stand. Include their support in print AND preview.
    support=box(x-1.42,0,x+1.42,high-.45)
    a.paint(support,teal)
    a.paint(line([(x,2),(x,high-.7)],.59),gold,False)
    a.paint(g,navy)
    def paint(q,c):a.paint(q.intersection(g),c,False)
    if name=="fir":
        for i,(z,top,w) in enumerate([(14,43,30),(44,68,26),(69,99,18)]):
            paint(box(0,z,120,top),[teal,jade,teal][i])
            for j in range(-3,4):
                tip=x+j*w*.30
                paint(poly((x,top+2),(tip-6,z),(tip,z+4),(tip+6,z)),[light,jade,teal][j%3])
                paint(oval(tip,z+6+.6*abs(j),1.6,1.9,n=9),lemon if j%2 else "fe5060")
                paint(star(tip,z+6+.6*abs(j),1.2),white)
            paint(poly((x-w,z),(x,z+5),(x+w,z),(x+w,z+2),(x,z+7),(x-w,z+2)),white)
    elif name=="balloon":
        paint(box(0,0,120,16),gold)
        for i in range(-9,10,2):
            paint(line([(x+i,0),(x+i+6,18)],.46),ink)
        colors=["c64152","ff9551","cd245b","ffcb5f","1e9194","ffcc78","b51c54","ec8251"]
        for i in range(8):
            def edge(t):
                return [(x+(t-4)*sqrt(max(0,r*r-((b-5)*L)**2))/4,z) for z,r in prof if z>=22]
            seg=Polygon(edge(i)+edge(i+1)[::-1]).buffer(0)
            paint(seg,colors[i])
            paint(line(edge(i),.71),lemon)
        for zz in [39,68,83]:
            wave=[(x+t,zz+2.15*cos(t*pi/6))for t in np.linspace(-32,32,80)]
            paint(line(wave,4.5),navy)
            paint(line(wave,.8),lemon)
            for j in range(-5,6):
                paint(star(x+j*6,zz+(-1)**j*2.15,1.41,5,.43),white)
        for j in (-1,1):paint(line([(x+j*7,13),(x+j*7,29)],1.1),lemon)
    elif name=="rocket":
        paint(box(0,18,120,100),white)
        for z in [9,17,21,64,71,81]:
            paint(box(0,z,120,z+3.6),"dd4945")
        for z in [37,52]:
            for h,c in [(6.25,gold),(4.8,ink),(3.4,blue),(2,light)]:
                paint(oval(x,z,h,h,n=16),c)
        for s in [-1,1]:
            q=poly((x+s*8,15),(x+s*9,36),(x+s*18,23),(x+s*21,7),(x+s*17,8))
            a.paint(q,"df3d4a");a.paint(q.buffer(-1),gold,False)
    else:
        levels={"lighthouse":[9,23,37,51,63,81,90],"observatory":[10,26,32,54,61,74,78,88],
                "lantern":[9,21,27,33,60,66,83],"bell":[15,20,29,62,72]}
        if name=="lighthouse":
            paint(box(0,7,120,59),white)
            for h in range(4,60,16):
                paint(poly((x-17,h-6),(x+17,h+8),(x+17,h+15),(x-17,h+1)),"d94044")
        else:
            paint(g.buffer(-1.4),blue)
        if name=='observatory':
            for j in range(-3,4):
                paint(line([(x+j*8,34),(x+j*7,46),(x+j*3,60)],1.3),gold)
            paint(oval(x,78,11,11,n=24),"ff7d4f")
            paint(oval(x-2,80,8,8,n=24),"ffcb7b")
            paint(oval(x,76,24,2.6,n=24),lemon)
        for n,z in enumerate(levels.get(name,[p[0]for p in prof][1::2])):
            paint(box(0,z-1.25,120,z+1),gold)
            paint(box(0,z-.41,120,z+.24),lemon)
        start,end={"lighthouse":(65,79),"lantern":(33,59),"observatory":(10,24),
                   "bell":(33,52)}.get(name,(10,min(40,high-5)))
        if end>start+4:
            for j in range(-4,5):
                u=x+j*6.5
                for inset,c in [(0,gold),(.68,ink),(1.32,"fd8e45"),(1.82,lemon)]:
                    q=poly((u-2.85,start),(u+2.85,start),(u+2.85,end-4),(u,end),(u-2.85,end-4))
                    paint(q.buffer(-inset),c)
                paint(star(u,start+4,1.35),white)
        for i in range(2,round(high),8):
            for j in (-1,1):paint(star(x+j*11,i,1.72,6,.34),lemon)
    paint(g.difference(g.buffer(-.79,quad_segs=2)),gold)
    if b==5:
        y=prof[-1][0]-2
        a.paint(star(x,y,5.1,6,.57),gold)
        a.paint(star(x,y,3.75,6,.4),lemon,False)
        a.paint(star(x,y,2,6,.46),white,False)


def foreground(a,b,choice):
    if b>4:return
    if choice=='boats' and b<=2:
        x=(3.42-.26*abs(1-b))*L
        w=22-abs(1-b)*3
        a.paint(poly((x-w,13),(x+w,13),(x+w-7,3),(x-w+7,3)),navy)
        a.paint(line([(x-w+1,12),(x+w-1,12)],1.45),gold,False)
        for i in range(-3,4):
            a.paint(oval(x+4*i,9,1.24,1.24,n=8),lemon,False)
        h=44-12*abs(b-1)
        a.paint(box(x-1.45,9,x+1.45,h),gold)
        for s,c in [(1,"eb5b49"),(-1,white)]:
            sail=poly((x,14),(x+s*(w-2),15),(x+s*w*.49,(14+h)/2),(x,h-4))
            a.paint(sail,c)
            a.paint(sail.difference(sail.buffer(-.95)),gold,False)
            a.paint(star(x+s*5,20,2.37,7,.49),teal,False)
        a.paint(poly((x,h-4),(x+9,h-2),(x,h+1)),"fc9452")
    elif choice=='pines' and b<3:
        for i in range(3):
            x=(1.6+i*1.62)*L;h=21+((i*8+b*11)%18)
            a.paint(box(x-1.5,4,x+1.5,h-4),gold)
            for j in range(3):
                w=9-j*1.63;z=7+(h-7)*j/4
                q=poly((x-w,z),(x+w,z),(x,z+(h-7)*.5))
                a.paint(q,[teal,jade,light][j])
                a.paint(q.difference(q.buffer(-.92)),white,False)
                for s in (-1,1):a.paint(star(x+s*2.5,z+2.5,1.3),lemon,False)
    elif 2<=b<=4:
        for x in (7,16):
            for t in (-1,1):a.paint(leaf(x,3,5.6,10+b,t*16),jade)
            a.paint(star(x,11,3.1,5,.49),gold,False)
