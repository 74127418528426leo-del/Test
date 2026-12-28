"""Assembly drawings use only the orchard part list, solved stations and print paths."""
from art import *
from importlib import import_module
from subprocess import check_output
from reportlab.lib.utils import simpleSplit
p=import_module('print')
c=p.doc('Orchard-Guide.pdf','The Orchard of Light | Illustrated workshop')
parts={b['id']:b for b in S['parts']}
sheets={a['id']:a['page']for a in json.loads((ROOT/'results/layout.json').read_text())}
frames=json.loads(check_output(['node','-e',"""const {pose}=require('./src/model'),s=require('./orchard.json');
console.log(JSON.stringify([0,45,90,135,180].map(a=>pose(s,a).joints)))"""],cwd=ROOT))
def block(x,y,w,title,items):
    tx(c,x,y,title,5.35,TEAL,'DB');y-=8
    for item in items:
        for line in simpleSplit(item,'DM',3.52,w):
            tx(c,x,y,line,3.52);y-=4.9
        y-=2.1
    assert y>12,(title,y)
    return y
def tag(x,y,key,tone=INK):
    circ(c,x,y,3.9,tone);tx(c,x,y-1,key,2.9,PAPER,'DB','center')
def section(x,y,frame,ids,k=.5):
    for j,key in enumerate(ids):
        J=frames[frame][key]
        col=[TEAL,RED,'#b88124','#245490'][j]
        points=[(x+a*k,y+b*k)for a,b in (J['feet'][0],J['tip'],J['feet'][1])]
        ln(c,points,col,1.05)
        for a,b in points:circ(c,a,b,.91,PAPER,col,.42)
        
        if k>.4:tag(points[1][0]-6,points[1][1],key,col)
        else:
            a,b=points[1]
            xx=x-13;yy=y+7+10*j
            ln(c,[(xx,yy),(a,b)],col,.16);tag(xx,yy,key,col)
p.page(c,'The Orchard of Light','01    /    Prepare the workbench. This is a research prototype. Test the small gate before committing to a full city.')
c.drawImage(str(ROOT/'site/orchard.jpg'),12*MM/MM,100,128,80)
block(12,90,122,'What moves',[
 'Two covers drive ten city gates and a central tree. Each new strip straddles both moving faces of its parent. All the ridges move from the book angle alone in the simulation.',
 'The city contains 70 strips. The tree adds six. The windows, stars and river are printed. Only the outlines, feet and central scores form the moving structure.',
 'Allow 480 × 337 mm on a flat table. The finished leaves measure 480 × 166 mm each. Closed thickness targets 4.90 mm including both covers.'])
block(145,172,120,'Print & measure',[
 'Use US Letter landscape, single sided, actual size. Disable fit, shrink, borderless zoom and duplex. Measure the bar above. Reprint if it is off by more than 0.2 mm.',
 'Begin with the one-sheet practice card. The full set uses tiles on pages 1–8 and strips on pages 9–13. Use a ruler, scissors, a blunt scoring tool, a caliper and a flat pressing board.',
 'Choose printable stock that measures about 0.16 mm. Allow up to 0.04 mm locally for one thin flexible film hinge including adhesive. Test coupons before cutting. Use grain parallel to the short centre score where possible.',
 'Make each cover from two printed faces and a stiff core. Count dry adhesive in the 0.45 mm total. Use a single unbroken core across each tiled seam. Use dry film sparingly. Press flat until set.',
 'Prepare offcuts for the shims, opaque edging 4 mm high and a 3 mm smooth rod with thin paper sleeves. See page 2. Use thin tape, a hard pencil, two temporary spacers and low-tack tabs for fitting.',
 'Keep trial pieces separate. Material compliance and bearing friction are unknown. Never squeeze the book shut to obtain a measurement.'])
p.finish(c,'Revelation 22:2   /   The two banks frame one tree. The paired leaves carry the river and the verse.')
p.page(c,'Make a constant gap','02    /    Assemble the two blank leaves and their hinge first. The binding is a prototype detail. Measure it before installing any artwork.')
rect(c,12,111,121,66,'#f4efe1')
def hinge(x,y,k):
    def tr(a,b):return x+k*a,y+k*b
    circ(c,x,y,k*2,GOLD,INK,.18);circ(c,x,y,k*1.65,PAPER);circ(c,x,y,1.50*k,TEAL)
    for i in (-1,1):
        a,b=tr(2.5,2*i-(.45 if i==-1 else 0))
        rect(c,a,b,9*k,.45*k,INK)
        ln(c,[tr(.1,1.99*i),tr(2.5,2*i),tr(4,2*i)],RED,1)
    for i in [-1,1]:
        ln(c,[tr(9,i*2),tr(9,0)],TEAL,.22)
        ln(c,[tr(8.7,i*1.7),tr(9,i*2),tr(9.3,i*1.7)],TEAL,.28)
    tx(c,x+8.55*k,y-1,'4 mm',3,INK,'DB','right')
    tx(c,x,y-1,'3',3,PAPER,'DB','center')
    tx(c,x+2.5*k,y-3.25*k,'Trim starts 2.5 mm from centre',2.96)
