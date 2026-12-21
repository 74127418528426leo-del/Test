from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor,Color
from reportlab.lib.pagesizes import landscape,letter
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
from math import *
import os, random, sys, json, fitz, functools
M=72/25.4
W,H=279.4,215.9
for alias,name in [('sans','dm-sans/DMSans_400Regular'),('bold','dm-sans/DMSans_700Bold'),('title','fraunces/Fraunces_400Regular'),('it','playfair-display/PlayfairDisplay_400Regular_Italic'),('mono','dm-mono/DMMono_400Regular')]:
 pm.registerFont(TTFont(alias,'../fonts/'+name+'.ttf'))
ink='#21383C'; pine='#154D49'; rose='#A53249'; gold='#BD8048'; sage='#567672'; cream='#FFF9E9'; blue='#166EA4'; red='#B42546'; grey='#486365'
rng=random.Random(71)
@functools.lru_cache(None)
def color(h):return HexColor(h)
def fill(h):C.setFillColor(color(h))
def stroke(h,w,d=None):
 C.setStrokeColor(color(h));C.setLineWidth(w);C.setDash(d or [])
def mix(a,b,t):
 t=min(1,max(0,t));return '#%02x%02x%02x'%tuple(round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t) for i in [1,3,5])
def txt(x,y,t,n=3.4,c=ink,f='sans',a='left'):
 fill(c);C.setFont(f,n);getattr(C,dict(left='drawString',mid='drawCentredString',end='drawRightString')[a])(x,y,t)
def line(x,y,u,v,c=ink,w=.25,d=None):
 stroke(c,w,d);C.line(x,y,u,v)
def rec(x,y,w,h,c,edge=None,sw=.2,r=0):
 if c:fill(c)
 if edge:stroke(edge,sw)
 C.roundRect(x,y,w,h,r,stroke=bool(edge),fill=bool(c)) if r else C.rect(x,y,w,h,stroke=bool(edge),fill=bool(c))
def oval(x,y,w,h,c,edge=None,sw=.2):
 if c:fill(c)
 if edge:stroke(edge,sw)
 C.ellipse(x-w,y-h,x+w,y+h,stroke=bool(edge),fill=bool(c))
def dot(x,y,r,c,edge=None,sw=.2):oval(x,y,r,r,c,edge,sw)
def begin(x=0,y=0,s=1,t=None,rot=0):
 C.saveState();C.translate(x,y);C.rotate(rot);C.scale(s,s if t is None else t)
def end():C.restoreState()
def trace(pts,closed=True,p=None):
 p=p or C.beginPath();p.moveTo(*pts[0])
 for v in pts[1:]:
  if len(v)==2:p.lineTo(*v)
  else:p.curveTo(*v)
 if closed:p.close()
 return p
def paint(p,c=None,ed=None,w=.2,d=None):
 if c:fill(c)
 if ed:stroke(ed,w,d)
 C.drawPath(p,fill=bool(c),stroke=bool(ed),fillMode=0)
def shape(pts,c=None,ed=None,w=.2,d=None):paint(trace(pts),c,ed,w,d)
def path(pts,c,w=.24,d=None):paint(trace(pts,False),None,c,w,d)
def clip(pts,holes=[]):
 C.saveState();p=trace(pts)
 for h in holes:trace(h,True,p)
 C.clipPath(p,stroke=0,fill=0,fillMode=0)
def grad(x,y,w,h,c,b,k=50):
 for i in range(k):rec(x,y+i*h/k,w,h/k+.035,mix(c,b,i/(k-1)))
def hp(x,y,w,h):
 return [(x,y),(x-w*.10,y+h*.16,x-w*.5,y+h*.39,x-w*.5,y+h*.71),(x-w*.5,y+h*1.07,x-w*.14,y+h*1.11,x,y+h*.81),(x+w*.14,y+h*1.11,x+w*.5,y+h*1.07,x+w*.5,y+h*.71),(x+w*.5,y+h*.39,x+w*.10,y+h*.16,x,y)]
def heart(x,y,w,h,c,angle=0,hi=True):
 begin(x,y,1,1,angle);shape(hp(0,0,w,h),c)
 if hi:shape([(0,0),(0,.81*h),(-w*.14,h*1.11,-w*.5,h*1.07,-w*.5,h*.71),(-w*.5,h*.39,-w*.10,h*.16,0,0)],mix(c,'#fff8ed',.23))
 end()
def bloom(x,y,r,c='#ffeddd',t=0):
 begin(x,y,1,1,t)
 for j in range(5):
  C.rotate(72);oval(0,.52*r,.38*r,.56*r,c)
 dot(0,0,.32*r,'#db8653');dot(0,.06*r,.18*r,'#ffe292');end()
def leaf(x,y,l,a,c):
 begin(x,y,1,1,a);shape([(0,0),(-l*.33,l*.34,-l*.27,l*.71,0,l),(l*.32,l*.77,l*.29,l*.24,0,0)],c);end()
