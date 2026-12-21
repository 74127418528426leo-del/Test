"""Aurora Alpine GT. All distances in mm. Axes run right and up the standing artwork."""
import sys,os,random,math,json
from math import *
sys.path.insert(0,'../rosewater')
import garden as g
from garden import (M,doc,start,end,begin,eop,save,txt,rec,line,dot,oval,path,shape,clip,grad,fold,heart,leaf,bloom,mix,pad,fitz)
navy='#102039'; midnight='#0b1c38'; dark='#121b28'; warm='#fff0bc'; light='#fffbee'; coral='#ed5043'; gold='#f7b95c'; red='#a31b32'; teal='#096965'; haze='#4b606e'
feet={'S':[(20,81),(173,234)],'V':[(20,81),(173,234)],'C':[(45,71),(183,209)],'D':[(45,71),(183,209)],'L':[(46,70)],'R':[(184,208)]}
off={'S':12,'V':34,'C':55,'D':87,'L':102,'R':102}
legs=[(39,59,'S'),(195,215,'S')]
# id, origin, follower, x0, x1, hinge height, span, visible material
links=[('1','S','V',28,60,42,22,'ivy'),('2','S','V',194,226,42,22,'ivy'),
 ('3','V','C',45,71,24,21,'stone'),('4','V','C',183,209,24,21,'stone'),
 ('5','C','D',40,88,39,32,'trunk'),('6','C','D',92,148,25,32,'cabin'),
 ('7','C','D',152,211,39,32,'hood'),('8','D','L',48,68,20,15,'axle'),('9','D','R',186,206,20,15,'axle')]
tabsz=6
bounds={'S':(3,0,248,151),'V':(3,0,248,122),'C':(14,0,225,73),'D':(14,0,225,54),'L':(36,0,44,42),'R':(174,0,44,42),'front':(0,0,254,184),'back':(0,0,254,184)}
for n,k,j,a,b,z,l,skin in links:bounds[skin]=(0,0,b-a,l)
for k,fs in feet.items():
 for i,(a,b) in enumerate(fs):bounds[k+str(i)]=(a,-8,b-a,8)
printing=False
def star(x,y,r,c='#e3f5ee'):
 shape([(x,y+r),(x+.18*r,y+.18*r),(x+.8*r,y),(x+.18*r,y-.18*r),(x,y-r),(x-.18*r,y-.18*r),(x-.8*r,y),(x-.18*r,y+.18*r)],c)

