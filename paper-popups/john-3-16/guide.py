"""Illustrated assembly guide and split print files."""
from design import *
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor
import fitz
for n,f in [('Serif','fraunces/Fraunces_400Regular.ttf'),('Sans','dm-sans/DMSans_400Regular.ttf'),('Bold','dm-sans/DMSans_700Bold.ttf')]:
 pdfmetrics.registerFont(TTFont(n,str(ROOT/'fonts'/f)))
O=ROOT/'output';O.mkdir(exist_ok=True)
m=build();c=canvas.Canvas(str(O/'Guide.pdf'),pagesize=(792,612),pageCompression=1)
c.setTitle('The Gift of Everlasting Life | Assembly guide')
ink='#342630';gold='#A46A24';teal='#17666C';ruby='#81233C';paper='#FCF5E6';muted='#6B5850'
def col(v):return HexColor(v)
def rect(x,y,w,h,v):
 c.setFillColor(col(v));c.rect(x,y,w,h,stroke=0,fill=1)
def line(x,y,X,Y,v=gold,w=1,d=None):
 c.setStrokeColor(col(v));c.setLineWidth(w);c.setDash(d or []);c.line(x,y,X,Y);c.setDash([])
def txt(x,y,s,sz=11,f='Sans',v=ink):
 c.setFont(f,sz);c.setFillColor(col(v));c.drawString(x,y,s)
def para(x,y,s,width,sz=11,lead=16,v=ink,f='Sans'):
 for t in simpleSplit(s,f,sz,width):txt(x,y,t,sz,f,v);y-=lead
 return y
def block(x,y,title,body,w):
 txt(x,y,title,14,'Serif',ruby)
 return para(x,y-22,body,w)-17
def page(n,title,sub):
 rect(0,0,792,612,paper);rect(0,600,792,12,ruby)
 txt(36,572,'THE GIFT OF EVERLASTING LIFE',10,'Bold',gold)
 txt(36,534,title,27,'Serif',ink);txt(36,513,sub,11,'Sans',muted)
 line(36,498,756,498);line(36,37,756,37)
 txt(36,21,'JOHN 3:16  /  PAPER ENGINEERING GUIDE',8,'Bold',teal)
 txt(723,21,f'{n} / 7',9,'Bold',teal)
def end():c.showPage()
page(1,'The Gift of Everlasting Life','A folding John 3:16 card  /  illustrated build guide')
p=O/'Preview.png'
if p.exists():c.drawImage(ImageReader(str(p)),36,118,490,365,preserveAspectRatio=True,anchor='c',mask='auto')
txt(548,464,'The finished design',17,'Serif',ruby)
y=para(548,438,'Six standing paper panels reveal a heart wreath, world, cross, lilies and the complete verse as the card opens.',205,12,17)
y=block(548,y-15,'What you will need','Two base leaves, 21 cut pieces, cardstock, a sharp craft knife, cutting mat, ruler, blunt stylus, flexible tape and paper glue.',205)
para(548,y-3,'The picture shows a digital render of the cut geometry. A physical prototype has not been made.',205,10,14,muted)
txt(36,76,'Print the four Cut files at 100% on US Letter landscape paper.',13,'Bold',teal)
end()
page(2,'How the card moves','The base opens like a book. The paper links pull each panel up together.')
# Side elevation at a 120 degree opening
t=2*pi/3;s=sin(t/2);cc=cos(t/2);ny=-8/60*s;nz=sqrt(1-ny*ny);k=s*ny+cc*nz;z=s*nz-cc*ny
def side(b,h=0,rear=False):
 if rear:Y=-b*cos(t)+h*sin(t);Z=b*sin(t)+h*cos(t)
 else:Y=-(b+h*k);Z=h*z
 return (500+1.55*Y,136+1.55*Z)