def patch(x,y,w,h,seed=0,n=48):
 r=random.Random(seed)
 for j in range(n):
  X=x+r.uniform(0,w);Y=y+r.uniform(0,h);a=r.uniform(-66,66)
  leaf(X,Y,r.uniform(1.4,5.2),a,r.choice(['#578869','#91a35c','#b8b969','#315849','#497868']))
  if j%3==0:bloom(X,Y+1.4,r.uniform(.65,1.7),r.choice(['#fbddd3','#fff5db','#fbc368','#df6364']),a)
# Universal dimensions in mm. x runs along the book spine, y up the face.
feet={'T':[(28,96)],'H':[(157,242)],'L':[(40,74)],'R':[(78,96),(158,176)],'P':[(181,245)],'F':[(9,73)],'B':[(78,96),(158,176)],'W':[(181,245)]}
off=dict(T=12,H=12,L=38,R=38,P=38,F=66,B=66,W=66)
# id, rear face, front face, xlow xhigh, elevation, reach
ties=[('1','T','L',50,68,24,26),('2','T','R',80,94,18,26),('3','H','R',160,174,18,26),('4','H','P',196,228,25,26),('5','L','F',45,65,10,28),('6','P','W',199,227,10,28),('7','R','B',78,176,26,28)]
ties.extend([(str(i),'T','L',x,x+10,y,26) for i,x,y in [(8,13,86),(9,24,105),(10,84,105),(11,95,86)]])
legs=[(49,69,'T'),(198,218,'H')]
def pad(x,y,w,h,label,rev=False):
 rec(x,y,w,h,'#ffe6a4','#b87938',.18)
 for i in range(1,int(w/2)):
  xx=x+i*2;line(xx,y,min(xx+h,x+w),y+min(h,x+w-xx),'#f1c575',.22)
 begin(x+w/2,y+h/2,1,-1 if rev else 1);txt(0,-1.14,label,3.16,'#633c20','bold','mid');end()
def fold(x,y,X,Y):
 line(x,y,X,Y,'#fffcf4',.52);line(x,y,X,Y,blue,.29,[1.55,.88])
def gardenfoot(a,b):
 clip([(a,0),(a,-8),(b,-8),(b,0)])
 rec(a,-8,b-a,8,'#719368');patch(a,-8,b-a,6.5,a,int((b-a)*1.26));end()
 rec(a,-8,b-a,8,None,ink,.2)
def tabs(k):
 for a,b in feet[k]:
  gardenfoot(a,b)
  fold(a,0,b,0)
def full(k,pts,fn,holes=[]):
 clip(pts,holes if not printing else [])
 fn()
 if printing:
  for n,j,m,a,b,h,r in ties:
   if j==k:
    if int(n)>7:
     rec(a,h-7,b-a,7,None,cream,.25);txt((a+b)/2,h-5,n,3.4,cream,'bold','mid')
    else:pad(a,h-(5 if n in ['5','6','7'] else 7),b-a,5 if n in ['5','6','7'] else 7,n)
 end()
 paint(trace(pts),None,'#493635',.25)
 for hole in holes:
  if printing:shape(hole,'#fffdf9',red,.3)
  else:shape(hole,None,'#662e31',.25)
 if printing:tabs(k)
def crown(k):
 # matching fold-cut windows at x=59
 rear=k=='T'
 x=59
 if rear:
  pts=[(10,0),(8,14,12,24,24,21),(26,29,35,25,40,23),(47,27,47,36,46,45),(45,56,37,60,26,66),(8,78,0,94,6,108),(9,118,16,121,22,120),(33,132,51,126,59,116),(68,129,88,130,96,120),(105,122,115,112,114,102),(117,88,104,74,91,66),(78,58,70,55,70,44),(70,34,76,29,79,30),(82,39,96,38,99,29),(99,0)]
 else:
  pts=[(36,0),(34,9,39,14,44,15),(49,22,49,37,46,45),(31,49,17,59,16,68),(6,69,2,84,8,92),(5,104,14,115,26,114),(39,123,50,114,59,105),(71,118,86,121,94,113),(107,113,114,102,109,91),(118,79,106,67,100,67),(96,55,81,51,72,46),(69,34,71,18,76,10),(76,0)]
 hole=hp(59,59 if rear else 57,52 if rear else 56,48 if rear else 46)
 def art():
  r=random.Random(746+int(rear))
  grad(0,0,120,130,'#723e3b','#b74759' if rear else '#983b48')
  # long curved bark sections and branch veins
  for j in range(32):
   u=r.uniform(-10,10);sx=59+u*1.8
   path([(sx,0),(59+u*.62,18,59+u*1.5,32,59+u*.96,48),(59+u,57,59+u*2.3,60,59+u*3,75)],r.choice(['#6b3535','#9c4d37','#bd7148','#4b2e2f','#df9856']),r.uniform(.18,1.1))
  for s in [-1,1]:
   for i in range(6):
    path([(59+s*7,17+i*3),(59+s*3,47,59+s*(21+i),52+i*2,59+s*(45-i*2),76+i*5)],'#542d34',2.2)
    path([(59+s*7,17+i*3),(59+s*3,47,59+s*(21+i),52+i*2,59+s*(45-i*2),76+i*5)],'#d78551',.48)
  pal=['#a31b39','#d12e4f','#c31d46','#e8495e','#a3254b','#f78981'] if rear else ['#d22c4c','#ec475b','#fa8682','#f9acaa','#d92449','#f7656f','#dc3c5b','#f7abb2','#b31c41']
  for i in range(620):
   xx=r.uniform(2,116);y=r.uniform(47 if not rear else 61,127)
   if (xx-59)**2/2704+(y-87)**2/1450<.28:continue
   w=r.uniform(3,8.5);a=r.uniform(-54,54)
   if i%6==0:leaf(xx,y,w*.95,a,'#9e6536')
   else:
    heart(xx+.35,y-.57,w,w*.94,'#8e253e',a,False)
    heart(xx,y,w,w*.94,r.choice(pal),a)
  for i in range(115):
   xx=r.uniform(0,118);y=r.uniform(51 if not rear else 63,128)
   bloom(xx,y,r.uniform(.5,2.3),r.choice(['#ffebdf','#ffc7c7','#ffc9bd']),xx)
  path(hole+[], '#f3b564',1.42)
  if rear:
   for a,b in [(5,39),(73,28)]:
    rec(a,0,b,36,'#3c6954');patch(a,0,b,34,a,172)
  rec(0,0,110,8,'#315c4f');patch(5,0,103,9,9,152)
  for j in range(7):
   u=37+j*6
   path([(59+(j-3)*2,24),(59+(j-3)*2,8,60+(j-3)*5,8,u,3)],'#57302e',2.5)
   path([(59+(j-3)*2,24),(59+(j-3)*2,8,60+(j-3)*5,8,u,3)],'#d48a54',.44)
  if printing:
   for y in [0,105 if not rear else 116]:line(59,y,59,y+(-2.4 if y else 2.4),blue,.48)
 full(k,pts,art,[hole])
