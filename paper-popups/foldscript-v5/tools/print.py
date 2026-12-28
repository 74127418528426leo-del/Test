from art import *
import fitz,sys,io,copy
OUT=ROOT/'site'
cache=Path(sys.argv[1] if len(sys.argv)>1 else ROOT/'tmp');cache.mkdir(exist_ok=True,parents=True)
s=S
W,H=279.4,215.9
def doc(f,title):
    c=Canvas(str(OUT/f),pagesize=(W*MM,H*MM),pageCompression=1,invariant=1);c.setTitle(title);c.setAuthor('FoldScript V5');return c
def page(c,title,subtitle,tag='FOLDSCRIPT   /   V5     +     THE ORCHARD OF LIGHT'):
    c.scale(MM,MM);tx(c,12,203,tag,2.55,TEAL,'DB')
    tx(c,12,194,title,6.8,INK,'Times-Roman');tx(c,12,188,subtitle,3.14)
    tx(c,251,201,'25.4 mm',3.1,INK,'DB','center')
    ln(c,[(238.3,196),(263.7,196)],INK,.4)
    for x in (238.3,263.7):ln(c,[(x,194.7),(x,197.3)],INK,.38)
def finish(c,caption):
    ln(c,[(12,15),(W-12,15)],TEAL,.2);tx(c,12,10,caption,2.78)
    tx(c,W-12,10,'%02d'%c.getPageNumber(),3,TEAL,'DB','right');c.showPage()
def duplex(c,press,side):
    name=['Front','Rear'][press%2];surface='inside' if press<2 else 'outside'
    suffix=['Left','Right'][side];x=19.7;y=18.5
    page(c,name+' leaf   /   '+surface+'   /   '+suffix,'Trim the 240 × 166 mm rectangle. Keep both halves in this orientation before joining. The long top edge meets the binding.')
    c.saveState();c.translate(x,y);c.clipPath(drawpath(c,[(0,0),(240,0),(240,166),(0,166)]),stroke=0)
    c.translate(-240*side,0)
    if press==1:c.translate(480,0);c.scale(-1,1)
    cover(c,s,press<2,press%2);c.restoreState();rect(c,x,y,240,166,None,RED,.18)
    finish(c,'Pair by long spine edge. Match front inside left to front outside right. Rear also swaps left and right. Butt the centre seam. Keep the total leaf at 0.45 mm.')
def strip(c,p,x,y,s):
    c.saveState();c.translate(x,y+p['w']);c.rotate(-90)
    face(c,p,s);w,L=p['w'],p['L'];c.saveState();c.translate(0,2*L);c.scale(1,-1);face(c,p,s,True);c.restoreState()
    n=len(p['out'])//2;left=p['out'][:n];both=left+[(u,2*L-z)for u,z in left[-2::-1]]
    outside=both+[(w-xa,za)for xa,za in reversed(both)]
    poly(c,outside,None,'#bd3b27',.18)
    c.setDash(.65,.45);ln(c,[(left[-1][0],L),(w-left[-1][0],L)],'#ffefbb',.28);c.setDash()
    c.restoreState()
def pack(s):
    sheets=[]
    for p in sorted(s['parts'],key=lambda p:(-p['w'],-p['L'])):
        w,h=p['L']*2+5,p['w']+4
        for sheet in sheets:
            loc=None
            for row in sheet:
                if h<=row['h'] and row['x']+w<=269:
                    loc=row;break
            if not loc:
                y=18.5+sum(q['h'] for q in sheet)
                if y+h<=186:loc={'h':h,'x':12,'y':y,'parts':[]};sheet.append(loc)
            if loc:break
        else:
            loc={'h':h,'x':12,'y':18.5,'parts':[]};sheets.append([loc])
        loc['parts'].append([p,loc['x'],loc['y']]);loc['x']+=w
    return sheets
def patterns():
    c=doc('Orchard-Patterns.pdf','Orchard of Light | Full size cut sheets')
    for press in range(4):
        for side in range(2):duplex(c,press,side)
    boxes=[]
    for i,sheet in enumerate(pack(s)):
        page(c,'Folded panels   /   '+str(i+1),'Cut red outside contours. Score the short cream dashes through the middle. Keep each pair in one piece. Dark marks are hinge pads.')
        regions=[]
        for row in sheet:
            for p,x,y in row['parts']:
                strip(c,p,x,y,s);u,v=x+p['L']*2,y+p['w']
                label=p['id']
                c.saveState();c.translate(u+3,y+p['w']/2);c.rotate(90);tx(c,0,0,label,2.42,INK,'DB','center');c.restoreState()
                assert u<=267 and v<=185 and x>=10 and y>=18
                for a,b,g,h in regions:assert x>g or a>u or y>h or b>v
                regions.append([x,y,u,v]);boxes.append(dict(id=label,page=c.getPageNumber(),x=x,y=y,width=u-x,height=v-y))
        finish(c,'Print landscape at actual size. The long dimension is twice the leg length. Preserve the printed feet. Front half on the left, rear half on the right.')
    assert len(boxes)==len(s['parts'])
    c.save();(ROOT/'results/layout.json').write_text(json.dumps(boxes,indent=1)+'\n')
