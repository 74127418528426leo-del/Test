exec(open('check.py').read().split('for n,k')[0])
from math import *
# Open-book geometry, fixed x coordinates; yz cross-section in the bisector frame.
worst=0;reach=0
for a,b,k in legs:assert coverage(k,a,b,45,52)>.9999
for angle in range(181):
 sn=sin(radians(angle/2));cs=cos(radians(angle/2))
 n=np.array([-12*sn/45,sqrt(1-(12*sn/45)**2)])
 e=np.array([sn,cs])
 def pos(k,g):return off[k]*e+g*n
 for a,b,k in legs:
  peak=pos(k,45)
  worst=max(worst,abs(peak[0]),abs(np.linalg.norm(peak-12*np.array([-sn,cs]))-45))
 for i,k,j,a,b,h,l in ties:
  diff=pos(j,h)-pos(k,h)
  worst=max(worst,np.linalg.norm(diff-l*e))
  if angle==0:
   t=5 if i in ['5','6','7'] else 7
   assert min(coverage(k,a,b,h-t,h),coverage(j,a,b,h,h+t))>.999
 for k in feet:reach=max(reach,np.linalg.norm(pos(k,bounds[k][3])))
assert reach<184 and worst<1e-8
print('181 angles across 0 to 180 degrees; worst residual (mm)',worst,'bound on radial reach of standing sheets',reach)
for k in feet:
 for a,b in feet[k]:assert coverage(k,a,b,0,1)>.9999
for fn in ['Rosewater_Cut_Sheets.pdf','Rosewater_Guide.pdf']:
 doc=fitz.open(fn)
 print(fn,len(doc),doc[0].rect)
 for pg in doc:
  assert all(0<=b[0] and b[2]<=pg.rect.width and 0<=b[1] and b[3]<=pg.rect.height for b in pg.get_text('blocks'))