def skyline():
 # Overlapping luminous bands, painted as solid ribbons for reliable PDF output.
 r=random.Random(318)
 grad(0,0,254,151,'#36558b','#101635',112)
 for j,(lo,hi) in enumerate([('#286d9a','#4affbf'),('#236f92','#71e4e9'),('#263b80','#b998ed')]):
  for q in range(28):
   t=q/28; yy=78+j*9+q*.65
   pts=[(0,yy),(38,yy+20,66,yy+23,106,yy+14),(164,yy-4,194,yy+51,254,yy+28),
        (254,yy+28.76),(194,yy+51.76,164,yy-3.24,106,yy+14.76),(66,yy+23.76,38,yy+20.76,0,yy+.76)]
   shape(pts,mix(lo,hi,(sin(t*pi)**.72)*.76))
 # Delicate filaments run along the broad curtains of light.
 for j in range(5):
  y=88+j*6.25
  path([(0,y),(38,y+20,66,y+23,106,y+14),(164,y-4,194,y+51,254,y+28)],mix('#348aab','#91ead1',j/24),.16)
 for i in range(420):
  x=r.uniform(4,250);y=r.uniform(71,150)
  if i%29==0:star(x,y,r.uniform(.75,1.8),'#e6f8ee')
  else:dot(x,y,r.uniform(.08,.34),r.choice(['#aad9fc','#e3f7f2','#adb9ec']))
 dot(177,113,11,'#a9cce0');dot(177.7,113.4,9.8,'#eef4df')
 for j in range(12):
  x=r.uniform(170,184);y=r.uniform(108,118)
  dot(x,y,r.uniform(.1,.47),'#d0dfd5')
 # Uneven alpine ridges with snowfields, shadow faces and thin rock seams.
 ridges=[
  ([( -18,73),(9,91),(25,79),(52,105),(69,83),(89,98),(108,78),(131,102),(151,83),(175,96),(194,76),(214,104),(232,82),(254,99),(273,76)],54,'#446492','#7296af','#b8d2df'),
  ([(-15,59),(13,78),(29,66),(43,86),(56,70),(77,92),(98,65),(120,84),(137,66),(158,87),(172,69),(196,83),(211,63),(230,91),(245,70),(269,83)],40,'#28486e','#527594','#a2c4d1'),
  ([(-18,41),(5,56),(19,47),(34,65),(48,50),(66,62),(84,46),(102,63),(118,46),(145,61),(165,47),(185,65),(204,50),(222,64),(242,48),(269,60)],27,'#1b3656','#365675','#799fac')]
 for points,base,shade,mid,snow in ridges:
  shape([(points[0][0],0)]+points+[(points[-1][0],0)],shade)
  for i in range(1,len(points)-1,2):
   lx,ly=points[i-1];x,y=points[i];rx,ry=points[i+1]
   cx=x+(rx-x)*.29
   shape([(lx,ly),(x,y),(cx,base-2),(lx-2,base)],mid)
   shape([(x,y),(rx,ry),(rx+1,base),(cx,base-2)],mix(shade,mid,.27))
   # Unequal snow tongues follow the lit face and fall into gullies.
   t=r.uniform(.30,.51)
   shape([(lx,ly),(x,y),(x+(rx-x)*t,y+(ry-y)*t),
          (x+2,y-(y-base)*.34),(x-.9,y-(y-base)*.21),
          (x+(lx-x)*.56,y+(ly-y)*.56)],snow)
   path([(x,y),(x+2,y-5,cx-2,base+10,cx,base)],mix(mid,snow,.37),.29)
   for j in range(5):
    v=(j+1)/7
    xx=x+(cx-x)*v;yy=y+(base-y)*v
    line(xx,yy,xx+(rx-x)*.18,yy-2.7,mix(shade,mid,.55),.19)
 grad(0,0,254,30,'#0e2949','#427792',28)
 for i in range(135):
  x=r.uniform(0,254);y=r.uniform(1,28)
  line(x,y,x+r.uniform(.4,4),y+.1,'#83bdce',.16)
 # Fine double frame follows the printed arch.
 for d in (0,1.8):
  path([(5+d,40),(5+d,101,65+d,146-d,127,146-d),(189-d,146-d,249-d,101,249-d,40)],'#76e1dc' if not d else '#b5a8da',.35 if not d else .18)

def fir(x,y,h):
 begin(x,y,h/30)
 rec(-.48,0,.96,9,'#395066')
 for i in range(6):
  y0=3.5+i*3.65;w=8.2-i*.98
  shape([(-w,y0),(0,y0+10),(w,y0),(w*.48,y0+1),(.1,y0-.4),(-w*.4,y0+.8)],'#164656')
  shape([(-w,y0+.5),(0,y0+10),(w*.78,y0+2.6),(w*.2,y0+4.1),(-w*.1,y0+3),(-w*.32,y0+4.2)],'#a0cbd4')
 end()
def chalet(x,y,w,h):
 begin(x,y)
 rec(0,0,w,h,'#35546d','#112841',.38)
 rec(0,0,w*.24,h,'#213d5c')
 for j in range(1,5):line(0,h*j/5,w,h*j/5,'#668495',.24)
 shape([(-2,h),(w*.5,h+7),(w+2,h),(w,h-1.6),(0,h-1.6)],'#244664','#142f4a',.45)
 shape([(-2,h+.5),(w*.5,h+7.5),(w+2,h+.5),(w*.72,h+2),(w*.5,h+5),(w*.29,h+2)],'#c0d9dc')
 for j in range(2):
  for i in range(4):
   xx=w*(.16+i*.215);yy=3+j*(h-5)/2
   rec(xx,yy,w*.13,4.8,'#e9a753','#193a53',.34)
   rec(xx+.35,yy+.35,w*.13-.7,3.9,'#ffd483')
   line(xx+w*.065,yy,xx+w*.065,yy+4.8,'#754f48',.27)
 end()