hinge(34,145,7)
tx(c,15,171,'Closed section   /   alternating tape connections in red',3,TEAL,'DB')
block(12,102,121,'A   /   Match the skins',[
 'Trim the straight red frame only. Join each left tile to its right partner in page order. Pair 1–2 with 5–6 for the front, 3–4 with 7–8 for the rear. Match the two long spine edges on each leaf. The outside right backs the inside left.',
 'Lay the inside faces up with the front leaf near you. Turn the rear inside pair by half a turn. Both spine edges should face the gap. Check that A faces A and the same letters align across the book.',
 'For the practice model use two 56 × 119 mm leaves. Marked side up, outlined stops towards you. Use the same thicknesses.'])
block(144,172,121,'B   /   Make a free hinge',[
 'Use a 478 mm long rod. Roll 12 individual paper sleeves 38.5 mm long, inside diameter 3.3 mm and finished outside diameter 4 mm. Glue only the paper to itself. Let it set off the rod.',
 'Thread the rod. Centre the sleeves at 20, 60, 100 mm and every 40 mm through 460 mm. For the small gate use a 54 mm rod and two 24 mm sleeves centred at 14 and 42 mm.',
 'Set the inner faces level on a jig with a 5 mm space between trimmed edges. Centre the barrel in the gap. Its lower tangent sits level with both inner faces. Tape alternate sleeves to opposite leaves along that tangent. Keep tape clear of the next sleeve and all hinge pads.',
 'Retain the rod ends within the book width using small collars on the rod only. Leave room for free rotation. Test the bare leaves. They should open level and close parallel against temporary 4 mm spacers.',
 'Prepare two 166 × 5 mm side stops and two 235 × 4 mm end stops, all 4 mm thick. For practice use two 119 × 5 and one 46 × 4 mm. Dry fit on the front inside edges. Attach after testing the moving pieces.'])
p.finish(c,'The simulation checks a solid 4 mm barrel envelope. Its sleeves, tape bends, collars and bearing play require a bench test.')
p.page(c,'Make one moving gate','03    /    Start with A on the practice sheet. The small card omits the upper two floors of each tower.')
p.strip(c,parts['A'],21,136,S)
tx(c,21,172,'FRONT HALF',2.9,TEAL,'DB');tx(c,113,172,'REAR HALF',2.9,TEAL,'DB','right')
ln(c,[(67,132),(67,123)],RED,.4);tx(c,67,118,'Score across the narrow centre',3,RED,'DB','center')
block(12,103,121,'C   /   Cut and pre-fold',[
 'Keep the ID next to each cut piece. Mark it lightly on the blank back. Cut the solid red perimeter. Never cut the dark child pads or split a pair in two.',
 'Score only the cream dashes across the narrow waist. Bend into a roof with the two blank backs facing each other. The print stays outside. The strip has two loose ends called feet.',
 'Place two 32 × 4 mm shims on the A rectangles, one per leaf. Finished height with adhesive is 0.45 mm. The outer edge of each pad is 24.5 mm from the trimmed spine edge. Let the shims set flat.'])
# Enlarged diagram. The tape crosses from the pad to the printed exterior.
rect(c,143,116,123,62,'#f4efe1')
rect(c,148,126,111,3,INK);rect(c,180,129,28,3.15,TEAL)
poly(c,[(208,132.15),(232,163),(230.9,163.9),(206.9,133)],GOLD)
ln(c,[(186,132.5),(206,132.5),(207,134.4),(219.6,150.8)],RED,1.25)
tx(c,148,159,'Tape on the print',3.6,RED,'DB');ln(c,[(184,160),(199,160),(216,146)],RED,.3)
tx(c,149,132,'4 mm shim',3,INK,'DB');tx(c,246,156,'Foot',3,TEAL,'DB','center')
tx(c,207,119,'Moving edge',3,RED,'DB','center');ln(c,[(207,123),(208,131)],RED,.28)
block(144,103,121,'D   /   Attach both ends',[
 'Hold the book partly open. Align the front foot to the outer edge of the front pad, ridge pointing towards the fore-edge when closed. Dry fit the other foot on the rear pad.',
 'Use one flexible strip across each joint, cut to the width of the foot. Anchor 3 mm to the pad and 3 mm to the printed foot. Leave the bend free. Keep adhesive off the pivot line. Burnish the two lands only.',
 'Check A first. Fold AL1 and AR1 the same way. Fit them to their matching marks on both faces of A, at the edge nearer its ridge. Use no shim on a moving parent. Open and close slowly before proceeding.'])
