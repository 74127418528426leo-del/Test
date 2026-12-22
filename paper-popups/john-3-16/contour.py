"""Boolean construction of printable cut contours in millimetres. Uses the public GEOS C API."""
from ctypes import CDLL, c_int as I, c_void_p as P, c_char_p as S, c_double as D, string_at
from ctypes.util import find_library
import math,json
lib=CDLL(find_library("geos_c") or "libgeos_c.so")
def bind(name,result,*args):
    f=getattr(lib,name)
    f.argtypes=args
    f.restype=result
    return f
bind("initGEOS",None,P,P)(None,None)
read=bind("GEOSGeomFromWKT",P,S)
free=bind("GEOSGeom_destroy",None,P)
writer=bind("GEOSGeoJSONWriter_create",P)()
encode=bind("GEOSGeoJSONWriter_writeGeometry",P,P,P,I)
release=bind("GEOSFree",None,P)
_buffer=bind("GEOSBuffer",P,P,D,I)
_union=bind("GEOSUnaryUnion",P,P)
_diff=bind("GEOSDifference",P,P,P)
_add=bind("GEOSUnion",P,P,P)
_simple=bind("GEOSTopologyPreserveSimplify",P,P,D)
def area(p):
    return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1])))/2
def wkt(p):
    return '('+','.join('%.5f %.5f'%tuple(pt) for pt in p+[p[0]])+')'
class Geo:
    def __init__(self,k):
        if not k: raise ValueError('GEOS could not construct face')
        self.k=k
    def __del__(self):
        if getattr(self,'k',None): free(self.k)
    def buffer(self,r):
        return Geo(_buffer(self.k,r,5))
    def plus(self,q):
        return Geo(_add(self.k,q.k))
    def minus(self,q):
        return Geo(_diff(self.k,q.k))
    def polys(self,t=.12):
        h=Geo(_simple(self.k,t))
        val=encode(writer,h.k,-1)
        d=json.loads(string_at(val))
        release(val)
        parts=[d['coordinates']] if d['type']=='Polygon' else d['coordinates']
        return sorted([[[(round(x,3),round(y,3)) for x,y in ring[:-1]] for ring in p] for p in parts if p],key=lambda p:-area(p[0]))
def poly(pts):
    return Geo(read(('POLYGON('+wkt(pts)+')').encode())).buffer(0)
def merge(seq):
    collection=Geo(read(('GEOMETRYCOLLECTION('+','.join('POLYGON('+wkt(p)+')' for p in seq)+')').encode()))
    return Geo(_union(collection.k))
def rectangle(x,y,w,h):return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
def bar(x,y,u,v,w):
    a=math.atan2(v-y,u-x)
    dx,dy=w*math.sin(a)/2,-w*math.cos(a)/2
    return [(x+dx,y+dy),(u+dx,v+dy),(u-dx,v-dy),(x-dx,y-dy)]
def bezier(pts,steps=12):
    out=[pts[0]]
    for v in pts[1:]:
        if len(v)==2:out.append(v)
        else:
            a,b=out[-1]
            for k in range(1,steps+1):
                s=k/steps;t=1-s
                out.append(tuple(t**3*z+3*t*t*s*v[j]+3*t*s*s*v[j+2]+s**3*v[j+4] for j,z in enumerate([a,b])))
    return out
def move(pts,x,y,rot=0):
    u=math.radians(rot)
    c,s=math.cos(u),math.sin(u)
    return [(x+i*c-j*s,y+i*s+j*c) for i,j in pts]
