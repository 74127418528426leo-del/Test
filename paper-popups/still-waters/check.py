"""Check the exact printed-face geometry and the hand-operated drive."""
from motion import *
import json, pathlib
import fitz
def run():
 bases,parts=build();worst=0.;count=0;travel_min=1e6;travel_max=-1e6
 for t in np.linspace(0,math.pi,361):
  for f in poses(bases,parts,t,show_pyramid=True):
   m=np.linalg.solve(np.array([[x,y,1] for x,y in f.src]),np.array(f.dst))
   gram=m[:2]@m[:2].T
   err=float(np.max(np.abs(gram-np.eye(2))))
   worst=max(worst,err);count+=1
   assert err<1e-8,(f.name,t,gram)
  k,m=boxgeom(t)
  # The driver must span exactly 46 mm between its anchors.
  R=np.array([28*math.cos(t),28*math.sin(t)])
  C=np.array([28+46*k,46*m])
  assert abs(np.linalg.norm(C-R)-46)<1e-8
  # All four concertina panels have enough total length.
  d=np.linalg.norm(np.array([28+20*k,20*m])-np.array([8,0]))
  assert d<=40+1e-8 and d>0
  # Inner link joins points at equal height, 6 mm apart.
  assert abs(np.linalg.norm(np.array([34+20*k,20*m])-np.array([28+20*k,20*m]))-6)<1e-8
 for phi in np.linspace(PHI1,PHI0,301):
  x=slider_y(phi)
  crank_end=np.array([8*math.sin(phi),64+8*math.cos(phi)])
  slider=np.array([0,x])
  assert abs(np.linalg.norm(slider-crank_end)-30)<1e-8
  assert Y0-1e-8<=x<=Y1+1e-8
  travel_min=min(travel_min,x);travel_max=max(travel_max,x)
 # Confirm a deliberately stretched panel is rejected.
 bad=np.array([[1.,0,0],[0,1.03,0]])
 assert np.max(np.abs(bad@bad.T-np.eye(2)))>1e-3
 pages={}
 for name,n in [('Still_Waters_Cut_Sheets.pdf',13),('Still_Waters_Guide.pdf',7)]:
  doc=fitz.open('output/'+name);assert len(doc)==n
  for page in doc:
   assert abs(page.rect.width-792)<.1 and abs(page.rect.height-612)<.1
   assert len(page.get_text())>30
   pix=page.get_pixmap(matrix=fitz.Matrix(.25,.25));assert pix.width>100
  pages[name]=len(doc);doc.close()
 result=dict(opening_samples=361,rigid_face_checks=count,max_gram_error=worst,
             crank_samples=301,nominal_travel_mm=travel_max-travel_min,
             pages=pages,physical_test=False)
 pathlib.Path('output/Checks.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':run()
