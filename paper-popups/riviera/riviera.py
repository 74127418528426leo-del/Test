"""Moonrise Motor Club. All distances in mm. Axes run right and up the standing artwork."""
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
def star(x,y,r,c=warm):
 shape([(x,y+r),(x+r*.19,y+r*.16),(x+r*.79,y),(x+.14*r,y-.14*r),(x,y-r),(x-.15*r,y-.14*r),(x-.79*r,y),(x-.18*r,y+.17*r)],c)
def lights(x,y,w,drop):
 pts=[(x+w*i/32,y-drop*sin(pi*i/32)) for i in range(33)]
 path(pts,'#3b2b3e',.43)
 for u,v in pts[::2]:
  dot(u,v-.69,.83,'#fc982d');dot(u,v-.64,.54,'#ffffc6')
def frieze(x,y,w,c):
 line(x,y,x+w,y,c,.38);line(x,y+2,x+w,y+2,c,.24)
 for i in range(floor(w/5)):
  j=x+2+i*5;shape([(j-1.3,y+1),(j,y+1.85),(j+1.3,y+1),(j,y+.15)],c)
def skyline():
 r=random.Random(235)
 grad(0,0,254,151,'#c57075','#19254b',116)
 grad(0,45,254,105,'#fc9668','#282764',97);grad(0,90,254,62,'#6e467e','#09183f',65)
 # gold crescent framing the deep twilight sky
 for i in [0,2.2,3.2]:
  path([(6+i,14),(6+i,180-1.38*i,248-i,180-1.38*i,248-i,14)],'#f7bd70',.46 if i==0 else .20)
 for i in range(250):
  x=r.uniform(4,250);y=r.uniform(64,151);a=r.random()
  if a<.12:star(x,y,r.uniform(.65,1.8))
  else:dot(x,y,r.uniform(.06,.38),r.choice([warm,'#b1def2','#e8d4ff']))
 for x,y,w in [(64,120,26),(100,140,14),(189,114,20),(91,106,12)]:
  shape([(x,y),(x+w,y+.31*w),(x,y-.28)],'#ffe3b4');star(x,y,1.55)
 for i in range(24):
  dot(143,114,24-.38*i,mix('#5e4281','#fbaf72',i/24))
 dot(143,114,14.6,'#ffeda0');dot(143,114,13.95,'#fff7d2')
 for i in range(10):
  a=r.random()*pi*2;d=r.uniform(0,10);dot(143+d*cos(a),114+d*sin(a),r.uniform(.52,2.4),'#ffedbc')
 # softly lit streaks and distant peaks
 for i in range(49):
  x=r.uniform(8,246);y=r.uniform(69,109)
  oval(x,y,r.uniform(3,19),r.uniform(.12,.61),mix('#e78d8c','#eadaae',r.random()*.48))
 for j,cc in enumerate(['#965178','#684374','#253764']):
  pts=[(0,0),(0,65)]
  for i in range(19):
   x=15*i;y=r.uniform(83,99)-j*11
   pts.extend([(x-6,y-r.uniform(4,11)),(x,y)])
  shape(pts+[(270,0)],cc)
  for i in range(2,len(pts),2):
   x,y=pts[i+1];shape([(x-6,pts[i][1]),(x,y),(x+3,y-4),(x-.4,y-2.2),(x-3.2,y-5)],mix(cc,'#ffd69f',.34))
 # bay
 grad(0,0,254,57,'#103754','#539dad')
 for i in range(920):
  y=r.uniform(0,56.8);x=r.uniform(5,249)
  oval(x,y,r.uniform(.15,3.8),r.uniform(.045,.24),r.choice(['#3f7a99','#83b7bd','#14476c','#62b8b8']))
 for i in range(125):
  y=r.uniform(1,56);x=143+r.gauss(0,7.7-y*.078)
  oval(x,y,r.uniform(.65,4.86),r.uniform(.07,.34),r.choice([warm,'#efa167','#ffde77']))
 for x,y,q in [(103,50,.52),(151,46,.78),(122,48,1.05)]:
  begin(x,y,q);shape([(-9,1),(8,1),(5,-1.5),(-6,-1.5)],navy)
  line(0,1,0,24,navy,.48)
  shape([(-.6,23),(-.6,2),(-9,2)],'#fff2c4');shape([(1,19),(6,12,7,6,9,2),(1,2)],'#f4a172');shape([(0,24),(7,22),(0,21)],coral);end()
 for x,y in [(28,103),(81,120),(164,102),(55,90),(203,82)]:
  path([(x-3,y),(x-1.4,y+.2,x-.7,y-.2,x,y-1.4),(x+1,y+.5,x+2,y,x+3.4,y+.9)],navy,.62)
