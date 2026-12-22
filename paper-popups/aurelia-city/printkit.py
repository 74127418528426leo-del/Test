"""Full-size, single-sided cut sheets. All dimensions are millimetres."""
from design import *
from PIL import Image,ImageOps
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from functools import lru_cache
import csv
OUT=ROOT/'output';OUT.mkdir(exist_ok=True)
for n,p in [('Sans','dm-sans/DMSans_400Regular.ttf'),('Bold','dm-sans/DMSans_700Bold.ttf'),('Mono','dm-mono/DMMono_400Regular.ttf'),('Display','fraunces/Fraunces_400Regular.ttf')]:
 pdfmetrics.registerFont(TTFont(n,str(ROOT/'fonts'/p)))
INK='#203746';TEAL='#327c87';GOLD='#b68745';PALE='#f1ede2'
def rgb(c):return tuple(v/255 for v in bytes.fromhex(c[1:]))
class Sheet:
 def __init__(self,name,portrait=False):
  self.name=name;self.w,self.h=(215.9,279.4) if portrait else (279.4,215.9)
  self.c=canvas.Canvas(str(OUT/(name+'.pdf')),pagesize=(self.w*mm,self.h*mm),pageCompression=1)
  self.c.setTitle('Aurelia | '+name);self.n=0
 def line(self,x,y,u,v,col=INK,w=.16,dash=None):
  c=self.c;c.setStrokeColorRGB(*rgb(col));c.setLineWidth(w*mm);c.setDash([z*mm for z in dash] if dash else [])
  c.line(x*mm,y*mm,u*mm,v*mm);c.setDash([])
 def rect(self,x,y,w,h,fill=None,stroke=None,lw=.16):
  self.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],fill,stroke,lw)
 def poly(self,p,fill=None,stroke=None,lw=.16):
  c=self.c;q=c.beginPath();q.moveTo(p[0][0]*mm,p[0][1]*mm)
  for x,y in p[1:]:q.lineTo(x*mm,y*mm)
  q.close()
  if fill:c.setFillColorRGB(*rgb(fill))
  if stroke:c.setStrokeColorRGB(*rgb(stroke));c.setLineWidth(lw*mm)
  c.drawPath(q,stroke=int(bool(stroke)),fill=int(bool(fill)))
 def txt(self,x,y,t,size=2.4,font='Sans',col=INK):
  c=self.c;c.setFillColorRGB(*rgb(col));c.setFont(font,size*mm);c.drawString(x*mm,y*mm,str(t))
 def img(self,im,x,y,w,h):
  self.c.drawImage(ImageReader(im) if isinstance(im,Image.Image) else im,x*mm,y*mm,w*mm,h*mm,mask='auto')
 def clipped(self,p,im,x,y,w,h):
  c=self.c;c.saveState();q=c.beginPath();q.moveTo(p[0][0]*mm,p[0][1]*mm)
  for u,v in p[1:]:q.lineTo(u*mm,v*mm)
  q.close();c.clipPath(q,stroke=0,fill=0);self.img(im,x,y,w,h);c.restoreState()
 def page(self,label):
  self.n+=1;w,h=self.w,self.h
  self.txt(10,h-11,'AURELIA',4,'Display');self.txt(44,h-11,label,2.8,'Bold',TEAL)
  self.line(10,h-15,w-10,h-15,TEAL,.25);self.line(10,15,w-10,15,TEAL,.25)
  self.txt(10,9,'100% actual size  |  solid cut  /  dashed fold',2,'Mono')
  self.line(w-52,9,w-26.6,9,INK,.28);self.line(w-52,8,w-52,10);self.line(w-26.6,8,w-26.6,10)
  self.txt(w-25,8,'25.4',1.8,'Mono');self.txt(w-12,8,self.n,1.8,'Mono')
 def next(self):self.c.showPage()
 def close(self):self.c.save()
@lru_cache(None)
def art(n):return Image.open(ROOT/'art'/(n+'.png')).convert('RGB')
@lru_cache(None)
def reader(n):return ImageReader(art(n))
def crop(n,x0,y0,x1,y1,fw,fh):
 im=art(n);sx=im.width/fw;sy=im.height/fh
 return im.crop((round(x0*sx),round((fh-y1)*sy),round(x1*sx),round((fh-y0)*sy)))
