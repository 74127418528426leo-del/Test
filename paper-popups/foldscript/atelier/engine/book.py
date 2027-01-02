"""Print set for the hinged garden. Coordinates are millimetres."""
from pose import *
facts=json.loads((root/'check.json').read_text())
assert facts['model']==key
title_text=cfg['title']
nb=facts['crosspanels']
layers=facts['closed_max_sampled_layers']
import fitz,re,sys
from collections import defaultdict
from model import path, rgb as col
p=root
tmp=p/"tmp";(p/"cutter").mkdir(exist_ok=True)
fontdir=p/'fonts';styles={'body':'jost/Jost_400Regular','bold':'jost/Jost_700Bold','title':'cormorant-garamond/CormorantGaramond_700Bold','italic':'cormorant-garamond/CormorantGaramond_400Regular_Italic'}
fonts={k:fitz.Font(fontfile=str(fontdir/(v+'.ttf')))for k,v in styles.items()}
mm=72/25.4
def rgb(c):return tuple(x/255 for x in bytes.fromhex(c))
ink=rgb('102945');water=rgb('006a66');quiet=rgb('40586c');gold=rgb('985d19');rule=rgb('bbd1ce');mist=rgb('eef6f2');white=rgb('ffffff');cut=rgb('ae2f43');blue=rgb('0066cb');purple=rgb('8d238f');lemon=rgb('f6cf80');mint=rgb('bce9df')
def P(x,y):return fitz.Point(x*mm,y*mm)
def R(x,y,w,h):return fitz.Rect(x*mm,y*mm,(x+w)*mm,(y+h)*mm)
def rect(x,y,w,h,bg=None,c=None,t=.6):pg.draw_rect(R(x,y,w,h),color=c,fill=bg,width=t)
def line(x,y,j,k,c=rule,t=.55,d=None):pg.draw_line(P(x,y),P(j,k),color=c,width=t,dashes=d)
def poly(q,c=ink,bg=None,t=.55):
 b=pg.new_shape();b.draw_polyline([P(x,y)for x,y in list(q)+[q[0]]]);b.finish(color=c,fill=bg,width=t);b.commit()
def tx(x,y,s,size=10.4,c=ink,f='body',align='l'):
 w=fonts[f].text_length(s,fontsize=size)/mm
 x-=w*dict(l=0,c=.5,r=1)[align];assert x>=4 and x+w<=W-4,(x,w,s)
 pg.insert_text(P(x,y),s,fontsize=size,fontname='F'+f,fontfile=str(fontdir/(styles[f]+'.ttf')),color=c)
def body(x,y,w,s,size=10.6,c=quiet):
 r=''
 for a in s.split()+['']:
  u=(r+' '+a).strip()
  if not a or fonts['body'].text_length(u,fontsize=size)>w*mm:
   tx(x,y,r,size,c);r=a;y+=size*1.36/mm
  else:r=u
 return y
def point(x,y,w,title,t,sz=10.5):
 tx(x,y,title,9.3,water,'bold');return body(x,y+6,w,t,sz)
def note(y,title,t,h=32):
 rect(13,y,W-26,h,mist);z=point(17,y+6,W-34,title,t,10.0);assert z<y+h+3,(title,z)
def pic(f,x,y,w,h):pg.insert_image(R(x,y,w,h),filename=str((p if f.endswith('png')else tmp)/f))
def pair(l,r,y=46):
 for j,(f,t)in enumerate([l,r]):
  x=13+97*j;pic(f,x,y,92.8,60.5);tx(x,y+66,t,8.8,gold,'bold')
def scale(x,y):
 line(x,y,x+50,y,ink,1.0)
 for j in range(6):line(x+j*10,y-1.3,x+j*10,y+1.3,ink,.7)
 tx(x+25,y+5,'50 mm   /   actual size',8.8,quiet,'body','c')
def begin():
 global doc,bookmarks
 doc=fitz.open();bookmarks=[]
def new(title,landscape=False):
 global W,H,C,pg
 W,H=(279.4,215.9)if landscape else(215.9,279.4);C=W/2;pg=doc.new_page(width=W*mm,height=H*mm)
 bookmarks.append([1,title,len(doc)])
def finish(name):
 doc.set_metadata(dict(author='FoldScript',title=title_text+'   /   '+name,keywords=key,subject='One moving page. Hinged paper sculpture. Unbuilt prototype.'))
 doc.set_toc(bookmarks);doc.subset_fonts();doc.save(p/(name+'.pdf'),deflate=True,garbage=4)
 print(name,len(doc),flush=True)
def mark(title,label,t):
 new(title);tx(13,13,'F O L D S C R I P T      /      A T E L I E R',9,water,'bold');tx(W-13,13,label,9,gold,'bold','r')
 line(13,17,W-13,17);tx(13,31,title,min(28,188*mm/fonts['title'].text_length(title,fontsize=1)),ink,'title');tx(13,39,t,10.5,quiet)
 line(13,H-17,W-13,H-17);tx(13,H-11,'ATELIER     /     PROTOTYPE',8,quiet,'bold');tx(C+9,H-11,key[:16],8,quiet,'body','c');tx(W-13,H-11,str(len(doc)).zfill(2),9,water,'bold','r')
def stream(s):
 a=doc.get_new_xref();doc.update_object(a,'<<>>');doc.update_stream(a,s.encode('ascii'))
 doc.xref_set_key(pg.xref,'Contents','['+' '.join(str(t)+' 0 R'for t in pg.get_contents()+[a])+']')
def ps(v):return ' '.join('%.5f %.5f '%(x*mm,(H-y)*mm)+('l'if i else'm')for i,(x,y)in enumerate(v))

def crop(name,x,y,w,h,left=0,full=None):
 pg.insert_image(R(0,0,1,1),filename=str(p/'art'/(name+'.jpg')))
 k=pg.get_contents()[-1];tag=re.search(rb'(/\S+) Do',doc.xref_stream(k))[1].decode()
 doc.update_stream(k,('q %.6f %.6f %.6f %.6f re W n %.6f 0 0 %.6f %.6f %.6f cm %s Do Q'%(x*mm,(H-y-h)*mm,w*mm,h*mm,(full or w)*mm,h*mm,(x-left)*mm,(H-y-h)*mm,tag)).encode())
 for i,t in [(x,-1),(x+w,1)]:
  for j,s in [(y,-1),(y+h,1)]:line(i+t*.3,j,i+t*3,j,cut,.42);line(i,j+s*.3,i,j+s*3,cut,.42)

def roofpart(r):
 v=hood(r)
 q=[v[[0,1,2,5]].tolist()]
 return dict(id=r['id'],kind='cap',body=q,net=q,scores=[[v[[0,2]].tolist(),'M']],tabs=[])
