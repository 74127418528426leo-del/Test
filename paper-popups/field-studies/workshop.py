"""One set of die paths for both US Letter cutting patterns and physical-size texture plates."""
import os,sys,random,json,math
from pathlib import Path
from math import sin,cos,pi
from contour import *
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path.insert(0,str(ROOT.parent/'rosewater'))
import garden as g
from garden import begin,end,trace,clip,paint,path,shape,rec,grad,line,oval,txt,dot,fold,mix,heart,hp,doc,start,save,eop,M,fitz
from reportlab.pdfbase.pdfmetrics import stringWidth
INK='#172e36'; SUB='#465b61'; HOT='#b04044'; GOLD='#f6c96f'; BLUE='#a7e1eb'
LAND=254; DEPTH=184; FOOT=8; TAB=5; TOP=6
def texture(asset,x,y,w,h):
    g.C.drawImage('art/'+asset+'.jpg',x,y,w,h)
def outlines(rings):
    p=trace(rings[0])
    for q in rings[1:]:trace(q,True,p)
    return p
def stamp(x,y,w,h,label,size=2.9):
    rec(x,y,w,h,'#ffdf93','#9e6923',.16)
    for j in range(1,int(w/2)):line(x+2*j,y,x+min(w,2*j+h),y+min(h,w-2*j),'#efbf64',.16)
    txt(x+w/2,y+h/2-size*.32,label,size,'#57350a','bold','mid')
def paperbase(back):
    # Local texture coordinates always point from the image bottom to its top.
    d=184 if not back else 0
    if card=='heart':
        rec(0,0,254,184,'#fff5f8')
        r=random.Random(443+back)
        for n in range(85):
            x=r.uniform(-27,275)
            y=r.uniform(0,14) if not back else r.uniform(170,184)
            size=r.uniform(8,37)
            g.C.saveState();g.C.setFillAlpha(.065)
            oval(x,y,size,.31*size,r.choice(['#ffdce7','#ffe7ea','#ffecf1','#fcdbe3']))
            g.C.restoreState()
        path([(3,d),(3,181 if back else 3),(251,181 if back else 3),(251,d)],'#c99376',.18)
        for x,y,s,a in [(r.uniform(10,244),r.uniform(9,176),r.uniform(2.8,8.1),r.randrange(-42,42)) for _ in range(31 if not back else 16)]:
            if (not back and x>151 and y<110) or (back and x<88 and y>90):continue
            heart(x,y,s,.86*s,r.choice(['#fb849f','#f74165','#e52751','#f8a0b5','#f06483']),a,False)
        if not back:
            begin(196,77,1,1,14)
            rec(-25,-13,50,26,'#f8d4db')
            shape([(-25,-13),(0,5),(25,-13)],'#f4baca')
            shape([(-25,13),(0,-2),(25,13)],'#ee8197')
            heart(0,-5,7,6,'#d72147',-8,False);end()
            heart(224,39,15,13,'#ee4262',10)
            path([(3,26),(16,24,24,39,38,36),(60,36)],'#bb8357',.45)
            for i in range(3):
                path([(49+4*i,39),(53+4*i,36),(49+4*i,33)],'#bb8357',.5)
            for x,y in [(22,18),(68,31),(157,18),(242,68),(165,112)]:dot(x,y,.63,'#b37e49')
        else:
            heart(42,133,21,18,'#f886a6',-15)
            heart(53,149,10,8,'#ec345b',12)
    else:
        texture('chart' if card=='clipper' else 'meadow',0,0 if not back else -184,254,368)
        if card=='clipper':
            r=random.Random(44+back)
            for j in range(105):
                x=r.uniform(9,218);y=r.uniform(120,179) if not back else r.uniform(0,20)
                w=r.uniform(7,35)
                g.C.saveState();g.C.setStrokeAlpha(r.uniform(.15,.7))
                path([(x,y),(x+.35*w,y+2,x+.75*w,y-1.1,x+w,y+1)],'#f7fffd',r.uniform(.11,.76));g.C.restoreState()
        else:
            if not back:
                for pts,width in [([(0,87),(6,91,13,94,18,94)],13), ([(91,95),(113,95,110,107,115,126)],13)]:
                    path(pts,'#a27345',width+.65);path(pts,'#e8bb86',width)
                    path(pts,'#f5cd9f',width*.74)
def begin_card(key,name,accent,offset,arm):
    global card,info,drawers,leaves
    card=key
    info=dict(key=card,title=name,accent=accent,offset=offset,arm=arm,foot=FOOT,tab=TAB,top=TOP,
              panels={},legs=[],links=[],threads=[],petals=[],sheets=[],decor=[])
    drawers={}
    leaves=[]
    Path(card+'/tex').mkdir(exist_ok=True,parents=True)
    Path(card+'/out').mkdir(exist_ok=True)
    return info
