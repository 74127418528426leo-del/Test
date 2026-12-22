"""Shared surface descriptions for the print, motion renderer and inspection viewer."""
from design import *
ACOLS,AROWS=5,4
def atlas_uv(p,x,h):
 i=p['side']*135+p['row']*15+p['col'];tile=i%20;col=tile%ACOLS;row=tile//ACOLS
 return ((col+x/112)/ACOLS,1-(row+1-h/H)/AROWS)
def wall_uv(a,x,h):
 if a['kind']=='plot':return atlas_uv(a['plot'],x,h)
 return x/112,h/H
def wall_mat(a):
 if a['kind']=='plot':
  p=a['plot'];return f"facades{(p['side']*135+p['row']*15+p['col'])//20:02d}"
 return a['style']
def add(out,side,pts,mat,uv=None,rev=False):
 if uv is None:uv=[(0,0),(1,0),(1,1),(0,1)]
 if rev:pts=pts[::-1];uv=uv[::-1]
 out.append((side,pts,mat,uv))
def static_surfaces(ps):
 main=[];caps_out=[]
 for s in range(2):
  add(main,s,[(0,0,0),(L,0,0),(L,D,0),(0,D,0)],f'ground{s}',rev=s==0)
 for a in assemblies(ps):
  s=a['side'];x=a['x'];lo=a['lo'];hi=a['hi'];p=a['poly']
  for face,b in enumerate((lo,hi)):
   add(main,s,[(x+u,b,h) for u,h in p],wall_mat(a),[wall_uv(a,u,h) for u,h in p],rev=(face==0)^bool(s))
  for h,l,r,kind,direction in roof_specs(a):
   mat='roof-'+({'field':'arena','train':'rail','under':'rail'}.get(kind, a['style'] if a['kind']=='plot' else a['style']))
   add(main,s,[(x+l,lo,h),(x+r,lo,h),(x+r,hi,h),(x+l,hi,h)],mat,rev=(s==0)^(direction=='up'))
  for u,l,r in cap_specs(a):
   upward=next(z2>z1 for (xx,z1),(yy,z2) in zip(p,p[1:]+p[:1]) if xx==u and yy==u and sorted((z1,z2))==[l,r])
   # A CCW x/h silhouette has its outward normal along +x on an upward edge.
   add(caps_out,s,[(x+u,lo,l),(x+u,hi,l),(x+u,hi,r),(x+u,lo,r)],
       'cap-'+a['style'],[(0,l/H),(1,l/H),(1,r/H),(0,r/H)],rev=(upward if s==0 else not upward))
 for s,c,lo,hi in street_links(ps):
  x=c*PITCH+14.5
  add(main,s,[(x,lo,6),(x+4.5,lo,6),(x+4.5,hi,6),(x,hi,6)],'roof-pier',rev=s==0)
 for s,x,w in drives():
  # The first edge is on the opposite leaf. The second is on the root wall.
  main.append(('drive',[(1-s,x,2,0),(1-s,x+w,2,0),(s,x+w,2,28),(s,x,2,28)],'drive',[(0,0),(1,0),(1,1),(0,1)]))
 return main,caps_out
def bay_faces(ps):
 for p in ps:
  s=p['side'];x=p['x'];lo=p['lo'];hi=p['hi']
  for q in bays(p):
   f=q['face'];b=(lo,hi)[f];sg=(-1,1)[f]
   if q.get('inward'):sg=-sg
   u=x+q['x'];w=q['w'];h=q['h'];r=b+sg*SPAN;st=q['style']
   for z,k in ((h,'F'),(h+RAIL,'C')):
    yield (s,[(u,b,z),(u+w,b,z),(u+w,r,z),(u,r,z)],f'bay-{st}-{k}',[(0,0),(1,0),(1,1),(0,1)],(s==0)^(sg<0))
   yield (s,[(u,r,h),(u+w,r,h),(u+w,r,h+RAIL),(u,r,h+RAIL)],f'bay-{st}-R',[(0,0),(1,0),(1,1),(0,1)],(sg<0)^bool(s))
