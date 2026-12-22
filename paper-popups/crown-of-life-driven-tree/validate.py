"""Check the nets and ideal linkage motion. All distances are millimetres."""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
from driven_tree import *
import json
def inside(q,poly):
 x,y=q;v=False
 for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
  if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:v=not v
 return v
def hit(a,b,c,d):
 def cross(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
 return cross(a,b,c)*cross(a,b,d)<-1e-9 and cross(c,d,a)*cross(c,d,b)<-1e-9
def check():
 parts=tree_parts();errors=[];maxerr=0.;minheight=1e9;last=[-1.,-1.]
 for p in parts:
  edges=list(zip(p.out,p.out[1:]+p.out[:1]))
  for i,(a,b) in enumerate(edges):
   if not (-1e-5<=a[0]<=p.w+1e-5 and -1e-5<=a[1]<=p.h+1e-5):errors.append(p.name+' bounds')
   for j in range(i+2,len(edges)):
    if i==0 and j==len(edges)-1:continue
    if hit(a,b,*edges[j]):errors.append(p.name+' outline crossing')
  for hole in p.holes:
   if not all(inside(q,p.out) for q in hole):errors.append(p.name+' hole outside')
 for t in np.linspace(0,math.pi,721):
  e,n,X,W,V,k,m=axes(t);other=np.array([0.,math.cos(t),math.sin(t)])
  othern=np.array([0.,math.sin(t),-math.cos(t)])
  maxerr=max(maxerr,abs(np.linalg.norm(B*e+H*W-B*other)-H))
  for i,(sg,a) in enumerate(ANCHORS):
   phi=wing_angle(t,sg,a)
   if phi<last[i]-1e-7:errors.append('Non-monotone wing angle')
   last[i]=phi
   D=sg*(math.cos(phi)*X+math.sin(phi)*V)
   end=B*e+h*W+L*D;anchor=sg*anchor_x(sg,a)*X+a*e
   maxerr=max(maxerr,abs(np.linalg.norm(end-anchor)-link_length(sg,a)))
   for x,y in [(0,82),*( (.8*x,y) for x,y in RIGHT if 18<=y<=81)]:
    point=B*e+(100-y)*W+x*D
    minheight=min(minheight,float(np.dot(point,n)),float(np.dot(point,othern)))
 # City driving link and four-panel pleat lengths, retained from the city design.
 cityerr=0.
 for t in np.linspace(0,math.pi,361):
  s=math.sin(t/2);c=math.cos(t/2);n=-.3*s;z=math.sqrt(1-n*n)
  k=s*n+c*z;m=s*z-c*n
  other=np.array([0.,math.cos(t),math.sin(t)])
  cityerr=max(cityerr,abs(np.linalg.norm(np.array([0.,12+40*k,40*m])-12*other)-40))
  P=np.array([4.,0.]);Q=np.array([12+20*k,20*m]);d=Q-P;dist=np.linalg.norm(d)
  amp=math.sqrt(max(0,49-(dist/4)**2));perp=np.array([-d[1],d[0]])/dist
  pts=[P+d*j/4+(perp*amp if j%2 else 0) for j in range(5)]
  cityerr=max(cityerr,max(abs(np.linalg.norm(pts[j+1]-pts[j])-7) for j in range(4)))
 if maxerr>1e-6 or cityerr>1e-6 or minheight< -1e-6 or any(abs(v-math.pi/2)>1e-6 for v in last):errors.append('Motion constraint failure')
 result={'tree_motion_samples':721,'tree_link_length_error_mm':float(maxerr),'city_link_length_error_mm':float(cityerr),
         'minimum_wing_vertex_distance_inside_leaves_mm':float(minheight),'open_wing_degrees':[math.degrees(x) for x in last],
         'tree_parts':len(parts),'errors':errors,'physical_tested':False,
         'limits':'Ideal centerline linkage and sampled leaf clearance only. Pin thickness, friction, joint travel and full collision clearance require a paper trial.'}
 (ROOT/'output'/'Checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));assert not errors
if __name__=='__main__':check()
