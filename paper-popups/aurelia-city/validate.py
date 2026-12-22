"""Check contact rectangles, motion, IDs and print page bounds. No physical test is implied."""
from design import *
from fair import wheels,FRAME
from collections import Counter
from pathlib import Path
import csv,math,json,fitz
PS=make();AA=assemblies(PS);OUT=ROOT/'output'
def inside(poly,x,y):
 hit=False
 for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
  if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:hit=not hit
 return hit
def solid(poly,l,r,lo,hi):
 # An orthogonal silhouette is constant between consecutive vertex coordinates.
 xs=sorted({l,r,*[x for x,y in poly if l<x<r]})
 ys=sorted({lo,hi,*[y for x,y in poly if lo<y<hi]})
 return all(inside(poly,(a+c)/2,(b+d)/2) for a,c in zip(xs,xs[1:]) for b,d in zip(ys,ys[1:]))
def run():
 checks=Counter();by={a['id']:a for a in AA};plots={p['id']:p for p in PS}
 def require(ok,why):
  if not ok:raise AssertionError(why)
 for a in AA:
  require(a['lo']>=0 and a['hi']+max(h for x,h in a['poly'])<=D,'base reach '+a['id'])
  for l,r in feet(a):
   require(solid(a['poly'],l,r,0,.1),'foot '+a['id']);checks['feet']+=2
  for h,l,r,kind,direction in roof_specs(a):
   low,high=(h-TAB,h) if direction=='down' else (h,h+TAB)
   require(solid(a['poly'],l,r,low,high),('roof contact',a['id'],h,l,r,direction))
   checks['roof_tab_contacts']+=2
  for x,l,r in cap_specs(a):
   require(r>l,('cap',a['id']));checks['end_panels']+=1
  if a['kind']=='plot':
   for q in bays(a['plot']):
    x=q['x'];r=x+q['w'];h=q['h']
    require(solid(a['poly'],x,r,h-TAB,h),('floor tab',a['id'],q))
    require(solid(a['poly'],x,r,h+RAIL,h+RAIL+TAB),('canopy tab',a['id'],q))
    require(q['w']>1 and 2*SPAN<a['hi']-a['lo'],'bay clearance')
    checks['bay_wall_contacts']+=2;checks['bays']+=1
 for s,c,lo,hi in street_links(PS):
  for b in (lo,hi):
   matches=[a for a in AA if a['side']==s and a['x']==c*PITCH and b in (a['lo'],a['hi'])]
   require(len(matches)==1,('link endpoint',s,c,b))
   require(solid(matches[0]['poly'],14.5,19,6-TAB,6),('link tab',matches[0]['id']))
   checks['link_tab_contacts']+=1
 # Every moving wall pair must be reachable from a driven root.
 graph={a['id']:set() for a in AA}
 for s,c,lo,hi in street_links(PS):
  a=next(a for a in AA if a['side']==s and a['x']==c*PITCH and a['hi']==lo)
  b=next(a for a in AA if a['side']==s and a['x']==c*PITCH and a['lo']==hi)
  graph[a['id']].add(b['id']);graph[b['id']].add(a['id'])
 seen={a['id'] for a in AA if a['kind']=='pier'};todo=list(seen)
 while todo:
  for v in graph[todo.pop()]-seen:seen.add(v);todo.append(v)
 require(len(seen)==len(AA),'unconnected moving structure')
 checks['reachable_structures']=len(seen)
 for q in bridges(PS):
  col=(q['x']-42)//PITCH
  for s in range(2):
   p=next(p for p in PS if p['side']==s and p['row']==0 and p['col']==col)
   require(solid(p['poly'],42,56,6-TAB,6),('bridge tab',q['id'],s))
   checks['bridge_tab_contacts']+=1
 for q in wheels(PS):
  p=plots[q['plot']]
  require(p['lo']<q['lo']<q['hi']<p['hi'] and q['x']-12>p['x']+8
          and q['x']+12<p['x']+104,('wheel frame',q['id']))
  checks['wheel_placements']+=1
 for s,x,w in drives():
  require(w==6 and x%PITCH==16,'drive width')
  for theta in range(0,181):
   a=point(1-s,x,2,0,theta);b=point(s,x,2,28,theta)
   require(abs(math.dist(a,b)-DRIVE)<1e-8,('drive length',theta))
   checks['drive_angle_samples']+=1
 for a in AA:
  require(a['lo']-max(h for x,h in a['poly'])/14>=-1e-8,('opposite leaf clearance',a['id']))
  checks['interleaf_envelopes']+=1
 # The symmetric leaf separation is b - h/14. Root tips meet at zero.
 require(not solid([(0,0),(4,0),(4,4),(0,4)],3,5,0,1),'negative contact test')
 require(abs(math.dist(point(0,0,2,28,90),point(1,0,2,0,90))-28)<1e-8,'reference drive')
 require(abs(math.dist(point(0,0,2,28,90),point(1,0,4,0,90))-28)>1e-4,'negative drive test')
 checks['negative_tests']=2
 pages={}
 for f in sorted([*OUT.glob('0*.pdf'),OUT/'10_Pilot.pdf',OUT/'Aurelia_Guide.pdf']):
  with fitz.open(f) as doc:
   require(len(doc)>0,('empty PDF',f.name));pages[f.name]=len(doc)
   for page in doc:
    require(page.rect.width>600 and page.rect.height>600,('page size',f.name))
    require(bool(page.get_contents()),('empty page',f.name,page.number))
    # Rasterize every page, including dense bay sheets.
    pix=page.get_pixmap(matrix=fitz.Matrix(.35,.35),alpha=False)
    require(pix.width>150 and len(pix.samples)>1000,'raster')
    for block in page.get_text('blocks',flags=fitz.TEXTFLAGS_TEXT):
     x0,y0,x1,y1=block[:4]
     require(x0>=-.5 and y0>=-.5 and x1<=page.rect.width+.5 and y1<=page.rect.height+.5,
             ('text bounds',f.name,page.number,block[:4]))
    checks['rasterized_pages']+=1
 with (OUT/'Bay_index.csv').open() as f:
  rows=list(csv.DictReader(f))
 require(len(rows)==checks['bays'],'bay index count')
 require(len({r['id'] for r in rows})==len(rows),'duplicate bay IDs')
 checks['unique_bay_ids']=len(rows)
 counts=dict(walls=2*len(AA),bay_pieces=3*checks['bays'],
  roofs=checks['roof_tab_contacts']//2,links=checks['link_tab_contacts']//2,
  end_panels=checks['end_panels'],drives=len(list(drives())),
  bridge_pieces=3*len(list(bridges(PS))),wheel_pieces=4*len(list(wheels(PS))))
 counts['total']=sum(counts.values())
 result=dict(status='passed',checks=dict(checks),parts=counts,pages=pages,
  limits=['Ideal zero-thickness geometry only.','No physical assembly, strength or closure test.',
          'End panels, bridges and fairgrounds are fitted by hand at full opening and removed before closing.',
          'The checks do not simulate glue, tape, friction or material thickness.'])
 (ROOT/'Checks.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':run()
