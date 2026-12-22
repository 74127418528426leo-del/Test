"""Clean-room regeneration in a temporary subtree. Never writes into a released kit."""
import sys,subprocess,shutil,json,fitz
from pathlib import Path
from tempfile import TemporaryDirectory
root=Path(__file__).resolve().parent
sets=('heart','clipper','summit')
with TemporaryDirectory(prefix='folding-studies-') as td:
    t=Path(td);w=t/root.name;w.mkdir()
    shutil.copytree(root.parent/'fonts',t/'fonts')
    for f in ['rosewater/garden.py','tools/check_cards.py']:
        (t/f).parent.mkdir(exist_ok=True)
        shutil.copy2(root.parent/f,t/f)
    for f in ['heart','clipper','summit','workshop','contour','guide','verify']:
        shutil.copy2(root/(f+'.py'),w)
    shutil.copytree(root/'art',w/'art')
    for part in sets:
        (w/part).mkdir()
        for fp in (root/part).glob('*.jpg'):shutil.copy2(fp,w/part)
    for stage in [*sets,'guide','verify']:
        subprocess.run([sys.executable,stage+'.py'],cwd=w,check=True)
    count=0
    for part in sets:
        f=Path(part)/'model.json'
        if json.loads((root/f).read_text())!=json.loads((w/f).read_text()):raise RuntimeError('Model mismatch '+part)
        for fn in ['Cut.pdf','Guide.pdf']:
            f=Path(part)/fn
            with fitz.open(root/f) as left,fitz.open(w/f) as right:
                if len(left)!=len(right):raise RuntimeError('Length mismatch '+part)
                for page,(p,q) in enumerate(zip(left,right),1):
                    a=p.get_pixmap();b=q.get_pixmap()
                    if (a.width,a.height,a.samples)!=(b.width,b.height,b.samples):
                        raise RuntimeError(f'Changed page {page} in {f}')
                    count+=1
    print('PASS',count,'matching pages at 72 dpi, three matching models.')
