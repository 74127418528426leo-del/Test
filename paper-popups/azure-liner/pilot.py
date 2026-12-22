"""Three-sheet full-scale test section using the same four-bar and bay dimensions."""
from printkit import *
s=Sheet('Pilot')
s.page('Trial 1 / base leaves')
s.txt(15,188,'Cut both rectangles. Join the 100 mm edges with flexible tape.',3.2,'Bold')
for name,x,sg in [('REAR',25,1),('FRONT',150,-1)]:
 y=48;w=100;h=100
 s.rect(x,y,w,h,PALE,INK);s.txt(x+5,y+47,name,4,'Bold',TEAL)
 spine=y if sg==1 else y+h
 s.txt(x,y+h+5,'b = 0 spine' if sg==-1 else 'b increases upward',2.8,'Mono')
 for b in ([2] if sg==1 else [2,18]):
  yy=spine+sg*b
  for xx in ([44] if sg==1 else [5,85]):
   ww=12 if sg==1 else 10
   s.rect(x+xx,min(yy,yy+sg*3),ww,3,stroke=GOLD,lw=.35)
 s.line(x,spine,x+w,spine,TEAL,.4,[1,.7])
s.txt(15,27,'Gold pads are glue areas. Front b increases downward and rear b increases upward.',2.8)
s.next()
s.page('Trial 2 / wall panels')
s.txt(15,188,'Cut the walls and their feet. Fold the feet toward +b.',3.2,'Bold')
for name,y,h,b in [('ROOT',131,40,2),('OUTER',43,72,18)]:
 x=28;s.rect(x,y,100,h,PALE,INK)
 for z in [5,85]:
  s.rect(x+z,y-3,10,3,PALE,INK);s.line(x+z,y,x+z+10,y,TEAL,.24,[1,.7])
 s.txt(x+6,y+h-7,name+'  b='+str(b),3,'Bold',TEAL)
 for h1 in ([29,37] if b==2 else [29,37,53,67]):
  s.line(x,y+h1,x+100,y+h1,GOLD,.28,[1,.7])
 s.txt(x+105,y+h-5,'h = '+str(h),2.8,'Mono')
s.txt(140,130,'Root drive W tab',3,'Bold');s.txt(140,124,'h = 28 to 31, x = 44 to 56',2.7,'Mono')
s.txt(140,100,'Outer bay W tabs',3,'Bold');s.txt(140,94,'h = 53 to 56 and 67 to 70',2.7,'Mono')
s.txt(140,72,'View the printed faces',2.8);s.txt(140,67,'from the -b side.',2.8)
s.txt(140,50,'Deck tabs attach at',2.8);s.txt(140,45,'h = 29-32 and 37-40.',2.8)
s.next()
s.page('Trial 3 / links and bay')
s.txt(15,188,'Cut the links. Fold dashed lines and use flexible hinges.',3.2,'Bold')
for y,h in [(153,32),(119,40)]:
 x=25;s.rect(x,y,100,22,PALE,INK);s.rect(x,y+3,100,16,'#d1b995')
 for v in [3,19]:s.line(x,y+v,x+100,y+v,TEAL,.24,[1,.7])
 s.txt(x+103,y+9,'D h='+str(h),2.8,'Mono')
x,y=25,64;s.rect(x,y,12,34,PALE,INK)
for v in [3,31]:s.line(x,y+v,x+12,y+v,TEAL,.24,[1,.7])
s.txt(x+16,y+19,'Z drive',3,'Bold');s.txt(x+16,y+13,'28 mm between folds',2.7,'Mono')
x,y=145,125;w=9.5
for i,k in enumerate('FRC'):
 xx=x+i*14
 if k=='R':
  s.rect(xx,y,w,11,'#537f8e',INK);s.txt(xx+1,y+4,'R',2.5,'Bold','white' if False else INK)
 else:
  s.rect(xx,y,w,12,PALE,INK);s.rect(xx,y+3,w,6,'#d1b995' if k=='F' else '#e8e6da')
  for v in [3,9]:s.line(xx,y+v,xx+w,y+v,TEAL,.24,[1,.7])
  s.txt(xx+.3,y+.5,k,1.8,'Mono')
s.txt(x,y+18,'Bay F / R / C',2.8,'Bold')
s.txt(x,103,'Span 6 mm, rail 11 mm',2.7,'Mono')
s.txt(140,91,'Bay at x = 65 to 74.5',2.7,'Mono')
s.txt(15,41,'Glue feet to base. Link walls with both decks. Attach Z to rear and root.',2.8)
s.txt(15,35,'Fit F down/up and C up/down at the outer wall and rail. Test slowly.',2.8)
s.txt(15,25,'See Guide.pdf pages 3-4 for the full bay and drive instructions.',2.8, 'Sans',TEAL)
s.next();s.close()