def stream(rear):
 r=random.Random(12+int(rear))
 # meadow on both leaves
 grad(0,0,254,184,'#648e71','#d1cf93' if rear else '#83aa8a',102)
 for i in range(1700):
  x=r.uniform(0,254);y=r.uniform(0,184)
  oval(x,y,r.uniform(.3,4.9),r.uniform(.1,1.1),mix('#447b63' if y<74 else '#6a9574','#ecda98',r.uniform(0,.7)))
 def cen(y):return 127+((18*sin(y/32)-y*.11) if rear else 9*sin(y/17)-.12*y)
 def half(y):return 23+(y*.11 if not rear else -y*.108)
 for e,c in [(6,'#739775'),(3,'#cebd89'),(1,'#ebdaaa'),(0,'#3a8684')]:
  shape([(cen(y)+s*(half(y)+e),y) for s in [-1,1] for y in (range(185) if s<0 else range(184,-1,-1))],c)
 for j in range(16):
  s=1-j*.054
  shape([(cen(y)+p*half(y)*s+sin(y/8+j*.1)*1.55,y) for p in [-1,1] for y in (range(185) if p<0 else range(184,-1,-1))],mix('#367579','#98d6c2',j/16))
 for i in range(600):
  y=r.uniform(1,183);x=cen(y)+r.uniform(-.86,.86)*half(y)
  oval(x,y,r.uniform(.3,4.8),r.uniform(.06,.35),r.choice(['#c4e3c9','#629d98','#fff5ce','#529c98']))
 for i in range(39):
  y=r.uniform(1,183);x=cen(y)+r.choice([-1,1])*(half(y)+2)
  oval(x,y,4.9,2.25,'#5b7662');oval(x,y+.4,4.15,2.14,'#a69075');oval(x-.26,y+1.3,3.7,1.23,'#d4bd91')
 for i in range(1750):
  x=r.uniform(1,253);y=r.uniform(1,183)
  if abs(x-cen(y))<half(y)+4:continue
  leaf(x,y,r.uniform(1,3.4),r.uniform(-80,80),r.choice(['#a8b369','#487159','#c1bf68','#92b374']))
  if i%3==0:bloom(x,y,r.uniform(.53,1.68),r.choice(['#fff5dc','#ffdf99','#ffadc0','#e68278']))
 for s in [-1,1]:
  for i in range(29):
   y=r.uniform(12,179);x=cen(y)+s*(half(y)+r.uniform(6,14))
   if y>84 or rear:patch(x-3,y-2,6,4,i+1,14)
 for j in [2.6,4]:
  path([(j,0),(j,184-j),(254-j,184-j),(254-j,0)],'#f5d999',.37 if j==4 else .74)
 for x in [9,245]:
  for y in range(10,184,12):
   shape([(x-1,y),(x,y+2),(x+1,y),(x,y-2)],'#f5da98')
 if not rear:
  for i in range(17):
   a=r.uniform(75,153);y=r.uniform(80,171)
   heart(a,y,r.uniform(2,5),3.6,r.choice(['#e85e61','#ffc3be','#f48d8c']),r.uniform(-55,50))
 if printing:
  if rear:
   for a,b,k in legs:pad(a,12,b-a,8,'K')
  else:
   for k in feet:
    for a,b in feet[k]:
     pad(a,off[k],b-a,8,k,True);line(a,off[k],b,off[k],blue,.35)