def seg(a,b,v,w=2,d=None):line(*a,*b,v,w,d)
seg(side(184),side(0),gold,4);seg(side(0,rear=True),side(184,rear=True),gold,4)
colors=[ruby,teal,gold,'#517445','#7A3857']
for lab,b,h,v in zip(['A','B','C','D','E/F'],[8,24,40,56,72],[126,108,115,72,44],colors):
 seg(side(b),side(b,h),v,3)
 a=side(b,h);txt(a[0]-7,a[1]+9,lab,11,'Bold',v)
for n,a,b,l,u,h in m['links']:
 seg(side(m['panels'][a]['b'],h),side(m['panels'][b]['b'],h),teal,1,[2,2])
seg(side(8,rear=True),side(8,60),gold,2)
txt(42,467,'SIDE VIEW  /  120° OPEN',10,'Bold',teal)
txt(638,376,'Rear leaf',12,'Bold',gold);line(666,370,*side(145,rear=True),gold,.8)
txt(48,159,'Front leaf',12,'Bold',gold);line(110,155,*side(156),gold,.8)
y=para(42,83,'A heart wreath   B world   C cross   D lilies   E/F verse plaques',680,11,15,ink,'Bold')
para(42,60,'Dashed lines are the links. Two K arms drive A from the rear leaf. This side view simplifies the width of the pieces.',690,9,12,muted)
end()
page(3,'Print and cut','Use the four Cut files in order. Their page numbers follow the combined 11-sheet set.')
y=block(40,466,'1  /  Check scale','Print landscape at Actual Size or 100%. Measure the 25.4 mm bar on each sheet. Turn off fit to page. Use 160–200 gsm matte cardstock for the parts and a sturdy base.',338)
y=block(40,y,'2  /  Cut the openings','On sheet 3, cut the small heart and leaf openings in A before cutting the outside. Use a cutting mat and several light passes. Keep the narrow bridges intact.',338)
block(40,y,'3  /  Keep the feet','Cut solid outlines. Score dashed lines lightly with a blunt tool. Keep the pale tabs attached to each panel. Trim the base leaves on sheets 1 and 2.',338)
y=block(413,466,'Sheet map','1–2  Front and rear base leaves. 3  Heart wreath A. 4  World B. 5  Cross C. 6  Lilies D.',335)
y=block(413,y,'Sheet map continued','7  Verse plaques E and F. 8  Links 1–6. 9  K drive arms. 10  Cross inset and petals P1–P6. 11  Reverse emboss guides.',335)
block(413,y,'Tools','Use a metal ruler for straight folds. Keep adhesive off the hinge lines. Test the paper and glue on a scrap first.',335)
end()
page(4,'Score and prepare','Work with the printed faces up unless the step says otherwise.')
y=block(40,464,'Join the base','Place the two leaves side by side with the spine edges touching. The front and rear labels must face up and read correctly. Tape the seam on the underside with flexible tape. Keep the edges touching without overlap.',340)
y=block(40,y,'Fold the feet','Score each dashed foot line. Bend the feet toward the printed face of the panel, so they lie on the front leaf when the panel stands. Dry-fit against the matching A–F boxes.',340)
block(40,y,'Prepare the links','Score both ends of each link on sheet 8. The free middle stays straight. Fold the A tab toward the donor face and the B tab toward the back of the next panel.',340)
y=block(413,464,'Make the verse tactile','Before folding E and F, place each plaque face down on a soft mat. Align its mirrored guide from sheet 11 to the back. Trace the letters gently with a blunt stylus. Remove the guide and check the front.',335)
y=block(413,y,'Fold the K arms','Score both ends of each arm on sheet 9. The 8 mm FOOT goes on the rear leaf. The 6 mm TOP goes behind A. The middle section stays straight.',335)
block(413,y,'Dry-fit the relief','Match the inset to the cross. Place P1–P3 on the left lily and P4–P6 on the right lily. Keep the numbered pieces in a small tray.',335)
end()
page(5,'Assemble the standing layers','Keep the card open on a flat surface. Let each glue joint set before testing the fold.')
y=block(40,465,'Start at the front','Glue E and F feet into the matching boxes on the front leaf. Hold the plaques upright while the glue sets. Add D at its two marked feet, then C, B and A in that order.',345)
y=block(40,y,'Connect the front pairs','Link 5 joins D to E. Link 6 joins D to F. Link 4 joins C to D. Glue the A tab to the front face of the first named panel and the B tab to the back of the second.',345)
block(40,y,'Connect the center','Link 3 joins B to C. Links 1 and 2 join A to B. Match each link height to the table on the next page. Keep the middle free of glue.',345)
y=block(413,465,'Add the drive arms','Glue each K FOOT to its marked box on the rear leaf. Glue each TOP to the back of A, 60–66 mm above its foot line. The free middle is 60 mm long.',332)
y=block(413,y,'Add the relief','Glue the cross inset face up onto C, matching its outline. Glue only the bottom 3 mm of each petal onto D. Lift the free tips very slightly for depth. Check that they stay within the card when closed.',332)
block(413,y,'Test slowly','Open and close a little at a time. Stop if any piece catches. Reposition the joint while the glue is still workable. Allow all glue to dry before closing fully.',332)
end()
page(6,'Glue locations','Measurements are in millimetres. Height is measured from each panel’s foot line.')
rect(40,445,710,32,teal)
for x,s in [(52,'Link'),(150,'From → to'),(305,'Across x'),(455,'Height'),(570,'Free span')]:txt(x,456,s,11,'Bold','#FFFFFF')
for i,(n,a,b,l,r,h) in enumerate(m['links']):
 y=416-i*36
 if i%2==0:rect(40,y-10,710,35,'#F1E5CC')
 for x,v in [(52,str(n)),(150,a+' to '+b),(305,f'{l}–{r}'),(455,str(h)),(570,str(m['panels'][b]['b']-m['panels'][a]['b']))]:txt(x,y,v,12,'Sans',ink)
