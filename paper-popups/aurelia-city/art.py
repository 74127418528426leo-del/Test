"""Original printed artwork. Atlas coordinates are shared with the cut sheets and renderer."""
from design import *
from PIL import Image,ImageDraw,ImageFont
import functools, colorsys
S=4
AW,AH=112*S,H*S
ACOLS,AROWS=5,4
A=ROOT/'art';A.mkdir(exist_ok=True)
FONT=ROOT/'fonts'
@functools.lru_cache(None)
def font(n,bold=False):
    return ImageFont.truetype(str(FONT/('dm-sans/DMSans_700Bold.ttf' if bold else 'dm-sans/DMSans_400Regular.ttf')),max(6,round(n*S)))
def rgb(s):return tuple(bytes.fromhex(s.lstrip('#')))
PAL={
 'glass':('#214d61','#407a8d','#8dc3c5','#e6d5a5','#a4c9ca'),
 'copper':('#623b37','#b66b4b','#e8aa70','#f6d89a','#90b6ae'),
 'terrace':('#465b5b','#76958b','#a9c2a0','#f1d398','#518695'),
 'twin':('#303f62','#666789','#a09bb9','#f5d5a2','#86b7c5'),
 'civic':('#a46e53','#d0a477','#f0d1a2','#ffe0a0','#599194'),
 'needle':('#193b56','#28657e','#78a8b5','#f2d290','#90c8cc'),
 'brick':('#80433e','#b56b56','#d49673','#ffcf88','#6596a0'),
 'crown':('#234d54','#357a80','#79aaa1','#f6d693','#79b5b3'),
 'garden':('#355d4f','#629679','#9ebc83','#edcc87','#608d8a'),
 'arena':('#5c4964','#90718b','#cf9d92','#f5d29b','#4c9a90'),
 'fair':('#5d4963','#a66b70','#e5ac80','#f4d08b','#6fa6a3'),
 'spire':('#203953','#326c89','#77afbb','#f6d688','#82c7d0'),
 'station':('#69483e','#a76b4c','#d7a06d','#f4d593','#75a4a7'),
 'museum':('#685b53','#bd9b7a','#ead1a3','#ffe2a1','#6c9aa0'),
 'market':('#74433f','#b9634c','#e7aa80','#f5ce88','#80a59d'),
 'pier':('#785b46','#b78658','#e7b977','#ffdf9d','#669d9b'),
 'rail':('#35475b','#52677b','#94a8ac','#f3ce8c','#70aab5')}
class Paint:
 def __init__(self,w,h,s=S,bg='#ffffff'):
  self.w=w;self.h=h;self.s=s;self.im=Image.new('RGB',(round(w*s),round(h*s)),rgb(bg));self.d=ImageDraw.Draw(self.im)
 def pt(self,x,y):return (round(x*self.s),round((self.h-y)*self.s))
 def box(self,x,y,w,h,c):
  if w>0 and h>0:self.d.rectangle([self.pt(x,y+h),self.pt(x+w,y)],fill=rgb(c))
 def ellipse(self,x,y,w,h,c):
  if w>0 and h>0:self.d.ellipse([self.pt(x,y+h),self.pt(x+w,y)],fill=rgb(c))
 def line(self,pts,c,w=.22):
  self.d.line([self.pt(x,y) for x,y in pts],fill=rgb(c),width=max(1,round(w*self.s)),joint='curve')
 def poly(self,pts,c):self.d.polygon([self.pt(x,y) for x,y in pts],fill=rgb(c))
 def text(self,x,y,t,c,n=3,b=False):
  self.d.text(self.pt(x,y),t,font=font(n,b),fill=rgb(c),anchor='ls')