def window(x,y,w,h,arched=False):
 begin(x,y)
 rec(-1.4,-1.4,w+2.8,h+2.8,'#996044','#ffe9b7',.46)
 rec(-.7,-.7,w+1.4,h+1.4,'#533934')
 grad(.25,.25,w-.5,h-.5,'#ffaf47','#fff6c3',18)
 for i in range(3):
  X=w*(i+.25)/3
  path([(X,0),(X+w*.33,h)],'#ffda7a',.4)
 for t in (.333,.667):
  line(w*t,0,w*t,h,'#945334',.8);line(0,h*t,w,h*t,'#945334',.8)
 rec(-2,-2.2,w+4,1.34,'#fcdfa1','#98442c',.23)
 if arched:
  for s in [-1,1]:
   u=-4.5 if s<0 else w+1.6
   rec(u,0,3,h,pine)
   for j in range(1,int(h)):line(u+.3,j,u+2.7,j,'#719581',.33)
 end()
def tiles(x1,x2,url,base):
 # shingled gable
 for i in range(19):
  y=base+i*3.1
  for j in range(15):
   x=x1+j*6.6+(i%2)*3.3-6.6
   shape([(x,y+5),(x+6.6,y+5),(x+6.6,y+.86),(x+5.8,y-1,x+.7,y-1,x,y+.86)],['#af483b','#bc5141','#a43e36','#c7573b','#c4644b'][(j*4+i*3)%5],'#702f2d',.28)
   line(x+.6,y+.68,x+5.6,y+.68,'#e88e5d',.26)
def house(k):
 rear=k=='H'
 if rear: pts=[(152,0),(152,29),(152,36,157,40,163,38),(161,45,168,54,173,51),(169,60),(180,67),(180,88),(190,88),(190,75),(205,98),(243,65),(244,59),(239,59),(239,31),(249,34,250,23,248,0)]
 else:pts=[(179,0),(179,26),(176,34,181,42,186,41),(185,51,191,55,197,51),(213,66),(238,44),(238,37),(233,37),(233,27),(242,34,248,28,248,18),(248,0)]
 def art():
  r=random.Random(15)
  rec(146,0,108,104,'#386b5b');patch(149,0,105,54,5,710)
  if rear:
   for j in range(130):
    x=r.uniform(150,180);y=r.uniform(26,55)
    bloom(x,y,r.uniform(.7,2.18),r.choice(['#d26179','#f5a69f','#f3ccbb','#fff1c0']))
   rec(180,60,10,28,'#cb8260')
   for y in range(60,88,3):
    line(180,y,190,y,'#f5bc8a',.42);line(184+y%2*2,y,184+y%2*2,y+3,'#f5bc8a',.46)
   rec(180,85,10,3,'#7b372d')
  x=205 if rear else 213;w=36 if rear else 25;h=98 if rear else 66;e=60 if rear else 39
  edge=[(x-w,e-1),(x-w,e+5),(x,h),(x+w,e+5),(x+w,e-1)]
  clip(edge);tiles(x-w,x+w,h,e-1);end()
  wall=[(x-w+4,0),(x-w+4,e),(x,h-12),(x+w-4,e),(x+w-4,0)]
  clip(wall);grad(x-w,0,w*2,h,'#cb8461' if rear else '#e4a778','#fff3c6')
  for i in range(0,h,3):line(x-w,i,x+w,i,'#be8861',.28)
  for xx in [x-w+6,x+w-6]:
   rec(xx-1,0,2,e,'#ffedbe')
  for j in range(6):line(x-w,1+j*2.5,x+w,1+j*2.5,'#985340',.55)
  end()
  for s in [-1,1]:
   line(x,h-10,x+s*w,e,'#713636',3.7);line(x,h-9,x+s*w,e+.4,'#fff1c6',1.41)
   for j in range(1,14):
    xx=j*w/14;yy=h-11-(h-10-e)*j/14;dot(x+s*xx,yy,.82,'#ffe9b4')
  if rear:
   for i in [183,200,217]:
    window(i,48,10,14)
    patch(i-1,44,12,1.7,i,28)
   dot(205,72,6.2,'#763f33','#fff3cc',1);dot(205,72,4.7,'#ffce69')
   for a in range(0,360,45):line(205,72,205+4.8*cos(radians(a)),72+4.8*sin(radians(a)),'#995638',.7)
   window(180,20,12,15)
  else:
   rec(206,0,14,32,'#faf0c2','#8b4a3c',.6,3)
   rec(207.3,1,11.5,29.5,'#285550',None,.4,2);window(210,18,6,9)
   rec(209,5,8,9,'#163f42','#d59954',.52);dot(216.9,16,1,'#ffcc73')
   window(195,19,7,11);window(224,19,7,11)
   heart(213,41,8,8,rose)
   for j in range(3):rec(203-j,4-j*1.6,20+2*j,1.45,'#ebc5a1','#714039',.23)
  for xx in ([173,233] if rear else [193,231]):
   for j in range(16):
    yy=j*1.8+7;leaf(xx+sin(yy),yy,3.4,(-1)**j*50,'#47795a')
    if j%2:bloom(xx+cos(yy)*2,yy,1.43,'#ef747b')
  for a,b in ([(147,33),(232,24)] if rear else [(175,28),(223,32)]):
   patch(a,0,b,15,10,112)
 full(k,pts,art)
