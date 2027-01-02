"""Compare encoded frames with the render, and proof every PDF page before packaging."""
import json
import math
import subprocess
from pathlib import Path

import fitz
import numpy as np
from PIL import Image, ImageDraw, ImageFont

p = Path(__file__).resolve().parent


def film_check():
    file = str(p / 'Card.mp4')
    probe = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-of', 'json', '-show_streams', file]))
    streams = probe['streams']
    assert len(streams) == 1 and streams[0]['codec_name'] == 'h264'
    stream = streams[0]
    assert (stream['width'], stream['height'], stream['avg_frame_rate']) == (1280,800,'24/1')
    expected = (0,72,146,292,460,528,600,671,744)
    scores = {}
    # Convert the entire decoded picture to RGB first. Use exactly the same BOX
    # reduction as the source frames. Downsampling YUV first biases fine gold edges.
    with subprocess.Popen(['ffmpeg','-nostdin','-loglevel','error','-xerror','-i',file,
                           '-pix_fmt','rgb24',
                           '-f','rawvideo','-'],stdout=subprocess.PIPE) as decoder:
        for i in range(745):
            raw = decoder.stdout.read(1280*800*3)
            assert len(raw)==1280*800*3, f"Truncated film at frame {i}"
            if i in expected:
                a = np.asarray(Image.open(p/'tmp'/f'frame{i:03d}.png'),dtype=float)
                im = Image.frombytes('RGB',(1280,800),raw)
                b = np.asarray(im.resize((320,200),Image.Resampling.BOX))
                err = abs(a-b).mean()
                scores[i]=round(float(err),4)
        assert not decoder.stdout.read(1) and decoder.wait()==0
    assert max(scores.values())<5, scores
    return dict(decoded=745,mean_channel_error_by_frame=scores)


def montage(images, width, height, cols, path):
    pad=12
    page=Image.new('RGB',(cols*(width+pad)+pad,math.ceil(len(images)/cols)*(height+40)+pad),'#102838')
    draw=ImageDraw.Draw(page)
    font=ImageFont.truetype(str(p/'fonts/jost/Jost_400Regular.ttf'),16)
    for i,(label,im) in enumerate(images):
        im.thumbnail((width,height),Image.Resampling.LANCZOS)
        x=pad+i%cols*(width+pad)
        y=pad+i//cols*(height+40)
        page.paste(im,(x+(width-im.width)//2,y))
        draw.text((x+1,y+height+3),label,fill='#fbe4ad',font=font)
    page.save(p/path,quality=94)


def proof():
    proof_pages={}
    for name in ['Patterns','Trial','Guide']:
        with fitz.open(p/(name+'.pdf'))as doc:
            pages=[]
            for page in doc:
                pix=page.get_pixmap(matrix=fitz.Matrix(1,1),alpha=False)
                im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
                assert min(im.convert('L').getextrema())<130, (name,page.number,'blank')
                pages.append((f"{name}  /  {page.number+1:02d}",im))
            proof_pages[name]=len(pages)
            cols=2 if name=='Trial' else 4
            w=612 if cols==2 else 340
            montage(pages,w,round(w*792/612),cols,'Proof-'+name+'.jpg')
    views=[('hero','Open'),('half','Opening'),('flat','Closed cover'),('side','Edge'),
           ('roof','Plan'),('back','Reverse'),('underside','Under the book'),('closing','22 degrees'),
           ('birds','Foreground'),('wing','Wing hinge'),('spires','Roof seam'),('ray','Center')]
    montage([(s,Image.open(p/'tmp'/(k+'.jpg')))for k,s in views],510,319,3,'Views.jpg')
    return proof_pages


if __name__=='__main__':
    result={'pages_rendered':proof(),'film':film_check() if (p/'Card.mp4').is_file() else None}
    (p/'review.json').write_text(json.dumps(result,indent=2))
    print(result)