def panel(k,title,b,feet,rings,fn,footcolor):
    x,y=zip(*rings[0])
    assert min(y)>=-.01 and max(x)<=254 and min(x)>=0,(k,min(x),max(x),min(y))
    left=math.floor(min(x));w=math.ceil(max(x))-left;h=math.ceil(max(y))
    if min(y)<0:rings[0]=[(a,max(z,0)) for a,z in rings[0]]
    info['panels'][k]=dict(title=title,b=b,feet=feet,box=[left,w,h],rings=rings,footcolor=footcolor)
    drawers[k]=fn
def leg(k,x0,x1):
    info['legs'].append([k,x0,x1])
def tie(a,b,x0,x1,h,design):
    n=len(info['links'])+1
    span=info['panels'][b]['b']-info['panels'][a]['b']
    info['links'].append([n,a,b,x0,x1,h,span,design])
def face(k,printing=False):
    p=info['panels'][k];rings=p['rings']
    clip(rings[0],rings[1:])
    drawers[k]()
    end()
    if printing:
        for a,z in p['feet']:
            rec(a,-FOOT,z-a,FOOT,p['footcolor'],INK,.20)
            # Foot identity is keyed by sheet, silhouette and gold base pads.
        paint(outlines(rings),None,INK,.22)
        for a,z in p['feet']:fold(a,0,z,0)
        for n,A,B,a,z,h,span,skin in info['links']:
            if k==A:stamp(a,h-TAB,z-a,TAB,str(n))
def surface(skin,w,l):
    clip(rectangle(0,0,w,l))
    if skin in ('deck','plank','oak','root'):
        a,z={'deck':('#5a2616','#d08945'),'plank':('#835333','#e7b574'),
             'oak':('#532516','#8a4531'),'root':('#451720','#97353a')}[skin]
        rec(0,0,w,l,z)
        r=random.Random(3634)
        for i in range(1,int(w*4)):
            x=i*.25
            line(x,0,x+.17,l,mix(a,z,r.uniform(.28,1)),.29)
        for i in range(1,int(w/3)+1):
            line(i*3,0,i*3,l,a,.2);line(i*3-.2,0,i*3-.2,l,mix(z,'#fff8e7',.5),.15)
            for y in (1,l-1):dot(i*3-1.2,y,.22,a)
        if skin=='deck' and w>32:
            for i in range(2):
                rec(w*.28+i*w*.3,3,w*.2,l-6,'#68311a','#f1bb7f',.32)
                for a in range(1,6):line(w*(.28+.3*i+.2*a/6),3,w*(.28+.3*i+.2*a/6),l-3,'#a86a38',.45)
    elif skin=='leaf':
        rec(0,0,w,l,'#79242f')
        for i in range(9):
            heart((i*3.11)%w,((i*7.44)%l)-1,5,4,['#ff928a','#fc3250','#ac1530'][i%3],i*7,False)
    elif skin in ['trail','water','grass']:
        x,y={'trail':(530,780),'water':(217,600),'grass':(650,780)}[skin]
        texture('meadow',-x/4,(y-1536)/4,256,384)
        if skin=='trail':
            path([(w/2,0),(w/2+2,l*.4,w/2-1,l*.6,w/2,l)],'#e7ae6e',min(w-1,12))
            path([(w/2,0),(w/2+2,l*.4,w/2-1,l*.6,w/2,l)],'#f7ce94',min(w-2,9))
    end()
def barpiece(row):
    n,A,B,a,z,h,l,skin=row;w=z-a
    surface(skin,w,l)
    for y,ch,c in [(-TAB,'A',GOLD),(l,'B',BLUE)]:
        rec(0,y,w,TAB,c)
        txt(w/2,y+1.46,str(n)+ch,2.88,INK,'bold','mid')
    rec(0,-TAB,w,l+2*TAB,None,INK,.24)
    for y in (0,l):fold(0,y,w,y)
def support(k,w):
    h=info['arm']; c=info['panels'][k]['footcolor']
    rec(0,-FOOT,w,h+FOOT+TOP,c,INK,.24)
    rec(0,-FOOT,w,FOOT,BLUE);rec(0,h,w,TOP,GOLD)
    for y,label,sz in [(-5,'FOOT',min(2.85,w/3.15)),(h+2,'TOP',min(2.85,w/2.6)),(h/2-1.3,'K'+k,min(3.5,w/2))]:
        txt(w/2,y,label,sz,INK if y<0 or y>h else '#fffaf3','bold','mid')
    fold(0,0,w,0);fold(0,h,w,h)
def page(n,title):
    start()
    txt(12.7,202.1,info['title'].upper()+'    /    %02d'%n,3.3,info['accent'],'bold')
    txt(84,202.1,title,3.3,INK,'bold')
    txt(238,202.1,'1 inch',3.15,INK,'bold','end')
    line(241.3,203.1,266.7,203.1,INK,.36)
    for a in [241.3,266.7]:line(a,201.9,a,204.3,INK,.36)
    info['sheets'].append(dict(title=title,parts=[]))
def bottom(note):
    assert stringWidth(note,'sans',3.35)<253,(note,stringWidth(note,'sans',3.35))
    txt(12.7,10.0,note,3.35,SUB)
    eop()