def cypress(x,y,h):
 begin(x,y,h/30)
 rec(-.42,0,.84,8,'#55323c')
 shape([(-.2,30),(-2.9,19,-6.2,1,0,2),(4,3,2.5,19,-.2,30)],'#0c3740')
 for i in range(14):
  u=1.9*cos(i*1.9);leaf(-.5,4+i*1.36,2.86,u*19,'#296353' if i%2 else '#577d53')
 end()
def villa(x,y,w,h,wall,roof,levels=3):
 begin(x,y)
 rec(0,0,w,h,wall);rec(0,0,w*.18,h,mix(wall,navy,.46));rec(w*.93,0,w*.07,h,'#8b4741')
 rec(-.62,h-1.6,w+1.24,2.6,navy);rec(-.76,h-1,w+1.52,1.34,roof)
 shape([(-1,h),(w*.23,h+4),(w*.74,h+4),(w+1,h)],roof)
 line(w*.21,h+4,w*.77,h+4,'#ffd286',.5)
 for i in range(levels):
  v=h-5-i*(h-3)/levels
  for j in range(3):
   u=w*(.3+j*.24)
   rec(u-w*.071,v-3,w*.14,4.7,'#3b2b40',None,r=.48)
   if (j+2*i+round(x))%6:rec(u-w*.05,v-2.5,w*.101,3.8,'#ffdc78',None,r=.35)
   line(u,v-3,u,v+1.5,'#71373d',.28)
   line(u-w*.09,v-3,u+w*.09,v-3,cream,.42)
   if i%2:
    for p in [-1,1]:rec(u+p*.089*w-.32,v-2,.64,3.5,teal)
  if i%2==0:
   line(w*.2,v-1.6,w*.9,v-1.6,navy,.4)
   for j in range(12):line(w*(.2+.062*j),v-3.41,w*(.2+.062*j),v-1.7,navy,.26)
   line(w*.18,v-3.65,w*.94,v-3.65,cream,.8)
 end()
cream=warm
def roses(x,y,w,h,seed):
 r=random.Random(seed)
 for i in range(int(w*2.1)):
  u=x+r.random()*w;v=y+r.random()*h;leaf(u,v,r.uniform(2.1,4),r.uniform(-70,70),r.choice([teal,'#156657','#295241','#4b996b','#708b51']))
  if i%3==0:bloom(u,v,r.uniform(.48,1.4),r.choice(['#ff8c81','#f03d53','#fab749','#ffd7bd']),u)
def town():
 r=random.Random(209)
 rec(0,0,254,123,'#184348')
 for i in range(160):dot(r.uniform(4,250),r.uniform(35,99),r.uniform(2,8),r.choice(['#174c4e','#306657','#36655a']))
 for x,h in [(12,37),(22,46),(59,58),(77,43),(183,54),(193,42),(252,48),(66,44)]:cypress(x,48,h)
 for a in [(22,59,18,39,'#ffad77'),(51,56,17,30,'#e7b462'),(68,46,15,22,'#f9987d'),(171,41,21,28,'#efbb95'),(187,51,23,32,'#e37952'),(208,46,25,38,'#f8b05e'),(231,40,17,22,'#fa8171')]:
  villa(*a,'#983b46',3 if a[3]>25 else 2)
 # tiled bell tower with inlaid clock
 rec(31,50,21,55,'#ffcd84');rec(31,52,5,52,'#c16a4e');rec(49,50,3,55,'#e69961')
 for h in (77,94,105):rec(29.8,h-1,23.4,2,'#7f4046');line(30,h,53,h,warm,.5)
 for x in (36,41.5,47):
  rec(x-1.58,96,3.16,7,navy,None,r=1.5);rec(x-.9,97.2,1.8,3.6,gold)
 dot(41.5,86,6.4,navy,gold,.66);dot(41.5,86,5.2,warm)
 for i in range(12):
  u=i*pi/6;dot(41.5+4.45*sin(u),86+4.45*cos(u),.32,red)
 path([(39,88.5),(41.5,86),(45,87.6)],navy,.7)
 shape([(29,105),(41.5,119),(54,105)],'#a43d45')
 for i in range(6):line(41.5,118,31+i*4,105,'#f28957',.4)
 for a in [(4,29,18,34,'#da7565'),(20,28,24,42,'#ef814f'),(43,29,19,37,'#ffc270'),(61,26,21,26,'#ef8f83'),(80,24,17,24,'#eda877'),(167,21,18,32,'#e9897b'),(185,24,19,38,'#eac785'),(204,25,19,25,'#97c2aa'),(224,27,26,26,'#ffe4a1')]:
  villa(*a,'#993844',3 if a[3]>30 else 2)
 for x in [84,238,164,24,64,214]:cypress(x,29,21+(x%4)*3)
 # lighthouse
 rec(207,67,14,23,'#f8e2bb');rec(207,76,14,6,coral);rec(207,86,14,5,coral)
 rec(206,90,16,2,navy);rec(208,92,12,9,gold);rec(209,93,10,6,'#fff1ad')
 for j in [208,212,216,220]:line(j,92,j,101,navy,.58)
 shape([(205,100),(214,107),(223,100)],'#be3542');line(205,100,223,100,navy,1.4)
 for x in [112,138]:
  path([(x,40),(x,49)],'#152433',.88)
  dot(x,49,2.3,gold);dot(x,49,1.39,light)
 lights(98,44,59,7)
 rec(0,0,254,32,'#785765')
 # quay
 for i in range(5):
  for j in range(34):
   x=j*8.45+(i%2)*4-5;y=i*5.1
   rec(x,y,8.34,4.93,r.choice(['#9b655c','#b17f71','#83636a','#bf846d']),navy,.15,.54)
 for j in range(18):
  x=6+j*14.1;rec(x,0,10,18,navy,None,r=4.8);rec(x+1.1,0,8,16,'#245666',None,r=3.8)
 rec(0,25,254,2.4,'#f2bf84');rec(0,28,254,6,navy)
 for x in range(0,254,4):line(x,27,x,34,'#daa469',.44)
 line(0,34,254,34,gold,.72)
 for x in [6,66,152,206]:lights(x,35,42,6)
 for x in [0,69,139,217]:roses(x,24,35,10,int(x)+3)
 roses(2,1,250,6,320)
