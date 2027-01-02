from pose import *
from graph import graph
(root/'assembly.json').write_text(json.dumps(graph(data),indent=2))
from roofcheck import verify
from banks import flowers
from itertools import combinations
from shapely import contains_xy
from shapely.affinity import translate
from itertools import product
by={q['id']:q for q in parts}
walls=list(pieces())
roof_errors=verify()
assert not roof_errors,("ROOF_SUPPORT",roof_errors)
assert len(data['roofs'])==4*len(cfg['skyline']) and len(by)==len(parts)
assert all(sum(p['kind']=='B'and p['i']==i for p in parts)>=2 for i in range(17))
# Check paper lands and count repeated material at the closed endpoint.
issues=[];lands={};steps=0
stack=np.zeros((D*2,W*2),int);X,Y=np.meshgrid(-(np.arange(0,W,.5)+.25),np.arange(0,D,.5)-D/2+.25)
def stackup(poly):
 x0,y0,x1,y1=poly.bounds
 sl=np.s_[max(0,int((y0+D/2)*2)-1):min(D*2,int((y1+D/2)*2)+2),max(0,int(-x1*2)-1):min(W*2,int(-2*x0)+2)]
 stack[sl]+=contains_xy(poly,X[sl],Y[sl])
def closed(r,g):
 def tr(q):
  return pose(wpos(r['kind'],r['i'],r['row'],np.array(q)),0)[:,:2]
 return Polygon(tr(g[0]),[tr(h)for h in g[1:]])
for r in parts:
 net=face(r['net']);paper=face(r['body'])
 assert net.is_valid and paper.is_valid and paper.area>10 and paper.buffer(-.24).area>1
 stackup(closed(r,r['body']))
 for (name,n,low,high,w),g in zip(r['joins'],r['tabs']):
  lower=np.array(g[0]);x=lower[0,0];sign=1 if r['scores'][r['tabs'].index(g)][1]=='V' and r['kind']=='B' else -1
  y=by[name];mask=Polygon(np.c_[n*L+sign*abs(lower[:,0]-x),lower[:,1]])
  if mask.difference(face(y['body']).buffer(.0002)).area>.00001:issues.append([r['id'],name])
  stackup(closed(y,[list(mask.exterior.coords)]))
  land=(name,'behind' if r['kind']=='B' and x<r['i']*L+.02 else 'front')
  if any(t.intersection(mask).area>.001 for t in lands.get(land,[])):issues.append([land[0],r['id'],'mutual overlap'])
  lands.setdefault(land,[]).append(mask);steps+=1
 if r['id'] in ['L00','R00']:
  for g in r['tabs']:
   q=np.array(g[0]);s=-q[:,1];u=q[:,0]
   stackup(Polygon(np.c_[-(u+s)/sqrt(2),front+(u-s)/sqrt(2)]))
assert not issues,issues
C,F=silk()
corn=top(C,F,0).reshape(-1,3,3)
for q in corn:stackup(Polygon(q[:,:2]))
# Check the sculpted terraced linkages, including the tabs at both ends.
cw={r['id']:r for r in beds}
banktabs=bankfeet=0
def projected_bank(r,rings):
 def tr(g):return pose(site(r,np.array(g)),0,5 if r['side']==-1 else 6)[:,:2]
 return Polygon(tr(rings[0]),[tr(h)for h in rings[1:]])
for r in beds:
 assert face(r['net']).is_valid and face(r['body']).is_valid
 stackup(projected_bank(r,r['body']))
 if r['kind']=='bed':
  for tab in r['tabs']:
   u,v=np.array(tab[0]).T;f=18*r['ch']-v
   stackup(Polygon(np.c_[-(u+f)/sqrt(2),front+(u-f)/sqrt(2)]));bankfeet+=1
  continue
 for end,tab in enumerate(r['tabs']):
  ch=r['ch']-1+end
  u,v=np.array(tab[0]).T
  z=r['h']-abs(v-(18 if end==0 else 0))
  g=Polygon(np.c_[u+r['x'],z]);label=r['id'][0]+chr(64+ch) if ch else ('L00'if r['side']==-1 else 'R00')
  receiver=(by|cw)[label]
  if g.difference(face(receiver['body']).buffer(.0001)).area>.00001:issues.append([r['id'],label,'no paper',g.bounds])
  land=(label,('front'if r['side']==1 else 'behind') if end==0 else ('behind' if r['side']==1 else 'front'))
  if any(t.intersection(g).area>.0001 for t in lands.get(land,[])):issues.append([r['id'],label,'overlap'])
  lands.setdefault(land,[]).append(g)
  stackup((projected_bank if ch else closed)(receiver,[list(g.exterior.coords)]))
  banktabs+=1
assert not issues,issues
bankq={j:np.vstack([q for k,m,t,q,u in lively()if m==j]) for j in [5,6]}
# Propagate the actual triangles. No scaling, visibility switch or page clipping is used.
A=np.vstack([q for k,j,t,q,u in walls]);B=np.vstack([A,top(C,F,180)]+[pose(v,180,j)for j,v in bankq.items()])
def edges(V):
 P=V.reshape(-1,3,3)
 return np.linalg.norm(P-np.roll(P,1,axis=1),axis=2)