y=block(40,173,'Base positions','Distance from spine to foot line  /  A 8, B 24, C 40, D 56, E and F 72. The printed boxes give the across-page positions. Measure x from the left edge of the trimmed base.',350)
block(413,173,'Drive arms','K1 sits at x 48–60 and K2 at x 194–206. Both rear feet start 8 mm from the spine. Their tops attach to A at height 60–66.',335)
para(40,73,'Petal centers on D, in x and height  /  P1 (41, 46), P2 (64, 46), P3 (53, 55), P4 (189, 46), P5 (212, 46), P6 (201, 55). Match the tilt to the printed petals.',710,9,12,muted)
end()
page(7,'Review and care','What the design checks cover, and what still needs a real paper test.')
y=block(40,464,'Checked in the model','The cut panels remain connected after a 0.5 mm inset. The glue tabs fit on solid paper. The ideal linkage preserves its lengths at 181 opening angles. The verse is printed across two separate plaques.',340)
y=block(40,y,'Design trade-offs','The globe and cross are layered flat forms. The drive-arm pads leave square shoulders inside the wreath. The petals have free tips. The full verse can be embossed by hand.',340)
block(40,y,'Limitations','Real paper thickness, glue and stiffness can cause binding. The geometry check does not establish that a physical card will close perfectly. Make a plain-paper test before using heavy stock.',340)
y=block(413,464,'If it catches','Check that all feet sit on their boxes and every free span has the correct length. Look for glue on hinges. Gently lift a sticking petal or flatten it if it snags.',335)
y=block(413,y,'If it will not rise','Check both K arms and the direction of their top tabs. Confirm that the links join the correct pair of panels and the feet fold toward the front.',335)
block(413,y,'Verse text','For God so loved the world, that he gave his only begotten Son, that whosoever believeth in him should not perish, but have everlasting life.  John 3:16, KJV.',335)
end();c.save()
src=fitz.open(O/'Cut.pdf')
for name,start,stop in [('Cut_01.pdf',0,2),('Cut_02.pdf',2,5),('Cut_03.pdf',5,8),('Cut_04.pdf',8,11)]:
 d=fitz.open();d.insert_pdf(src,from_page=start,to_page=stop-1);d.save(O/name,garbage=4,deflate=True);d.close()
src.close()
print('Guide and split cut sheets written')