def bridge(k):
 a=78;b=176;m=127
 pts=[(a,0),(96,0),(108,26,146,26,158,0),(b,0),(b,43),(175,48,169,48,168,44),(145,48,107,48,86,44),(84,48,79,48,78,43)]
 holes=[]
 for j in range(7):
  x=91+12*j;holes.append([(x-4.2,36),(x,32.1),(x+4.2,36),(x,39.9)])
 def art():
  rec(76,0,102,49,'#89392d')
  for i in range(6):
   for j in range(14):
    xx=72+j*8+4*(i%2)
    rec(xx,i*4.8,7.9,4.62,['#d3936e','#ad7153','#b87653','#d99975','#dfac84'][(i*4+3*j)%5],'#764634',.2,.54);line(xx+.5,i*4.8+4,xx+6.9,i*4.8+4,'#f5c89c',.34)
  for i in range(15):
   def pt(t,u):
    return (127+(32+u)*cos(pi*t),-2+(22+u)*sin(pi*t))
   shape([pt(i/15,0),pt((i+1)/15,0),pt((i+1)/15,5),pt(i/15,5)],'#ffdaa1' if i%2 else '#edb17e','#8b4f32',.34)
  path([(96,0),(108,26,146,26,158,0)],'#724131',1.45)
  rec(77,27,100,20,'#872c2b')
  for h,c,w in [(27,'#61282b',.88),(28,'#efaa62',.55),(30,'#ffdb8d',.32),(42,'#eab572',.45)]:
   line(a,h,b,h,c,w)
  path([(83,43),(106,47.8,149,47.8,171,43)],'#f4bd70',.67)
  for i in range(8):
   x=85+12*i
   line(x,29,x,43,'#461f2c',1.9);line(x,30,x,43,'#ec9a55',.62)
   for s in [-1,1]:
    path([(x,31),(x+s*4.8,29,x+s*4.9,33,x+s*2,33),(x+s*1.2,32,x+s*2.1,31.6,x+s*2.4,32.2)],'#ffd399',.39)
    path([(x,41),(x+s*4.8,43,x+s*4.9,39,x+s*2,39),(x+s*1.2,40,x+s*2.1,40.4,x+s*2.4,39.8)],'#ffd399',.39)
  for hole in holes:shape(hole,None,'#f5a957',1.3)
  for x in [82,172]:
   dot(x,43,2.25,'#f4ae58','#6e2c29',.47);dot(x-.3,43.45,1.18,'#fff3b8')
   patch(x-5,-1,10,5,int(x),40)
  if printing:
   for x in [78,173]:line(x,36,x+3,36,'#bce8ea',.53)
 full(k,pts,art,holes)
def flowers():
 pts=[(8,0),(8,11),(9,18,15,21,20,16),(23,26,30,26,34,20),(37,30,47,26,49,21),(54,25,60,22,62,17),(69,23,75,15,74,0)]
 def art():
  grad(7,0,69,29,'#184541','#95ab62')
  patch(7,0,67,20,44,316)
  for x,y in [(16,12),(24,6),(28,19),(34,11),(43,21),(52,14),(55,6),(67,13)]:
   for a in range(0,360,36):
    begin(x,y,1,1,a);oval(0,2.3,1,2.25,'#fff4dc','#ffd99a',.15);end()
   dot(x,y,1.57,'#d57633');dot(x,y+.25,1,'#ffcd58')
 full('F',pts,art)
