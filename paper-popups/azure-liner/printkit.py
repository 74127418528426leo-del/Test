"""Generate full-scale tiled cutting sheets from scene.json. Units are millimetres."""
import json,math,io,functools
from pathlib import Path
from PIL import Image,ImageOps
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from design import L,D,H,B,ROOT,TAB,SPAN
M=json.loads((ROOT/'scene.json').read_text())
OUT=ROOT/'output';OUT.mkdir(exist_ok=True)
FONTS=ROOT/'fonts'
for name,path in [('Sans','dm-sans/DMSans_400Regular.ttf'),('Bold','dm-sans/DMSans_700Bold.ttf'),('Mono','dm-mono/DMMono_400Regular.ttf'),('Display','fraunces/Fraunces_400Regular.ttf')]:
    pdfmetrics.registerFont(TTFont(name,str(FONTS/path)))
PW,PH=279.4,215.9
INK='#203746'; TEAL='#327c87'; GOLD='#b68745'; PALE='#f1ede2'; RED='#b34c40'
def color(c):return tuple(v/255 for v in bytes.fromhex(c.strip('#')))
class Sheet:
 def __init__(self,name):
    self.name=name;self.c=canvas.Canvas(str(OUT/(name+'.pdf')),pagesize=(PW*mm,PH*mm),pageCompression=1)
    self.c.setTitle('Azure Meridian | '+name);self.n=0
 def line(self,x,y,u,v,col=INK,w=.18,dash=None):
    c=self.c;c.setStrokeColorRGB(*color(col));c.setLineWidth(w*mm);c.setDash([a*mm for a in dash] if dash else [])
    c.line(x*mm,y*mm,u*mm,v*mm);c.setDash([])
 def rect(self,x,y,w,h,fill=None,stroke=None,lw=.18):
    c=self.c
    if fill:c.setFillColorRGB(*color(fill))
    if stroke:c.setStrokeColorRGB(*color(stroke));c.setLineWidth(lw*mm)
    c.rect(x*mm,y*mm,w*mm,h*mm,stroke=int(bool(stroke)),fill=int(bool(fill)))
 def txt(self,x,y,t,size=2.5,font='Sans',col=INK):
    c=self.c;c.setFillColorRGB(*color(col));c.setFont(font,size*mm);c.drawString(x*mm,y*mm,str(t))
 def path(self,p,fill=None,stroke=INK,lw=.18):
    c=self.c;q=c.beginPath();q.moveTo(p[0][0]*mm,p[0][1]*mm)
    for x,y in p[1:]:q.lineTo(x*mm,y*mm)
    q.close()
    if fill:c.setFillColorRGB(*color(fill))
    if stroke:c.setStrokeColorRGB(*color(stroke));c.setLineWidth(lw*mm)
    c.drawPath(q,stroke=int(bool(stroke)),fill=int(bool(fill)))
 def img(self,im,x,y,w,h):
    self.c.drawImage(ImageReader(im),x*mm,y*mm,w*mm,h*mm,mask='auto')
 def clipped(self,pts,im,x,y,w,h,outline=True):
    c=self.c;c.saveState();q=c.beginPath();q.moveTo(pts[0][0]*mm,pts[0][1]*mm)
    for u,v in pts[1:]:q.lineTo(u*mm,v*mm)
    q.close();c.clipPath(q,stroke=0,fill=0);self.img(im,x,y,w,h);c.restoreState()
    if outline:self.path(pts)
 def page(self,label):
    self.n+=1
    self.txt(10,205,'AZURE MERIDIAN',4.1,'Display');self.txt(67,205,label,3,'Bold',TEAL)
    self.line(10,201,269,201,TEAL,.3)
    self.line(10,15,269,15,TEAL,.25)
    self.txt(10,9,'PRINT 100% / ACTUAL SIZE   |   solid = cut   /   dashed = fold',2.2,'Mono')
    self.line(224,9,249.4,9,INK,.35);self.line(224,8,224,10);self.line(249.4,8,249.4,10)
    self.txt(250.5,8,'25.4 mm',1.8,'Mono');self.txt(263,9,str(self.n),2.3,'Mono')
 def next(self):self.c.showPage()
 def close(self):self.c.save()
@functools.lru_cache(None)
def art(name):return Image.open(ROOT/'art'/(name+'.png')).convert('RGB')
def crop(name,x0,y0,x1,y1,fullw,fullh):
 im=art(name);sx=im.width/fullw;sy=im.height/fullh
 return im.crop((round(x0*sx),round((fullh-y1)*sy),round(x1*sx),round((fullh-y0)*sy)))