def town():
 # Continuous snowy ridge with lodge and observatory, printed detail inside the edge.
 grad(0,0,254,121,'#193a57','#4e7c97',65)
 for j in range(24):
  x=j*12-10
  shape([(x,38),(x+10,65+12*sin(j*1.7)),(x+24,38)],'#527c97')
  shape([(x+4,48),(x+10,65+12*sin(j*1.7)),(x+15,50),(x+10,55)],'#a5c5d0')
 for x,y,w,h in [(8,38,25,22),(30,39,28,48),(59,39,25,20),(169,39,23,20),(204,38,31,23)]:
  chalet(x,y,w,h)
 # Observatory under a faceted dome.
 rec(183,39,27,43,'#496b80','#193149',.45)
 rec(182,79,29,3,'#c6dadd','#233b56',.48)
 shape([(183,82),(183,92,191,101,196.5,102),(203,101,210,92,210,82)],'#688b9d','#172f49',.6)
 for x in [188,192,196.5,201,205]:
  path([(x,82),(x,92,196.5,100,196.5,102)],'#c1d9de',.43)
 for x in (189,196,203):
  rec(x,43,3.4,9,'#ffd080','#26465c',.45)
 for x,y,h in [(5,35,27),(16,35,20),(70,37,24),(87,36,18),(103,35,15),(149,35,18),(162,35,22),(224,35,27),(242,35,29)]:
  fir(x,y,h)
 rec(0,0,254,39,'#294762')
 for j in range(8):
  y=j*4.5
  for i in range(34):
   x=i*8+(j%2)*4-4
   rec(x,y,7.8,4.25,['#4d6b82','#56738a','#38566e','#698596'][(i+2*j)%4])
   line(x,y+4.1,x+7.5,y+4.1,'#8aa5b1',.2)
 for j in range(15):
  x=3+j*17
  rec(x,26,2.2,8,'#183448');dot(x+1.1,34,1.6,'#ffb960');dot(x+1.1,34,1.0,'#fff2ba')
 line(0,38,254,38,'#d3ebeb',.9)
 for j in range(60):
  x=4.2*j;line(x,37,x+2,37,'#8cbdc9',.25)
def wheel(x,y,R=20):
 begin(x,y,R/20)
 for rad,col in [(20,'#102039'),(19.45,'#1c344d'),(18.2,'#324b60'),(17.6,'#0d2137'),(15.3,'#81b4c7'),(14.7,'#c8e4e9'),(13.2,'#2a536c'),(12.5,'#e1af60'),(11.9,'#142d43'),(9.4,'#436c81')]:
  dot(0,0,rad,col)
 for j in range(48):
  begin(0,0,1,1,j*7.5)
  line(0,17.5,1.0,19.1,'#668092',.24);end()
 for j in range(10):
  begin(0,0,1,1,j*36)
  shape([(-1.2,3),(1.3,3),(3.6,11.2),(1.5,11.6)],'#a3dbe0','#214862',.28)
  line(.4,4,2.2,10.7,'#fff1c4',.34);end()
 dot(0,0,4.6,'#163954','#e4b85e',.53)
 star(0,0,2.8,'#ffe2a1');end()