def practice():
    q=copy.deepcopy(s);q.update(width=56,depth=119,parts=[copy.deepcopy(p) for p in s['parts'] if p['id'] in ['A','AL1','AR1']])
    for p in q['parts']:p['x']+=3
    c=doc('Orchard-Practice.pdf','Orchard | One-district rehearsal')
    page(c,'Build one gate first','One leaf pair, one gate and two linked towers. Use the same paper, spacing, binding and hinge tape planned for the large assembly.')
    for i in range(2):
        x=12+i*62;y=61
        rect(c,x,y,56,119,None,RED)
        rect(c,x+12,y+119-27+2.5,32,4,TEAL);tx(c,x+28,y+119-27+3.55,'A',2.6,PAPER,'DB','center')
        tx(c,x+28,y+110,'SPINE EDGE',2.6,INK,'DB','center')
        tx(c,x+28,y+15,['Front','Rear'][i],5,TEAL,'DB','center')
        tx(c,x+28,y+7,'56 × 119 mm',3,TEAL,'DM','center')
        if i==0:
            for k in [0,51]:rect(c,x+k,y,5,119,None,TEAL)
            rect(c,x+5,y,46,4,None,TEAL)
    for i,p in enumerate(q['parts']):strip(c,p,151,[145,123,101][i],q)
    for i,t in enumerate(['1    Trim red edges. Score the central cream dash on each strip.',
      '2    Fold print out. Test all three folds separately before assembly.',
      '3    Mount 4 × 32 mm pads on both A marks, total height 0.45 mm.',
      '4    Fit a 4 mm binding barrel. Start each leaf 2.5 mm from the axis.',
      '5    Tape A onto the outer edges of the two pads, then add AL1 and AR1.',
      '6    Cover each joint with one thin, flexible hinge. Keep glue off the crease.',
      '7    Add 4 mm high stops to the three outlined sides of the front leaf.',
      '8    Open and close gently. Stop at any catch. Record the actual thickness.']):
        tx(c,147,89-i*6.3,t,3)
    tx(c,12,45,'Practice only',4.7,INK,'DB')
    tx(c,12,36,'Laminate leaf backs to 0.45 mm.',3)
    tx(c,12,30,'Read the guide before fitting the pivot.',3)
    tx(c,12,24,'Use these spare parts only for the trial.',3)
    finish(c,'Trial uses district A from the full design. It cannot establish that the entire city will clear.');c.save()
def atlas():
    # One lossless texture map from the print drawing functions. No camera poses or visual substitutions.
    a=4;ww=1920;hh=2900
    out=io.BytesIO();c=Canvas(out,pagesize=(ww,hh),invariant=1)
    chart={}
    def item(key,x,y,w,h,fn):
        assert y+h*a<=hh and x+w*a<=ww
        chart[key]=[x,y,int(w*a),int(h*a)]
        c.saveState();c.translate(x,hh-y-h*a);c.scale(a,a);fn();c.restoreState()
    for i in range(4):item('leaf'+str(i),0,666*i,480,166,lambda:cover(c,s,i<2,i%2))
    c.showPage();c.save()
    d=fitz.open(stream=out.getvalue(),filetype='pdf')
    (cache/'pages.raw').write_bytes(d[0].get_pixmap(alpha=True).samples)
    out=io.BytesIO();c=Canvas(out,pagesize=(ww,hh),invariant=1)
    xx=yy=rh=0
    parents={p['parent'] for p in s['parts']}
    pair=[(p,side) for p in s['parts'] for side in [False,True] if not side or p['id'] in parents]
    for p,rear in sorted(pair,key=lambda pair:-pair[0]['L']):
        if xx+p['w']*a>ww:yy+=rh+4;xx=rh=0
        item(('back' if rear else '')+p['id'],xx,yy,p['w'],p['L'],lambda:face(c,p,s,rear))
        xx+=int(p['w']*a)+4;rh=max(rh,p['L']*a)
    c.showPage();c.save();d=fitz.open(stream=out.getvalue(),filetype='pdf')
    corners=d[0].get_pixmap(alpha=True).samples
    (cache/'walls.raw').write_bytes(corners[:int(ww*(yy+rh)*4)])
    (cache/'atlas.json').write_text(json.dumps(dict(width=ww,height=hh,second=yy+rh,map=chart)))
if __name__=='__main__':
    patterns();practice();atlas();print('Checked full-size sheet placement for',len(s['parts']),'strips')

