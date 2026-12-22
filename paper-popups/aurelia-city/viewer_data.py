"""Build a standalone WebGL viewer from the same city surfaces and bay coordinates."""
from design import *
from surfaces import static_surfaces
from fair import faces as fair_faces
from collections import defaultdict
from array import array
from PIL import Image
import base64,io,sys,json,gzip
ps=make();groups=defaultdict(lambda:array('f'));instances=defaultdict(lambda:array('f'))
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def triangulate(p):
 # Project the planar polygon onto its largest coordinate plane.
 normal=[sum((a[(k+1)%3]-b[(k+1)%3])*(a[(k+2)%3]+b[(k+2)%3]) for a,b in zip(p,p[1:]+p[:1])) for k in range(3)]
 drop=max(range(3),key=lambda k:abs(normal[k]));v=[tuple(x[k] for k in range(3) if k!=drop) for x in p]
 area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(v,v[1:]+v[:1]))
 ids=list(range(len(v)));out=[]
 if area<0:ids.reverse()
 while len(ids)>3:
  for j,b in enumerate(ids):
   a=ids[j-1];c=ids[(j+1)%len(ids)]
   if cross(v[a],v[b],v[c])<=1e-8:continue
   if any(cross(v[a],v[b],v[t])>=-1e-8 and cross(v[b],v[c],v[t])>=-1e-8 and cross(v[c],v[a],v[t])>=-1e-8 for t in ids if t not in (a,b,c)):continue
   out.append((a,b,c));ids.pop(j);break
  else:raise ValueError(('triangulation',v,ids))
 out.append(tuple(ids));return out
def add(key,pts,uv):
 for tri in triangulate([p[:3] for p in pts]):
  for i in tri:groups[key].extend((*pts[i],*uv[i]))
main,cap=static_surfaces(ps)
for s,pts,key,uv in main+[(s,p,'manual|'+k,u) for s,p,k,u in cap]+[(s,p,'manual|'+k,u) for s,p,k,u in fair_faces(ps)]:
 if s=='drive':add(key,[(x,b,h,side) for side,x,b,h in pts],uv)
 else:add(key,[(x,b,h,s) for x,b,h in pts],uv)
for q in bridges(ps):
 x,w,y,z=q['x'],q['w'],q['front'],q['z'];v=-q['rear'];uv=[(0,0),(1,0),(1,1),(0,1)]
 add('manual|roof-pier',[(x,v,z,3),(x+w,v,z,3),(x+w,y,z,3),(x,y,z,3)],uv)
 for xx in (x,x+w):
  add('manual|cap-pier',[(xx,v,z,3),(xx,y,z,3),(xx,y,z+3.4,3),(xx,v,z+3.4,3)],uv)
for p in ps:
 for q in bays(p):
  f=q['face'];sg=(-1,1)[f]*(-1 if q.get('inward') else 1)
  instances[q['style']].extend((p['x']+q['x'],(p['lo'],p['hi'])[f],q['h'],p['side'],q['w'],sg))
def encode(a):
 if sys.byteorder!='little':a.byteswap()
 return base64.b64encode(a.tobytes()).decode()
data={k:encode(v) for k,v in groups.items()};inst={k:encode(v) for k,v in instances.items()}
tex={}
for k in set(groups)|{f'bay-{s}-{p}' for s in instances for p in 'FRC'}:
 k=k.removeprefix('manual|')
 if k.startswith('#') or k=='drive':continue
 im=Image.open(ROOT/'art'/(k+'.png')).convert('RGB')
 if max(im.size)>1536:im.thumbnail((1536,1536),Image.Resampling.LANCZOS)
 # The viewer uses a compact indexed palette. Print and render artwork stay full resolution.
 im=im.quantize(colors=128,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE)
 buf=io.BytesIO();im.save(buf,format='PNG',optimize=True);tex[k]=base64.b64encode(buf.getvalue()).decode()
template=(ROOT/'viewer_template.html').read_text()
payload=json.dumps(dict(data=data,inst=inst,tex=tex),separators=(',',':')).encode()
packed=base64.b64encode(gzip.compress(payload,mtime=0)).decode()
out=template.replace('/*PACK*/',json.dumps(packed))
(ROOT/'output/Aurelia_Viewer.html').write_text(out)
print('Static batches',len(data),'bay instances',sum(len(a)//6 for a in instances.values()),'bytes',len(out))