def waltz():
 # two joined dancers, cut inward from the bottom gap using a pale outline
 pts=[(181,0),(181,12),(181,17,187,18,190,17),(189,25,190,31,189,36),(185,35,184,44,187,55),(188,59,192,59,195,60),(190,66,193,75,199,75),(204,76,208,70,206,63),(210,67,216,73,221,75),(226,76,225,68,227,64),(237,66,236,59,243,55),(244,51,237,50,233,51),(232,43,241,38,247,32),(247,27,237,25,234,23),(235,12),(244,19,246,10,245,0)]
 # external outline surrounding both, optional access to open area from center seam
 space=[(206,16),(204,33,208,42,206,53),(211,56,217,62,219,66),(220,60,215,58,220,52),(220,46,208,36,207,28),(210,25,215,23,218,23),(218,16)]
 def art():
  rec(178,0,75,80,'#ffe6c5')
  c='#252337';q='#453047'
  # partner in a suit
  shape([(191,16),(193,21),(192,39),(192,48),(190,39),(191,35),(189,34),(187,39),(188,53),(190,56),(196,58),(197,61),(194,65),(192.5,72,196,75,202,73),(205,72,205,71,203.6,69.6),(203.75,68),(204.8,66.4),(204,66),(204.1,65.4),(203.6,65.1),(203.9,64.6),(203.3,63.3,201.5,64.1,201,63.8),(201,60),(204,60),(212,66),(218,71),(221,73),(222,72),(219,68),(211,59),(204,54),(203,47),(205,39),(203,38),(204,31),(201,19),(204,17),(204,16),(199,16),(198,21),(199,31),(198,36),(197,29),(196,19),(198,17),(197,16)],c)
  shape([(196,59),(199,52),(202,60),(200,58)],cream)
  path([(193,55),(198,48),(196,41)],'#926352',.48)
  for y in [44,47,50]:dot(199,y,.36,'#d9aa71')
  heart(194,53,2.7,2.7,'#e86169')
  shape([(201,66),(203,66.8),(204,70),(202.5,70)],'#593640')
  # dress and raised arm
  shape([(218,15),(221,17),(222,25),(208.8,29),(211,32,214,41,222,45),(223,48),(220,51),(222,56),(220.5,68),(219.4,71),(221,73),(223,71),(224,58),(225.4,58),(225.4,58.5),(224,58.7),(223.8,60),(223,60.3),(224.1,61.5),(224.5,64.2,229,65.3,231,62),(231.8,59),(235,61,237,56,242,54),(239,54,238,54,236,55),(239,52.8),(236,52,233,54,231,55),(233,52),(227,54),(228,49),(229,46),(241,43,242,35,245,32),(241,28,232,25,229,26),(232,17),(234,16),(233,15),(229,15),(226,23),(225,17),(225,15)],c)
  shape([(223,45),(219,40,215,33,213,31),(218,29,237,27,243,33),(238,40,232,40,228,45)],q)
  for j in range(7):
   x=214+4.5*j;path([(225,45),((225+x)/2,36,x,34,x,31+.06*(x-226)**2/4)],'#8f5256',.32)
   bloom(x,31+.018*(x-226)**2,1.07,'#ffdda7',j*32)
  path([(226,50),(223,44,219,46,214,42)],c,1.6)
  path([(223,45),(226,44,227,45,229,46)],'#df6756',1)
  bloom(230,63,1.53,'#f46676');bloom(229,61.6,1.12,'#ffba77')
  rec(180,0,70,16,'#547f53')
  patch(180,0,70,12,82,187)
  for i in [185,207,216,239]:bloom(i,13,2.54,'#fff4dc')
  if printing:line(220.7,75,219,66,red,.46,[1,.7])
 full('W',pts,art,[space])
def tile(k):
 if k in 'TL':crown(k)
 elif k in 'HP':house(k)
 elif k in 'BR':bridge(k)
 elif k=='W':waltz()
 else:flowers()
def planks():
 rec(0,0,98,28,'#b36d40')
 for i in range(14):
  x=i*7;rec(x+.06,0,6.88,28,['#bc764c','#d18b55','#cc8450','#e2985c'][i%4],'#7f4437',.24)
  line(x+.5,0,x+.5,28,'#f0bb77',.43)
  for y in [2,26]:dot(x+3.5,y,.48,'#6b4139')
  for j in range(4):
   xx=x+1.4+j*1.34
   path([(xx,3+2*(i%3)),(xx+.3,12,xx-.6,19,xx+.28,24-i%4)],'#a65f3a',.13)
def pendant():
 rec(-1.4,13,2.8,23,'#a86544');line(0,14,0,36,'#f5ce82',.4)
 heart(0,0,21,20,'#b60f33')
 shape([(0,0),(-4,8,-5,22,0,16.2),(5,22,4,8,0,0)],'#f24b62')
 line(0,.6,0,16,'#ffb69d',.41)
def doc(p,size=landscape(letter)):
 global C
 C=canvas.Canvas(p,pagesize=size)
 C.setTitle('Rosewater Lane   /   A pop-up in three layers')
def start():
 C.scale(M,M);C.setLineCap(1);C.setLineJoin(1)
def eop():C.showPage()
def save():C.save()
def heading(n,title,sub):
 txt(12.7,199,'ROSEWATER LANE     /     CUT SHEET   0'+str(n),3.0,pine,'mono')
 txt(12.7,186,title,8.4,ink,'title');txt(12.7,177.8,sub,3.7,grey)
def mark(x,y,k,s):
 dot(x+3,y+1.04,3.3,pine);txt(x+3,y,k,3,cream,'bold','mid');txt(x+9,y,s,3.45,pine,'bold')
def footer(n,tip):
 line(12.7,21.6,266.7,21.6,'#d6cdba',.34)
 txt(12.7,14,tip,3.3,grey);txt(266.7,14,'%02d / 08'%n,3.2,pine,'mono','end')
def twig():
 r=random.Random(86)
 clip([(0,0),(10,0),(10,26),(0,26)])
 for j in range(33):
  heart(r.uniform(0,10),r.uniform(-3,26),r.uniform(3,6),r.uniform(3,6),r.choice(['#d3334e','#ffb4af','#ed6e78']),r.uniform(-30,30))
 for j in range(5):bloom(r.uniform(1,9),r.uniform(1,25),1.26)
 end()
def strip(i):
 n,j,m,a,b,h,l=ties[i-1];w=b-a
 if i==7:planks()
 elif i>7:
  rec(0,0,w,l,'#982545')
  twig()
 
 else:
  rec(0,0,w,l,['#975339','#557762','#557762','#996243','#3f6945','#487357'][i-1]);txt(w/2,l/2-1,n,3.45,cream,'bold','mid')
 sz=5 if i in [5,6,7] else 7
 for y,c,t in [(-sz,'#ffe6a4',n+'   A'),(l,'#dbecef',n+'   B')]:
  rec(0,y,w,sz,c);txt(w/2,y+sz/2-.96,t,2.64,ink,'bold','mid')
 rec(0,-sz,w,l+2*sz,None,ink,.25)
 for y in [0,l]:fold(0,y,w,y)
