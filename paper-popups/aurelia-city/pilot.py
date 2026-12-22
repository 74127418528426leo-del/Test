"""Small two-leaf practice build using the same root, link and drive dimensions."""
from printkit import Sheet,INK,TEAL,GOLD,PALE,TAB,DRIVE
from design import *
s=Sheet('10_Pilot')
s.page('Practice / cut two base leaves')
for side,y in enumerate((112,36)):
 x=20;s.rect(x,y,112,60,PALE,INK)
 def mark(l,b,r,t):s.rect(x+l,y+b,r-l,t-b,stroke=GOLD,lw=.25)
 for b in (2,10):
  for l,r in ((9,13),(23,27)):mark(l,b,r,b+TAB)
 for b in (27,51):
  for l,r in ((10,14),(98,102)):mark(l,b,r,b+TAB)
 mark(16,2,22,2+TAB)
 s.txt(x+2,y+54,'Leaf '+str(side+1),2.5,'Mono',TEAL)
 s.txt(x+32,y+2,'Spine edge',2,'Mono',TEAL)
s.txt(151,150,'Cut both rectangles.',3)
s.txt(151,143,'Tape the spine edges',3)
s.txt(151,136,'on the back.',3)
s.txt(151,118,'Gold marks show',3)
s.txt(151,111,'the glue positions.',3)
s.next()
s.page('Practice / wall pairs')
for side in range(2):
 for face in range(2):
  x=18+face*127;y=136-side*30
  # Plot wall, local x 8..104, h 0..6
  s.rect(x,y,96,6,'#91b3b5',None)
  for l,r in ((2,6),(90,94)):
   s.rect(x+l,y-TAB,r-l,TAB,PALE)
   s.line(x+l,y-TAB,x+r,y-TAB);s.line(x+l,y-TAB,x+l,y);s.line(x+r,y-TAB,x+r,y)
   s.line(x+l,y,x+r,y,TEAL,.22,[1,.6])
  s.line(x,y,x+2,y);s.line(x+6,y,x+90,y);s.line(x+94,y,x+96,y)
  s.line(x,y+6,x+96,y+6);s.line(x,y,x,y+6);s.line(x+96,y,x+96,y+6)
  s.txt(x,y+8,f'Plot {side+1} / '+('a' if face==0 else 'b'),2.2,'Mono',TEAL)
  xx=18+face*127;yy=51-side*26
  s.rect(xx,yy,20,28,'#b78d64')
  for l in (1,15):
   s.rect(xx+l,yy-TAB,4,TAB,PALE)
   s.line(xx+l,yy-TAB,xx+l+4,yy-TAB);s.line(xx+l,yy-TAB,xx+l,yy)
   s.line(xx+l+4,yy-TAB,xx+l+4,yy);s.line(xx+l,yy,xx+l+4,yy,TEAL,.22,[1,.6])
  s.line(xx,yy,xx+1,yy);s.line(xx+5,yy,xx+15,yy);s.line(xx+19,yy,xx+20,yy)
  s.line(xx,yy,xx,yy+28);s.line(xx,yy+28,xx+20,yy+28);s.line(xx+20,yy,xx+20,yy+28)
  s.txt(xx+23,yy+15,f'Root {side+1} / '+('a' if face==0 else 'b'),2.2,'Mono',TEAL)
s.next()
s.page('Practice / roofs, links and drives')
def strip(x,y,w,d,label):
 s.rect(x,y,w,d+2*TAB,PALE,INK)
 s.rect(x,y+TAB,w,d,'#91b3b5')
 for v in (y+TAB,y+TAB+d):s.line(x,v,x+w,v,TEAL,.22,[1,.6])
 s.txt(x,y+d+2*TAB+2,label,2,'Mono',TEAL)
for side in range(2):
 x=18+side*125
 strip(x,145,96,24,f'Plot roof {side+1}')
 strip(x,103,20,8,f'Root roof {side+1}')
 strip(x+30,103,4.5,17,f'Link {side+1}')
 strip(x+68,96,6,28,f'Drive {side+1}')
 s.txt(x+68+.2,96+.1,'O',1.2,'Mono')
 s.txt(x+68+.2,96+TAB+DRIVE+.1,'R',1.2,'Mono')
s.txt(18,66,'Fold both roof and link tabs down. Fold the drive tabs toward their attachment faces.',3)
s.txt(18,57,'Use the guide for the 28 mm drive and root placement. Test without the full city.',3)
s.next()
s.close()
