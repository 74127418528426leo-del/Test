"""Assembly booklets generated from the shipped models and panel proofs."""
from workshop import *
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase.pdfmetrics import stringWidth as length
PAPER='#fffcf6'; LIGHT='#edf1ef'; HAZE='#536366'; LIME='#bbdace'; NAVY='#173339'
collection={
'heart':dict(order='DCBAW',number='01',desc='Four flowering crowns and a pair of dancers',deck='A heart-shaped canopy opens over a blush page. A second support lifts the couple by their joined silhouette.',
    kit='Seven sheets. Keep all 28 loose heart leaves aside for the last test.',
    notes={'D':'Find the smallest crown. The front of this piece has no numbered patches. Leave its loose leaves off for now.',
    'C':'Keep both side branches level. All three strips should lie flat against D without pulling the trunk sideways.',
    'B':'Center the hanging heart in the window. Keep the stem free of glue and check that it lies inside the crown.',
    'A':'Keep LOVE on your left. The thin red line joins the word to the trunk. Do not glue the letters to the base.',
    'W':'Keep the dancers together. The taller figure stays left. Both tiny feet land on their own pads to the right of the tree.'},
    cuts=['Pencil A, B, C and D on the white backs. Start each window by gently pinching only waste paper. Snip a short entry and open the sheet flat.',
          'Cut around the inside of the wreath. For B, work around the red pendant and leave its stem attached. The O in LOVE has a small opening.',
          'Follow the outside last. Smooth out tight leaf notches if needed. Keep the dancers joined at their fingertips. Narrow leg and trunk slots may stay solid.'],
    fault='If the pendant catches, flatten the stem and check links 4–6. If the dancers lean, reset the narrow KW leg. Remove any leaf that hits a fold.'),
'clipper':dict(order='NSMR',number='02',desc='A three-masted ship on a blue chart',deck='The jibs and full-height masts stand on different layers. Nine timber strips separate the sides of the hull and form a stepped deck.',
    kit='Eight sheets. Sheet 8 is an optional guide for fine dark sewing thread.',
    notes={'N':'The three tall dark ladders stay on the near hull. Set both blue feet on their N marks. The bow points left.',
           'S':'Keep the triangular bow sails to the left of the three ladders. The middle deck sits 3 mm below the outer two.',
           'M':'Support the mast tips as you lower the piece. Keep thread flat against this panel. No thread should touch another moving panel.',
           'R':'Set the far hull closest to the spine. All four hull outlines should nest without the cabins bending the long sails.'},
    cuts=['On M, start inside the pale openings. Pinch a scrap of white waste, snip and turn the paper. Leave the cream shapes attached to the mast edges.',
          'Cut the three masts and both flags as one piece with the hull. Protect the narrow bowsprit at the left. S carries the triangular sails on a separate plane.',
          'On N, trim around each tapered ladder. Keep the rungs and blocks printed. On R, follow the rooflines. Keep two feet on every hull.'],
    fault='If the masts bow, ease or remove taut thread. If the hull twists, compare the three strips in that row. Recheck the lower middle deck.'),
'summit':dict(order='P B T H C F M'.replace(' ',''),number='03',desc='A timber crossing below twin peaks',deck='A separate bridge crosses the painted river. The cascade, cabin, hikers and spruce trees each stand at a different place on the trail.',
    kit='Six sheets. Keep both bridge rails separate until you attach the plank deck.',
    notes={'P':'The near bridge rail has no gold link patch. With the arch centered over the stream, its two feet land on opposite banks.',
    'B':'Keep the arch over the water. Press across the full width of the plank deck. Both piers must land squarely.',
    'T':'Place the tall pair of spruce trees at the right. There is no strip to attach yet. Leave space for the hikers on the left.',
    'H':'The hikers stand left of the spruces. The short sandy path connects to the right pier of B.',
    'C':'Align the cabin behind T. Its roof must stay clear of the moving spruce tops.',
    'F':'The waterfall stands behind H, left of the log cabin. Check the narrow green connection before pressing.',
    'M':'The highest peaks are the last picture to mount. The water strip joins the cascade. Check all four ends before gluing.'},
    cuts=['On M, follow the blue ridges and both peaks. Trim tree tips in small turns. Keep the whole forest connected to the mountain.',
          'Sheet 4 has four parts. F carries the cascade, C the cabin, T the tallest loose trees and H the small hikers. Write the letters on their backs first.',
          'Start each bridge arch from the lower edge. Leave the rail triangles printed. Keep both feet, even on the front rail with no gold link patch.'],
    fault='If the bridge bows, free one end of the wide deck and align the piers again. A flat waterfall usually means that link 1 or 2 missed F.')}
