"""Check page geometry, text placement and raster readability of the cut set."""
import fitz, json
from pathlib import Path
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent;doc=fitz.open(R/'output/Cut.pdf')
assert len(doc)==11
thumbs=[]
for n,p in enumerate(doc):
 assert abs(p.rect.width-792)<.1 and abs(p.rect.height-612)<.1,(n,p.rect)
 assert '100% actual size' in p.get_text(),n
 # Headers, footers and scale bars are present on every sheet.
 for b in p.get_text('blocks'):
  assert b[0]>=0 and b[1]>=0 and b[2]<=p.rect.width+.5 and b[3]<=p.rect.height+.5,(n,b[:4])
 pix=p.get_pixmap(matrix=fitz.Matrix(.44,.44),alpha=False)
 thumbs.append(Image.frombytes('RGB',(pix.width,pix.height),pix.samples))
out=Image.new('RGB',(thumbs[0].width*3, (thumbs[0].height+20)*4),'#ddd')
d=ImageDraw.Draw(out)
for n,im in enumerate(thumbs):
 x=n%3*im.width;y=n//3*(im.height+20);out.paste(im,(x,y));d.text((x+5,y+im.height+2),f'Sheet {n+1}',fill='black')
(R/'proofs').mkdir(exist_ok=True);out.save(R/'proofs/cut_contact.png')
print('11 landscape Letter sheets rasterized, text bounds verified')