items=parts+[roofpart(r)for r in data['roofs']]+beds
by={r['id']:r for r in items}
def pack(selected):
 # Axis-aligned placement reserves room for a paper tag above each part.
 bins=[]
 for u in sorted(selected,key=lambda o:-face(o['net']).bounds[3]):
  x,y,r,t=face(u['net']).bounds;w,h=math.ceil((r-x+2.7)*10),math.ceil((t-y+6.8)*10);best=None
  for i,a in enumerate(bins):
   for l,b,wi,hi in a['free']:
    if w<=wi and h<=hi:
     cost=i,b,l,min(wi-w,hi-h)
     if best is None or cost<best:best=cost
   if best:break
  if not best:
   assert w<=1990 and h<=2340,(u['id'],w,h)
   bins.append(dict(free=[(0,0,1990,2340)],paper=[]));best=len(bins)-1,0,0,0
  i,bot,left,_=best
  bins[i]['paper'].append((u['id'],9.8+left/10-x,24.7+bot/10+t))
  free=[]
  for l,b,W1,H1 in bins[i]['free']:
   if l>=left+w or b>=bot+h or l+W1<=left or b+H1<=bot:free.append((l,b,W1,H1));continue
   if l<left:free.append((l,b,left-l,H1))
   if b<bot:free.append((l,b,W1,bot-b))
   if l+W1>left+w:free.append((left+w,b,l+W1-left-w,H1))
   if b+H1>bot+h:free.append((l,bot+h,W1,b+H1-bot-h))
  bins[i]['free']=sorted(v for v in set(free)if not any(v!=q and v[0]>=q[0] and v[1]>=q[1] and v[0]+v[2]<=q[0]+q[2] and v[1]+v[3]<=q[1]+q[3]for q in free))
 return [v['paper']for v in bins]
sheets=[];idx={}
for title,kinds in [('Long ribs',('U','V')),('Links',('B',)),('Roof halves',('cap',)),('Flower banks',('bed','tie'))]:
 for group in pack([r for r in items if r['kind']in kinds]):
  name='S%02d'%(len(sheets)+1)
  sheets.append((name,title,group))
  for k,x,y in group:idx[k]=name
assert len(idx)==len(items)==facts["paper_parts"]==sum(len(g)for n,t,g in sheets)
exceptions=[r["id"]for r in parts if r["kind"]=="B" and all(t=="M" for _,t in r["scores"])]
def drawcap(w,h):
 # Spire.jpg is used at the exact UV mapping of the animation.
 pg.insert_image(R(0,0,1,1),filename=str(p/'art'/'Spire.jpg'))
 k=pg.get_contents()[-1];tag=re.search(rb'(/\S+) Do',doc.xref_stream(k))[1].decode()
 doc.update_stream(k,b'')
 return 'q %.6f 0 0 %.6f %.6f %.6f cm %s Do Q'%(w*2,h/.98,-w,-h*.01/.98,tag)
def foldmark(q,typ):
 st='0 .31 .96 RG [1 .47]'if typ=='M'else'.68 .02 .59 RG [.27 .42]'
 return 'q 1 1 1 RG .44 w '+q+' S .22 w '+st+' 0 d '+q+' S Q'
def net(k,x,y,rev,svg):
 r=by[k];g=face(r['net']);b=face(r['body']);u,v,U,V=g.bounds
 X=lambda a:W-a if rev else a
 tx(X(x+(u+U)/2),y-V-1.65,k,7.3,water if rev else ink,'bold','c')
 mt='%.8f 0 0 %.8f %.8f %.8f cm'%((-1 if rev else 1)*mm,mm,X(x)*mm,(H-y)*mm)
 cmd=['q',mt,'1 j 1 J',col(teal)+' rg '+path(g)+' f*']
 if r['kind']=='cap':
  cmd+=['q',path(g)+' W* n',drawcap(U,V),'Q']
 else:
  cmd+=['q',path(b)+' W* n']
  for shape,a in r['extra']:
   f=face(shape)
   cmd.append(col(copper)+' rg '+path(f)+' f*')
   for h in pick(f.intersection(box(a-.29,0,a+.29,110))):cmd.append('.99 .86 .59 rg '+path(h)+' f*')
  cmd+=[(data['banks'] if r['kind']in ('bed','tie')else data)['rows'][r['row']]['art']]
  if r['kind']in ('U','V'):
   for j in range(N[r['row']]+1):
    cmd+=['1 .99 .87 rg %.4f .53 .2 2.43 re f'%(j*L-.10)]
    if j%5==0:cmd+=['1 .72 .15 rg %.4f 3.22 .78 .78 re f'%(j*L-.39)]
  cmd+=['Q']
 def tr(q):return (np.asarray(q)*[1,-1]+[x,y]).tolist()
 if not rev:
  for a,t in r['scores']:
   assert g.buffer(.0003).covers(LineString(a)),k
   svg[t].append((k,tr(a)))
   cmd.append(foldmark('%.5f %.5f m %.5f %.5f l'%tuple(sum(a,[])),t))
  cmd+=['.70 .06 .18 RG .124 w '+path(g)+' S']
  for a in r['net'][::-1]:svg['CUT'].append((k,tr(a)))
 stream('\n'.join(cmd+['Q']))
def patterns():
 begin();count=Counter()
 for name,title,group in sheets:
  svg=defaultdict(list)
  for rev in (False,True):
   new(name+'   /   '+title+('   /   reverse'if rev else''))
   tx(11,12.5,name+'    /    '+title.upper(),9.4,water,'bold')
   tx(C,12.5,'REVERSE ART    /    NO CUTS'if rev else'FRONT    /    SCORE BEFORE CUTTING',8.5,quiet,'bold','c')
   tx(W-11,12.5,'%02d PIECES    /    %02d'%(len(group),len(doc)),9,gold,'bold','r');line(11,16,W-11,16)
   for x in [11,W-11]:
    for y in [18.5,255.5]:
     line(x-1,y,x+1,y,ink,.5);line(x,y-1,x,y+1,ink,.5)
   for k,x,y in group:net(k,x,y,rev,svg)
   line(11,258,W-11,258);scale(153,263)
   if not rev:
    for x,c,d,t in [(11,cut,None,'Cut'),(42,blue,'[3 2] 0','Mountain'),(91,purple,'[.6 1.6] 0','Valley')]:
     line(x,265,x+10,265,c,1.1,d);tx(x+13,266,t,8.8,ink,'bold')
   else:tx(11,266,'Long-edge flip   /   check crosses against the light   /   cut from front',9,quiet)
  s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}mm" height="{H}mm" viewBox="0 0 {W} {H}"><title>{name} / {title}</title><desc>Millimetres. {key}</desc>']
  for a,c in [('M','#004ed2'),('V','#b4009a'),('CUT','#af1435')]:
   s.append(f'<g id="{a}" stroke="{c}" fill="none" stroke-width=".1">')
   for i,(k,q)in enumerate(svg[a]):
    pt='M'+' L'.join('%.6f,%.6f'%tuple(v)for v in q)+(' Z'if a=='CUT'else'')
    s.append(f'<path id="{a}-{k}-{i}" d="{pt}"/>')
    count[a]+=1
   s.append('</g>')
  (p/'cutter'/(name+'.svg')).write_text('\n'.join(s+['</svg>']))
 print([(n,t,len(g))for n,t,g in sheets],count,flush=True)
 assert count['M']+count['V']==sum(len(o['scores'])for o in items)
 (p/'print.json').write_text(json.dumps(dict(model=key,sheets=sheets,index=idx,paths=count),indent=2))
 finish('Patterns')