def facade(p):
 st=p['style'];dark,mid,light,gold,glass=PAL[st]
 a=Paint(112,H,bg=dark);rng=random.Random(6000+p['side']*101+p['row']*113+p['col']*17)
 a.box(0,0,112,6,mid);a.box(8,0,96,1.2,dark);a.box(8,5.3,96,.7,gold)
 for x in range(12,101,4):
  a.box(x,1.5,2.3,2.8,dark);a.box(x+.35,2,1.6,1.8,glass)
 if st=='garden':
  for t in p['tiers']:
   for l,r in t['spans']:
    z=t['z'];top=t['top'];a.box(l,z,r-l,top-z,mid)
    for yy in range(int(z)+1,int(top),2):
     for xx in range(int(l),int(r),2):
      a.ellipse(xx,yy,1.8,1.7,rng.choice([mid,light,'#799f68','#a3b86e','#4c7858']))
    a.line([((l+r)/2,z),((l+r)/2,min(top,z+3))],dark,.45)
  return a.im
 if st=='fair':
  for x in range(11,100,4):
   a.poly([(x,5.2),(x+2.5,5.2),(x+3,3.6),(x+.5,3.6)],gold if x%3 else glass)
 if st=='arena':
  for z,l,r in [(6,19,93),(14,28,84)]:
   a.box(l,z,r-l,8,mid);a.box(l,z+.2,r-l,.7,gold)
   for x in range(l+1,r-1,3):
    a.box(x,z+2,2,3.5,dark);a.box(x+.3,z+2.4,1.3,2.2,glass)
   a.box(l,z+7.2,r-l,.8,light)
 for t in p['tiers']:
  for z in range(t['z'],t['top'],FLOOR):
   for l,r in t['spans']:
    a.box(l,z,r-l,FLOOR,mid)
    a.box(l,z,r-l,.65,dark);a.box(l,z+.7,r-l,.38,gold)
    a.box(l,z+7.35,r-l,.65,light)
    n=max(1,round((r-l)/8.5));pitch=(r-l)/n
    for j in range(n):
     x=l+j*pitch+.4;w=pitch-.8
     # Window opening, inset frame, reflected sky, mullion and warm interior.
     a.box(x+.65,z+1.45,w-1.3,5.3,dark)
     for k in range(2):
      xx=x+.94+k*(w-1.8)/2;ww=(w-2.1)/2
      col=rng.choice([glass,glass,'#84afb2','#54818e','#bdb48a','#dfb871'])
      a.box(xx,z+1.8,ww,4.55,col)
      a.poly([(xx,z+4.6),(xx+ww*.8,z+6.3),(xx,z+6.3)],light)
      a.line([(xx,z+3.0),(xx+ww,z+3.0)],dark,.22)
     a.box(x+.2,z+1.15,.38,5.9,light)
    if st in ('copper','brick','civic','crown'):
     for x in range(math.ceil(l)+1,math.floor(r),4):
      a.line([(x,z+7.1),(x+1.3,z+7.1)],gold,.24)
 if st=='crown':
  t=p['tiers'][-1];h=t['top']-4
  a.ellipse(51,h-2.7,10,5.4,gold);a.ellipse(52,h-2.1,8,4.2,dark)
  a.line([(56,h),(56,h+1.3),(58,h+.3)],gold,.45)
 if st in ('station','museum'):
  z=18 if st=='station' else 9
  a.ellipse(52,z,8,8,gold);a.ellipse(52.7,z+.7,6.6,6.6,'#eee0bc')
  a.line([(56,z+6.4),(56,z+4),(58,z+3)],dark,.35)
  for x in range(19,94,5):
   a.box(x,6.8,1.2,6.2,light);a.box(x-.3,12.4,1.8,.7,gold)
 if st=='market':
  for x in range(15,98,4):
   a.poly([(x,5),(x+3,5),(x+3.7,3.8),(x+.7,3.8)],gold if x%3 else glass)
 if st=='spire':
  for t in p['tiers']:
   for l,r in t['spans']:
    a.box(l,t['z'],.8,t['top']-t['z'],gold)
    a.box(r-.8,t['z'],.8,t['top']-t['z'],gold)
 return a.im