def pack(items,box):
 # Each item carries its own width and height. No scaling or rotation.
 pages=[];cur=[];x=0;y=0;rh=0
 for item in sorted(items,key=lambda a:-box(a)[1]):
    w,h=box(item)
    if w>257 or h>177:raise ValueError(('oversize',item.get('id'),w,h))
    if x+w>257+1e-6:x=0;y+=rh+2;rh=0
    if y+h>177+1e-6:
        pages.append(cur);cur=[];x=0;y=0;rh=0
    cur.append((item,11+x,197-y));x+=w+2;rh=max(rh,h)
 if cur:pages.append(cur)
 return pages
def bbox(p):return min(x for x,y in p),min(y for x,y in p),max(x for x,y in p),max(y for x,y in p)
def base():
 s=Sheet('Base')
 for leaf in ['water','rear']:
  for iy in range(4):
   for ix in range(8):
    x=ix*225;y=iy*132.5;w=225;h=132.5
    s.page('Base / '+('front' if leaf=='water' else 'rear')+f' / {ix+1},{iy+1}')
    im=crop(leaf,x,y,x+w,y+h,L,D)
    if leaf=='water':im=ImageOps.flip(im)
    px,py=27,39;s.img(im,px,py,w,h);s.rect(px,py,w,h,stroke=INK)
    s.txt(px,181,f'{leaf.upper()}  X {ix+1}/8  B {iy+1}/4   |   origin {x:g}, {y:g} mm',2.8,'Mono')
    def point(xx,yy):return (px+xx-x,py+(y+h-yy if leaf=='water' else yy-y))
    def mark(xx,yy,ww,hh):
        a,b=point(xx,yy);u,v=point(xx+ww,yy+hh)
        s.rect(min(a,u),min(b,v),abs(u-a),abs(v-b),stroke=GOLD,lw=.3)
    if leaf=='water':
      for q in M['walls']:
       for l,r in q['foot']:
        b=q['b']
        if min(r,x+w)>max(l,x) and min(b+3,y+h)>max(b,y):
          ll,rr=max(l,x),min(r,x+w);bb,tt=max(b,y),min(b+3,y+h);mark(ll,bb,rr-ll,tt-bb)
    else:
      for q in M['drives']:
       l,r=max(x,q['x']),min(x+w,q['x']+q['w'])
       if r>l and y<=2 and 5<=y+h:mark(l,2,r-l,3)
    s.next()
 s.close()
def walls():
 s=Sheet('Walls');items=M['walls']
 def box(q):
    a,b,c,d=bbox(q['poly']);return max(c-a,29),d-b+(3 if q['foot'] else 0)+5
 for page in pack(items,box):
  s.page('Wall tiles / join on blank backs')
  for q,xx,yy in page:
    p=q['poly'];a,b,c,d=bbox(p);w=c-a;h=d-b;foot=3 if q['foot'] else 0
    yy-=5+h+foot
    mir=q['b']<102
    def pt(x,y):return xx+(c-x if mir else x-a),yy+foot+y-b
    im=crop('wall'+str(q['b']),a,b,c,d,L,H)
    if mir:im=ImageOps.mirror(im)
    s.clipped([pt(x,y) for x,y in p],im,xx,yy+foot,w,h,False)
    for a1,a2 in zip(p,p[1:]+p[:1]):
      if q['foot'] and abs(a1[1])<.001 and abs(a2[1])<.001:
        left,right=sorted([a1[0],a2[0]]);intervals=[(left,right)]
        for l,r in q['foot']:
          intervals=[seg for u,v in intervals for seg in [(u,min(v,l)),(max(u,r),v)] if seg[1]-seg[0]>.001]
        for u,v in intervals:s.line(*pt(u,0),*pt(v,0))
      else:s.line(*pt(*a1),*pt(*a2))
    for l,r in q['foot']:
      u,v=pt(l,0);z,_=pt(r,0);left=min(u,z)
      ww=abs(z-u);s.rect(left,yy,ww,3,PALE)
      s.line(left,yy,left+ww,yy);s.line(left,yy,left,yy+3);s.line(left+ww,yy,left+ww,yy+3)
      s.line(left,yy+3,left+ww,yy+3,TEAL,.24,[1,.7])
    s.txt(xx,yy+foot+h+1.1,q['id']+'  B'+str(q['b']),2.05,'Mono',TEAL)
  s.next()
 s.close()