if __name__=='__main__'and 'small'not in sys.argv:patterns()


def dot(x,y,r=1,c=gold,bg=lemon):pg.draw_circle(P(x,y),r*mm,color=c,fill=bg,width=.53)
def cross(x,y,c=gold):
 line(x-1.5,y,x+1.5,y,c,.65);line(x,y-1.5,x,y+1.5,c,.65)
def prefold(x,y,X,Y,t):
 line(x,y,X,Y,white,1.1)
 line(x,y,X,Y,blue if t=='M'else purple,.72,'[2.6 1.5] 0'if t=='M'else'[.55 1.5] 0')

def trialwings():
 # Exact profiles trimmed along their long axis for the smaller book.
 new('First fold   /   a butterfly')
 tx(13,13,'F O L D S C R I P T     /     F O L D S C R I P T   A T E L I E R',9,water,'bold')
 tx(203,13,'ONE BUTTERFLY    /    100%    /    LETTER',9,gold,'bold','r')
 tx(13,25,'Let a butterfly rise',24,ink,'title');scale(151,21)
 rect(C-88,32,176,98,mist,cut,.54)
 prefold(C,32,C,130,'V')
 for j,l,r,f,tag in [(-1,0,64,0,'P'),(1,0,64,0,'A'),(1,16,64,18,'B')]:
  def coord(x,t):return C+j*(x+t)/sqrt(2),100+(-x+t)/sqrt(2)
  poly([coord(i,v) for i,v in [(l+2,f),(r-2,f),(r-2.65,f+3.85),(l+2.65,f+3.85)]],water,mint,.5)
  line(*coord(l,f),*coord(r,f),water,1.05)
  dot(*coord(l,f),.63,water,white);dot(*coord(r,f),.63,water,white)
  x,y=coord(r,f);tx(x+j*3,y-1.6,tag,10.5,water,'bold','c')
 tx(38,68,'LEFT PAGE',8.2,quiet,'bold')
 tx(175,93,'RIGHT PAGE',8.2,quiet,'bold','c')
 tx(C-5,105,'NOSE',8.3,gold,'bold','r')
 tx(C+7,123,'FRONT',8.3,gold,'bold')
 tx(13,137,'RED   Cut outline',8.6,cut,'bold');tx(66,137,'BLUE   Fold back',8.6,blue,'bold');tx(116,137,'PURPLE   Fold toward the ink',8.6,purple,'bold')
 for idd,x,l in [('DA',13,28),('DB',86,44)]:
  r=by[idd];b=face(r['body']).intersection(box(l,0,92,49))
  assert b.geom_type=='Polygon' and b.buffer(-.15).geom_type=='Polygon'
  shape=polyline_tab(l+2,90)
  k=idd[-1];by[k]=dict(r,body=loops(b),net=loops(b.union(shape)),scores=[[[[l+2,0],[90,0]],'V']])
  net(k,x-l,181,False,defaultdict(list));del by[k]
 net('DB1',166,170,False,defaultdict(list))
 g=box(0,0,64,10).union(polyline_tab(2,62))
 poly([(139+u,189-v) for u,v in g.exterior.coords],cut,mint,.54)
 prefold(141,189,201,189,'M')
 tx(171,186,'P     /     LEFT',9,water,'bold','c')
 tx(141,185.7,'0',8,gold,'bold')
 line(13,198,203,198)
 y=point(13,205,90,'01    Make a five-piece book','Score and cut the base, P, A, B and the blue wing DB1. Fold the base with print inside. Open it flat. Stand P and A on their guide lines, with both left ends at the nose. Glue the P and A feet to their green pads. Join the two upright ends with a 5 mm tape hinge.',9.55)
 y=point(13,y+2,90,'02    Align the second bank','Stand B on the outside line, 18 mm from A. Both strips face the right front corner. Keep their far ends level. Test the fit before gluing B.',9.55)
 y2=point(111,205,91,'03    Match the wing','Fold both DB1 tabs down. Set the ink facing up. Attach the upper tab to the front of A at the butterfly body. The other tab attaches to the back of B. Each crease sits 19 mm above the foot. Measure at 37 mm along A and 27.9 mm along B from each strip’s own left end.',9.55)
 y2=point(111,y2+2,91,'04    Test the motion','Glue B’s foot and both tabs. Let them dry. Close partly. The blue wings should come together as the stems lean. Reopen slowly. If paper buckles, stop and check alignment.',9.55)
 assert max(y,y2)<271,(y,y2)
def polyline_tab(u,v):
 return Polygon([(u,0),(v,0),(v-.65,-3.85),(u+.65,-3.85)])