def wheel(x,y,R=20):
 begin(x,y,R/20)
 for rad,c in [(20,navy),(19.5,'#172033'),(18.2,'#2c3747'),(17.45,'#0c1929'),(16.3,'#ffe9c2'),(15.9,'#fff6dd'),(12.6,'#d4c2a4'),(12.1,navy),(11.6,'#cb8a4f'),(11.1,'#2f4250')]:dot(0,0,rad,c)
 for j in range(48):
  begin(0,0,1,1,j*7.5)
  line(0,17.9,.66,19.24,'#576070',.22)
  line(-2.6,4,0,11,warm,.24);line(2.6,4,0,11,'#aaa7a4',.26);dot(0,11.15,.28,'#fee8aa');end()
 dot(0,0,7.4,gold,navy,.44);dot(0,0,6.61,'#7e4252')
 for j in range(12):
  begin(0,0,1,1,j*30);dot(0,5.5,.51,warm);end()
 dot(0,0,4.6,navy,gold,.56);star(0,0,3.37,gold);end()
def metal(x,y,w,h):
 rec(x,y,w,h,navy,None,r=h*.45)
 rec(x+.24,y+.33,w-.48,h*.71,'#bfcdd4',None,r=h*.3);line(x+.6,y+.7*h,x+w-.6,y+.7*h,light,h*.19)
