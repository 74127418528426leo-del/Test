"""Life-size US Letter landscape cut sheets, with visible fold and glue directions."""
from design import *
from artwork import A,base,Image,ImageOps,ImageDraw,ImageFont,FONT,S,text_lines,font
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import io
F=ROOT/'fonts'
for name,p in [('Sans','dm-sans/DMSans_400Regular.ttf'),('Bold','dm-sans/DMSans_700Bold.ttf'),('Serif','fraunces/Fraunces_400Regular.ttf')]:
 pdfmetrics.registerFont(TTFont(name,str(F/p)))
INK='#382b33';GOLD='#a77431';FOLD='#287b85';PALE='#f7e3ba';BLUE='#c4e2e3'
def rgb(s):return tuple(v/255 for v in bytes.fromhex(s[1:]))
class Sheet:
 def __init__(self,path):
  self.c=canvas.Canvas(str(path),pagesize=(279.4*mm,215.9*mm),pageCompression=1);self.n=0
 def txt(self,x,y,t,size=2.8,font='Sans',col=INK):
  c=self.c;c.setFillColorRGB(*rgb(col));c.setFont(font,size*mm);c.drawString(x*mm,y*mm,str(t))
 def line(self,a,b,col=INK,w=.2,dash=None):
  c=self.c;c.setStrokeColorRGB(*rgb(col));c.setLineWidth(w*mm);c.setDash([v*mm for v in dash] if dash else [])
  c.line(a[0]*mm,a[1]*mm,b[0]*mm,b[1]*mm);c.setDash([])
 def poly(self,rings,origin=(0,0),fill=None,stroke=None,w=.2):
  c=self.c;p=c.beginPath();x,y=origin
  for r in rings:
   p.moveTo((x+r[0][0])*mm,(y+r[0][1])*mm)
   for u,v in r[1:]:p.lineTo((x+u)*mm,(y+v)*mm)
   p.close()
  if fill:c.setFillColorRGB(*rgb(fill))
  if stroke:c.setStrokeColorRGB(*rgb(stroke));c.setLineWidth(w*mm)
  c.drawPath(p,fill=int(bool(fill)),stroke=int(bool(stroke)),fillMode=0)
 def rect(self,x,y,w,h,fill=None,stroke=None):self.poly([rectangle(0,0,w,h)],(x,y),fill,stroke)
 def img(self,im,x,y,w,h):
  if isinstance(im,Image.Image) and im.mode=='RGBA':
   im=im.copy()
   im.paste((0,0,0,0),mask=ImageOps.invert(im.getchannel('A')))
  self.c.drawImage(ImageReader(im),x*mm,y*mm,w*mm,h*mm,mask='auto')
 def page(self,title):
  self.n+=1;self.txt(12.7,203,'THE GIFT OF EVERLASTING LIFE',3.2,'Serif',GOLD)
  self.txt(112,203,title,2.9,'Bold',FOLD)
  self.line((12.7,199),(266.7,199),GOLD,.3)
  self.line((12.7,15),(266.7,15),GOLD,.25)
  self.txt(12.7,8,'US Letter  /  100% actual size  /  solid cut  /  dashed fold',2.3)
  self.line((230,9),(255.4,9),INK,.35)
  for x in (230,255.4):self.line((x,8),(x,10),INK,.3)
  self.txt(256.6,8,'25.4',1.8);self.txt(265,8,self.n,2.3)
 def next(self):self.c.showPage()
 def close(self):self.c.save()