def testfold():
 begin();new('First fold   /   one tower')
 tx(13,13,'F O L D S C R I P T     /     F O L D S C R I P T   A T E L I E R',9,water,'bold')
 tx(203,13,'ONE TOWER    /    100%    /    LETTER',9,gold,'bold','r')
 tx(13,25,'Try the fold first',24,ink,'title');scale(151,21)
 x=C;y=100;a=38/sqrt(2)
 rect(x-88,32,176,98,mist,cut,.57)
 for j,k in [(-1,'L00'),(1,'R00')]:
  def loc(s,t):return (x+j*(s+t)/sqrt(2),y+(-s+t)/sqrt(2))
  poly([loc(s,t)for s,t in [(2,0),(36,0),(36,5),(2,5)]],water,mint,.48)
  line(x,y,x+j*a,y-a,water,1.2)
  line(x+j*a,y-a,x,y-2*a,quiet,.55,'[3 2] 0')
  tx(x+45*j,84,k+'   /   GLUE FOOT',8.3,water,'bold','c')
  u,v=loc(20,2.5);line(x+j*30,83,u,v,water,.5);dot(u,v,.59,water,white)
  tx(x+j*38,61,'R01'if j<0 else'B00-01',8.3,quiet,'bold','c')
  line(x+j*30,60,x+j*a/2,y-1.5*a,quiet,.48)
  tx(x+48*j,115,'LEFT PAGE'if j<0 else'RIGHT PAGE',8,quiet,'bold','c')
 prefold(x,32,x,130,'V')
 tx(x-4,44,'B',9,gold,'bold','r');tx(x+4,104,'A',9,gold,'bold')
 for u,v in [(x,y),(x,y-2*a),(x-a,y-a),(x+a,y-a)]:dot(u,v,.78,water,white)
 tx(x-4,125,'FRONT',7.5,water,'bold','r');tx(x+4,125,'FRONT',7.5,water,'bold')
 tx(13,138,'RED   Cut outline',8.7,cut,'bold');tx(65,138,'BLUE   Mountain away from ink',8.7,blue,'bold');tx(139,138,'PURPLE   Valley toward ink',8.7,purple,'bold')
 for k,x0,left,right,base in [('L00',13,None,None,'M'),('R00',58,None,None,'V'),('R01',108,'V',None,None),('B00-01',159,'M','M',None)]:
  q=box(0,0,38,22);segs=[]
  if base:q=q.union(box(2,-5,36,0));segs+=[(2,0,36,0,base)]
  if left:q=q.union(box(-4,1,0,21));segs+=[(0,1,0,21,left)]
  if right:q=q.union(box(38,1,42,21));segs+=[(38,1,38,21,right)]
  poly([(x0+u,165-v)for u,v in q.exterior.coords],cut,mint,.57)
  rect(x0+.14,143.15,37.72,21.70,ink)
  for i in range(5):
   u=x0+5+7*i;rect(u-1.45,148,2.9,5.4,water,lemon,.48)
   poly([(u-1.45,148),(u,146),(u+1.45,148)],lemon,lemon,.45)
  tx(x0+19,160,k,10.7,white,'bold','c');tx(x0+2,163.6,'0',7.5,lemon,'bold');tx(x0+36,163.6,'1',7.5,lemon,'bold','r')
  if base:tx(x0+19,168.6,'FOOT',7,water,'bold','c')
  for a1,b,c,d1,t in segs:prefold(x0+a1,165-b,x0+c,165-d1,t)
 a=hood(dict(n=38/L,h=14))
 for x0,k in [(45,'A'),(117,'B')]:
  f=lambda i:(x0+a[i,0],205-a[i,1])
  poly([f(0),f(1),f(2),f(5)],cut,ink,.52)
  for j in [1,5]:
   line(*f(0),*f(j),lemon,1.9)
   line(*f(j),*f(2),cut,.58);line(*f(j),*f(0),cut,.5)
  prefold(*f(0),*f(2),'M');tx(x0+5,193,k,10,lemon,'bold')
 tx(153,181,'ROOF   /   A + B',9.2,gold,'bold')
 body(153,187,49,'Tape gold edges to walls. The tip above the crease is the peak. Leave the two plain slopes free.',9.5)
 line(13,210,203,210)
 b=point(13,217,91,'01    Build the book','This trial uses its own folds. Cut seven pieces. Fold the base in half with the print inside. Open flat. Stand L00 and R00 on the two solid lines with both zeros at A. Glue their feet to the green pads. Hinge the short vertical corner at A with thin tape.',9.55)
 point(13,b+2,91,'02    Close the square','Fold R01’s tab toward its print. Glue it inside L00 at end 1. Rest the free end at B.',9.55)
 b=point(111,217,91,'03    Add the last wall','B00-01 runs from R00 end 1 to R01 end 1. Fold its tabs back. Glue both toward the zeros, to R00’s reverse and R01’s front. Leave the dotted base lines dry. Try closing.',9.55)
 z=point(111,b+2,91,'04    Add the roof','Raise both peaks. Set each lower corner over A or B. Tape each gold edge to its own wall top. Keep A and B separate. Close slowly, then reopen. Stop if anything catches.',9.55)
 assert z<274,z
 trialwings()
 finish('Trial')
if __name__=='__main__'and 'nets' not in sys.argv:testfold()


def overview():
 mark(title_text,cfg['density'].upper()+'   /   '+key[:10],'A paper sculpture that rises as the right page opens.')
 pic('Card.png',13,45,189.9,118.7)
 for j,(v,s)in enumerate([('386 × 204 mm','OPEN SPREAD'),('%.1f mm'%facts['height_mm'],'TALLEST POINT'),('%d pieces'%len(items),'MOVING INSERT')]):
  x=13+j*64;tx(x,176,v,17,water,'title');tx(x,182,s,8.5,gold,'bold')
 line(13,188,203,188)
 z=point(13,196,90,'Start with the two small tests','Print Trial.pdf. Try the tower and butterfly separately. The tower teaches the roof seam. The butterfly uses the same wing that connects the full card’s first two banks.',10.4)
 z=point(111,196,91,'Then, build from the spine','Build the center and towers on a hinged grid. Test the grid before adding the ten flower banks. The lily pads and butterfly wings connect each bank to the one beside it.',10.4)
 note(230,'Experimental paper model','The images are digital renders. No paper build has been tested. Individual petals and stems are cut outlines. The interlocking rows give the scene depth. Read the thickness notes on page 12 before choosing stock.',26)
def supplies():
 mark('Print & prepare','01     /     MATERIALS','Use US Letter, portrait, actual size. Disable page fitting and borderless enlargement.')
 rect(13,46,189.9,23,mist);scale(22,55)
 tx(86,55,'Measure the line on every test sheet.',10,water,'bold')
 tx(86,61,'Reprint if it is not 50 mm. Check both axes.',10,quiet)
 z=point(13,80,90,'01    Pages to print','Print Trial.pdf once, single-sided. In this guide, print pages 13–16 single-sided for the four page skins. Keep the first twelve pages as your reference.',10.15)
 z=point(13,z+3,90,'02    The insert',f'Patterns.pdf has {len(sheets)} pairs. Print all {len(sheets)*2} pages double-sided, flipping over the long edge. Each even page is reverse art. Check the four crosses against light first.',10.15)
 z=point(13,z+3,90,'03    If the reverse drifts','Use only odd pages, single-sided. Tint exposed backs with dry color. Never sandwich two prints together. Extra thickness adds up at the folds.',10.15)
 z=point(111,80,92,'Paper & covers',f"Test paper at {cfg['stock_mm']:g} mm for the insert. Measure a stack of ten sheets and divide by ten. For the two separate boards, try 0.7–1.2 mm stock. Use flexible book cloth for the outside hinge.",10.15)
 z=point(111,z+3,92,'Tools','Use a mat, ruler, sharp knife or precision cutter, blunt scoring tool, tweezers, a fine glue applicator, paper glue and thin flexible hinge tape. Keep scraps for glue trials.',10.15)
 z=point(111,z+3,92,'Keep the IDs','Score from the front. Cut internal openings before the perimeter. Pencil the ID and a tiny arrow toward the right end on the back before separating each piece.',10.15)
 assert z<189,z
 line(13,157,203,157)
 tx(13,165,'Keep the small bridges intact',9.5,gold,'bold')
 body(13,172,188,'Check narrow joins at the top of each rib. Cut on the waste side of the red outline and support the paper when removing waste. Printed gold veins, stars and flower centers stay intact. Never cut a decorative line unless it is marked in red.',9.8)
 rect(13,190,190,28,mist)
 for j,(c,d1,s,t)in enumerate([(cut,None,'Solid red','Cut through'),(blue,'[3 1.5] 0','Blue dashes','Mountain • fold back'),(purple,'[.55 1.5] 0','Purple dots','Valley • fold toward ink')]):
  x=18+62*j;line(x,198,x+11,198,c,1.15,d1);tx(x+14,199,s,9.2,ink,'bold');tx(x,209,t,9.2,quiet)
 tx(13,229,'Station ruler   /   Place 0 at the start of the paper wall, excluding its tab.',9,water,'bold')
 x0=(W-17*L)/2
 rect(x0,234,17*L,18,None,rule,.6)
 for i in range(18):
  x=x0+L*i;line(x,234,x,240 if i%5==0 else 238,water,.7);tx(x,246,str(i),8.3,water if i%5==0 else quiet,'bold','c')
 tx(C,257,'One space = 11.314 mm     /     17 spaces = 192.333 mm',9,quiet,'body','c')
