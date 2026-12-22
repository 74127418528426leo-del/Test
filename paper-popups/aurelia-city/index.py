"""Human-readable locating table for all non-bay cut parts."""
from design import *
from fair import wheels
import csv
ps=make();aa=assemblies(ps);rows=[]
def add(id,kind,side,x,lo,hi,h,notes):
 rows.append([id,kind,side+1,round(x,4),round(lo,4),round(hi,4),round(h,4),notes])
for a in aa:
 for f,b in enumerate((a['lo'],a['hi'])):
  add(a['id']+'ab'[f],'wall',a['side'],a['x'],b,b,0,'matching wall pair '+a['id'])
n=0
for a in aa:
 for h,l,r,kind,direction in roof_specs(a):
  n+=1;add(f'Q{n:04}','roof',a['side'],a['x']+l,a['lo'],a['hi'],h,f"{a['id']} width {r-l:g}; tabs {direction}")
n=0
for a in aa:
 for x,l,r in cap_specs(a):
  n+=1;add(f'E{n:04}','end panel',a['side'],a['x']+x,a['lo'],a['hi'],l,f"{a['id']} top {r:g}; fit at 180")
for n,(s,c,lo,hi) in enumerate(street_links(ps),1):
 add(f'L{n:04}','link',s,c*PITCH+14.5,lo,hi,6,'width 4.5; tabs down')
for n,(s,x,w) in enumerate(drives(),1):
 add(f'Z{n:02}','drive',s,x,2,2,28,f'root P{s+1}-{int(x//PITCH)+1:02}; foot on leaf {2-s}; width {w}')
for q in bridges(ps):
 for k in 'DLR':
  add(q['id']+'-'+k,'bridge',0,q['x'],-q['rear'],q['front'],q['z'],'global y at 180; fit by hand')
for q in wheels(ps):
 for k in ('wheel','A','B','axle'):
  add(q['id']+'-'+k,'fairground',q['side'],q['x'],q['lo'],q['hi'],31,q['plot']+'; fit by hand')
with (ROOT/'output/Assembly_index.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['part','type','leaf_1_or_2','global_x_mm','b_start_mm','b_end_mm','height_mm','placement']);w.writerows(rows)
print(len(rows),'indexed parts')
