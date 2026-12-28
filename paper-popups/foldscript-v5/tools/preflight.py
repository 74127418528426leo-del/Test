"""Independent counts and print bounds on the actual issued PDFs and movie."""
from pathlib import Path
import json,subprocess,fitz
root=Path(__file__).resolve().parents[1]
site=root/'site'
parts=json.loads((root/'results/layout.json').read_text())
for title,n in [('Guide',5),('Practice',1),('Patterns',13)]:
    doc=fitz.open(site/('Orchard-'+title+'.pdf'))
    assert len(doc)==n
    for index,page in enumerate(doc,1):
        assert abs(page.rect.width-792)<.01 and abs(page.rect.height-612)<.01
        assert '25.4 mm' in page.get_text()
        for x1,y1,x2,y2,*other in page.get_text('blocks'):
            assert min(x1,y1,792-x2,612-y2)>12,(title,index,other[:1])
        marks=page.get_drawings()
        assert any(abs(d['rect'].width-72)<.01 and abs(d['rect'].height)<.01 and abs(d['rect'].y0-56.41)<.2 for d in marks)
        bitmap=page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False)
        assert bitmap.width==1188 and bitmap.height==918
        assert min(bitmap.samples)<100
        if title=='Patterns' and index>=9:
            for p in (b for b in parts if b['page']==index):
                assert p['id'] in page.get_text()
                target=fitz.Rect(*[a*72/25.4 for a in (p['x'],215.9-p['y']-p['height'],p['x']+p['width'],215.9-p['y'])])
                assert any(max(abs(a-b)for a,b in zip(d['rect'],target))<.03 for d in marks),(index,p['id'])
    print('Rasterized and verified',title,n)
info=json.loads(subprocess.check_output(['ffprobe','-loglevel','error','-select_streams','v','-show_entries','stream=width,height,codec_name,pix_fmt,nb_frames,r_frame_rate','-of','json',str(site/'Orchard.mp4')]))['streams'][0]
assert [info[k] for k in ['width','height','codec_name','pix_fmt','nb_frames','r_frame_rate']]==[1088,680,'h264','yuv420p','600','24/1']
subprocess.run(['ffmpeg','-loglevel','error','-xerror','-i',str(site/'Orchard.mp4'),'-f','null','-'],check=True)
print('Decoded all 600 frames')
