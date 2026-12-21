"""Rebuild the issued PDFs in a temporary workspace and compare their rendered pages."""
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil,subprocess,sys,json
import fitz
root=Path(__file__).resolve().parents[1]
with TemporaryDirectory(prefix='aurora-rebuild-') as tmp:
    dest=Path(tmp)
    shutil.copytree(root/'fonts',dest/'fonts')
    (dest/'rosewater').mkdir()
    shutil.copy2(root/'rosewater/garden.py',dest/'rosewater/garden.py')
    folder=dest/'alpenglow';folder.mkdir()
    for file in ('alpenglow.py','guide.py'):
        shutil.copy2(root/'alpenglow'/file,folder/file)
    shutil.copytree(root/'alpenglow/book',folder/'book')
    for file in ('alpenglow.py','guide.py'):
        subprocess.run([sys.executable,file],cwd=folder,check=True)
    if json.loads((folder/'model.json').read_text())!=json.loads((root/'alpenglow/model.json').read_text()):
        raise SystemExit('Model data changed.')
    count=0
    for name in ('Aurora_Cut_Sheets.pdf','Aurora_Guide.pdf'):
        with fitz.open(root/'alpenglow'/name) as old,fitz.open(folder/name) as new:
            if len(old)!=len(new):raise SystemExit(f'Page count differs in {name}')
            for i,(a,b) in enumerate(zip(old,new),1):
                x=a.get_pixmap();y=b.get_pixmap()
                if (x.width,x.height,x.samples)!=(y.width,y.height,y.samples):
                    raise SystemExit(f'Pixels differ in {name} page {i}')
                count+=1
    print(f'PASS. {count} PDF pages match at 72 dpi. Model data matches.')
