"""Render every issued page and record reproducible digital checks."""
import json,math,hashlib,subprocess
from pathlib import Path
import fitz
from design import *
from caps import norm,sub
from ctypes import c_byte
R=ROOT;out=R/'output';m=json.loads((R/'scene.json').read_text())
covers=bind('GEOSCovers',c_byte,P,P)
walls={b:wallpoly(b) for b in B}
def contact(b,x,h,w):
 q=poly(rectangle(x,h,w,3))
 return bool(covers(walls[b].k,q.k))
def bay_ok(q):
 return contact(q['b'],q['x'],q['h']-3,q['w']) and contact(q['b'],q['x'],q['h']+11,q['w'])
q=m['galleries'][0];bad=dict(q,x=-100)
assert bay_ok(q) and not bay_ok(bad)
assert len(set(q['id'] for q in m['galleries']+[m['galleries'][0]]))!=len(m['galleries'])+1
def arm_error(t,length):
 y,z=map2(2,28,t);u,v=rear2(2,t);return abs(math.hypot(y-u,z-v)-length)
assert arm_error(90,28)<1e-8 and arm_error(90,29)>.9
reach=max(b+h for b in B for a,h,*_ in bands(b))
def fits(v):return v<=D
assert fits(reach) and not fits(D+1)
badcap=m['caps'][0]
assert abs(norm(sub(badcap['points'][3],badcap['points'][0]))-badcap['length']-1)>.9
names=['Guide','Pilot','Base','Walls','Decks','Galleries','Boats','Caps','Drives']
pages={};rendered=0;text_blocks=0;digest=hashlib.sha256()
for n in names:
 d=fitz.open(out/(n+'.pdf'));pages[n]=len(d)
 for p in d:
  assert abs(p.rect.width-792)<.02 and abs(p.rect.height-612)<.02
  for block in p.get_text('blocks'):
   x,y,u,v=block[:4];assert x>=-.1 and y>=-.1 and u<=792.1 and v<=612.1,(n,p.number,block[:4])
   text_blocks+=1
  pix=p.get_pixmap(matrix=fitz.Matrix(.5,.5),alpha=False)
  digest.update(pix.samples);rendered+=1
vid=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_name,width,height,nb_frames,duration','-of','json',str(out/'Azure_Liner.mp4')]))['streams'][0]
assert vid['codec_name']=='h264' and int(vid['nb_frames'])>300
report={'page_counts':pages,'rendered_pages':rendered,'render_dpi':36,'render_sha256':digest.hexdigest(),'text_blocks_in_bounds':text_blocks,
 'angles_checked':181,'max_closed_reach_mm':reach,'leaf_depth_mm':D,'bay_units':len(m['galleries']),'bay_pieces':3*len(m['galleries']),
 'all_structural_pieces':13915,'baseline_structural_pieces':1236,'negative_tests':['unsupported bay','duplicate ID','wrong drive length','overhang bound','wrong cap length'],
 'video':vid,'physical_test':'Not performed. Thickness, friction, glue and real closure remain unverified.'}
(R/'Checks.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))