e=edges(B)
Z=np.vstack([np.array([q[0],q[1]])for r in parts for q,k in r['scores']])
hulls=hull();err=0;side=100;lean=100;axial=100;depth=100
for t in np.linspace(0,180,721):
 closed_roof=top(C,F,t)
 V=np.vstack([pose(A,t),closed_roof]+[pose(v,t,j)for j,v in bankq.items()])
 err=max(err,float(abs(edges(V)-e).max()))
 x,y,z=V.T;a=radians(t)
 side=min(side,float(z.min()),float(np.min(-x*sin(a)-z*cos(a))))
 axial=min(axial,float(D/2-abs(y).max()))
 # radial reach between the page edges, measured from the spine
 depth=min(depth,float(W-np.hypot(x,z).max()))
 if t==0:
  margin=W+x.min();near=float(x.max());thickness=abs(z).max()
  assert x.max()<.0001 and margin>1 and thickness<1.e-6
assert err<.000001 and axial>0 and side>-.001 and depth>0,(err,side,axial,depth)
# Check that the entire page footprint of every glue foot fits on its own board.
# Work in the local coordinates from the spine to the outer edge of one page.
feet={1:[], -1:[]}
for p in parts+beds:
 if p['id'] not in ('R00','L00') and p['kind']!='bed':continue
 sideID=p['side'] if p['kind']=='bed' else (1 if p['id']=='R00' else -1)
 for g in p['tabs']:
  u,v=np.array(g[0]).T
  f=18*p.get('ch',0)-v
  pad=Polygon(np.c_[(u+f)/sqrt(2),front+(u-f)/sqrt(2)])
  assert box(0,-D/2,W,D/2).covers(pad),p['id']
  feet[sideID].append(pad)
gap=min(a.distance(b)for group in feet.values()for a,b in combinations(group,2))
assert gap>0 and [len(g)for g in feet.values()]==[19,19]
# For positive opening angles, the three axes of a bank are independent.
# A tie is at fixed height, strictly between successive strips except at its hinge ends.
# Disjoint longitudinal spans keep ties in the same channel apart as the bank leans.
tie_groups=defaultdict(list)
for p in beds:
 if p['kind']!='tie':continue
 lo,first,hi,last=face(p['body']).bounds
 assert 0<=first and last<=18 and p['h']>0
 tie_groups[p['side'],p['ch']].append((lo+p['x'],hi+p['x']))
tie_gap=min(max(a-c2,c-a2) for group in tie_groups.values()for (a,a2),(c,c2) in combinations(group,2))
assert tie_gap>0
kinds=Counter(p['kind']for p in parts+beds)
motifs=Counter(p['motif'] for p in beds if p['kind']=='tie')
added_blooms=sum(len(flowers[p['ch']-1])for p in beds if p['kind']=='bed')
assert len(parts)+len(data['roofs'])+len(beds)>=cfg['min_parts'],"Fewer actual parts than requested. Use grand density."
facts=dict(height_mm=float(B[:,2].max()),estimated_paper_mm=round(int(stack.max())*cfg['stock_mm'],3),model=key,angles_checked=721,book_degrees=[0,180],paper_parts=len(parts)+len(data['roofs'])+len(beds),beds=kinds['bed'],garden_links=kinds['tie'],butterflies=kinds['tie']-motifs['pad'],lily_pads=motifs['pad'],added_blooms=added_blooms,rib_count=kinds['U'],crosspanels=kinds['B'],towers=len(set(r['id'][:3] for r in data['roofs'])),
 min_foot_separation_mm=gap,min_same_channel_tie_span_gap_mm=tie_gap,
 glue_lands_verified=steps+banktabs,grid_glue_lands=steps,bed_lands=banktabs,page_feet=sum(len(group)for group in feet.values()),glue_tabs_and_feet=sum(len(r['tabs'])for r in parts+beds),max_triangle_edge_change_mm=err,min_page_halfspace_margin_mm=side,
 min_axial_margin_mm=axial,min_radius_margin_mm=depth,closed_outer_margin_mm=float(margin),closed_plane_residual_mm=float(thickness),
 closed_layer_grid_spacing_mm=.5,closed_max_sampled_layers=int(stack.max()),ideal_stack_at_008mm=round(int(stack.max())*.08,2),
 excluded='Continuous and finite thickness collision, adhesive and roof tape, stiffness, seam buckling, individual fold direction and stack order under load, real durability.',physical_prototypes=0)
if 'gap_mm' in cfg and facts["estimated_paper_mm"]>=cfg['gap_mm']:
 raise ValueError(f"STACK: {facts['estimated_paper_mm']} mm of paper alone reaches the {cfg['gap_mm']} mm gap. Change the stock or binding and retest.")
print(facts);(root/'check.json').write_text(json.dumps(facts,indent=2))