def auto(back):
 # The same two wheel stations occur on both sides of the convertible.
 grad(13,0,229,77,'#510e2a','#bb2739')
 if back:
  # cabin with leather piping
  rec(62,41,73,29,'#431f31')
  for x,y in [(78,47),(113,45)]:
   rec(x-6,y-11,26,27,'#782e27',gold,.5,4)
   rec(x-3,y-8,21,23,'#da7647',warm,.5,3)
   for i in range(7):
    line(x+i*2.3,y-4,x+i*2.3,y+13,'#9b4734',.65)
    line(x+i*2.3+.52,y-4,x+i*2.3+.52,y+13,'#edb873',.3)
   rec(x-3,y+13,21,3,'#a75232',warm,.28,1)
  # windscreen and gold steering wheel
  oval(140,47,7,11,navy,gold,1);oval(140,47,4.8,8,'#bc6d41')
  line(135,52,145,42,gold,1.1)
  shape([(140,70),(146,70),(167,44),(154,44)],'#a4dae0',navy,.83)
  path([(141,70),(146,70),(166,45)],warm,1.25)
  line(145,67,157,48,'#fff6ca',1.6)
  shape([(26,42),(60,52),(75,47),(95,45),(126,41),(162,46),(221,45),(238,35),(238,0),(14,0),(14,43)],'#840f23')
 # red body
 ytop=45 if back else 52
 clip([(12,0),(241,0),(241,49),(190,52),(166,50),(147,42),(100,44),(70,51),(16,50)])
 grad(12,0,230,ytop,'#5e0d2a','#f94237',58)
 shape([(15,37),(42,49,66,49,101,35),(129,31,187,45,227,40),(224,36),(160,33,116,28,82,31),(19,35)],'#ee3732')
 shape([(15,28),(80,21,111,9,161,32),(187,40,213,43,238,34),(236,29),(211,36,189,35,169,25),(109,2,60,19,15,25)],'#850c26')
 path([(18,36),(70,30,111,29,182,39),(204,42,216,40,223,39)],'#590b20',1.7)
 path([(18,36.4),(70,30.4,111,29.4,182,39.4),(204,42.4,216,40.4,223,39.4)],'#ffd892',.95)
 path([(18,36.6),(70,30.6,111,29.6,182,39.6),(204,42.6,216,40.6,223,39.6)],'#fff9ce',.35)
 path([(17,47),(78,53,84,37,140,41),(170,43,190,52,231,43)],'#ff9565',1.32)
 metal(73,12,109,3.6);line(73,16.6,177,16.6,'#fa7554',.63)
 path([(96,42),(91,16,98,17,121,17),(151,17),(154,33,152,43,152,43)],'#6c1424',.64)
 metal(100,37,12,1.9)
 for j in range(5):
  line(155+2.47*j,23,158+2.47*j,31,navy,1.32);line(155.6+2.47*j,23,158.6+2.47*j,31,'#f9b672',.46)
 for x in [58,196]:
  path([(x-22,15),(x-24,47,x+24,51,x+22,15)],'#670e28',4.5)
  path([(x-23,15),(x-24,48,x+24,52,x+23,15)],'#ff9576',1.56)
  path([(x-23,15),(x-24,48,x+24,52,x+23,15)],'#ffe7ae',.53)
  dot(x,19,21.7,'#1e1525')
 metal(14,16,21,5);metal(218,15,22,5.7)
 rec(18,28,5,11,'#ffd384',navy,.5,1.5);rec(18.4,31,3,7,red,None,r=.7)
 for x in (224,):
  oval(x,34,7.3,7.6,'#6e1025',navy,.45)
  oval(x+.8,34,5.9,6.6,'#fbc46e',warm,.68);oval(x+1,34,4.3,5.5,'#ffefb8')
  for i in [-2,0,2]:line(x+i,30,x+i,38,'#daa453',.28)
 for i in range(4):line(224,22.3+1.2*i,231,22.3+1.2*i,navy,.73)
 txt(124,23,'Riviera',5.35,'#ffe4b2','it','mid')
 for s in [-1,1]:
  line(124+s*12,25,124+s*20,25,gold,.36);star(124+s*19,25,1.2,warm)
 end()
 for x in [58,196]:wheel(x,19,20.3)
 if not back:
  path([(34,45),(73,46,93,38,131,41),(158,43,185,53,221,45)],'#ffe3ae',.8)
  path([(140,42),(138,48)],navy,1.32)
  oval(138,48,4,2.23,navy,warm,.44);oval(137.8,48,2.9,1.45,'#b9dae3')
def outline(k):
 if k=='S':return [(5,0),(5,43),(5,101,65,146,127,146),(189,146,249,101,249,43),(249,0)]
 if k=='V':return [(5,0),(5,59),(14,64),(20,61),(20,85),(30,89),(30,105),(41.5,119),(53,105),(53,88),(59,94),(62,87),(68,85),(69,71),(76,74),(87,64),(87,56),(97,51),(97,45),(118,40,136,40,163,45),(174,70),(186,74),(186,83),(197,89),(205,88),(206,100),(214,107),(222,100),(223,87),(234,82),(234,65),(249,59),(249,0)]
 if k in 'CD':
  bot=[(236,15),(220,12),(212,12,211,3,209,0),(183,0),(179,2,178,9,173,11),(81,11),(76,10,75,2,71,0),(45,0),(40,4,41,11,34,13),(15,16)]
  top=[(15,21),(18,25),(18,52),(38,46,55,51,66,49)]
  if k=='C':top+=[(73,49),(71,64,75,65,86,65),(95,65,96,60,96,45),(108,44),(106,61,108,63,120,63),(134,63,133,56,133,51),(141,55),(150,52),(139,70),(146,71),(165,49)]
  else:top+=[(94,44,112,42,134,43),(132,53,144,54,143,44),(166,49)]
  return top+[(202,51,221,49,230,40),(234,35,230,25,234,21),(237,20)]+bot
 x=58 if k=='L' else 196
 return [(x-12,0),(x-25,8,x-25,29,x-12,37),(x-5,42,x+5,42,x+12,37),(x+25,29,x+25,8,x+12,0)]