def place(k,left,y):
    p=info['panels'][k];x,w,h=p['box']
    info['sheets'][-1]['parts'].append([k,left,y-FOOT,w,h+FOOT])
    begin(left-x,y);face(k,True);end()
def sheets():
    doc(card+'/Cut.pdf')
    g.C.setTitle(info['title']+'  /  Cutting patterns')
    for back in (False,True):
        page(1+int(back),'Rear leaf   /   Spine along the bottom' if back else 'Front leaf   /   Spine along the top')
        begin(12.7,15.3)
        clip(rectangle(0,0,254,184))
        paperbase(back);end()
        if back:
            for k,a,z in info['legs']:stamp(a,info['offset'],z-a,8,'K'+k,2.7)
        else:
            for k,p in info['panels'].items():
                for a,z in p['feet']:stamp(a,184-p['b']-FOOT,z-a,FOOT,k)
        rec(0,0,254,184,None,INK,.22)
        end()
        bottom('Cut only the outside rectangle. Butt the two long spine edges together and tape the blank side. Leave the gold pads intact.')
def rowparts(n,parts,extra=''):
    page(n,'  /  '.join([k+'   '+info['panels'][k]['title'] for k,_,_ in parts]))
    for k,x,y in parts:place(k,x,y)
    bottom(extra or 'Keep the feet. Cut the outer contour and any enclosed white windows. Leave each numbered gold patch attached.')
def joinpage(n,petals=False):
    page(n,'Links and rear supports'+('   /   Optional heart leaves' if petals else ''))
    x=14;y=189;deep=0
    rows=info['links']
    for r in rows:
        no,A,B,a,z,h,l,skin=r;w=z-a
        if x+w>266 or (x>140 and w>70):
            x=14;y-=deep;deep=0
        begin(x,y-l-TAB);barpiece(r);end()
        txt(x+w/2,y-l-2*TAB-5.2,A+'–'+B,2.96,INK,'bold','mid')
        info['sheets'][-1]['parts'].append(['L'+str(no),x,y-l-2*TAB,w,l+2*TAB])
        x+=w+8;deep=max(deep,l+2*TAB+15)
    y-=deep;x=14
    for i,(k,a,z) in enumerate(info['legs']):
        w=z-a;height=info['arm']+TOP+FOOT
        begin(x,y-height+FOOT);support(k,w);end()
        info['sheets'][-1]['parts'].append(['K'+str(i),x,y-height,w,height])
        x+=w+9
    x=max(103,x+6)
    txt(x,y-8,'Keep the two colored ends',6.2,info['accent'],'title')
    notes=['Fold on each blue dash. Keep both end tabs on the strip.',
           'Match the gold A end to its number, print against print.',
           'Glue the blank back of B to the next blank panel back.',
           'The free middle bends at the two folds. Keep it dry.']
    for j,t in enumerate(notes):txt(x,y-17-6.35*j,t,3.6,SUB)
    if petals:
        yy=y-height-12
        txt(14,yy,'Optional relief   /   Fold along the dotted center. Glue just one half to the last crown.',3.58,INK,'bold')
        for i,t in enumerate(info['petals']):
            x=21+(i%16)*15.5;v=yy-16-(i//16)*14
            begin(x,v);petal(t[3]);end()
            line(x,v,x,v+8.1,'#ffdbd4',.21,[.7,.65])
            info['sheets'][-1]['parts'].append(['Leaf'+str(i),x-6,v,12,10.4])
    bottom('Cut around each complete strip. The letters below it identify its two panels. Test each crease before using glue.')
def petal(i):
    heart(0,0,12,10,['#ed1846','#ff6b78','#ffa5ac','#b81837','#f14453'][i%5],0,False)
    shape([(0,0),(0,8.1),(-1.68,11.1,-6,10.7,-6,7.1),(-6,3.9,-1.2,1.6,0,0)],['#fa4960','#ff8997','#ffd4c9','#ce1b38','#ff6f75'][i%5])
def finish():
    save()
    doc(card+'/tex/plates.pdf')
    keys=[]
    def plate(k,w,h):
        g.C.setPageSize((w*M,h*M));start();keys.append(k)
    for k,p in info['panels'].items():
        a,w,h=p['box'];plate(k,w,h);g.C.translate(-a,0);face(k);eop()
    for back in (False,True):
        plate('back' if back else 'front',254,184);paperbase(back);eop()
    for n,A,B,a,z,h,l,skin in info['links']:
        plate('link'+str(n),z-a,l);surface(skin,z-a,l);eop()
    if info['petals']:
        for i in range(5):
            plate('petal'+str(i),12,10.4);begin(6,0);petal(i);end();eop()
    save()
    with fitz.open(card+'/tex/plates.pdf') as f:
        for p,k in zip(f,keys):
            p.get_pixmap(matrix=fitz.Matrix(3.9,3.9),alpha=True).save(card+'/tex/'+k+'.png')
    Path(card+'/model.json').write_text(json.dumps(info,separators=(',',':'))+'\n')
    print(info['title'],[(k,p['box'],len(p['rings'])-1) for k,p in info['panels'].items()])