def label(x,y,s,n=3.5,c=INK,f='sans',a='left'):
    w=length(s,f,n);lower=x-({'mid':.5,'left':0,'end':1}[a])*w
    assert lower>=3 and lower+w<=157,(name,num,s,w)
    txt(x,y,s,n,c,f,a)
def wrap(x,y,w,s,n=4.05,c=INK,lead=None,f='sans'):
    for v in simpleSplit(s,f,n,w):
        label(x,y,v,n,c,f);y-=lead or n*1.31
    return y
def step(y,i,title,body):
    dot(15,y+1.3,3.97,accent);label(15,y+.05,str(i),3.6,'#ffffff','bold','mid')
    label(23,y,title,4.62,accent,'bold')
    return wrap(23,y-6.4,124,body,3.74,INK,4.77)-4.7
def pic(path,x,y,w,h):
    g.C.drawImage(name+'/'+path+'.jpg',x,y,w,h)
def header(category,title):
    global num
    num+=1;start();rec(0,0,160,232,PAPER)
    label(11,220,d['title'].upper()+'   /   '+category.upper(),3.27,accent,'mono')
    label(149,220,'%02d'%num,3.27,accent,'mono','end')
    line(11,216,149,216,'#c6bdb1',.29)
    label(11,201.5,title,8.47,INK,'title')
def foot(s,y=42):
    assert y>=25,(name,num,y)
    rec(11,9,138,16,LIGHT,r=1.5)
    z=wrap(15,18.8,130,s,3.35,NAVY,4.25,'bold')
    assert z>7,(name,num,s)
    eop()
def cover():
    global num
    num=1;start();rec(0,0,160,232,accent)
    label(11,218,'PAPER POP-UPS     /     STUDY   '+s['number'],3.37,'#fff3ce','mono')
    label(10,192,d['title'],15.8,'#fffef9','title')
    pic('Preview',0,76.7,160,106.67)
    label(11,63,s['desc'],5.32,'#fff3ce','bold')
    wrap(11,52,136,s['deck'],4.24,'#ffffff',5.56)
    line(11,26,149,26,'#f4d7ab',.26)
    label(11,17,'ILLUSTRATED ASSEMBLY GUIDE     /     DIGITAL PROTOTYPE',3.04,'#ffefda','mono')
    label(11,10,'The model uses the printable parts. A physical trial is still pending.',3.35,'#ffffff')
    eop()