def atlases(ps):
 for n in range(math.ceil(len(ps)/(ACOLS*AROWS))):
  im=Image.new('RGB',(AW*ACOLS,AH*AROWS),'#ffffff')
  for j,p in enumerate(ps[n*ACOLS*AROWS:(n+1)*ACOLS*AROWS]):
   im.paste(facade(p),((j%ACOLS)*AW,(j//ACOLS)*AH))
  im.save(A/f'facades{n:02d}.png',optimize=True)
def sprite_index(i):
 return i//(ACOLS*AROWS),i%ACOLS,i//ACOLS%AROWS
def special(st):
 dark,mid,light,gold,glass=PAL[st];a=Paint(112,H,bg=dark)
 if st=='pier':
  a.box(8,0,20,28,mid)
  for y in range(2,28,4):
   a.box(8,y,20,.7,gold)
   for x in range(10,27,4):a.box(x,y+1.2,2.1,2.0,dark)
 elif st=='rail':
  a.box(0,0,112,18,mid)
  a.box(0,5,112,1,gold);a.box(0,8.5,112,1.5,dark)
  for x in range(1,112,3):a.box(x,6.1,1.3,1.7,light)
  for l,r in railrects()[1]:
   a.box(l,10,r-l,8,light);a.box(l,10,r-l,1.4,gold)
   for x in range(l+2,r-2,4):
    a.box(x,12,3,4,dark);a.box(x+.4,12.4,2.1,3.1,glass)
 return a.im
def roof_art(st):
 dark,mid,light,gold,glass=PAL.get(st,PAL['civic'])
 a=Paint(112,26,5,bg=mid)
 for x in range(0,113,3):a.line([(x,0),(x,26)],light,.2)
 a.box(0,0,112,.8,gold);a.box(0,25.2,112,.8,gold)
 if st=='fair':
  a.box(0,1,112,24,'#b78069')
  for x in range(0,112,4):
   for y in range(2,25,4):
    if (x//4+y//4)%2:a.box(x,y,3.8,3.8,'#d5b68b')
 elif st in ('garden','terrace','civic','crown'):
  a.box(0,2,112,22,'#557759')
  for x in range(2,110,7):
   a.box(x,3,5,7,'#91a875');a.ellipse(x+.6,4,3.8,4.5,'#b5c486')
   a.box(x,16,5,7,'#91a875');a.ellipse(x+.6,17,3.8,4.5,'#9fb788')
  a.box(0,11,112,4,'#d2b27c')
 elif st=='fair':
  a.box(0,1,112,24,'#b78069')
  for x in range(0,112,4):
   for y in range(2,25,4):
    if (x//4+y//4)%2:a.box(x,y,3.8,3.8,'#d5b68b')
  a.line([(0,1),(112,1)],gold,.7)
 elif st=='arena':
  a.box(0,1,112,24,'#995e48')
  a.box(12,2.5,88,21,'#387c67')
  for x in range(12,100,8):a.box(x,3,4,20,'#448770')
  a.line([(14,4),(98,4),(98,22),(14,22),(14,4)],'#eee1b2',.45)
  a.line([(56,4),(56,22)],'#eee1b2',.45);a.ellipse(51,8,10,10,'#e6d8ab');a.ellipse(51.6,8.6,8.8,8.8,'#448770')
 elif st in ('rail','train','under','pier'):
  for y in (5,21):a.line([(0,y),(112,y)],gold,.65)
  for x in range(0,112,4):a.line([(x,4),(x,22)],dark,.35)
 else:
  for x in range(3,108,9):
   a.box(x,4,7,17,dark);a.box(x+.5,4.5,6,16,glass)
   a.line([(x+.5,5),(x+6.5,19)],light,.4)
 return a.im
def cap_art(st):
 dark,mid,light,gold,glass=PAL[st];a=Paint(26,H,4,bg=mid)
 for z in range(0,H,8):
  a.box(0,z,26,.75,gold);a.box(0,z+1,26,5.8,dark)
  for b in range(1,25,4):
   a.box(b,z+1.6,3,4.8,glass);a.line([(b,z+4),(b+3,z+4)],mid,.3)
  a.box(0,z+7,26,.6,light)
 return a.im
def ground(side,ps):
 a=Paint(L,D,3,bg='#697b71');r=random.Random(321+side*918)
 # Central tidal channel and outer sea.
 for y in list(range(0,19))+list(range(578,D)):
  c=(31+int(y%7),100+int(y%9),112+int(y%8))
  a.box(0,y,L,1,'#'+''.join(f'{v:02x}' for v in c))
 for _ in range(12500):
  y=r.choice([r.uniform(0,18),r.uniform(580,D)])
  x=r.uniform(0,L);le=r.uniform(1,8)
  a.line([(x,y),(min(L,x+le),y)],r.choice(['#438d98','#65a4a5','#a3bdb1','#347783']),r.uniform(.12,.38))
 # Boulevard grid and raised quay markings.
 for col in range(16):
  x=col*PITCH
  a.box(x-6,18,12,558,'#44565b')
  for y in range(20,572,5):a.box(x-.25,y,.5,2.3,'#c6aa76')
 for row in range(9):
  y=60*row+68
  a.box(0,y-7,L,14,'#45585d')
  for x in range(1,L,6):a.box(x,y-.25,2.7,.5,'#cfb17c')
 for x in range(0,L+1,PITCH):
  for row in range(9):
   y=60*row+68
   for k in range(5):
    a.box(x-6+k*2.4,y-9,1.35,1.7,'#e1cba1')
    a.box(x-6+k*2.4,y+7.3,1.35,1.7,'#e1cba1')
 for p in ps:
  if p['side']!=side:continue
  x=p['x'];b=p['lo'];hi=p['hi']
  a.box(x+5,b-3,102,hi-b+6,'#b1a78b')
  a.box(x+7,b-1,98,hi-b+2,'#d0bc92')
  if p['style'] in ('garden','arena','fair'):
   for xx in range(10,103,5):
    a.ellipse(x+xx,b-2.5,2.3,2.3,r.choice(['#6b8b5b','#8a9f65','#b6ad76']))
  # Foot marks are applied in the print layout on top of this artwork.
 for y in (19,575,579):
  a.line([(0,y),(L,y)],'#d0ad73',.6)
 for _ in range(1750):
  x=r.uniform(3,L-3);row=r.randrange(9);y=60*row+68+r.choice([-3,3])
  a.box(x,y,2.6,1.1,r.choice(['#d2a86e','#b9715b','#b5c1a6','#6a9da3','#e4d0a1']))
 # Piers and bridge pads.
 for c in range(15):a.box(c*PITCH+7,1,22,11,'#b7a27c')
 for c in BRIDGECOLS:a.box(c*PITCH+40,17,18,3,'#d9b77a')
 a.text(18,592,'A U R E L I A   /   '+('NORTH SHORE' if side else 'SOUTH SHORE'),'#e7d4a2',5,True)
 return a.im
def main():
 ps=make();atlases(ps)
 for st in ('pier','rail'):special(st).save(A/f'{st}.png',optimize=True)
 for st in PAL:
  roof_art(st).save(A/f'roof-{st}.png',optimize=True)
  cap_art(st).save(A/f'cap-{st}.png',optimize=True)
 for s in range(2):
  ground(s,ps).save(A/f'ground{s}.png',optimize=True)
 print('Artwork ready',flush=True)
if __name__=='__main__':main()