def anchors():
 mark('Set the two feet','02     /     THE SPINE','Work with the greeting toward you. The board on the right will turn over the left.')
 o=C;z=130;f=.475
 rect(o-193*f,z-180*f,386*f,204*f,mist,None)
 rect(o-193*f,z-180*f,386*f,204*f,None,water,.7)
 line(o,z-180*f,o,z+24*f,quiet,.6,'[3 2] 0')
 for j,label in [(-1,'L00'),(1,'R00')]:
  for s,t in [(2,53),(56,105),(108,157),(160,17*L-2)]:
   poly([(o+j*(u+v)*f/sqrt(2),z-(u-v)*f/sqrt(2))for u,v in [(s,0),(s+2,5.8),(t-2,5.8),(t,0)]],gold,lemon,.54)
  line(o,z,o+j*136*f,z-136*f,water,1.1)
  dot(o+j*136*f,z-136*f,.84,water,white)
  tx(o+67*j,57,label+'    /    17',9.7,water,'bold','c')
  tx(o+62*j,96,'136 mm out',10.4,ink,'bold','c')
  tx(o+62*j,102,'160 mm from front',9.5,quiet,'body','c')
  tx(o+62*j,132,'LEFT' if j<0 else'RIGHT',8.3,gold,'bold','c')
 tx(C,80,'DRY',9.5,water,'bold','c');tx(C,86,'The grid floats here',9.1,quiet,'body','c')
 dot(o,z,1.3,water,white);tx(o+5,z+1,'0',8.2,water,'bold');tx(o+5,z+7,'24 mm',8,quiet)
 tx(C,149,'FRONT    /    GREETING',8.4,gold,'bold','c')
 z=point(13,161,91,'01    Make a flexible book','Cut two boards to 193 × 204 mm. Mount each inside skin with the spine edge flush. With the edges touching, test a loose cloth hinge on the outside. Leave a flexible loop to wrap the stack on closing. Delay final binding until the dry fit.',10.2)
 z=point(13,z+3,91,'02    Align the V','Find L00 on '+idx['L00']+' and R00 on '+idx['R00']+'. Keep the book open flat. Check the gold guides against the diagram. Both strips start at the same dot, 24 mm back from the greeting edge.',10.2)
 assert z<232,z
 z=point(111,161,91,'03    Attach the feet','Stand the walls upright. R00’s printed front faces the right front corner. L00’s printed front faces the right rear corner. Fold all eight feet outside the V and glue them to their matching gold lines. Keep the scored edges free.',10.2)
 z=point(111,z+3,91,'04    Hinge the nose','Use a tiny strip of thin hinge tape to join the first 5 mm of the two upright ends above the dot. Keep it off the spine. Try moving the right page. The walls should tilt toward you.',10.2)
 assert z<233,z
 note(233,'Keep the center free','Only L00 and R00 attach the center to the book. Keep the other ribs and links free of the base. Reserve the five shorter lines outside each long diagonal for the flower banks on page 8.',23)
def links():
 mark('Connect the ribs','03     /     HINGES','Read every ID from the printed front on an odd-numbered pattern page.')
 rect(13,46,190,88,mist)
 # Plan detail in local row coordinates with a left and a right tab.
 for y,tag in [(68,'R01'),(111,'R00')]:
  line(34,y,181,y,ink,1.5);tx(20,y+1.2,tag,9.5,water,'bold')
  for i in range(6):
   x=34+i*29;line(x,y-2,x,y+2,ink,.65)
   tx(x,y+8 if y==111 else y-5,str(i),8.5,quiet,'body','c')
  tx(193,y+1,'+',10.4,quiet,'bold','r')
 x=121
 for y,t in [(69.1,-1),(109.9,1)]:line(x+10*t,y,x,y,gold,2.25)
 line(x,69,x,110,water,2)
 for j in [69,110]:dot(x,j,.96,water,white)
 tx(24,55,'TOP VIEW    /    RIBS ROTATED TO RUN LEFT TO RIGHT',8,gold,'bold')
 tx(26,78,'Printed front of R01',8.7,water,'bold')
 tx(26,105,'Back of R00',8.7,water,'bold')
 tx(145,89,'B00-03',12.2,water,'bold','c');tx(145,95,'Print faces right',8.9,quiet,'body','c')
 line(x+2,89,x+10,89,water,.9);poly([(x+10,87.8),(x+13,89),(x+10,90.2)],water,water)
 tx(25,128,'Gold marks the tabs. On R00 the tab points to 4. On R01 it points to 2.',9.4,gold,'bold')
 z=point(13,145,91,'01    Read the address','B00-03 connects R00 to R01 at station 3 on both. White ticks mark stations along each rib. Gold squares mark every fifth tick. Use the ruler on page 2, starting from the left edge of the wall, after any tab.',10.15)
 z=point(13,z+3,91,'02    Attach the first ends','Glue the left tabs to the back of the lower-numbered rib. Place each crease on its tick. Purple tabs fold toward the ink and point to higher numbers. Blue tabs fold back and point to lower numbers. Match upper and lower creases.',10.15)
 assert z<226,z
 z=point(111,145,91,'03    Seat the next rib','On R01 through R17 fold the left tab toward its print. Glue it to the printed face of L00 at the station equal to its rib number. Aim this tab toward L00’s zero. Keep the new rib parallel to R00.',10.15)
 z=point(111,z+3,91,'04    Complete the row','Fold the right tabs back. Glue to the new rib’s front at the same ticks, toward lower numbers. Keep bottoms level. Dry fit before applying glue. Remove spacers. Try a short close after each row dries.',10.15)
 assert z<226,z
 note(228,'Blue tabs at both ends   /   %d links'%len(exceptions),', '.join(exceptions)+'. Both tabs point toward lower numbers. Use the folds printed for this edition.',26)