def auto(back):
 # Wide low nose at right, high rear aerofoil at left, faceted canopy.
 grad(12,0,230,73,'#112c56','#198e9c',70)
 if back:
  shape([(15,53),(58,50),(76,46),(72,41),(18,46)],'#123653','#83cbd0',.5)
  line(18,51,62,49,'#ffc85d',1.1)
  # Panoramic canopy with an amber reflected horizon.
  shape([(70,45),(88,66),(119,71),(140,65),(165,47),(147,41)],'#123651','#a9e3e7',.85)
  shape([(75,46),(91,64),(117,68),(132,64),(113,45)],'#296d91')
  shape([(116,46),(135,63),(142,61),(158,48)],'#48a2b4')
  shape([(88,64),(117,68),(125,66),(98,61)],'#a8dce1')
  path([(75,47),(91,65),(118,69),(140,64),(162,48)],'#f9d576',.75)
  for i in range(7):
   line(94+i*2.4,58+i*.34,104+i*2.4,63+i*.32,'#89c9d8',.32)
 # Lower body, layered reflections and side sill.
 shape([(14,18),(16,47),(48,49),(73,46),(94,44),(136,44),(164,48),(208,48),(235,36),(240,22),(236,13),(207,9),(44,9)],'#165274','#10283f',.6)
 shape([(17,43),(51,47),(78,43),(100,38),(151,41),(190,46),(230,35),(208,34),(151,35),(97,33),(57,38),(19,38)],'#54c3c5')
 shape([(16,33),(52,39),(95,31),(149,32),(189,39),(235,33),(237,24),(209,28),(161,23),(103,19),(48,27),(15,23)],'#1a7390')
 shape([(15,20),(58,24),(106,17),(157,19),(209,26),(238,25),(234,16),(186,13),(106,10),(44,13)],'#143a60')
 path([(17,41),(48,46,68,41,94,37),(134,34,163,43,190,44),(210,45,225,38,236,34)],'#f5cc70',1.05)
 path([(17,42),(48,47,68,42,94,38),(134,35,163,44,190,45),(210,46,225,39,236,35)],'#e2f5eb',.37)
 path([(22,19),(77,16,99,11,153,17),(192,22,215,22,235,21)],'#40b6c1',1.3)
 path([(87,38),(90,22),(142,20),(150,34)],'#113e5b',.65)
 rec(97,34,11,1.25,'#d9e7df',None,r=.5)
 for j in range(5):
  x=153+j*2.8
  line(x,26,x+3.4,33,'#123851',1.15);line(x+.4,26,x+3.8,33,'#8bdddc',.39)
 for x in (58,196):
  path([(x-23,15),(x-23,45,x+20,49,x+23,15)],'#102f4c',3.4)
  path([(x-23,16),(x-23,46,x+20,50,x+23,16)],'#82d4d6',.85)
  dot(x,19,21.4,'#10263d')
 rec(15,22,12,7,'#102d49','#8ddbe1',.35,r=2)
 rec(16,24,8,2.5,'#f64d50',None,r=1)
 shape([(222,37),(235,32),(238,27),(226,29)],'#082842','#9acbd4',.45)
 for i in range(4):
  line(225+i*2.2,34-i*.7,227+i*2.2,30.5-i*.7,'#ffebaa',.8)
 txt(120,23,'A U R O R A',3.0,'#e4e7ce','bold','mid')
 for x in (58,196):wheel(x,19,20.3)
 if not back:
  shape([(131,44),(136,48),(143,48),(146,45),(137,43)],'#285b79','#c0e6e1',.55)
  line(136,47,142,47,'#e5f5de',.52)
def outline(k):
 if k=='S':return [(5,0),(5,43),(5,101,65,146,127,146),(189,146,249,101,249,43),(249,0)]
 if k=='V':return [(5,0),(5,63),(10,68),(17,68),(20,74),(30,78),(30,87),(44,94),(60,87),(60,71),(70,75),(82,65),(90,55),(101,49),(117,46,139,46,160,49),(169,60),(178,67),(183,64),(183,82),(185,92,192,101,196.5,102),(203,101,208,92,210,84),(210,72),(224,77),(238,67),(249,63),(249,0)]
 if k in 'CD':
  bot=[(236,15),(220,12),(212,12,211,3,209,0),(183,0),(179,2,178,9,173,11),(81,11),(76,10,75,2,71,0),(45,0),(40,4,41,11,34,13),(15,16)]
  top=[(15,21),(16,28),(15,52),(20,55),(58,51),(66,47)]
  if k=='C':top+=[(71,46),(87,66),(118,72),(140,66),(165,48)]
  else:top+=[(85,46),(105,43),(129,45),(134,50),(143,50),(146,45),(165,48)]
  return top+[(202,51,221,49,230,40),(234,35,230,25,234,21),(237,20)]+bot
 x=58 if k=='L' else 196
 return [(x-12,0),(x-25,8,x-25,29,x-12,37),(x-5,42,x+5,42,x+12,37),(x+25,29,x+25,8,x+12,0)]
def pavement(x,y,w,h,floral=False):
 rec(x,y,w,h,'#2b4760')
 for j in range(int(h/4)+1):
  for i in range(int(w/12)+2):
   xx=x+i*12-6*(j%2);yy=y+4*j
   rec(xx,yy,11.7,3.75,['#456078','#536f85','#3d5772','#344d68','#62798b'][(i*3+j*2)%5],None,r=.35)
   line(xx+.6,yy+3.3,xx+10.8,yy+3.3,'#7c9faf',.22)