def kick():
 rec(0,-8,20,60,'#a9744b',ink,.24);rec(0,45,20,7,'#ffe6a4',ink,.23);rec(0,-8,20,8,'#dbecef',ink,.23)
 txt(10,47,'TOP',2.96,ink,'bold','mid');txt(10,-5,'FOOT',2.96,ink,'bold','mid')
 txt(10,22,'K',5,cream,'bold','mid')
 for y in [0,45]:fold(0,y,20,y)
def leafpiece(x,y,j):
 heart(x,y,15,16,['#ce1948','#fa8588','#f65767','#fba3ab'][j%4])
# Keep the central 18 mm of the flower panel solid through heights 24..31.
practice_flowers=[(-16,0),(-16,27),(-16,34,-11,38,-6,34),(-2,41,6,41,9,34),(14,37,16,32,16,26),(16,0)]
def practice():
 start()
 txt(11,201,'08   /   TRY THIS FIRST     •     Fold the blue line. Keep both halves joined.',3.39,pine,'bold')
 # 104 x 176, around fold y=108
 rec(12,20,104,176,'#fff9eb',ink,.25)
 for i in range(2):
  txt(64,186-i*152,['BACK','FRONT'][i],3.3,pine,'mono','mid')
  for x in [22,106]:
   heart(x,181-152*i,6,6,'#d55367')
 pad(54,120,20,8,'K');pad(47,88,34,8,'A');pad(48,62,32,8,'B')
 fold(12,108,116,108)
 for x in [18,110]:dot(x,108,1.4,blue)
 txt(64,46,'Practice garden',6,rose,'title','mid')
 txt(131,190,'One moving heart',7.7,ink,'title')
 txt(131,181,'Follow the practice pages in the guide.',3.62,grey)
 begin(164,113)
 shape([(-17,0),(-17,18),(-36,45,-15,67,0,55),(15,67,36,45,17,18),(17,0)],'#d64563','#70283b',.24)
 heart(0,26,31,23,'#ffacac');pad(-9,17,18,7,'1');gardenfoot(-17,17);fold(-17,0,17,0);end()
 mark(144,98,'A','Heart panel')
 begin(228,113);kick();end();mark(222,98,'K','Back leg')
 begin(148,48)
 shape(practice_flowers,'#507453',ink,.25)
 patch(-14,1,28,28,18,88)
 for x,y in [(-9,29),(1,33),(10,27)]:bloom(x,y,4.9,'#fff5cb')
 gardenfoot(-16,16);fold(-16,0,16,0);end()
 mark(132,30,'B','Flower panel')

 # practice dimensions are the same as link 1
 rec(191,30,27,53,'#ffffff')
 begin(194,46);strip(1);end()
 mark(190,30,'1','Link')
 for i,y in enumerate([74,66,58,50,42]):txt(230,y,['Cut the base,','two panels,','one leg and','one link. Keep','all tabs intact.'][i],3.37,grey)
 line(237.4,29,262.8,29,ink,.44);txt(250,23,'1 inch',3.1,grey,'bold','mid')
 txt(12,12,'PRACTICE ONLY    /    One sheet, single-sided. The white backs of the two panels face up as you glue them down.',3.18,grey)
 eop()