def roster():
 mark('All %d links'%nb,'04     /     ASSEMBLY ORDER','Each number in a colored column is a station. The column tells you which pattern sheet to use.')
 rect(13,46,190,12,ink)
 columns=[s for s,t,g in sheets if t=='Links']
 width=139/len(columns)
 for x,label in [(16,'ROW'),(36,'ADD RIB')]+[(62+width*j,s)for j,s in enumerate(columns)]:tx(x,53.6,label,8.3,white,'bold')
 for i in range(17):
  y=58+i*9.62
  if i%2==0:rect(13,y,190,9.62,mist)
  k='R%02d'%(i+1)
  tx(16,y+6.1,'B%02d'%i,8.8,ink,'bold')
  tx(36,y+6.1,k+' · '+idx[k],8.6,quiet)
  for n,s in enumerate(columns):
   x=62+n*width;limit=x+width-2;c=(water,ink,gold)[n%3]
   nums=[j for j in range(1,18)if idx.get('B%02d-%02d'%(i,j))==s]
   ranges=[]
   for u in nums:
    if not ranges or ranges[-1][-1]+1!=u:ranges.append([u])
    else:ranges[-1].append(u)
   string=', '.join(str(v[0])+('–'+str(v[-1])if len(v)>1 else'')for v in ranges)or'—'
   size=min(9.5,(limit-x)*mm/fonts['body'].text_length(string,fontsize=1))
   assert size>=7.4,(i,s,string,size)
   tx(x,y+6.1,string,size,c)
 line(13,222,203,222)
 note(228,'Example    /    B00','Take R00 from '+idx['R00']+'. Find B00-01 on '+idx['B00-01']+'. Use only the stations printed in the first row. Connect those pieces to R01 from '+idx['R01']+'. The next line adds R02.',26)


def turrets():
 mark('Raise the roofs','05     /     %d HALVES'%len(data['roofs']),'Put each A and B pair together on your work surface. Keep their joining seam free.')
 rect(13,46,190,84,mist)
 for x0,t in [(60,'HALF A   /   NET'),(153,'A + B   /   LOOKING DOWN')]:
  tx(x0,55,t,9.0,water,'bold','c')
 x0=60;v0=hood(dict(n=3.3,h=38))
 def f(j):return (x0+v0[j,0],111-v0[j,1])
 poly([f(0),f(1),f(2),f(5)],ink,ink)
 prefold(*f(0),*f(2),'M')
 for j in (1,5):line(*f(0),*f(j),gold,2.4)
 tx(64,88,'A',11.5,white,'bold');tx(60,117,'A corner',8.2,ink,'bold','c')
 tx(60,124,'Gold edges hinge to two walls.',9.1,gold,'bold','c')
 x0=153;y0=87;t=27
 for sign,tag,bg in [(1,'A',water),(-1,'B',ink)]:
  poly([(x0,y0+t*sign),(x0-t,y0),(x0+t,y0)],gold,bg,.5)
  line(x0,y0,x0,y0+t*sign,white,.8,'[3 2] 0')
  for m in [-1,1]:line(x0,y0+t*sign,x0+t*m,y0,gold,2.3)
  tx(x0+4,y0+sign*10+1,tag,11.4,white,'bold')
 line(x0-t,y0,x0+t,y0,white,1.8);dot(x0,y0,.93,gold,lemon)
 tx(x0,124,'White seam opens on closing.',9.1,gold,'bold','c')
 z=point(13,141,90,'01    Gather the halves on '+', '.join(s for s,t,g in sheets if t=='Roof halves'),'Read the location table on page 7. A starts at the corner nearest the greeting. B starts at the opposite corner. The difference between ticks gives the width of the tower in spaces.',10.15)
 z=point(13,z+3,90,'02    Make the ridge','Fold the center dashes as a mountain, with the odd-page print outside. In the pattern, the lower point is the corner and the top point is the peak. Place the lower point over A. Turn the second half around to sit over B.',10.15)
 assert z<219,z
 z=point(111,141,91,'03    Make the hinges','Hold the book fully open. Match the lower edges of A to two adjacent wall tops. Use thin tape across each edge. Leave room to rotate. End the tape just before each crossing. Repeat on the other two walls with B.',10.15)
 z=point(111,z+3,91,'04    Watch the seam','The two peaks should meet at full opening and separate as the book closes. Never join the peaks or the two sloping seams. If a roof resists, remove its tape and test that row again.',10.15)
 assert z<225,z
 note(229,'Try one roof first','Start with E01. Check it through a slow, partial fold. Keep tape away from the ridge crease and the vertical corner hinges. Add the other roofs one pair at a time.',26)
def positions():
 mark('Find each tower','06     /     LOCATION MAP','Stand at the greeting edge. W is on your left and E is on your right.')
 # Ground plan includes all continuous ribs and all present link intervals.
 def place(a,b):return C+5.04*(a-b),142-5.04*(a+b)
 rect(13,46,190,102,mist)
 for j in range(18):
  line(*place(0,j),*place(N[j],j),rule,.6)
 line(*place(0,0),*place(0,17),water,1.05)
 line(*place(0,0),*place(17,0),water,1.05)
 for o in parts:
  if o['kind']=='B':line(*place(o['row'],o['i']),*place(o['row'],o['i']+1),rule,.6)
 for r in data['roofs'][::2]:
  a,b,n=r['a'],r['b'],r['n']
  poly([place(a,b),place(a+n,b),place(a+n,b+n),place(a,b+n)],white,ink if a>b else water,.75)
  x,y=place(a+n/2,b+n/2)
  tx(x,y+1.03,r['id'][1:3],7.45,white,'bold','c')
 tx(20,55,'W',11.4,water,'bold');tx(W-20,55,'E',11.4,ink,'bold','r')
 tx(26,139,'L00',9.1,water,'bold');tx(190,139,'R00',9.1,water,'bold','r')
 tx(C,131,'FRONT',8.7,gold,'bold','c')
 for j in [0,1]:
  x=13+97*j
  rect(x,153,93,9,water if not j else ink)
  for xx,s in [(3,'PAIR'),(18,'A   /   rib · tick'),(45,'B   /   rib · tick'),(73,'Wall mm')]:tx(x+xx,159,s,8.2,white,'bold')
  for i,r in enumerate(data['roofs'][(2 if not j else 0)::4]):
   a,b,n=r['a'],r['b'],r['n'];y=162+i*5.8
   if i%2==0:rect(x,y,93,5.8,mist)
   for u,t in [(3,r['id'][:3]),(18,'R%02d · %02d'%(b,a)),(45,'R%02d · %02d'%(b+n,a+n)),(73,'%.2f'%r['wall'])]:
    tx(x+u,y+4.18,t,8.84,ink,'bold'if u==3 else'body')
 note(234,'Read the two corners','Follow the E or W side and number. Put the lower tip of A at its rib and tick. Do the same for B at the opposite corner. Tape each half to the two wall tops meeting at its tip.',22)
