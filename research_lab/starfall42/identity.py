"""Starfall-specific reference tracking. Coordinates use a normalized 190x285 canvas."""
import cv2 as cv,numpy as np
POINTS=[
[(81,58,20)],[(82,60,12)],[(94,98,15)],[(81,102,9),(129,93,10)],[],
[(49,77,12)],[(76,111,18),(139,81,19)],[(85,80,10)],[(104,106,12),(22,111,8)],[],
[(90,109,10),(24,161,11)],[(128,104,18),(42,62,9)],[],[(59,101,14),(100,127,14)],[(79,74,22)],
[(153,90,12),(71,80,10)],[(101,99,12),(48,75,11)],[],[(73,75,12)],[(69,83,20),(99,55,21)]]
class Guard:
 def __init__(self,ref,shot,zoom=1):
  self.ref=ref;self.points=[]
  h,w=ref.shape[:2]
  for x,y,r in POINTS[shot]:
   x,y=int((.5+(x/190-.5)*zoom)*w),int((.5+(y/285-.5)*zoom)*h)
   a,b=int(r*w/190*zoom),int(r*h/285*zoom)
   if min(x-a,y-b,w-x-a,h-y-b)<0 or min(a,b)<10:continue
   patch=ref[y-b:y+b,x-a:x+a]
   v,u=np.mgrid[-1:1:complex(2*b),-1:1:complex(2*a)]
   alpha=np.clip((1-u*u-v*v)*3,0,1).astype(np.float32)
   self.points.append((patch,alpha,x,y))
 def apply(self,frame):
  h,w=frame.shape[:2];scores=[]
  for patch,alpha,x,y in self.points:
   b,a=alpha.shape;b//=2;a//=2
   l,t=max(0,x-2*a),max(0,y-2*b)
   region=frame[t:y+2*b,l:x+2*a]
   def gray(im):return cv.GaussianBlur(cv.cvtColor(im,cv.COLOR_BGR2GRAY),(5,5),1.2)
   s=cv.matchTemplate(gray(region),gray(patch),cv.TM_CCOEFF_NORMED)
   _,q,_,(dx,dy)=cv.minMaxLoc(s);scores.append(round(q,3))
   if q<.81:continue
   roi=frame[t+dy:t+dy+2*b,l+dx:l+dx+2*a]
   # Keep the original contours only where local colors and pose agree.
   diff=cv.GaussianBlur(cv.absdiff(roi,patch).mean(2).astype(np.float32),(0,0),max(2,a*.09))
   weight=(alpha*np.clip((65-diff)/37,0,1)*min(1,(q-.81)/.11))[:,:,None]
   roi[:]=np.rint(roi*(1-weight)+patch*weight).astype(np.uint8)
  return frame,scores
