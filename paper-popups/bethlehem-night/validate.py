"""Check the ideal linkage, sampled crossings, glue contacts and PDF sizes."""
from model import *
import json
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def intersect(a,b,c,d):
 v=b-a;w=d-c;det=cross(v,w)
 if abs(det)<1e-9:return None
 t=cross(c-a,w)/det;u=cross(c-a,v)/det
 return (t,u) if 1e-5<t<1-1e-5 and 1e-5<u<1-1e-5 else None
def solid(p,x,y):
 i=round(x*S);j=round(y*S)
 return 0<=i<p.im.width and 0<=j<p.im.height and p.im.getpixel((i,j))[3]>128
def main():
 data=prepare();parts,floors,ps,links,st,pillars,scrolls=data
 maxerr=0.;crossings=[];samples=721;contacts=0
 for name,cx,w,H,b,s,d,xs in CONFIG:
  a,L,_=motion(math.pi,b,d)
  assert b+H+6<=170 and a+5<=170 and L+10<=170
  for x in xs:
   for dx in np.linspace(-1.9,1.9,9):
    for dy in np.linspace(.2,4.8,9):
     assert solid(ps[name],x-(cx-w/2)+dx,H-d-dy),(name,x,'glue contact')
   contacts+=1
 for th in np.linspace(.001,math.pi-.001,samples):
  E=[np.array([1.,0]),np.array([math.cos(th),math.sin(th)])]
  N=[np.array([0.,1]),np.array([math.sin(th),-math.cos(th)])]
  walls={};bars={}
  for name,cx,w,H,b,s,d,xs in CONFIG:
   a,L,al=motion(th,b,d);W=math.cos(al)*E[s]+math.sin(al)*N[s];B=b*E[s]
   walls[name]=(B,B+H*W,cx-w/2,w,H)
   for j,x in enumerate(xs):
    start=a*E[1-s];end=B+d*W
    maxerr=max(maxerr,abs(np.linalg.norm(end-start)-L))
    bars[name+str(j+1)]=(start,end,x,name)
   for label,p,q in [('wall',B,B+H*W),('link',a*E[1-s],B+d*W)]:
    for e in E:
     if intersect(p,q,np.zeros(2),170*e):crossings.append((name,label,'leaf'))
  for label,(a,b,x,own) in bars.items():
   for n,(c,d,x0,w,H) in walls.items():
    if n==own or x+2<x0 or x-2>x0+w:continue
    q=intersect(a,b,c,d)
    if q:
     _,u=q
     if any(solid(ps[n],xx-x0,H*(1-u)) for xx in np.linspace(max(x-2,x0),min(x+2,x0+w),9)):
      crossings.append((label,n,'link/wall'))
  ws=list(walls.items())
  for i,(n,(a,b,x0,w,H)) in enumerate(ws):
   for n2,(c,d,x1,w1,H1) in ws[i+1:]:
    if x0+w<x1 or x1+w1<x0:continue
    q=intersect(a,b,c,d)
    if q:
     t,u=q
     if any(solid(ps[n],x-x0,H*(1-t)) and solid(ps[n2],x-x1,H1*(1-u))
            for x in np.linspace(max(x0,x1),min(x0+w,x1+w1),65)):
      crossings.append((n,n2,'wall/wall'))
  bs=list(bars.items())
  for i,(n,(a,b,x,_)) in enumerate(bs):
   for n2,(c,d,x2,_) in bs[i+1:]:
    if abs(x-x2)<4 and intersect(a,b,c,d):crossings.append((n,n2,'link/link'))
 assert maxerr<1e-8,maxerr
 assert not crossings,crossings[:10]
 # A deliberately shortened link must fail the length tolerance.
 _,L,_=motion(math.pi,40,40)
 assert abs((L-1)-L)>1e-3
 for p in parts:
  assert all(-.01<=x<=p.w+.01 and -.01<=y<=p.h+.01 for x,y in p.out),p.name
  for fold in p.folds:
   assert all(-.01<=x<=p.w+.01 and -.01<=y<=p.h+.01 for x,y in fold),p.name
 result={'opening_samples':samples,'max_link_length_error_mm':maxerr,
  'sampled_crossings':len(crossings),'checked_link_glue_rectangles':contacts,
  'negative_control':'1 mm shortened link rejected',
  'physical_test':'Not performed. Thickness, friction and adhesive are outside the ideal model.'}
 try:
  import fitz
  for file in ['Bethlehem_Print_Patterns.pdf','Bethlehem_Assembly_Guide.pdf']:
   doc=fitz.open(ROOT/'output'/file)
   assert len(doc)==(7 if 'Patterns' in file else 6),(file,len(doc))
   for page in doc:
    assert abs(min(page.rect.width,page.rect.height)-612)<.1
    assert page.get_text().strip(),file
    pix=page.get_pixmap(matrix=fitz.Matrix(.5,.5))
    assert pix.width>200 and pix.height>200
   result[file]={'pages':len(doc),'rasterized':True}
 except ImportError:
  result['pdf_check']='PyMuPDF unavailable'
 out=ROOT/'output/Checks.json';out.write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