def borderbeds():
 mark('Build the flower banks','07     /     OUTER GARDENS','Work from the long anchor on each page outward. Complete one bank and test it before adding the next.')
 pair(('flutter.jpg','Right page    /    D pieces'),('pond.jpg','Left page    /    G pieces'))
 # Side section of a parallel fold. In the open book the tie is level.
 rect(13,119,190,46,mist)
 for x,title,dx in [(19,'BOOK OPEN',0),(117,'PARTWAY CLOSED',14.5)]:
  tx(x,126,title,8.1,water,'bold')
  y=157;h=math.sqrt(21**2-dx**2)
  line(x,y,x+80,y,ink,1)
  for t in [x+7,x+45]:
   line(t,y,t+dx,y-h,water,1.75)
   line(t,y,t+8,y,gold,2.55)
   dot(t,y,.9,water,white)
  line(x+7+dx,y-h,x+45+dx,y-h,gold,1.6)
  for t in [x+7+dx,x+45+dx]:dot(t,y-h,.85,water,white)
  tx(x+26+dx,y-h-1.9,'Pad or wing',8,quiet,'body','c')
 tx(19,162,'Cutaway across two upright strips. The bar between them stays parallel to the page.',8.4,quiet)
 z=point(13,175,91,'01    Start on the right','Locate DA on '+idx['DA']+'. Match the left end of the odd-page pattern to the A line’s end nearest the greeting. Stand it upright. The patterned front faces the right front corner. Its three feet fold outward over the gold bars.',9.75)
 z=point(13,z+2,91,'02    Connect DA to R00','Use DA1 through DA5. Face the print up. Fold both tabs down. The upper tab on the print joins R00, the lower joins DA. Each crease sits on the fine gold line between two stars. Check page 9 for exact positions.',9.75)
 assert z<233,z
 z=point(111,175,91,'03    Add DB through DE','Dry fit each group before gluing. Fit the inner tabs first. Leave the outer strip free until all tabs line up. Glue the three feet and the outer tabs. Keep the pads level and the bend lines dry.',9.75)
 z=point(111,z+2,91,'04    Repeat on the left','Use GA to GE, starting at L00. The odd-page fronts of the strips face the right rear corner. Fold feet away from the ink. Hold each pad or wing with its print down. Fold both tabs down toward its print.',9.75)
 assert z<233,z
 note(234,'A butterfly is also a hinge','One wing is part of a standing flower stem. Its partner links two banks. Keep both wings free to move. Glue only the two tabs on the separate wing.',22)
def channels():
 mark('Place the 38 connectors','08     /     BOTH PAGES','Read each row twice. Use D parts on the right page and G parts on the left. All distances are in mm.')
 tx(13,50,'Outer strip',8.8,water,'bold');tx(52,50,'Right / left sheet',8.8,water,'bold')
 for i,(l,r) in enumerate([(28,190),(44,191),(61,192),(81,181),(99,164)]):
  x=chr(65+i);y=57+i*6.15
  tx(13,y,x+'     '+str(r-l)+' mm',9.4,ink,'bold')
  tx(52,y,idx['D'+x]+'  /  '+idx['G'+x],9.3,quiet)
 body(97,50,105,'Measure from the end of each upright strip nearest the greeting. Follow the strip’s own bottom edge. The inner and outer values locate tab centers. Height runs from the foot fold to the connector crease. Check the gold marks before adding glue.',10.1)
 line(13,86,203,86)
 heads=[(15,'ID'),(32,'Piece'),(63,'From / to'),(95,'Inner'),(115,'Outer'),(136,'High'),(155,'D sheet'),(181,'G sheet')]
 rect(13,90,190,9,ink)
 for x,label in heads:tx(x,96,label,8.3,white,'bold')
 n=0
 for q in beds:
  if q['kind']!='tie' or q['side']!=1:continue
  j=q['ch'];k=q['id'][1:];letter=k[0]
  s=by['D'+chr(ord(letter)-1)]['start'] if j>1 else 0
  t=by['D'+letter]['start']
  v=[k,'Pad'if q['motif']=='pad'else q['motif'].title(),('Root'if j==1 else chr(ord(letter)-1))+' / '+letter,
     '%g'%(q['x']-s),'%g'%(q['x']+q['shift']-t),str(q['h']),idx['D'+k],idx['G'+k]]
  y=99+n*6.76
  if n%2==0:rect(13,y,190,6.76,mist)
  if k[-1]=='1':line(13,y,203,y,rule,.8)
  for m,((x,label),val) in enumerate(zip(heads,v)):
   tx(x,y+4.8,val,8.85,gold if m==1 and val!='Pad'else water if m==0 else ink,'bold'if m in (0,1)else'body')
  n+=1
 assert n==19
 note(232,'B1    /    The blue butterfly','DB1 connects DA to DB. The inner crease is centered 37 mm along DA and the outer one 27.9 mm along DB. Both sit 19 mm high. Root means R00 on the right or L00 on the left.',24)
def inspect():
 mark('See how the parts meet','09     /     VISUAL CHECKS','Open Card.html in a WebGL 2 browser. Tap a piece, or choose its ID in Find a piece.')
 pair(('birds.jpg',cfg['foreground'].title()+'    /    Keep the parts free'),('ray.jpg','Crown    /    Check narrow joins'))
 pair(('wing.jpg','Butterflies    /    One fixed wing on each stem'),('back.jpg','Rear    /    Check the roofs from behind'),119)
 z=point(13,199,90,'Check the silhouette','Choose Side, Rear or Overhead. Drag to rotate and pinch to zoom. Use the slider to fold the card slowly. Choose Home to reset the camera and clear the highlighted part.',10.2)
 z=point(111,199,91,'Find a loose part','The viewer shows the ID, its function and its pattern page. The page number points to the cut side. Turn to the following page for the reverse art. Tiny tabs appear on the print only.',10.2)
 note(232,'Match the edition','Use patterns and page skins with the same model key. The gold landing marks on the inside covers match the ten banks. Stars and ornaments on the covers stay printed.',24)