def key():
    header('Inventory','Find the moving pieces')
    n=len(panels)
    for i,k in enumerate(s['order']):
        q=panels[k]
        x=11+(i%2)*71;y=156-(i//2)*36
        rec(x,y,67,35,'#f1eee5',r=1.5)
        _,w,h=q['box'];scale=min(59/w,23.7/h)
        g.C.drawImage(name+'/tex/guide-'+k+'.png',x+33.5-scale*w/2,y+9.4,scale*w,scale*h,mask='auto')
        label(x+3,y+3.1,k+'   '+q['title'],3.35,INK,'bold')
        sh=next(i for i,t in enumerate(d['sheets'],1) if any(a[0]==k for a in t['parts']))
        label(x+64,y+3.1,'SHEET '+str(sh),2.74,accent,'mono','end')
    y=156-((n-1)//2)*36-7
    label(11,y,'Also set aside',4.22,accent,'bold')
    y=wrap(11,y-6,138,f"Two base leaves, {len(links)} numbered strips and two K supports. "+s['kit'],3.76)
    if name=='heart':pic('detail',89,84,52.5,35)
    if name=='clipper':pic('detail',11,30,89,59.33)
    foot('These pictures identify the parts. Print the matching Cut.pdf at 100% for the full-size outlines.',y)
def basics():
    header('Preparation','Print and join the book')
    rec(11,130,138,61,LIGHT,r=2)
    for i in [0,1]:
        g.C.drawImage(name+'/tex/guide-'+('front' if i==0 else 'back')+'.png',17,133+27.5*i,37.8,27.4)
        rec(17,133+27.5*i,37.8,27.4,None,'#7c857c',.22)
    line(15,160.5,57,160.5,HOT,.7)
    for y,v in [(174,'2   Rear leaf'),(159,'Tape the blank side'),(145,'1   Front leaf')]:label(62,y,v,4.18,INK,'bold')
    y=step(120,1,'Check the size','Use US Letter, landscape, one side and actual size. Turn off Fit and borderless enlargement. Every scale bar must be one inch (25.4 mm).')
    y=step(y,2,'Gather the tools','Use small scissors, a ruler, a pencil, a glue stick and flexible tape. Try copy paper first. For a sturdier trial, try 160–200 gsm for the leaves and 120–160 gsm for the parts.')
    y=step(y,3,'Tape one straight seam','Trim the two rectangles. Put sheet 1 near you, sheet 2 beyond it. Butt the long spine edges together. Flip as a pair, tape the blank side, then fold prints together and reopen.')
    foot('One trimmed leaf measures 254 × 184 mm. The fully open base measures 254 × 368 mm.',y)
def specials():
    header('Cut order',{'heart':'Keep the heart suspended','summit':'Follow the skyline','clipper':'Cut around the rig'}[name])
    if name=='heart':
        p=panels['D'];x,w,h=p['box'];scale=min(124/w,73/h)
        begin(80-(x+w/2)*scale,118,scale)
        g.C.drawImage(name+'/tex/guide-D.png',x,0,w,h,mask='auto')
        for i,(a,b,ang,c) in enumerate(d['petals']):
            dot(a,b+4,2.06,'#ffecb4',INK,.28)
        end()
        label(80,112,'Optional leaf positions on D after the first fold test',3.34,accent,'bold','mid')
    elif name=='clipper':
        rec(11,111,138,82,LIGHT,r=2);begin(142,114,-.48,.48)
        paint(outlines(panels['M']['rings']),'#c1d1d0',INK,.43)
        for k,x,y,u,v,w in d['threads']:
            line(x,y,u,v,INK,.55)
            dot(x,y,1.08,HOT);dot(u,v,1.08,HOT)
        end()
    else:
        pic('detail',18.5,111,123,82)
    y=104
    for i,(t,u) in enumerate(zip(['Begin with the inside','Keep the joints intact','Finish the outline'],s['cuts']),1):
        if name=='summit':t=['Shape the peaks','Separate the valley','Open the two arches'][i-1]
        y=step(y,i,t,u)
    foot({'heart':'Small folded leaves go on D after testing. Bend one half up slightly and glue the other half near a gold dot. Add a few at a time.',
          'clipper':'For optional rigging, use sheet 8 before mounting. Fix each end to the back of M with a tiny dab of glue. Keep the thread slack-free without bending a mast.',
          'summit':'The deck is a working connector. Keep the colored ends and the entire 20 mm span between its fold lines.'}[name],y)
def folds():
    header('Hinges','Fold the feet and strips')
    rec(11,136,138,55,LIGHT,r=2)
    # Face-up strip and its face-down position after a lateral turn.
    A=links[0][1]
    rec(21,145,21,41,'#976439',INK,.23);rec(21,145,21,8,GOLD);rec(21,178,21,8,BLUE)
    for h in (153,178):fold(21,h,42,h)
    for h,sx in ((147.6,'1A'),(180.5,'1B')):label(31.5,h,sx,3.8,INK,'bold','mid')
    label(31.5,163,'FREE',3.1,'#ffffff','mono','mid')
    rec(91,141,45,29,'#b4c9bb',INK,.25)
    rec(102,145,21,41,'#ffffff',INK,.25)
    for h in (153,178):fold(102,h,123,h)
    rec(102,145,21,8,None,'#c18a1b',.54)
    label(112.5,147.6,'A down',3.37,INK,'bold','mid');label(112.5,180.8,'B up',3.37,INK,'bold','mid')
    line(49,163,84,163,accent,.6);path([(80,165.5),(84,163),(80,160.5)],accent,.6)
    label(66.5,168,'Turn sideways',3.5,accent,'bold','mid')
    label(66.5,155,'Panel '+A,3.6,INK,'bold','mid')
    y=step(125,1,'Crease every blue dash','Fold each picture foot up onto its printed face, then flatten it briefly. Flex both end folds of every strip. Fold the K feet onto the colored side as well.')
    y=step(y,2,'Glue gold A, print against print','Lay each picture face up. Set A below B, flip the strip sideways and glue the printed gold end onto its numbered patch. The A crease meets the top of the patch. B points up.')
    y=step(y,3,'Leave the free end dry','The white back of the strip faces you. Keep the center span and B dry. Let the A joints set, then refold the feet. Hold the book open flat, front page nearest you.')
    foot('A goes on the printed face. B will go on the next white back. Do not glue the moving center between the creases.',y)
def register():
    header('Link chart','Match each numbered strip')
    label(11,190,'All lengths are in millimetres. The patterns include both 5 mm tabs.',3.85,SUB)
    xv=[15,35,60,84,110,140]
    rec(11,171,138,11,accent)
    for x,t in zip(xv,['No.','A face','B back','Span','Width','Press']):label(x,175,t,3.3,'#ffffff','bold','mid' if x>15 else 'left')
    for i,(n,a,b,x,u,h,l,skin) in enumerate(links):
        y=171-(i+1)*9.2
        rec(11,y,138,9.2,LIGHT if i%2==0 else PAPER)
        for j,(xp,v) in enumerate(zip(xv,[n,a,b,l,u-x,panels[b]['b']+h+2.5])):
            label(xp,y+3.55,str(v),3.65,INK,'mono','mid' if j else 'left')
    y=step(y-12,1,'Read the last column','Measure from the spine toward you to the center of B while the pieces lie flat. The dots on the next pages show where to press.')
    n,a,b,x,u,h,l,skin=links[0]
    y=step(y,2,'Try the first strip',f'Strip 1 is {u-x} mm wide and {l+10} mm long. Fold at 5 and {l+5} mm from the A end. Glue 1A on {a} first. Later, 1B lands behind {b}, {panels[b]["b"]+h+2.5} mm from the spine.')
    foot('Attach all gold A ends before stacking. Assemble from the nearest row back toward the spine.',y)
def mounting(k,i):
    q=panels[k];b=q['b']
    header('Layer %02d of %02d'%(i+1,len(panels)),k+'   '+q['title'])
    affected=[t for t in links if t[1]==k]
    label(80,190,'SPINE   /   HINGE AWAY FROM YOU',3.13,SUB,'mono','mid')
    rec(16.5,94,127,92,'#eeeae1',INK,.27)
    begin(16.5,186,.5,-.5)
    for h in s['order'][:i+1]:
        r=panels[h];begin(0,r['b'])
        paint(outlines(r['rings']),'#ffffff' if h==k else '#c9d5d1',INK if h==k else '#98aaa5',.47)
        if h==k:
            for a,u in r['feet']:
                rec(a,0,u-a,8,'#a4dceb',INK,.4);line(a,0,u,0,'#1278a4',.85)
            for n,A,B,a,u,z,l,skin in affected:
                rec(a,z,u-a,l,None,'#b4662e',.42)
                rec(a,z+l,u-a,5,'#f3a89b')
        end()
    end()
    line(16.5,186,143.5,186,HOT,.65)
    for n,A,B,a,u,z,l,skin in affected:
        X=16.5+.25*(a+u);Y=186-.5*(b+z+l+2.5)
        dot(X,Y,3,HOT);label(X,Y-1.08,str(n),3.2,'#ffffff','bold','mid')
    label(16.5,87,'Blue feet   /   White back facing up',3.21,'#1c7394','bold')
    label(143.5,87,'Red dots   /   Press B' if affected else 'Feet only',3.21,HOT,'bold','end')
    y=step(77,1,'Try it dry',s['notes'][k])
    text='Tip the panel toward you, top first, without swapping left and right. '
    text+=f'Set the folded feet underneath. Align the creases {b} mm from the spine, on the near-spine edge of the gold pads.'
    if len(q['feet'])==1:text=text.replace('feet','foot').replace('creases','crease').replace('gold pads','gold pad')
    y=step(y,2,'Match the foot line',text)
    note=('Glue only the blank backs of the folded feet and the B ends. Press the feet first, then '+
        ', '.join(str(v[0])+'B' for v in affected)+'. Let the joints set flat.' if affected else 'Glue only the blank backs of the folded feet. Press down without sliding. Let the joints set flat.')
    if len(q['feet'])==1:note=note.replace('the blank backs of the folded feet','the blank back of the folded foot').replace('the feet first','the foot first')
    foot(note,y)
def closure():
    header('Rear supports','Let the cover set the tops')
    pic('rear',21.5,116,117,78)
    b=d['offset'];h=d['arm'];span=b+h
    y=step(106,1,'Fix the two K feet',f'On sheet 2, place the K creases {b} mm from the spine. Point TOP away from the spine and keep the blank backs up. Glue only the white backs of the folded feet. Let dry.')
    y=step(y,2,'Rehearse with no glue',f'Close the rear leaf over the flat stack. The full TOP tabs must meet the backs of {" and ".join(k for k,a,z in d["legs"]) if name=="heart" else d["legs"][0][0]}, {span}–{span+6} mm from the spine. Reopen the book.')
    y=step(y,3,'Close once to bond',f'Coat only the blank backs of the two TOP ends. Close the book in alignment. Press gently through the cover {span+3} mm from the spine. Wait until the glue has set throughout.')
    foot('Keep the support arms dry. The picture shows the back of the open model, with the two K legs holding it up.',y)
def testpage():
    header('Trial and repair','Open the book slowly')
    pic('first',23,118,114,76)
    y=step(109,1,'Keep the front leaf down','Raise the rear leaf a little. Pause at 15°, 45°, 90° and 135°. Continue to 180° only if every fold moves freely. Support the layers gently on the first lift.')
    y=step(y,2,'Stop at the first catch',s['fault'])
    y=step(y,3,'Test three slow cycles','Check for loose tabs, bent tips and any paper beyond the cover. Record paper weight, measured bar length, angle and joint if a part sticks. Let repairs dry before cycling again.')
    gap=184-max(q['b']+q['box'][2] for q in panels.values())
    foot(f'The flat digital model leaves {gap} mm to the outer edge. Paper thickness, adhesive and repeated folding still need a physical test.',y)
def make(folder):
    global name,d,s,accent,links,panels,num
    name=folder;s=collection[name];d=json.loads(Path(name+'/model.json').read_text())
    accent=d['accent'];panels=d['panels'];links=d['links']
    assert set(s['order'])==set(panels)
    assert all(s['order'].index(link[1])>s['order'].index(link[2]) for link in links)
    # A separate proof pass at booklet resolution keeps the phone guide small.
    with fitz.open(name+'/tex/plates.pdf') as src:
        for a,k in enumerate([*panels,'front','back']):
            src[a].get_pixmap(matrix=fitz.Matrix(1.35,1.35),alpha=True).save(name+'/tex/guide-'+k+'.png')
    doc(name+'/Guide.pdf',(160*M,232*M));g.C.setTitle(d['title']+'  /  Illustrated assembly guide')
    cover();key();basics();specials();folds();register()
    for i,k in enumerate(s['order']):mounting(k,i)
    closure();testpage();save()
    print('Built',name,num)
if __name__=='__main__':
    for folder in collection:make(folder)