def pavement(x,y,w,h,floral=False):
 rec(x,y,w,h,'#263549')
 for j in range(int(h/4)+1):
  for i in range(int(w/10)+2):
   xx=x+i*10-5*(j%2);yy=y+4*j
   rec(xx,yy,9.7,3.7,['#4b4f65','#565668','#45495e','#363c54','#655969'][(i*3+j*2)%5],None,r=.55)
   line(xx+.6,yy+3.4,xx+8.9,yy+3.4,'#987865',.22)
 if floral:roses(x,y,w,h*.8,50)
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
  grad(0,0,254,184,'#964b65','#0f1d3d')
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
  txt(127,141,'Moonrise',14,warm,'it','mid')
  txt(127,126,'M O T O R    C L U B',4.35,gold,'bold','mid')
  if printing:
   for a,b,k in legs:pad(a,12,b-a,8,'K')
 else:
  pavement(0,0,254,188)
  for j in (39,50,81,119):
   line(0,j,254,j,'#c29471',.56)
  grad(0,117,254,67,'#16324b',midnight)
  for x in [0,195]:
   roses(x,118,59,51,x)
  for j in [22,232]:
   for n in range(5):
    x=j+12*sin(n*4);y=133+n*8;heart(x,y,6,6,coral,20*cos(n*3))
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
  rec(0,0,w,l,'#552433')
  for x in [1,28]:
   rec(x,1,25,l-2,'#aa4d35',gold,.55,2)
   for i in range(7):
    rec(x+2+i*3,3,2.65,l-6,'#d98b54','#713636',.26,1.23)
   for y in [4,l-4]:line(x+.5,y,x+24.5,y,'#f3c579',.56)
 else:
  grad(0,0,w,l,'#982437','#f05037',30)
  for y in (2,l-2):line(0,y,w,y,'#fca47a',.45)
  if skin=='trunk':
   for x in [7,39]:metal(x,4,2.8,l-8)
   for y in [6,12,18,24]:metal(5,y,w-10,1.6)
  else:
   for x in [6,9,12,15,18,21]:
    for y in [5,19]:line(x,y,x+2,y+8,navy,.98);line(x+.48,y,x+2.48,y+8,gold,.52)
   metal(0,15,w,1.65);star(w-7,16,3.5,light)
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
 txt(13,201,'MOONRISE MOTOR CLUB     /     0'+str(n)+'    •    '+t,3.55,navy,'bold')
 line(241.3,202,266.7,202,navy,.45)
 for a in (241.3,266.7):line(a,200.5,a,203.5,navy,.46)
 txt(238,201,'1 inch',3,navy,'bold','end')
def caption(x,y,k,s):
 dot(x+3,y+1.27,3.2,navy);txt(x+3,y+.2,k,3.2,warm,'bold','mid');txt(x+8,y,s,3.44,navy,'bold')
def finish(s):
 txt(13,11.2,s,3.3,haze);eop()
def make():
 global printing
 printing=True;doc('Moonrise_Cut_Sheets.pdf');g.C.setTitle('Moonrise Motor Club   /   Six cut sheets')
 for back in (False,True):
  start();head(1+int(back),'BACK PAGE     /     Spine at the bottom' if back else 'FRONT PAGE     /     Spine at the top')
  begin(12.7,15.95 if back else 199.95,1,1 if back else -1);base(back);end()
  finish('Trim only the outer rectangle. Match the two spine edges and tape the blank side of the seam.')
 start();head(3,'S    /    The bay at dusk');begin(12.7,36);panel('S');end()
 caption(14,20,'S','Keep both feet below the skyline. The two gold pads take links 1 and 2.')
 finish('Follow the single curved edge around the sky. Leave the moon, mountains and boats printed.')
 start();head(4,'V    /    The waterfront');begin(12.7,60);panel('V');end()
 caption(14,40,'V','Cut around the town as one piece. Keep the two tiled feet.')
 finish('Turn the sheet at the roof corners. Leave windows, lamps and arches printed. Fold each foot on its blue line.')
 start();head(5,'C + D    /    The two sides of the convertible')
 begin(12.7,111);panel('C');end();begin(12.7,36);panel('D');end()
 caption(14,96,'C','Far side with seats and windshield');caption(14,20,'D','Near side with mirror and chrome trim')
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
 txt(151,70,'Five layers, one motion',6.5,navy,'title')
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