def bbox(p):return min(x for x,y in p),min(y for x,y in p),max(x for x,y in p),max(y for x,y in p)
def pack(items,box,w,h):
 pages=[];cur=[];x=y=dh=0
 for q in sorted(items,key=lambda q:-box(q)[1]):
  a,b=box(q)
  assert a<=w+1e-6 and b<=h+1e-6,(q.get('id'),a,b,w,h)
  if x+a>w+1e-6:x=0;y+=dh+2;dh=0
  if y+b>h+1e-6:pages.append(cur);cur=[];x=y=dh=0
  cur.append((q,10+x, y));x+=a+2;dh=max(dh,b)
 if cur:pages.append(cur)
 return pages
def wall_art(a):
 if a['kind']!='plot':return art(a['style'])
 p=a['plot'];i=p['side']*135+p['row']*15+p['col'];tile=i%20
 x=(tile%5)*448;y=(tile//5)*800
 return art(f'facades{i//20:02d}').crop((x,y,x+448,y+800))
def base():
 s=Sheet('01_Base')
 for side in range(2):
  for row in range(5):
   for col in range(7):
    x=col*240;b=row*142;w=240;h=142;s.page(f'Base / {side+1} / column {col+1} row {row+1}')
    im=crop('ground'+str(side),x,b,x+w,b+h,L,D)
    if side==0:im=ImageOps.flip(im)
    px,py=19,37;s.img(im,px,py,w,h);s.rect(px,py,w,h,stroke=INK)
    s.txt(px,184,f'Leaf {side+1}  x {x}–{x+w}  b {b}–{b+h} mm',2.6,'Mono',TEAL)
    def pt(xx,bb):return px+xx-x,py+(b+h-bb if side==0 else bb-b)
    def mark(x0,b0,x1,b1):
     l=max(x0,x);r=min(x1,x+w);u=max(b0,b);v=min(b1,b+h)
     if r<=l or v<=u:return
     a,c=pt(l,u);d,e=pt(r,v);s.rect(min(a,d),min(c,e),abs(a-d),abs(c-e),stroke=GOLD,lw=.3)
    for a in AA:
     if a['side']!=side:continue
     for l,r in feet(a):
      for bb in (a['lo'],a['hi']):mark(a['x']+l,bb,a['x']+r,bb+TAB)
    for source,xx,ww in drives():
     if 1-source==side:mark(xx,2,xx+ww,2+TAB)
    s.next()
 s.close()
def walls():
 s=Sheet('02_Walls',True);items=[]
 for a in AA:
  for f in (0,1):items.append(dict(a=a,face=f,id=a['id']+('a' if f==0 else 'b')))
 def box(q):
  l,b,r,t=bbox(q['a']['poly']);return max(r-l,30),t-b+TAB+6
 for page in pack(items,box,195.9,242):
  s.page('Walls / join matching a and b faces')
  for q,x,y in page:
   a=q['a'];f=q['face'];p=a['poly'];l,b,r,t=bbox(p);w=r-l;h=t-b
   top=s.h-20-y;bot=top-6-h-TAB;mirror=(f==0)^bool(a['side'])
   def pt(u,v):return x+(r-u if mirror else u-l),bot+TAB+v-b
   im=wall_art(a).crop((round(l*4),round((H-t)*4),round(r*4),round((H-b)*4)))
   if mirror:im=ImageOps.mirror(im)
   s.clipped([pt(u,v) for u,v in p],im,x,bot+TAB,w,h)
   for v,z in zip(p,p[1:]+p[:1]):
    if v[1]==0 and z[1]==0:
     for u,ww in subtract([tuple(sorted((v[0],z[0])))],feet(a)):s.line(*pt(u,0),*pt(ww,0))
    else:s.line(*pt(*v),*pt(*z))
   for u,v in feet(a):
    aa,_=pt(u,0);bb,_=pt(v,0);left=min(aa,bb);ww=abs(aa-bb);y0=bot
    s.rect(left,y0,ww,TAB,PALE)
    s.line(left,y0,left+ww,y0);s.line(left,y0,left,y0+TAB);s.line(left+ww,y0,left+ww,y0+TAB)
    s.line(left,y0+TAB,left+ww,y0+TAB,TEAL,.22,[1,.6])
   s.txt(x,top-3,q['id']+'  b'+str(a['lo'] if f==0 else a['hi']),2,'Mono',TEAL)
  s.next()
 s.close()
def horizontal(name,items):
 s=Sheet(name)
 def box(q):return max(q['w'],32),q['d']+2*TAB+6
 for page in pack(items,box,259.4,175):
  s.page(name[3:]+' / end tabs fold')
  for q,x,y in page:
   w=q['w'];d=q['d'];top=s.h-20-y;bot=top-6-d-2*TAB
   s.rect(x,bot,w,d+2*TAB,PALE,INK)
   s.img(reader(q['art']),x,bot+TAB,w,d)
   for v in (bot+TAB,bot+TAB+d):s.line(x,v,x+w,v,TEAL,.22,[1,.6])
   s.txt(x,top-3,q['id'],2,'Mono',TEAL)
  s.next()
 s.close()
def roofs_links():
 rs=[];ls=[]
 for a in AA:
  for h,l,r,kind,direction in roof_specs(a):
   sty={'field':'arena','train':'rail','under':'rail'}.get(kind,a['style'])
   rs.append(dict(id='Q'+f'{len(rs)+1:04}',w=r-l,d=a['hi']-a['lo'],art='roof-'+sty,assembly=a['id'],h=h,l=l,r=r,direction=direction))
 for side,col,lo,hi in street_links(PS):
  ls.append(dict(id='L'+f'{len(ls)+1:04}',w=4.5,d=hi-lo,art='roof-pier',side=side,col=col,lo=lo,hi=hi,h=6,x=col*PITCH+14.5))
 horizontal('03_Roofs',rs);horizontal('04_Links',ls)
 return rs,ls
def caps():
 s=Sheet('05_End_panels');items=[];k,m=motion(180)
 for a in AA:
  for x,l,r in cap_specs(a):
   items.append(dict(id='E'+f'{len(items)+1:04}',a=a['id'],style=a['style'],w=a['hi']-a['lo'],h=r-l,lo=l,hi=r,x=x))
 def box(q):return max(18,q['w']+abs(k*q['h'])),m*q['h']+6
 for page in pack(items,box,259.4,175):
  s.page('End panels / removable at full opening')
  for q,x,y in page:
   w=q['w'];h=q['h'];shift=k*h;top=s.h-20-y;bot=top-6-m*h;off=max(0,-shift)
   c=s.c;c.saveState();c.transform(mm,0,k*mm,m*mm,(x+off)*mm,bot*mm)
   im=crop('cap-'+q['style'],0,q['lo'],26,q['hi'],26,H)
   c.drawImage(ImageReader(im),0,0,w,h);c.restoreState()
   p=[(x+off,bot),(x+off+w,bot),(x+off+w+shift,bot+m*h),(x+off+shift,bot+m*h)]
   s.poly(p,stroke=INK);s.txt(x,top-3,q['id'],2,'Mono',TEAL)
  s.next()
 s.close();return items
def drives_print():
 s=Sheet('06_Drives');items=list(drives())
 for st in range(0,len(items),18):
  s.page('Drive arms / 28 mm between folds')
  for i,(side,x,w) in enumerate(items[st:st+18]):
   u=12+(i%6)*42;v=151-(i//6)*57
   s.rect(u,v,w,DRIVE+2*TAB,PALE,INK)
   for yy in (v+TAB,v+TAB+DRIVE):s.line(u,yy,u+w,yy,TEAL,.22,[1,.6])
   s.txt(u+8,v+17,'Z'+f'{st+i+1:02}',2.3,'Mono');s.txt(u,v+2,'O',1.5,'Mono');s.txt(u,v+31,'R',1.5,'Mono')
  s.next()
 s.close()
def bridge_print():
 s=Sheet('07_Bridges')
 for i,q in enumerate(bridges(PS)):
  s.page('Bridge '+q['id']+' / hand fit')
  d=q['front']+q['rear'];w=q['w'];x=24;y=68
  s.rect(x,y,w,d+2*TAB,PALE,INK);s.img(reader('roof-pier'),x,y+TAB,w,d)
  for v in (y+TAB,y+TAB+d):s.line(x,v,x+w,v,TEAL,.22,[1,.6])
  s.txt(x,60,q['id']+' D',2.5,'Mono')
  for j in range(2):
   u=65+j*75;s.rect(u,65,d,3.4+TAB,PALE,INK);s.line(u,65+TAB,u+d,65+TAB,TEAL,.22,[1,.6])
   s.txt(u,76,q['id']+(' L' if j==0 else ' R'),2.5,'Mono')
  s.txt(24,125,'Fit deck tabs against the first pair of plot walls at 180 degrees.',3)
  s.txt(24,118,'Fold both rail feet inward and attach to the deck. Remove before closing.',3)
  s.next()
 s.close()
def fair_print():
 from fair import FRAME,GOLD,TEAL as WT,CORAL,DARK,wheels,wheel_outer,wheel_pieces,holes
 s=Sheet('09_Fairgrounds')
 for q in wheels(PS):
  s.page(q['id']+' / hand fit at 180 degrees')
  # The wheel is one piece with eight cut-out windows.
  def tr(p,x,y):return [(x+u,y+h) for u,h in p]
  x=40;y=98
  for p,col in wheel_pieces():s.poly(tr(p,x,y),fill=col)
  s.poly(tr(wheel_outer(),x,y),stroke=INK)
  for p in holes():s.poly(tr(p,x,y),fill='#ffffff',stroke=INK)
  s.txt(20,160,q['id']+' / wheel',2.5,'Mono',TEAL)
  for j,x in enumerate((105,143)):
   y=99;s.poly(tr(FRAME,x,y),fill=DARK)
   for (u,v),(uu,vv) in zip(FRAME,FRAME[1:]+FRAME[:1]):
    if v==vv==6:continue
    s.line(x+u,y+v,x+uu,y+vv)
   for l,r in ((-12,-8),(8,12)):
    s.rect(x+l,y+6-TAB,r-l,TAB,PALE)
    s.line(x+l,y+6-TAB,x+r,y+6-TAB)
    s.line(x+l,y+6-TAB,x+l,y+6);s.line(x+r,y+6-TAB,x+r,y+6)
    s.line(x+l,y+6,x+r,y+6,TEAL,.22,[.8,.5])
   s.txt(x-12,137,q['id']+(' / A' if j==0 else ' / B'),2,'Mono',TEAL)
  d=q['hi']-q['lo'];x=191;y=103
  s.rect(x,y,3,d+2*TAB,PALE,INK)
  for z in (y+TAB,y+TAB+d):s.line(x,z,x+3,z,TEAL,.22,[.8,.5])
  s.txt(x-8,y+d+7,q['id']+' / axle',2,'Mono',TEAL)
  s.txt(20,77,'Cut the eight white windows out of the wheel with a craft knife.',3)
  s.txt(20,69,'Fold the four frame feet onto the plaza. Join the frames with the axle.',3)
  s.txt(20,61,'Tape the wheel hub to frame A. The wheel is fixed in this model.',3)
  s.next()
 s.close()
def bay_print():
 files=[];index=[];number=0
 for side in range(2):
  for group in range(3):
   s=Sheet(f'08_Bays_{side+1}_{group+1}')
   entries=[]
   for p in PS:
    if p['side']!=side or p['row']//3!=group:continue
    for q in bays(p):
     number+=1;entries.append((p,q,number))
     index.append([f'B{number:05}',p['id'],q['face'],q['x'],q['w'],q['h'],int(q.get('inward',False))])
   for st in range(0,len(entries),128):
    batch=entries[st:st+128];s.page(f"Bays B{batch[0][2]:05}–B{batch[-1][2]:05}")
    for j,(p,q,num) in enumerate(batch):
     x=12+(j%8)*32;y=190-(j//8)*10.7
     s.txt(x,y+1,f'B{num:05}',1.45,'Mono',TEAL)
     for k,part in enumerate('FRC'):
      xx=x+k*(q['w']+.55);w=q['w'];hh=RAIL if part=='R' else SPAN;yy=y-1.2-hh-(0 if part=='R' else 2*TAB)
      if part=='R':
       s.img(reader('bay-'+q['style']+'-R'),xx,yy,w,hh);s.rect(xx,yy,w,hh,stroke=INK)
      else:
       s.rect(xx,yy,w,hh+2*TAB,PALE,INK)
       s.img(reader('bay-'+q['style']+'-'+part),xx,yy+TAB,w,hh)
       for vv in (yy+TAB,yy+TAB+hh):s.line(xx,vv,xx+w,vv,TEAL,.20,[.8,.5])
       s.txt(xx+.2,yy+.12,'W' if part=='F' else 'R',1.15,'Mono')
       s.txt(xx+.2,yy+TAB+hh+.12,'R' if part=='F' else 'W',1.15,'Mono')
      s.txt(xx+.1,yy-.95,part,1.0,'Mono',TEAL)
    s.next()
   s.close();files.append(s.name)
 with (OUT/'Bay_index.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(['id','plot','face_0_lo_1_hi','local_x','width','height','inward']);w.writerows(index)
 return files
PS=make();AA=assemblies(PS)
if __name__=='__main__':
 import json
 for fn in (base,walls,roofs_links,caps,drives_print,bridge_print,fair_print,bay_print):
  print('Building',fn.__name__,flush=True);fn()
 print('Cut sheets complete',flush=True)