def kit():
 global printing
 printing=True;doc('Rosewater_Cut_Sheets.pdf')
 for i in range(2):
  start();txt(12.7,202.1 if not i else 10.8,'0'+str(i+1)+'     /     '+('FRONT     •     Spine along this edge     •     Keep the plant pattern facing up' if not i else 'BACK     •     Spine along this edge     •     Match the ends of the stream'),3.2,ink,'bold')
  begin(12.7,199.95 if not i else 15.95,1,-1 if not i else 1)
  clip([(0,0),(254,0),(254,184),(0,184)]);stream(i);end();rec(0,0,254,184,None,ink,.25);end()
  y=11.25 if not i else 202.5
  txt(12.7,y,'THE TEST BAR SHOULD MEASURE ONE INCH     /     Check the bar at right before trimming.     •     US Letter, landscape, actual size.',3.08,grey)
  line(241.3,y+1,266.7,y+1,ink,.45)
  for x in [241.3,266.7]:line(x,y-.36,x,y+2.31,ink,.35)
  txt(238.5,y,'1 inch',3.06,ink,'bold','end')
  eop()
 start();heading(3,'The back row','Keep the floral feet attached. The two blue ticks on T mark a temporary fold for cutting the heart opening.')
 begin(12.7,40);tile('T');tile('H');end()
 mark(25,27,'T','Tall tree');mark(177,27,'H','Cottage and orchard')
 footer(3,'Cut only the outside and the white heart. The gold rectangles stay on the paper.');eop()
 start();heading(4,'The middle row','Cut the crown, porch and rear rail separately. Each thin blue dash at a foot is a fold.')
 begin(12.7,42);tile('L');end()
 begin(10,40);tile('P');end()
 begin(66,122);tile('R');end()
 mark(27,27,'L','Second crown');mark(193,27,'P','Porch');mark(146,107,'R','Rear rail')
 footer(4,'Keep the paper above and below the diamonds. The open spaces are cut by folding the band once.');eop()
 start();heading(5,'The front row','Cut the arch from the bottom. To open the space between the dancers, snip down the red line from above.')
 begin(185,142);tile('F');end()
 begin(21,81);tile('B');end()
 begin(-151,80);tile('W');end()
 mark(204,125,'F','Daisies');mark(100,66,'B','Front rail');mark(30,64,'W','Waltz')
 begin(238,55);pendant();end();mark(218,44,'J','Pendant')
 txt(81,55,'Optional folded leaves',4.7,ink,'title')
 for j in range(11):
  heart(81+j*12.8,37,12,13,['#b61f42','#fa8081','#dc3552','#f8b4a8'][j%4])
  line(81+j*12.8,38,81+j*12.8,46.9,'#ffe7bc',.19,[.91,.6])
 txt(28,46,'Use them in pairs, or',3.6,grey);txt(28,40,'cut a few at a time.',3.6,grey)
 footer(5,'The pendant is one piece. Keep its narrow stem attached. Finish all cutouts before you start gluing.');eop()
 start();heading(6,'The moving parts','Cut out nine rectangles. Keep both colored ends on each one. Crease on the blue dashes, then reopen flat.')
 for x,i in [(14,1),(48,2),(78,3),(108,4),(156,5),(193,6)]:
  begin(x,132);strip(i);end()
  n,j,m,*_=ties[i-1]
  txt(x,117,n+'    '+j+' to '+m,3.39,ink,'bold')
 for x in [14,51]:
  begin(x,45);kick();end()
  txt(x,30,'K   /   Leg',3.38,ink,'bold')
 begin(92,53);strip(7);end();txt(92,39,'7    R to B    /    Plank deck',3.5,ink,'bold')
 txt(203,86,'A   /   Gold',4,ink,'bold');txt(203,79,'Glue the PRINT side',3.45,grey);txt(203,73.4,'to its numbered patch.',3.45,grey)
 txt(203,58,'B   /   Pale blue',4,ink,'bold');txt(203,51,'Glue the BLANK side',3.45,grey);txt(203,45.4,'to the next piece later.',3.45,grey)
 footer(6,'Keep the colored middle free of glue. The wide strip is the bridge deck. The two K legs are identical.');eop()
 start();heading(7,'A crown with real depth','These four links join the two heart outlines. For a quicker version, skip this page and use the trunk link alone.')
 for i in range(8,12):
  x=24+(i-8)*27
  begin(x,125);strip(i);end();txt(x+5,110,str(i),3.6,ink,'bold','mid')
 txt(140,154,'Four flowering branches',5.1,ink,'title')
 for j,st in enumerate(['Fold and attach these just like strip 1.','The four white boxes on T mark their places.','Glue 8 and 11 near the sides of the canopy.','Glue 9 and 10 near the top of the lobes.']):txt(140,143-7*j,st,3.8,grey)
 txt(20,91,'Extra heart leaves',5.2,ink,'title')
 txt(20,82,'Fold gently from the notch to the point. Glue just one half to the outer edge of the pink crown.',3.7,grey)
 for row in [0,1]:
  for j in range(14):
   xx=26+j*17.3;yy=57-row*23
   leafpiece(xx,yy,j+row)
 footer(7,'The leaves are optional. Keep them off the bridge, the pendant and the moving tabs.');eop();practice();save()
# texture planes (visible bounds, world axes) for the exact digital preview
bounds={'T':(3,0,114,129),'L':(3,0,113,123),'H':(150,0,101,100),'P':(175,0,75,68),'R':(77,0,100,49),'B':(77,0,100,49),'F':(6,0,71,31),'W':(178,0,71,78),'J':(-11,0,22,36),'deck':(0,0,98,28),'front':(0,0,254,184),'back':(0,0,254,184)}
bounds.update({'twig':(0,0,10,26)})
for j in range(4):bounds['leaf'+str(j)]=(-7.5,0,15,16)
for k in feet:
 for j,(a,b) in enumerate(feet[k]):bounds[k+str(j)]=(a,-8,b-a,8)
def textures():
 os.makedirs('tex',exist_ok=True)
 global printing
 printing=False;doc('tex/plates.pdf')
 for k,(x,y,w,h) in bounds.items():
  C.setPageSize((w*M,h*M));start();C.translate(-x,-y)
  if k in feet:tile(k)
  elif k=='deck':planks()
  elif k=='twig':twig()
  elif k.startswith('leaf'):leafpiece(0,0,int(k[-1]))
  elif k[0] in feet and k[-1].isdigit():gardenfoot(x,x+w)
  elif k=='J':pendant()
  else:stream(k=='back')
  eop()
 save();p=fitz.open('tex/plates.pdf')
 for page,k in zip(p,bounds):
  page.get_pixmap(matrix=fitz.Matrix(3.6,3.6),alpha=True).save('tex/'+k+'.png')
 json.dump([bounds,feet,off,ties,legs],open('model.json','w'))
if __name__=='__main__':
 kit();textures()
