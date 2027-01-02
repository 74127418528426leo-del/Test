"""Full integration test against the original 237-piece River archive.

Pin PyMuPDF and geometry dependencies using requirements.txt first. A different
renderer may change pixels. Inspect diffs instead of replacing expectations.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
import fitz

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from atelier import digest, verify, read

GEOMETRY="2691efa80dd6193fe813e72ced883330dcf591bf160f80527c5f90846157ba71"
PAGES="a7ff731d0c3c52e58470d20c73938720182fe5bbb1d38a3b26ce7786861b4632"
FILES={
    "panels.bin":"490a0eb27b108332db403c7032e09a54bf5d3a22e7f9339efa6d808a5e4f4eb4",
    "art/Forms.jpg":"1a7e6289d744bc765e62adade32841796f06b2fcd8f94592218adcf1d7c3bef7",
    "art/Flora.jpg":"2b4d7986612b9d19dbc85da5afd5fc15b60175de77783bd265a4e5a26de3457a",
    "art/Spire.jpg":"31d756209b44bba09827465ee78db1d317f9361cfa4fedf62cc19cd237409f7c",
    "art/Jacket.jpg":"fb6903c1b7c7eeaed383e83d3d6607e2526c44660de5f410d09875c1e331f46d",
    "art/Colophon.jpg":"ea6251558990e9ea406be3025b44188f7ea71389d910b400ce64a2ef5eaf645c",
    "art/Spread.jpg":"68e5da3b868eb6468f391cd59bef083c6a65a34aa6d32bd95cea8cc1fcb4c1ae"
}


def check_reference(root):
    report=verify(root)
    assert report["pieces"]==237 and report["sheets"]==11
    assert read(root/'garden.json')['geometry_key']==GEOMETRY
    for fn,expected in FILES.items():
        assert digest(root/fn)==expected,fn
    h=hashlib.sha256()
    with fitz.open(root/'Patterns.pdf') as doc:
        assert len(doc)==22
        for page in doc:
            h.update(page.get_pixmap().samples)
    assert h.hexdigest()==PAGES, h.hexdigest()
    assert read(root/'audit.json')['net_checks']==4740
    assert read(root/'check.json')['closed_max_sampled_layers']==49


def rehearsal():
    if not __debug__: raise RuntimeError("Enable assertions")
    with tempfile.TemporaryDirectory(prefix='atelier-replay-') as folder:
        tmp=Path(folder)
        out=tmp/'new book'
        cmd=[sys.executable,str(BASE/'atelier.py'),'build','--mode','kit','--brief',
             str(BASE/'examples'/'river.json'),'--out',str(out)]
        fresh=json.loads(subprocess.check_output(cmd))
        check_reference(out)
        cache=json.loads(subprocess.check_output(cmd+['--reuse']))
        assert cache['reused'] and cache['model']==fresh['model']
        extracted=tmp/'unpacked'
        with zipfile.ZipFile(out/'Kit.zip') as z:
            z.extractall(extracted)
        check_reference(extracted)
        print("Original geometry, six images, vertices and 22 print pages matched.")
        print("Seconds in this run",dict(new=fresh['seconds'],local_recheck=cache['seconds']))
        for name in ('Patterns.pdf','Card.html','panels.bin','cutter/S02.svg','design.json',
                     'engine/pose.py','Guide.pdf','Trial.pdf','art/Flora.jpg'):
            file=extracted/name
            old=file.read_bytes()
            file.write_bytes(old+b"drift")
            try:
                verify(extracted)
            except ValueError as err:
                assert 'Changed file' in str(err),err
            else:
                raise AssertionError("Changed file accepted: "+name)
            finally:
                file.write_bytes(old)
        print("Nine independently changed artifacts rejected.")
        draft=read(BASE/'examples'/'river.json')
        draft['gap_mm']=1
        path=tmp/'wrong.json'
        path.write_text(json.dumps(draft))
        broken=tmp/'impossible'
        run=subprocess.run(cmd[:-3]+[str(path),'--out',str(broken)],capture_output=True)
        assert run.returncode!=0 and 'STACK' in read(broken/'failure.json')['detail']
        assert not (broken/'Kit.zip').exists() and not (broken/'manifest.json').exists()
        print("Insufficient stack budget blocked before kit publication.")


if __name__=='__main__':
    rehearsal()