def cut_panel(s,k,p,x,y):
 rings=p['rings'];s.img(Image.open(A/(k+'.png')),x,y,W,H)
 # Outline all contours, omitting the foot folds from the outer cut.
 for j,r in enumerate(rings):
  for a,b in zip(r,r[1:]+r[:1]):
   if j==0 and abs(a[1])<.002 and abs(b[1])<.002:
    lo,hi=sorted([a[0],b[0]]);ranges=[(lo,hi)]
    for l,u in p['feet']:
     ranges=[v for c,d in ranges for v in [(c,min(d,l)),(max(c,u),d)] if v[1]-v[0]>.001]
    for l,u in ranges:s.line((x+l,y),(x+u,y))
   else:s.line((x+a[0],y+a[1]),(x+b[0],y+b[1]))
 for l,r in p['feet']:
  s.rect(x+l,y-FOOT,r-l,FOOT,PALE)
  s.line((x+l,y-FOOT),(x+r,y-FOOT));s.line((x+l,y-FOOT),(x+l,y));s.line((x+r,y-FOOT),(x+r,y))
  s.line((x+l,y),(x+r,y),FOLD,.28,[1,.65])
def basepage(s,m,back):
 s.page('Base '+('R' if back else 'F'))
 x,y=12.7,15.3
 im=Image.open(A/('base'+str(int(back))+'.png'))
 if not back:im=ImageOps.flip(im)
 # Embed opaque base art as high-quality JPEG to keep the print files portable.
 buf=io.BytesIO();im.convert('RGB').save(buf,format='JPEG',quality=97,subsampling=0);buf.seek(0)
 s.img(buf,x,y,W,D);s.rect(x,y,W,D,stroke=INK)
 def rect_at(l,b,w,h,lab):
  yy=y+b if back else y+D-b-h
  s.rect(x+l,yy,w,h,None,GOLD)
  s.txt(x+l+.35,yy+2,lab,2,'Bold',GOLD)
 if back:
  for i,(l,r) in enumerate(m['drivers'],1):rect_at(l,OFFSET,r-l,FOOT,'K'+str(i))
 else:
  for k,p in m['panels'].items():
   for l,r in p['feet']:rect_at(l,p['b'],r-l,FOOT,k)
 s.next()
