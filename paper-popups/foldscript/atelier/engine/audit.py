"""Check the pose against the binding geometry, then compare artwork, cut files and assembly addresses."""
from pose import *
from shapely import affinity
from itertools import combinations
from xml.etree import ElementTree as ET
import re,fitz,base64,subprocess
from book import items as patterns
from collections import Counter
def norm(f):return np.linalg.norm(f,axis=-1)
def unit(f):return f/norm(f)[...,None]
def binding(theta):
 # Construct the two axes solely from the covers and their 45-degree mount lines.
 v=np.array([-1.,1,0])/sqrt(2);u=np.array([-cos(theta),1,sin(theta)])/sqrt(2)
 if theta==0:return v,v,np.array([-1.,-1,0])/sqrt(2)
 return u,v,unit(np.cross(u,v))
def assess():
 facts=json.loads((root/'check.json').read_text())
 layout=json.loads((root/'print.json').read_text())
 scene=json.loads((root/'panels.json').read_text())
 assert facts['model']==layout['model']==scene['key']==key
 assert key==hashlib.sha256(json.dumps({k:v for k,v in data.items()if k!='key'},sort_keys=True).encode()).hexdigest()
 html=(root/'Card.html').read_text()
 inside=json.JSONDecoder().raw_decode(html.split('const art=',1)[1])[0]
 assert all(scene[k]==inside[k]for k in scene)
 assert base64.b64decode(inside['vertices'])==(root/'panels.bin').read_bytes()
 for k,v in inside['tex'].items():assert base64.b64decode(v)==(root/'art'/(k+'.jpg')).read_bytes()
 for t,digest in data['skins'].items():
  assert hashlib.sha256((root/'art'/(t+'.jpg')).read_bytes()).hexdigest()==digest
 assert cfg==data["design"]
 if (root/'Card.mp4').exists():assert key in subprocess.check_output(['ffprobe','-v','error','-show_entries','format_tags=comment',str(root/'Card.mp4')]).decode()
 printed={o['id']:o for o in patterns};live={k for k,j,t,i,n in scene['objects']if j in (0,3,5,6)}
 assert set(layout['index'])==set(printed)==live and len(live)==len(patterns)==facts['paper_parts']
 assert inside['sheets']==layout['index'] and set(inside['where'])==live
 assert {r['id']for r in parts if r['kind']=='B'and r['row']==1}=={'B%02d-01'%i for i in range(17)}
 # Match vertical crease endpoints to their receiving stations, including the second tab where present.
 source=[];target=[]
 for r in parts:
  for (fold,k),(rid,i,lo,hi,w) in zip(r['scores'],r['joins']):
   recv=printed[rid]
   source.extend(wpos(r['kind'],r['i'],r['row'],np.array(fold)))
   target.extend(wpos(recv['kind'],recv['i'],recv['row'],np.array([[i*L,z]for _,z in fold])))
 intervals=Counter();width=215.9
 for label,count in [('Trial',2),('Patterns',2*len(layout['sheets'])),('Guide',16)]:
  doc=fitz.open(root/(label+'.pdf'))
  assert len(doc)==count and doc.metadata['keywords']==key
  for page in doc:
   assert max(abs(page.rect.width-612),abs(page.rect.height-792))<.015
   assert len(page.get_text())>50
   for x0,y0,x1,y1,s,*_ in page.get_text('words'):assert min(x0,y0,612-x1,792-y1)>4,(label,page.number,s)
   if label=='Patterns':
    name,_,set1=layout['sheets'][page.number//2]
    text=page.get_text()
    for k,x,y in set1:assert k in text
 for name,z,group in layout['sheets']:
  tree=ET.parse(root/'cutter'/(name+'.svg')).getroot()
  assert tree.get('width')=='215.9mm' and tree.get('height')=='279.4mm'
  ar={};polys=[]
  for layer in tree:
   for path in layer:
    k=path.get('id').split('-',1)[1].rsplit('-',1)[0];job=layer.get('id')
    xy=np.array(re.findall(r'[-\d.]+',path.get('d')),float).reshape(-1,2)
    ar.setdefault((k,job),[]).append(xy);intervals[job]+=1
  for k,x,y in group:
   z=printed[k]
   pol=affinity.translate(affinity.scale(face(z['net']),1,-1,origin=(0,0)),x,y)
   polys.append(pol);a,b,c,d1=pol.bounds
   assert a>9 and b>22 and c<width-9 and d1<254
   assert layout['index'][k]==name
   for dest,pts in [(v,'CUT')for v in z['net'][::-1]]+z['scores']:
    assert np.max(abs(np.array(dest)*[1,-1]+[x,y]-ar[k,pts].pop(0)))<.000001
  assert not any(ar.values())
  assert all(g.distance(h)>2.5 for g,h in combinations(polys,2))
 assert layout['paths']==intervals
 # Compare the cover-driven solution with all link hinges and every folded roof vertex.
 orig=np.array([0.,front,0]);s=np.asarray(source);t=np.asarray(target)
 V=np.vstack([s,t,np.vstack([q for _,_,_,q,_ in pieces()])[::9]])
 a=(V[:,1]-front+V[:,0])/sqrt(2);b=(V[:,1]-front-V[:,0])/sqrt(2)
 coeff=np.c_[a,b,V[:,2]]
 M,F=silk()
 Nroof=np.array([[r['a']+r['far']*r['n'],r['b']+r['far']*r['n'],r['wall'],(1-2*r['far'])*r['n'],r['h']]for r in data['roofs']])
 j,k,w,n,h=Nroof.T
 bankset={m:np.vstack([q for _,j,_,q,_ in lively() if j==m]) for m in (5,6)}
 eb=0.
 # Second trial uses portions of two beds and the actual DB1 wing, measured from the nose.
 bt=[]
 for idd,l in [('DA',28),('DB',44)]:
  bed=printed[idd]
  shape=face(bed['body']).intersection(box(l,0,92,49))
  bt.append(site(bed,tris(shape))-[28,18,0])
 wing=printed['DB1']
 bt.append(site(wing,tris(face(wing['body'])))-[28,18,0])
 bt=np.vstack(bt)
 ptab=np.array([[x,0,h]for x in (0,64)for h in (0,10)])
 mx=er=ep=pilot=bp=0
 for angle in np.linspace(0,180,721):
  u,v,e=binding(radians(angle))
  for m,pts0 in bankset.items():
   tangent=v if m==5 else u
   outside=tangent*np.array([1.,-1.,1.])
   world=orig+pts0@np.array([tangent,outside,e])
   eb=max(eb,float(norm(world-pose(pts0,angle,m)).max()))
  calc=orig+coeff@np.array([u,v,e])
  mx=max(mx,float(norm(calc-pose(V,angle)).max()))
  er=max(er,float(norm(calc[:len(s)]-calc[len(s):len(s)*2]).max()))
  # Trilaterate a ridge tip from its two moving eaves and its flat-net ridge.
  O=orig+L*j[:,None]*u+L*k[:,None]*v+w[:,None]*e
  A=O+L*n[:,None]*u;B=O+L*n[:,None]*v
  r=n*L/np.linalg.norm(u+v)
  top1=O+r[:,None]*unit(u+v)+np.sqrt(h*h+(n*L)**2/2-r*r)[:,None]*e
  pred=np.stack([O,A,top1,O,top1,B],axis=1).reshape(-1,3)
  ep=max(ep,float(norm(pred-top(M,F,angle)).max()))
  o=np.array([0.,-19.,0.]);test=np.vstack([o+38*(a*u+b*v)+c*e for a in [0,1]for b in[0,1]for c in[0,22]])
  r=38/np.linalg.norm(u+v)
  tip=np.vstack([o+i*38*(u+v)+(1-2*i)*r*unit(u+v)+(22+sqrt(14**2+38**2/2-r*r))*e for i in (0,1)])
  pts=np.vstack([test,tip]);x,y,z=pts.T
  assert abs(y).max()<49 and np.hypot(x,z).max()<88 and z.min()>-1e-6 and (-x*sin(radians(angle))-z*cos(radians(angle))).min()>-1e-6
  pilot=max(pilot,float(np.hypot(x,z).max()))
  btest=o+np.vstack([bt@np.array([u,u*[1,-1,1],e]),ptab@np.array([v,v*[1,-1,1],e])])
  x,y,z=btest.T
  assert abs(y).max()<49 and np.hypot(x,z).max()<88 and z.min()>-1e-6 and (-x*sin(radians(angle))-z*cos(radians(angle))).min()>-1e-6
  bp=max(bp,float(np.hypot(x,z).max()))
 assert max(mx,er,ep,eb)<.00001
 offset_failures={}
 for i in range(1,21):
  flagged=[]
  for pid,item in printed.items():
   eroded=face(item['net']).buffer(-i*.025)
   if eroded.is_empty or eroded.geom_type!='Polygon':flagged.append(pid)
  offset_failures['%.3f'%(i*.025)]=flagged
 assert not any(offset_failures.values()),offset_failures
 out=dict(model=key,angle_samples=721,bank_error_mm=eb,wing_trial_radius_max_mm=bp,
          cut_offset_failures_by_mm=offset_failures,net_checks=len(printed)*20,driven_ribs_max_difference_mm=mx,hinge_axis_error_mm=er,
          split_roof_max_difference_mm=ep,trial_radius_max_mm=pilot,trial_page_width_mm=88,
          matching_part_codes=len(live),svg_paths=intervals,print_sheets=len(layout['sheets']),front_back_pages=2*len(layout['sheets']),
          detail_alerts=[k for k,z in printed.items()if face(z['net']).buffer(-.15).geom_type!='Polygon'],
          limits='Ideal book inputs and crease axes. Inward offsets only check whether the remaining flat net stays connected. Fine detail or hinge function can still be lost. Motion under load and physical stacks have not been tested.')
 print(out)
 (root/'audit.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':assess()