def panel(k):
 pts=outline(k);clip(pts)
 if k=='S':skyline()
 elif k=='V':town()
 elif k in 'CD':auto(k=='C')
 else:
  rec(0,0,254,45,navy);wheel(58 if k=='L' else 196,19,21)
 end()
 shape(pts,None,navy,.32)
 if printing:
  for n,j,f,a,b,h,l,skin in links:
   if j==k:pad(a,h-tabsz,b-a,tabsz,n)
  for a,b in feet[k]:
   rec(a,-8,b-a,8,None,navy,.26)
   clip([(a,-8),(a,0),(b,0),(b,-8)]);pavement(a,-8,b-a,8,k in 'SV');end()
   fold(a,0,b,0)
def base(back):
 clip([(0,0),(254,0),(254,184),(0,184)])
 if back:
  grad(0,0,254,184,'#285d73','#101e3c')
  r=random.Random(714)
  for i in range(440):
   x=r.uniform(5,249);y=r.uniform(3,181)
   if i%14==1:star(x,y,1.63,gold)
   else:dot(x,y,r.uniform(.13,.45),warm)
  for x in [20,234]:
   for a in range(0,360,15):
    begin(x,135,1,1,a);line(0,4,0,13,gold,.17);star(0,16,.72);end()
  for y in (112,161):
   line(71,y,183,y,'#e19764',.26);star(65,y,2,gold);star(189,y,2,gold)
  txt(127,141,'Aurora',14,warm,'it','mid')
  txt(127,126,'A L P I N E    G T',4.35,gold,'bold','mid')
  if printing:
   for a,b,k in legs:pad(a,12,b-a,8,'K')
 else:
  pavement(0,0,254,184)
  for j in (39,50,81,119):
   line(0,j,254,j,'#c29471',.56)
  grad(0,117,254,67,'#16324b',midnight)
  for x in [0,195]:
   fir(x+14,119,36);fir(x+29,119,26);fir(x+42,119,40)
  for j in [22,232]:
   for n in range(5):
    x=j+12*sin(n*4);y=133+n*8;star(x,y,2.2,gold)
  rec(48,128,158,43,light,gold,.8,7)
  rec(50,130,154,39,None,'#d29153',.35,6)
  for x in (54,200):star(x,149,2.5,red)
  if printing:
   for k in feet:
    for a,b in feet[k]:
     pad(a,off[k],b-a,8,k,True);line(a,off[k],b,off[k],g.blue,.35)
 for t in (2.0,3.2):path([(t,0),(t,184-t),(254-t,184-t),(254-t,0)],gold,.37)
 end();rec(0,0,254,184,None,navy,.25)
def skinart(skin,w,l):
 clip([(0,0),(w,0),(w,l),(0,l)])
 if skin=='ivy':pavement(0,0,w,l,True)
 elif skin in ('stone','axle'):pavement(0,0,w,l)
 elif skin=='cabin':
  grad(0,0,w,l,'#19496d','#56c1c3',38)
  shape([(0,0),(w*.35,l),(w*.58,l),(w*.24,0)],'#70cfd0')
  shape([(w*.52,0),(w*.87,l),(w,l),(w*.68,0)],'#a6ded6')
  for y in (1,l-1):line(0,y,w,y,'#e3b96e',.7)
 else:
  grad(0,0,w,l,'#16516f','#50bfc2',38)
  shape([(0,0),(w*.63,l),(w*.88,l),(w*.25,0)],'#87d7d0')
  for y in (1,l-1):line(0,y,w,y,'#ffd681',.65)
  if skin=='trunk':
   for y in (5,10,16,22,28):line(2,y,w-2,y,'#173f60',.65)
   line(3,3,3,l-3,'#e5bc73',1.1);line(w-3,3,w-3,l-3,'#e5bc73',1.1)
  else:
   for x in range(5,int(w)-3,4):
    line(x,4,x+2,l-4,'#153f60',1.2);line(x+.4,4,x+2.4,l-4,'#b9e5df',.4)
 end()
def strip(i):
 n,k,f,a,b,h,l,skin=links[i-1];w=b-a
 skinart(skin,w,l)
 for y,t,co in [(-6,'A','#ffdc8c'),(l,'B','#b5e4ea')]:
  rec(0,y,w,6,co);txt(w/2,y+1.88,n+' '+t,3.1,navy,'bold','mid')
 rec(0,-6,w,l+12,None,navy,.28)
 fold(0,0,w,0);fold(0,l,w,l)
def kick():
 rec(0,-8,20,60,'#2e4658',navy,.25);rec(0,45,20,7,'#ffdc8c');rec(0,-8,20,8,'#b5e4ea')
 for y,t in [(46.9,'TOP'),(-5,'FOOT')]:txt(10,y,t,3,navy,'bold','mid')
 txt(10,21,'K',5,warm,'bold','mid')
 fold(0,0,20,0);fold(0,45,20,45)
