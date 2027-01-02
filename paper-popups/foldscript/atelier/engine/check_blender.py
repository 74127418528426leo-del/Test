"""Run inside Blender with Card.blend open."""
from pathlib import Path
import bpy,json,numpy as np
p=Path(__file__).resolve().parent
sc=bpy.context.scene
assert sc['master']==json.loads((p/'garden.json').read_text())['key']
a=[o for o in bpy.data.objects if o.get('pattern') and ' 'not in o['pattern']]
design=json.loads((p/'garden.json').read_text())
live={o['id'] for o in design['parts']+design['roofs']+design['banks']['parts']}
assert len(a)==len(live)+len(design['roofs']) and {o['pattern']for o in a}==live
facts=json.loads((p/'check.json').read_text())
assert sum(bool(f.packed_file) for f in bpy.data.images)==6
for f in (1,120,241):
 sc.frame_set(f)
 X=np.vstack([[o.matrix_world@v.co for v in o.data.vertices] for o in a])*1000
 assert np.isfinite(X).all()
 print(f,'bounds mm',X.min(0),X.max(0))
 if f==120:assert abs(X[:,2].max()-facts['height_mm'])<.001 and X[:,0].min()<-135 and X[:,0].max()>135
 else:assert abs(X[:,2]).max()<.0001 and X[:,0].max()<.0001 and X[:,0].min()>-193 and abs(X[:,1]).max()<102
print('Blender verification passed')