def decks():
 s=Sheet('Decks');items=M['decks']
 def box(q):
    a,b,c,d=bbox(q['poly']);return max(c-a,46),d-b+6+5
 for page in pack(items,box):
  s.page('Deck panels / tabs fold down')
  for q,xx,yy in page:
   p=q['poly'];a,b,c,d=bbox(p);w=c-a;h=d-b;yy-=5+h+6
   def pt(x,y):return xx+x-a,yy+3+y-b
   for e,f in [(p[0],p[1]),(p[3],p[2])]:
    u,v=e;z,t=f;sg=-1 if v==b else 1
    pp=[pt(u,v),pt(z,t),pt(z,t+sg*3),pt(u,v+sg*3)]
    s.path(pp,PALE,stroke=None)
    for aa,bb in zip(pp[1:],pp[2:]+pp[:1]):s.line(*aa,*bb)
    s.line(*pt(u,v),*pt(z,t),TEAL,.24,[1,.7])
   name='decktop' if q['h'] in (40,360) else 'deck'
   im=crop(name,a,b,c,d,L,204);s.clipped([pt(x,y) for x,y in p],im,xx,yy+3,w,h,False)
   s.line(*pt(*p[0]),*pt(*p[3]));s.line(*pt(*p[1]),*pt(*p[2]))
   s.txt(xx,yy+h+7,q['id']+f"  B{q['b']}-{q['c']} H{q['h']}",2.05,'Mono',TEAL)
  s.next()
 s.close()
def caps():
 s=Sheet('Caps');items=M['caps']
 def box(q):return max(q['width']+5,16),q['length']+abs(q['shear'])+5
 for page in pack(items,box):
  s.page('Removable end panels / fit at full opening')
  for q,x,y in page:
   w=q['width'];le=q['length'];sh=q['shear'];bottom=y-5-le-abs(sh);off=max(0,-sh)
   p=[(x,bottom+off),(x+w,bottom+off+sh),(x+w,bottom+off+sh+le),(x,bottom+off+le)]
   name='cap'+('tier' if q['kind'].startswith('tier') else q['kind'])
   s.clipped(p,art(name),x,bottom,w,le+abs(sh)) if False else None
   # Affine transform maps the rectangular artwork to the developed parallelogram.
   c=s.c;c.saveState();c.transform(w*mm,sh*mm,0,le*mm,x*mm,(bottom+off)*mm)
   c.drawImage(ImageReader(art(name)),0,0,1,1);c.restoreState();s.path(p)
   s.txt(x,bottom+le+abs(sh)+1.2,q['id']+' '+q['side'][:1].upper(),2.05,'Mono',TEAL)
  s.next()
 s.close()
def gallery_net(s,x,y,q,kind,boat=False):
 w=q['w'];id=q['id']
 if kind=='R':
    h=11;s.img(art('boat' if boat else 'rail'),x,y,w,h)
    s.rect(x,y,w,h,stroke=INK)
    s.rect(x,y,w,1.7,'#e4dfd0');s.txt(x+.15,y+.25,id,1.32,'Mono')
 else:
    h=12;s.rect(x,y,w,h,PALE,INK)
    s.rect(x,y+3,w,6,'#d1b995' if kind=='F' else '#e8e6da')
    for i in range(1,7):s.line(x+.2,y+3+i*.8,x+w-.2,y+3+i*.8,'#ad987e',.1)
    for z in (3,9):s.line(x,y+z,x+w,y+z,TEAL,.24,[1,.6])
    s.txt(x+.15,y+.55,kind+id,1.3,'Mono')
    s.txt(x+.15,y+9.65,'W' if kind=='F' else 'R',1.35,'Mono')
def galleries():
 s=Sheet('Galleries');a=M['galleries']
 for start in range(0,len(a),65):
  group=a[start:start+65];s.page(f"Galleries / {group[0]['id']}-{group[-1]['id']}")
  for i,q in enumerate(group):
    x=11+(i%6)*42.8;y=179-(i//6)*14.6
    for j,k in enumerate('FRC'):gallery_net(s,x+j*(q['w']+.9),y,q,k)
  s.next()
 s.close()
def boats():
 s=Sheet('Boats');a=M['boats']
 for start in range(0,len(a),10):
  group=a[start:start+10];s.page('Lifeboat units / same folds as galleries')
  for i,q in enumerate(group):
   x=12+(i%2)*129;y=177-(i//2)*34
   for j,k in enumerate('FRC'):gallery_net(s,x+j*33,y,q,k,True)
  s.next()
 s.close()
def drives():
 s=Sheet('Drives');s.page('Four-bar drives / 12 identical-length arms')
 for i,q in enumerate(M['drives']):
  x=15+(i%6)*42;y=118-(i//6)*72;w=q['w']
  s.rect(x,y,w,34,PALE,INK);s.rect(x,y+3,w,28,'#e9e2d1')
  for z in [3,31]:s.line(x,y+z,x+w,y+z,TEAL,.24,[1,.7])
  s.txt(x+14,y+19,q['id'],2.8,'Mono');s.txt(x+14,y+14,'28 mm',2,'Mono')
  s.txt(x,y+1,'R',1.7,'Mono');s.txt(x,y+32,'W',1.7,'Mono')
 s.next();s.close()
if __name__=='__main__':
 for f in [base,walls,decks,caps,galleries,boats,drives]:
  f();print(f.__name__,flush=True)