def linkpage(s,m):
 s.page('Links 1–6  /  keep both tabs')
 for i,(n,a,b,l,r,h) in enumerate(m['links']):
  x=23+(i%3)*86;y=119-(i//3)*77;w=r-l;span=m['panels'][b]['b']-m['panels'][a]['b']
  s.txt(x,y+span+2*TAB+7,f'{n}  {a} to {b}',3.1,'Bold',FOLD)
  s.rect(x,y,w,TAB,PALE);s.rect(x,y+TAB,w,span,'#e9d6ae');s.rect(x,y+TAB+span,w,TAB,BLUE)
  s.rect(x,y,w,span+2*TAB,stroke=INK)
  for yy in (y+TAB,y+TAB+span):s.line((x,yy),(x+w,yy),FOLD,.28,[1,.65])
  s.txt(x+1,y+1,'A',2.6,'Bold');s.txt(x+1,y+span+TAB+1,'B',2.6,'Bold')
  s.txt(x+w+4,y+11,f'{span} mm free',2.6)
 s.next()
 s.page('K supports  /  60 mm free')
 for i,(l,r) in enumerate(m['drivers']):
  x=39+i*112;y=55;w=r-l
  s.rect(x,y,w,FOOT,BLUE);s.rect(x,y+FOOT,w,ARM,'#e7c88c');s.rect(x,y+FOOT+ARM,w,TOP,PALE)
  s.rect(x,y,w,FOOT+ARM+TOP,stroke=INK)
  for yy in (y+FOOT,y+FOOT+ARM):s.line((x,yy),(x+w,yy),FOLD,.28,[1,.65])
  s.txt(x,y-6,'K'+str(i+1),3,'Bold',FOLD);s.txt(x+1,y+2,'FOOT',2,'Bold')
  s.txt(x+1,y+FOOT+ARM+1,'TOP',2,'Bold')
 s.txt(16,30,'FOOT attaches to the rear leaf. TOP attaches to the back of A at h = 60–66 mm.',3)
 s.next()
def inset_rings(p):
 q=geometry(p['rings']).buffer(-2).polys(.12)
 assert len(q)==1;return q[0]
def petals():
 out=[]
 for cx in (53,201):
  for dx,dy,rx,ry,ang in [(-12,46,3.5,12,48),(11,46,3.5,12,-48),(0,55,3.4,12,0)]:
   p=ellipse(cx+dx,dy,rx,ry,ang,36);out.append(p)
 return out
def relief(s,m):
 s.page('Cross inset and six lily petals')
 r=inset_rings(m['panels']['C'])
 # The original cross coordinates stay intact on this sheet.
 x,y=-75,39
 c=s.c;c.saveState();p=c.beginPath()
 for ring in r:
  p.moveTo((x+ring[0][0])*mm,(y+ring[0][1])*mm)
  for u,v in ring[1:]:p.lineTo((x+u)*mm,(y+v)*mm)
  p.close()
 c.clipPath(p,stroke=0,fill=0,fillMode=0)
 s.img(Image.open(A/'C.png'),x,y,W,H);c.restoreState();s.poly(r,(x,y),stroke=INK)
 s.txt(20,174,'C inset',3,'Bold',FOLD)
 for i,p in enumerate(petals()):
  # Move each petal into its own box on the right.
  xs,ys=zip(*p);cx=(min(xs)+max(xs))/2;cy=(min(ys)+max(ys))/2
  xx=141+(i%3)*40;yy=130-(i//3)*55
  q=move(p,xx-cx,yy-cy)
  s.poly([q],fill='#f9e9bc',stroke=INK)
  s.txt(xx-11,yy-22,'P'+str(i+1),2.6,'Bold',FOLD)
 s.txt(132,30,'Glue only the lower 3 mm of each petal.',2.6)
 s.next()
def emboss(s):
 s.page('Reverse emboss guide  /  trace from back')
 for i,k in enumerate('EF'):
  x=16+i*132;y=76
  # Mirror the exact vector outlines used on the printed face and in the model.
  import json
  im=Image.new('L',(112*S,44*S),255);d=ImageDraw.Draw(im)
  for glyph in json.loads((ROOT/'letters.json').read_text())[k]:
   for ring in glyph:
    pts=[(round((u-(10 if k=='E' else 132))*S),round((44-v)*S)) for u,v in ring]
    d.line(pts+pts[:1],fill=0,width=1)
  im=ImageOps.mirror(im)
  s.img(im.convert('RGB'),x,y,112,44);s.rect(x,y,112,44,stroke=GOLD)
  s.txt(x,y+49,k+'  /  reverse',3,'Bold',FOLD)
 s.txt(16,51,'Cut the rectangles. Align each to the back of its matching plaque, then trace on a soft mat.',3)
 s.txt(16,44,'Use a blunt stylus and light pressure. Remove this guide before assembly.',3)
 s.txt(16,37,'The printed lettering remains readable if you skip embossing.',3)
 s.next()
def main():
 s=Sheet(ROOT/'output/Cut.pdf');m=build()
 basepage(s,m,False);basepage(s,m,True)
 for k in 'ABCD':
  s.page(k+'  /  cut holes first')
  cut_panel(s,k,m['panels'][k],12.7,38)
  s.txt(16,188,k+'  /  '+{'A':'Heart wreath','B':'World','C':'Cross','D':'Lily garden'}[k],3.3,'Bold',FOLD)
  s.next()
 s.page('E and F  /  verse plaques')
 for k in 'EF':cut_panel(s,k,m['panels'][k],12.7,75)
 s.txt(18,144,'E  /  left plaque',3,'Bold',FOLD);s.txt(151,144,'F  /  right plaque',3,'Bold',FOLD)
 s.txt(18,48,'Emboss from the back before folding the feet. Use the mirrored guide on the last sheet.',3)
 s.next();linkpage(s,m);relief(s,m);emboss(s);s.close()
 print('Cut sheets written')
if __name__=='__main__':main()