def bench():
 mark('Check the last few degrees','10     /     PAPER TEST','Use a light touch near closure. Paper thickness matters most when the surfaces approach each other.')
 rect(13,47,190,34,mist)
 point(17,54,181,'The model predicts where to look','Each bank leans toward the next one. In the ideal geometry the planes of neighboring banks approach each other as shown below. The lowest pad also approaches the page. Actual contact depends on the local outline and the thickness of the assembled parts.',10.15)
 for i,t in enumerate(['Opening','Bank spacing','Lowest pad height']):
  tx([15,47,95][i],91,t,8.9,water,'bold')
 for i,t in enumerate([90,30,10,5,2,1,.5,0]):
  v=sin(radians(t/2));q=v/sqrt(2-v*v)
  y=100+8.3*i
  line(13,y-5.8,203,y-5.8,rule,.46)
  tx(15,y,('%g°'%t),10,ink,'bold')
  tx(47,y,'%.3f mm'%(18*q),10,ink)
  tx(95,y,'%.3f mm'%(8*q),10,gold if 8*q<.08 else ink)
  if q>0:rect(148,y-3.5,51*math.sqrt(q*sqrt(3)),3,water)
 line(13,162,203,162)
 body(13,169,188,'The bars show the square root of the bank spacing so you can see small changes. Gold marks predicted pad heights below 0.08 mm. These are distances between ideal planes. They do not establish a safe closing angle.',9.5)
 point(13,188,91,'Fit the spine to this copy','Cut a loose piece of binding cloth. Dry fit it around the natural closed stack. Check that the two inner edges still meet when open. Mark the fit with pencil before gluing the cloth to the outside boards.',10.15)
 point(111,188,91,'Keep a record','Write down the paper caliper, adhesive, closed gap, part ID and angle of the first catch. Recheck after the glue cures. Use trials.csv in the project folder to record changes and results.',10.15)
 tx(13,229,'Trial record    /    one build',9.6,water,'bold')
 for i,label in enumerate(['Stock and glue','First catch','Closed gap','Cycles']):
  x=13+97*(i%2);y=240+12*(i//2);tx(x,y,label,9.5,quiet);line(x+25,y+.5,x+90,y+.5,rule,.7)


def testing():
 mark('Let the pages do the work','11     /     TEST THE FOLD','Fold with the right page. Leave every moving part free. The first test is a short stroke.')
 pair(('half.jpg','A    /    Partway through the fold'),('flat.jpg','B    /    Closed in the digital model'))
 z=point(13,124,90,'01    Work in stages','Check the two feet, then each added row, then each roof. Start at 180° and move to 150°. If free, try 90°, then 45°. Stop at the first buckle, lifted foot or caught peak. Never press the covers together.',10.1)
 z=point(13,z+3,90,'02    If one side binds','Return to the last free angle. Check the latest tab against the ruler. Look for glue across a bend, tape over a free seam, reversed end labels or an edge stuck to the base. Lift that joint and retest before regluing.',10.1)
 z=point(13,z+3,90,'03    Fit the spine last','With the assembly completely dry, measure its natural closed gap. Set the loose outer cloth to accommodate this gap plus the boards. Keep the inner edges together when open. If they separate, refit the hinge.',10.1)
 assert z<234,z
 z=point(111,124,91,'How thick could it get?',f"A 0.5 mm grid found up to {layers} overlapping layers. At {cfg['stock_mm']:g} mm each, this gives {facts['estimated_paper_mm']:.2f} mm before glue, tape, air and covers. A real stack can be thicker. Allow a gap.",10.1)
 z=point(111,z+3,91,'What the model checked',f"Across {facts['angles_checked']} book positions the panels kept their edge lengths. The closed insert cleared the outer edge by {facts['closed_outer_margin_mm']:.1f} mm. All {facts['glue_lands_verified']} inter-panel tabs had matching paper to land on.",10.1)
 z=point(111,z+3,91,'What still needs a paper test','The animation assumes ideal hinges and paper with zero thickness. It cannot establish hinge strength, friction, freedom from collisions or reliable closure. If a trial fails, record the part ID and the angle.',10.1)
 assert z<234,z
 note(234,'A useful first test','Try ten gentle cycles without touching the figures. Record the closed gap, any catches, and whether the paired roofs meet again. Stop if you see new creases.',22)
def covers():
 for i,(title,name,offset)in enumerate([('Inside left','Spread',0),('Inside right','Spread',193),('Outside front','Jacket',0),('Outside back','Colophon',0)]):
  new(title)
  tx(12,13,'F O L D S C R I P T   A T E L I E R      /      P A G E   S K I N',9.1,water,'bold')
  tx(W-12,13,'%02d    /    16'%len(doc),9.3,gold,'bold','r')
  tx(12,26,title,21,ink,'title');tx(W-12,25,'SPINE ON THE '+('RIGHT'if i in (0,3)else 'LEFT'),9.1,quiet,'bold','r')
  x=C-96.5;y=35
  crop(name,x,y,193,204,offset,386 if i<2 else 193)
  if i<2:
   a=x+193*(1-i);b=y+180;j=1 if i else -1
   line(a,b,a+j*136,b-136,lemon,.48)
   def loc(s,t):return (a+j*(s+t)/sqrt(2),b+(-s+t)/sqrt(2))
   for m,n in [(2,53),(56,105),(108,157),(160,17*L-2)]:
    line(*loc(m+2,2.85),*loc(n-2,2.85),lemon,.95)
    for u in [m+2,n-2]:line(*loc(u,1.9),*loc(u,3.8),lemon,.76)
   for r in beds:
    if r['kind']!='bed' or r['side']!=j:continue
    f=18*r['ch']
    line(*loc(r['start'],f),*loc(r['end'],f),lemon,.54)
    for u in (r['start'],r['end']):dot(*loc(u,f),.48,lemon,water)
    for sc,_ in r['scores']:
     m,n=sc[0][0],sc[1][0]
     line(*loc(m+1,1.95+f),*loc(n-1,1.95+f),lemon,.92)
     for u in [m+1,n-1]:line(*loc(u,1.20+f),*loc(u,2.70+f),lemon,.76)
    X,Y=loc(r['start']+8,f+2.0);dot(X,Y,1.72,water,ink);tx(X,Y+.7,r['id'][1],6.1,lemon,'bold','c')
   dot(a+j*136,b-136,.61,lemon,water)
   line(a,b-.77,a,b+.77,lemon,1.4)
  tx(12,249,'Trim to 193 × 204 mm at the crop marks. Keep the top edge at the top of the book.',9.8,ink)
  tx(12,257,['Left    /    L00 on the long line. GA through GE on the five shorter lines.','Right    /    R00 on the long line. DA through DE on the five shorter lines.','Mount on the reverse of the right board. Keep the spine flexible.','Mount on the reverse of the left board. Keep the spine flexible.'][i],9.8,water)
  tx(12,268,key[:16],8.3,quiet);scale(150,263)
def guide():
 begin()
 for fn in (overview,supplies,anchors,links,roster,turrets,positions,borderbeds,channels,inspect,bench,testing,covers):fn()
 assert len(doc)==16
 finish('Guide')
if __name__=='__main__'and 'nets' not in sys.argv:guide()