def head(n,t):
 txt(13,201,'AURORA ALPINE GT     /     0'+str(n)+'    •    '+t,3.55,navy,'bold')
 line(241.3,202,266.7,202,navy,.45)
 for a in (241.3,266.7):line(a,200.5,a,203.5,navy,.46)
 txt(238,201,'1 inch',3,navy,'bold','end')
def caption(x,y,k,s):
 dot(x+3,y+1.27,3.2,navy);txt(x+3,y+.2,k,3.2,warm,'bold','mid');txt(x+8,y,s,3.44,navy,'bold')
def finish(s):
 txt(13,11.2,s,3.3,haze);eop()
def make():
 global printing
 printing=True;doc('Aurora_Cut_Sheets.pdf');g.C.setTitle('Aurora Alpine GT   /   Six cut sheets')
 for back in (False,True):
  start();head(1+int(back),'BACK PAGE     /     Spine at the bottom' if back else 'FRONT PAGE     /     Spine at the top')
  begin(12.7,15.95 if back else 199.95,1,1 if back else -1);base(back);end()
  finish('Trim only the outer rectangle. Match the two spine edges and tape the blank side of the seam.')
 start();head(3,'S    /    The aurora above the pass');begin(12.7,36);panel('S');end()
 caption(14,20,'S','Keep both feet below the sky. The two gold pads take links 1 and 2.')
 finish('Follow the curved edge around the sky. Leave the aurora and mountains printed.')
 start();head(4,'V    /    The alpine station');begin(12.7,60);panel('V');end()
 caption(14,40,'V','Cut around the town as one piece. Keep the two tiled feet.')
 finish('Turn at the roof corners. Leave the dome ribs, windows and trees printed. Fold each foot on its blue line.')
 start();head(5,'C + D    /    The two sides of the sports coupe')
 begin(12.7,111);panel('C');end();begin(12.7,36);panel('D');end()
 caption(14,96,'C','Far side with glass canopy');caption(14,20,'D','Near side with mirror and side sill')
 finish('Cut the continuous outside edges, including the two wheel feet on each side. Keep every wheel attached.')
 start();head(6,'Hinges    /    Cut nine strips, two rear legs and two separate wheels')
 for x,y,i in [(15,164,1),(55,164,2),(95,164,3),(128,164,4),(161,164,8),(189,164,9),(15,101,5),(76,101,6),(145,101,7)]:
  begin(x,y);strip(i);end()
  n,a,b,*rest=links[i-1]
  txt(x,y-11.7,n+'   '+a+' to '+b,3.33,navy,'bold')
 for x in [218,244]:
  begin(x,127);kick();end()
 for x,k in [(25,'L'),(91,'R')]:
  begin(x-(58 if k=='L' else 196)+22,40);panel(k);end()
  caption(x,24,k,'Left wheel' if k=='L' else 'Right wheel')
 txt(151,70,'Five layers in motion',6.5,navy,'title')
 for j,s in enumerate(['Keep the colored ends on every strip.','Blue dashed lines are folds.','Gold A glues print to print.','Pale blue B glues blank to blank.','Leave the middle free to swing.']):
  txt(151,58-7.3*j,s,3.69,haze)
 finish('Label the blank backs of the wheels L and R. The two legs marked K are interchangeable.')
 save()
def export():
 global printing
 printing=False;os.makedirs('tex',exist_ok=True);doc('tex/parts.pdf')
 for k,(x,y,w,h) in bounds.items():
  g.C.setPageSize((w*M,h*M));start();g.C.translate(-x,-y)
  if k in feet:panel(k)
  elif k in ['front','back']:base(k=='back')
  elif k[0] in feet and k[-1].isdigit():pavement(x,-8,w,h,k[0] in 'SV')
  else:skinart(k,w,h)
  eop()
 save()
 with fitz.open('tex/parts.pdf') as pdf:
  for p,k in zip(pdf,bounds):p.get_pixmap(matrix=fitz.Matrix(3.45,3.45),alpha=True).save('tex/'+k+'.png')
 with open('model.json','w') as f:json.dump([bounds,feet,off,links,legs],f,indent=2)
if __name__=='__main__':make();export()
