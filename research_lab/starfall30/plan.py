import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from beats import BEATS

work=Path('work')
command=sys.argv[1]
if command=='init':
 shot,stage=map(int,sys.argv[2:])
 subprocess.run([sys.executable,'research_lab/starfall60/build.py','prepare',str(shot)],check=True)
 shutil.copyfile(work/'sample.dgl',work/'template.dgl')
 if stage:
  shutil.copyfile('incoming/checkpoint.png',work/'reference.png')
elif command=='plan':
 shot,stage,sub=map(int,sys.argv[2:])
 beat=stage*2+sub
 m=json.loads((work/'meta.json').read_text())
 camera=[
  'slow dolly forward','gentle lateral tracking','slow pan','subtle push in',
  'smooth camera arc','gentle tracking shot','slow tilt','subtle lateral drift',
  'gradual pullback','wide cinematic reveal'
 ][beat]
 prompt=('Hand-drawn cinematic fantasy anime, crisp cel shading and painted backgrounds. '
         'Preserve the reference character identities, clothing, architecture and palette. '
         'Animate naturally: '+BEATS[shot][beat]+'. Camera: '+camera+'. '
         'Continuous action, coherent anatomy, stable faces, consistent perspective, detailed moving environment.')
 dgl=(work/'template.dgl').read_text()
 line=f'    context = encode_prompt(text, {json.dumps(prompt,ensure_ascii=False)}, width = {m["W"]}, height = {m["H"]})'
 dgl=re.sub(r'^    context = encode_prompt\(.*$',lambda _:line,dgl,flags=re.M)
 dgl=re.sub(r'seed = \d+',f'seed = {417+shot*10+beat}',dgl)
 (work/'sample.dgl').write_text(dgl)
elif command=='advance':
 shutil.copyfile(work/'checkpoint.png',work/'reference.png')
else:
 raise ValueError(command)
