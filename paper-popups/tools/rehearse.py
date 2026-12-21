"""Reconstruct both kits away from the release. No Blender, network or credentials needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil,subprocess,sys,json
import fitz
from check_cards import ROOT,CARDS,need,check
from check_tables import check_tables
def run(folder,name):
    r=subprocess.run([sys.executable,name],cwd=folder,check=False,text=True,capture_output=True)
    if r.stderr:print(r.stderr)
    if r.stdout:print(r.stdout.strip())
    r.check_returncode()
    need(not any(k in r.stdout for k in ('LOW ','TIP ')),f'{name} layout warning')

def compare(a,b):
    with fitz.open(a) as old, fitz.open(b) as new:
        need(len(old)==len(new),'page count '+a.name)
        for i,(p,q) in enumerate(zip(old,new),1):
            p1=p.get_pixmap(alpha=False)
            p2=q.get_pixmap(alpha=False)
            need((p1.width,p1.height)==(p2.width,p2.height) and p1.samples==p2.samples,
                 f'visual mismatch {a.name}, page {i}')
        return len(old)

def main():
    check_tables()
    with TemporaryDirectory(prefix='card-build-') as tmp:
        target=Path(tmp)
        shutil.copytree(ROOT/'fonts',target/'fonts')
        total=0
        for name,(prefix,n,m) in CARDS.items():
            release=ROOT/name
            fresh=target/name
            fresh.mkdir()
            for script in release.glob('*.py'):shutil.copy2(script,fresh/script.name)
            shutil.copytree(release/'book',fresh/'book')
            # Rosewater goes first because the car borrows the drawing primitives.
            drawing,guide=('garden.py','book.py') if name=='rosewater' else ('riviera.py','guide.py')
            print('Generating',name,flush=True)
            run(fresh,drawing)
            run(fresh,guide)
            model=lambda base:json.loads((base/'model.json').read_text())
            need(model(release)==model(fresh),'model data changed for '+name)
            check(fresh)
            for suffix in ('Cut_Sheets','Guide'):
                pdf=f'{prefix}_{suffix}.pdf'
                total+=compare(release/pdf,fresh/pdf)
            print('Matched all reference pages for',name,flush=True)
        print(f'PASS. {total} pages compared pixel for pixel at 72 dpi. Both model files match.')
if __name__=='__main__':main()
