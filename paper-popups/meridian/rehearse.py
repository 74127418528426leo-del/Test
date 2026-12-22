"""Rebuild individual sheets in a clean directory and compare rendered pixels."""
import os,shutil,subprocess,sys,hashlib,tempfile,json,csv
from pathlib import Path
import fitz
root=Path(__file__).resolve().parent
sheets=['Guide','Pilot','Base','Quays','Bridges','Towers','Observatory','Links','Supports']
def digest(pg):
    return hashlib.sha256(pg.get_pixmap(matrix=fitz.Matrix(1.25,1.25),alpha=False).samples).digest()
def run():
    with tempfile.TemporaryDirectory() as directory:
        parent=Path(directory)/'paper-popups'
        work=parent/'meridian';work.mkdir(parents=True)
        for name in ('field-studies','rosewater','fonts','riviera','alpenglow'):
            (parent/name).symlink_to(root.parent/name,target_is_directory=True)
        for nm in ['art.py','city.py','guide.py','printkit.py','verify.py','Preview.jpg','viewer.py','viewer.html.in']:
            shutil.copy(root/nm,work/nm)
        shutil.copytree(root/'proofs',work/'proofs')
        for src in ['art.py','printkit.py','verify.py','guide.py','viewer.py']:
            subprocess.run([sys.executable,src],cwd=work,check=True,stdout=subprocess.DEVNULL)
        for f in ['model.json','layout.json','Parts.csv','Meridian.html']:
            assert (root/f).read_bytes()==(work/f).read_bytes(),f
        records=list(csv.DictReader((work/'Parts.csv').open()))
        assert len({p['id'] for p in records})==len(records)==1133
        single=fitz.open(work/'out/Meridian.pdf')
        issued=fitz.open(root/'out/Meridian.pdf') if (root/'out/Meridian.pdf').exists() else single
        total=0
        for f in sheets:
            with fitz.open(root/(f+'.pdf')) as d,fitz.open(work/(f+'.pdf')) as e:
                assert len(d)==len(e)
                for j,pg in enumerate(d):
                    assert digest(pg)==digest(e[j])==digest(single[total])==digest(issued[total]),(f,j+1)
                    total+=1
                print(f,len(d),flush=True)
        assert total==len(single)==len(issued)==107
        print('Matched',total,'pages. Model, layout, manifest and viewer matched.')
if __name__=='__main__':run()
