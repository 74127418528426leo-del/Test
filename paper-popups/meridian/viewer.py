"""Bake the same vector faces at two px/mm for a self-contained WebGL inspection file."""
from printkit import *
import base64
ix=json.loads(Path('plates/map.json').read_text())
short={k:{kk:q[kk] for kk in ['x','w','h','b','feet','kind','row']} for k,q in P.items()}
plan=json.loads(Path('layout.json').read_text())
sheets={k:letter(nm)+'-'+str(t[0]).zfill(2) for nm,pl in plan.items() for k,t in pl.items()}
imgs=['data:image/png;base64,'+base64.b64encode(p.get_pixmap(matrix=fitz.Matrix(2/M,2/M),alpha=True).tobytes('png')).decode() for p in fitz.open('tmp/atlas.pdf')]
assert len(imgs)==4
out=Path('viewer.html.in').read_text().replace('/*ARCHIVE*/',json.dumps([ix,short,L,K,sheets,imgs],separators=(',',':')))
Path('Meridian.html').write_text(out)