p.finish(c,'Schematic at right shows one end only. Tape thickness, local relief and the live bend need a real coupon test. Never glue the blank backs together.')
p.page(c,'Build from the river outward','04    /    Add one tier per pass. Open and close the assembly gently after every pair of feet. Stop immediately if one side resists.')
section(66,113,4,['T','U','W','Y'],.43)
ln(c,[(16,113),(116,113)],INK,.35)
tx(c,67,106,'Tree at 180°   /   central section',3.05,TEAL,'DB','center')
block(12,95,120,'E   /   Root and crown',[
 'Place two 20 × 4 mm shims on the T marks. The moving edges sit 17.5 mm from the trimmed hinge edges. Fit T as you did A. Its printed trunk should face you.',
 'Add U to both T faces. Attach V, W and X side by side on U. Add Y to W. Use the dark pads on the print. No extra shims, braces or loose decorations.',
 'Proceed through E and F, D and G, C and H, B and I, then A and J. Fit one 32 × 4 mm shim to each matching base mark. Complete the roots before adding the upper tiers.'])
block(144,172,121,'F   /   Give each gate two towers',[
 'Each district uses its own letter. For A install AL1 and AR1 on A, AL2 on AL1 and AR2 on AR1. Finish with AL3 on AL2 and AR3 on AR2. Repeat by letter. The small trial ends at tier 1.',
 'The number below is the print page. Each row follows the order of attachment. See the parent column on the next page for the tree.'])
keys=['Gate','L1','R1','L2','R2','L3','R3']
for i,j in enumerate(keys):tx(c,154+i*16.7,118,j,3.22,TEAL,'DB','center')
for i,key in enumerate('ABCDEFGHIJ'):
    y=110-6.8*i
    if i%2==0:rect(c,144,y-1.5,120,6.6,'#f4efe1')
    tx(c,146,y,key,3.25,RED,'DB')
    for j,suf in enumerate(keys):tx(c,154+j*16.7,y,sheets[key+('' if j==0 else suf)],3.18,INK,'DM','center')
tx(c,144,38,'Tree strip pages',3.3,TEAL,'DB')
for j,id in enumerate('TUVWXY'):tx(c,144+20*j,31,id+'   '+str(sheets[id]),3.4,INK,'DB')
p.finish(c,'Check stance from both ends. A skewed ridge indicates a misplaced foot. Lift the tape and reseat it before installing another stage.')
p.page(c,'Measure the real object','05    /    Side views show the central fold chain. The circles mark working hinges. Their positions come from the same model as the film.')
for i,j in enumerate([1,2,3,4]):
    x=31+i*65
    section(x,125,j,['T','U','W','Y'],.32)
    tx(c,x+6,115,str(45+45*i)+'°',3.65,TEAL,'DB','center')
block(12,103,121,'G   /   Close under its own motion',[
 'Fit the opaque stops to the three free edges of the front. Set them flush and let the adhesive cure fully. Use the book covers alone. No finger may guide a tower or tuck in the tree.',
 'Record at 0°, 1°, 5°, 45°, 90°, 135° and 180° both ways. At zero, check all edges against light. Look for a raised cover or a trapped point. Check centre and corners with a caliper. Measure without squeezing.',
 'If the stack bows, stop. Locate the first contact with a loose tissue strip. Check shims, excess glue, orientation and tape. A failed fit requires a recorded revision and a new replay.'])
tx(c,144,103,'Tree registration',5.35,TEAL,'DB')
for j,k in enumerate(['ID','Parent','Offset','Leg','Foot','Peak at 180°']):tx(c,[145,159,182,202,219,236][j],94,k,3.06,TEAL,'DB')
for i,key in enumerate('TUVWXY'):
    b=parts[key]
    for j,a in enumerate([key,b['parent'] or 'Book',b['q'],b['L'],b['foot'],'%.2f'%frames[4][key]['tip'][1]]):tx(c,[145,159,182,202,219,236][j],87-5.5*i,a,3.3)
block(144,49,120,'Measure in millimetres',[
 'Book offset starts at the rod axis. Other offsets start at the parent foot and run towards its ridge. Peaks are above the front inner face. Record 25 full cycles on each of two independently built full copies.'])
p.finish(c,'Photograph every fault and save continuous opening and closing footage. The worksheet in the repository lists the evidence needed for review.')
c.save()

