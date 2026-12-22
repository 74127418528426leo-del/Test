"""Enlarged placement maps for the actual tree nets."""
from printkit import *
parts,fl,wa,de,dr,tr,tn,sk,ac,trees,fruits,boughs=prepare()
c=canvas.Canvas(str(OUT/'Tree_Placement_Maps.pdf'),pagesize=landscape(letter))
c.setTitle('Tree of Life | placement maps')
for ti,(p,coords,root,scale) in enumerate(trees):
 header(c,'Tree placement map',p.name+'  /  enlarged view, not a cutting sheet',ti+1)
 # Draw the printed face in its original orientation.
 x,y=14,34;factor=1.12/scale
 c.saveState()
 im=p.im.convert('RGB');buf=BytesIO();im.save(buf,'JPEG',quality=94);buf.seek(0)
 c.clipPath(path(c,[[tuple(np.array(q)*factor) for q in p.out]]+
    [[tuple(np.array(q)*factor) for q in h] for h in p.holes],x,y),stroke=0,fill=0,fillMode=0)
 c.drawImage(ImageReader(buf),x*mm,(PH-y-p.h*factor)*mm,p.w*factor*mm,p.h*factor*mm)
 c.restoreState()
 def mark(q,label,col):
  xx=x+q[0]*scale*factor;yy=y+q[1]*scale*factor
  c.setFillColor(col);c.circle(xx*mm,(PH-yy)*mm,1.55*mm,fill=1,stroke=0)
  txt(c,xx+2,yy-1,label,6,'Helvetica-Bold','#203c40')
 for j,(_,layer,sign,site) in enumerate(boughs):
  if layer!=ti:continue
  dx,yy,vx,vy=site
  mark((60+sign*dx,yy),'B%02d'%(j+1),'#e3b661')
  v=unit2(np.array([sign*vx,vy]));u=np.array([sign*v[1],-abs(v[0])])
  a=np.array([60+sign*dx,yy]);b=a+v*8
  c.setStrokeColor('#e3b661');c.setLineWidth(1)
  line(c,x+a[0]*scale*factor,y+a[1]*scale*factor,x+b[0]*scale*factor,y+b[1]*scale*factor)
 if ti==0:
  for j in range(12):
   sign=1 if j<6 else -1;dx,yy=FRUIT_POS[j%6]
   mark((60+sign*dx,yy),'F%02d'%(j+1),'#8ebfc7')
 txt(c,166,37,'READ THE MAP',12,'Play')
 for j,t in enumerate(['The root is at the top, as printed.',
  'Gold dots mark bough hinges.',
  'Gold lines show branch direction.',
  'Blue dots mark fruit centers.' if ti==0 else 'This layer has boughs only.',
  '',
  'Place the gold foot on its mark.',
  'The branch extends along the line.',
  'Fold the ridge and lift the face.',
  '',
  'The map is enlarged. Use the',
  'actual-size pattern to cut parts.']):
  txt(c,166,49+j*6,t,9)
 c.showPage()
c.save()
