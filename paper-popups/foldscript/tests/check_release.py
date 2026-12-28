"""Read the finished vector PDFs independently of the SVG and rasterize every sheet."""
from pathlib import Path
import json,sys,subprocess,math
import fitz
root=Path(__file__).resolve().parents[1]
site=root/'site'
MM=72/25.4
def run(*args):
    return subprocess.check_output(args,cwd=root,text=True)
def layout(key):
    code="""
    const s=require('fs').readFileSync((process.argv[1].includes('/')?'':'examples/')+process.argv[1]+'.fold','utf8');
    const m=require('./src/compiler').compile(s,720);
    console.log(JSON.stringify({sheets:require('./src/print').layout(m),report:m.report}));
    """
    return json.loads(run('node','-e',code,key))
def lines(page,rgb,thickness):
    def match(p):
        return p['color'] and max(abs(c*255-v) for c,v in zip(p['color'],rgb))<.1 and abs(p['width']/MM-thickness)<.001
    return [(tuple(a),tuple(b)) for p in page.get_drawings() if match(p) for item in p['items'] if item[0]=='l' for a,b in [item[1:3]]]
def compare(sheet,typ,actual,w,h):
    n=0
    for placement in sheet:
        p=placement['p']
        dx=(w-253)/2+placement['x']-p['box']['x']
        dy=(h-178)/2+placement['y']+placement['h']-p['box']['h']-p['box']['y']
        for edge in p[typ]:
            a,b=[((edge[k][0]+dx)*MM,(edge[k][1]+dy)*MM) for k in ('a','b')]
            hit=next((e for e in actual if math.dist(a,e[0])<.015 and math.dist(b,e[1])<.015),None)
            assert hit is not None,(p['id'],typ,a,b)
            actual.remove(hit)
            n+=1
    assert not actual,actual
    return n
def main():
    total=cuts=folds=0
    checks=json.loads((root/'Checks.json').read_text())
    for stem in ['Harbor','Pilot','bloom','iris','tide','firebird','seed','waltz','chime']:
        original=stem in ['Harbor','Pilot']
        if original and '--motions' in sys.argv: continue
        data=layout(stem.lower() if original else 'mechanisms/library/'+stem)
        if original: assert all(v==checks[stem.lower()][k] for k,v in data['report'].items())
        for suffix,w,h in [('',279.4,215.9),('-A4',297,210)]:
            name=stem+suffix
            pdf=fitz.open(site/(name+'.pdf'))
            assert len(pdf)==len(data['sheets'])+(4 if original or stem=='bloom' else 3)
            for i,page in enumerate(pdf):
                assert abs(page.rect.width-w*MM)<.01 and abs(page.rect.height-h*MM)<.01
                assert any(abs(a[0]-b[0]+72)<.015 and abs(a[1]-b[1])<.01 for a,b in lines(page,(24,41,67),.45))
                if i<len(data['sheets']):
                    sheet=data['sheets'][i]
                    cuts+=compare(sheet,'cuts',lines(page,(191,38,73),.26),w,h)
                    folds+=compare(sheet,'folds',lines(page,(0,124,167),.35),w,h)
                for block in page.get_text('blocks'):
                    assert page.rect.contains(fitz.Rect(block[:4])),(name,i,block)
                pix=page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False)
                if len(sys.argv)>1 and not sys.argv[1].startswith('-'):
                    out=Path(sys.argv[1])
                    out.mkdir(exist_ok=True,parents=True)
                    pix.save(out/f'{name}-{i+1}.png')
                total+=1
    print(f'Checked {total} pages, {cuts} cut edges, {folds} folds and {total} physical scale bars.')
    for stem,n in [('Motions',1344),('Harbor',384)]:
        if stem=='Harbor' and '--motions' in sys.argv: continue
        movie=str(site/(stem+'.mp4'))
        stream=json.loads(run('ffprobe','-v','error','-show_streams','-of','json',movie))['streams']
        assert len(stream)==1
        a=stream[0]
        assert a['width']==1280 and a['height']==720 and int(a['nb_frames'])==n and float(a['duration'])==n/24
        run('ffmpeg','-v','error','-xerror','-i',movie,'-f','null','-')
        print(f'Decoded all {n} frames of {stem}.')
if __name__=='__main__':main()
