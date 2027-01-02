"""A stack of elliptical rings per solid. All coordinates are millimetres.
The second orientation is cut by the lattice from the same drawing, so each
off-axis volume receives a reflected partner. This is a bilateral composition.
"""
import math

PITCH = 8*math.sqrt(2)
PLANES = tuple(i*PITCH for i in range(-2,3))


def validate_volumes(items):
    """Reject unbounded, needle-like and invisible input before creating artwork."""
    if not isinstance(items,list) or not 1<=len(items)<=32:
        raise ValueError("Use 1–32 volumes")
    heights=[]
    planes=set()
    for i,item in enumerate(items):
        if not isinstance(item,dict) or set(item)!={"tone","rings"}:
            raise ValueError("Each volume requires tone and rings")
        if type(item["tone"]) is not int or item["tone"] not in range(8):
            raise ValueError("Choose a tone index 0–7")
        rings=item["rings"]
        if not isinstance(rings,list) or not 2<=len(rings)<=30:
            raise ValueError("Use 2–30 rings per volume")
        last=-1
        hits=set()
        for row in rings:
            if not isinstance(row,list) or len(row)!=5 or not all(
                    type(n) in (int,float) and math.isfinite(n) for n in row):
                raise ValueError("Each ring needs [z, u, v, radius_u, radius_v]")
            z,u,v,r,s=row
            if not (last+1<=z<=102 and min(r,s)>=1.5 and
                    abs(u)+r<=31 and abs(v)+s<=31):
                raise ValueError(f"Ring {row} outside sculpture envelope or too close to its predecessor")
            last=z
            heights.append(z)
            hits.update(p for p in PLANES if min(abs(p-u)-r,abs(p-v)-s)<-.5)
        if not hits:
            raise ValueError(f"Volume {i} misses the cutting planes. Thicken it or shift its center.")
        planes.update(hits)
    if min(heights)!=0 or max(heights)<42 or len(planes)<3:
        raise ValueError("Ground the composition and reach 42 mm across at least three slicing planes.")
    return items


def slice_body(volume,plane,transpose):
    """Insert knots at plane crossings and interpolate each change in elliptical section."""
    import numpy as np
    from shapely import Polygon, union_all
    rings=np.array(volume["rings"],float)
    if transpose:
        rings=rings[:,[0,2,1,4,3]]
    strips=[]
    for a,b in zip(rings,rings[1:]):
        steps=set(np.linspace(0.,1.,max(5,math.ceil(b[0]-a[0])+1)))
        for sign in (1,-1):
            lo=a[2]+sign*a[4]
            hi=b[2]+sign*b[4]
            if min(hi,lo)<plane<max(hi,lo):
                steps.add((plane-lo)/(hi-lo))
        prev=None
        for t in sorted(steps):
            z,u,v,r,s=a+(b-a)*t
            radius=r*math.sqrt(max(0.,1-((v-plane)/s)**2))
            x=5*PITCH+u
            if prev:
                h,mid,width=prev
                if max(width,radius)>1.e-5 and z>h+1.e-6:
                    strips.append(Polygon([(mid-width,h),(mid+width,h),(x+radius,z),(x-radius,z)]))
            prev=z,x,radius
    return union_all(strips,grid_size=.00001)


def draw(a,b,cfg):
    from river import box, pick, star, line, gold, lemon, white, navy
    from model import repairs
    colors=cfg["colors"]
    plane=(b-5)*PITCH
    for i,vol in enumerate(cfg['volumes']):
        mirror=not all(u==v and r==s for _,u,v,r,s in vol["rings"])
        for flip in range(1+int(mirror)):
            result=slice_body(vol,plane,flip)
            for g in pick(result):
                if g.area<=1:continue
                left,bottom,right,top=g.bounds
                if bottom>4.4:
                    # Add real load paths, including the transverse cut geometry.
                    pt=g.representative_point()
                    x=pt.x
                    a.paint(box(x-1.3,3,x+1.3,pt.y),navy)
                    a.paint(line([(x,4),(x,pt.y)],.5),gold,False)
                    repairs.append(dict(cause="elevated volume",volume=i,row=b,station_mm=x,top_mm=pt.y))
                a.paint(g,colors[vol["tone"]])
                a.paint(g.difference(g.buffer(-.94,quad_segs=2)),gold,False)
                a.paint(g.difference(g.buffer(-.27,quad_segs=2)),lemon,False)
                # All filigree is clipped to paper and carried by the actual face.
                for k in range(1,4):
                    x=left+k*(right-left)/4
                    a.paint(box(x-.18,bottom,x+.18,top).intersection(g),lemon,False)
                for z,u,v,ru,rv in vol["rings"][1:-1]:
                    a.paint(box(left,z-.36,right,z+.36).intersection(g),lemon,False)
                pt=g.representative_point()
                a.paint(star(pt.x,pt.y,min(4,(right-left)/4),8,.38).intersection(g),white,False)

