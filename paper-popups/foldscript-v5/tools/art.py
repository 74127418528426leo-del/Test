"""Millimetre vector art. The texture atlas and every printed face call these same paths."""
from pathlib import Path
import json, math, random
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
ROOT=Path(__file__).resolve().parents[1]
S=json.loads((ROOT/'orchard.json').read_text())
FONT=ROOT.parent/'fonts/dm-sans'
for n,k in [('DM','400Regular'),('DB','700Bold')]:pdfmetrics.registerFont(TTFont(n,str(FONT/('DMSans_'+k+'.ttf'))))
MM=72/25.4
INK='#103342'; DEEP='#092637'; TEAL='#106463'; LIGHT='#78cbb6'; PAPER='#fff6da'; GOLD='#e9b959'; CREAM='#f2deb0'; RED='#c75536'; RUST='#a74634'; GREEN='#115a49'
PALETTES=[('#0a5961','#67b9a9'),('#843947','#d57951'),('#284b77','#6595b9'),('#0f695d','#8fc58b'),('#804526','#d89446'),('#503e68','#a77794'),('#174971','#66a7b5'),('#9a492d','#ea9a59'),('#176357','#79b594'),('#284578','#859ac3')]
def col(v):return HexColor(v)
def pen(c,k,w):
    c.setStrokeColor(col(k));c.setLineWidth(w);c.setLineJoin(1);c.setLineCap(1)
def rect(c,x,y,w,h,k,edge=None,t=.18):
    if k:c.setFillColor(col(k))
    if edge:pen(c,edge,t)
    c.rect(x,y,w,h,fill=bool(k),stroke=bool(edge))
def circ(c,x,y,r,k,edge=None,t=.18):
    if k:c.setFillColor(col(k))
    if edge:pen(c,edge,t)
    c.circle(x,y,r,fill=bool(k),stroke=bool(edge))
def drawpath(c,pts,close=True):
    z=c.beginPath();z.moveTo(*pts[0])
    for v in pts[1:]:z.lineTo(*v)
    if close:z.close()
    return z
def poly(c,pts,k,edge=None,t=.16):
    if k:c.setFillColor(col(k))
    if edge:pen(c,edge,t)
    c.drawPath(drawpath(c,pts),fill=bool(k),stroke=bool(edge))
def ln(c,pts,k,t=.18):
    pen(c,k,t);c.drawPath(drawpath(c,pts,False),fill=0,stroke=1)
def tx(c,x,y,word,size=3,k=INK,font='DM',align='left'):
    c.setFillColor(col(k));c.setFont(font,size)
    {'left':c.drawString,'center':c.drawCentredString,'right':c.drawRightString}[align](x,y,str(word))
def star(c,x,y,r,k,n=4):
    poly(c,[(x+math.cos(math.pi*i/n)*r*(.38 if i%2 else 1),y+math.sin(math.pi*i/n)*r*(.38 if i%2 else 1))for i in range(n*2)],k)
def arc(c,x,y,w,h,body,trim,sw=.22):
    p=c.beginPath();p.moveTo(x,y);p.lineTo(x,y+h*.56)
    p.curveTo(x,y+h*.86,x+w*.29,y+h*.86,x+w/2,y+h)
    p.curveTo(x+w*.71,y+h*.86,x+w,y+h*.86,x+w,y+h*.56)
    p.lineTo(x+w,y);p.close();pen(c,trim,sw);c.setFillColor(col(body));c.drawPath(p,fill=1,stroke=1)
def leaf(c,x,y,size,d,tone):
    dx,dy=math.cos(d)*size,math.sin(d)*size
    pts=[(x,y),(x+dx*.5-dy*.29,y+dy*.5+dx*.29),(x+dx,y+dy),(x+dx*.5+dy*.29,y+dy*.5-dx*.29)]
    poly(c,pts,tone);ln(c,[(x,y),(x+dx*.72,y+dy*.72)],CREAM,.09)
def botanical(c,x,y,w,h,seed,fruit=True):
    rng=random.Random(seed)
    for s in [-1,1]:
        for j in range(8):
            a=y+(.13+j*.083)*h;b=x+s*w*(.37-.19*max(0,(j-4)/4));v=a+h*(.15+.13*rng.random())
            branch=[(x,a),(x+s*w*.12,a+h*.047),(b,v)]
            ln(c,branch,'#492d31',max(.32,w*.025));ln(c,branch,GOLD,max(.12,w*.009))
            for m in range(8):
                k=rng.uniform(.23,1.1)
                u=x+k*(b-x);z=a+(v-a)*k
                leaf(c,u,z,min(w*.18,h*.10)*rng.uniform(.5,1.18),rng.uniform(-.45,1.8) if s==1 else rng.uniform(1.32,3.5),
                     rng.choice([LIGHT,'#63b276','#92c977','#338868','#e8cb66','#25977a']))
            if fruit and j in (2,4,6):
                radius=min(2,w*.071)
                circ(c,b,v,radius,RED,GOLD,.29);circ(c,b-radius*.3,v+radius*.3,radius*.24,PAPER)
    ln(c,[(x,y),(x,y+h*.38),(x+w*.025,y+h*.62),(x,y+h*.95)],'#66352b',max(1.7,w*.065))
    ln(c,[(x-.3,y),(x-.3,y+h*.38),(x+w*.025-.3,y+h*.62),(x,y+h*.95)],GOLD,max(.28,w*.014))
def canopy(c,p):
    w,L=p['w'],p['L'];cx=w/2;K=p['kind'];rng=random.Random(p['palette'])
    rect(c,0,0,w,L,{'grove':'#115e4b','crown':'#0d7160','bloom':'#157c65','fruit':'#164f4e'}[K])
    for i in range(88 if w>30 else 33):
        x=rng.random()*w;y=L*rng.random()
        circ(c,x,y,rng.uniform(2,7),rng.choice(['#156451','#174e45','#0e4c44','#15755a','#28735a']))
    if K=='grove':
        for i in range(9):
            ln(c,[(cx-9+i*2,0),(cx-5+i*1.25,12),(cx-12+i*3,24),(cx+(-1)**i*33,42)],'#8d5236',2.5)
            ln(c,[(cx-9+i*2,0),(cx-5+i*1.25,12),(cx-12+i*3,24),(cx+(-1)**i*33,42)],GOLD,.33)
    botanical(c,cx,10 if K=='grove' else 0,w*.93,L-10 if K=='grove' else L,2026+p['palette'],K!='fruit')
    for i in range(36):star(c,rng.uniform(0,w),rng.uniform(3,L),rng.uniform(.19,.84),PAPER)
    if K=='fruit':
        y=L-21
        for i in range(24):
            a=i*math.pi/12
            ln(c,[(cx,y),(cx+14*math.cos(a),y+14*math.sin(a))],CREAM,.25)
        circ(c,cx,y,8.7,GOLD,PAPER,.42);circ(c,cx,y,7.4,RED,INK,.38)
        star(c,cx,y,6,PAPER,8);circ(c,cx,y,2.5,GOLD,INK,.35)
def facade(c,p):
    w,L=p['w'],p['L'];cx=w/2;kind=p['kind'];a,b=PALETTES[p['palette']]
    rect(c,0,0,w,L,CREAM);rect(c,w*.52,0,w*.48,L,'#eacc91')
    for y in range(1,L,2):
        ln(c,[(0,y),(w,y)],'#caaf7b',.1)
        for x in range((y//2%2)*3,int(w),6):ln(c,[(x,y),(x,y+2)],'#c9a775',.11)
    for x in [0,w-1.6]:
        rect(c,x,0,1.6,L,PAPER);rect(c,x+.65,0,.3,L,GOLD)
    step=15 if w>22 else 12
    for j,y in enumerate(range(2,L-9,step)):
        n=3 if w>22 else (2 if j%2 else 1)
        pitch=(w-4)/n
        for i in range(n):
            x=2+(i+.5)*pitch;ww=pitch*.83;h=step-3
            arc(c,x-ww/2,y,ww,h,a,GOLD,.38)
            arc(c,x-ww*.37,y+.5,ww*.74,h-2,INK,b,.25)
            for d in [-1,1]:
                arc(c,x+ww*.15*d-ww*.115,y+.7,ww*.23,h*.52,('#fbd277' if i!=1 else LIGHT),a,.13)
            star(c,x,y+h*.67,min(.97,ww*.23),PAPER)
        rect(c,0,y-2,w,1.4,a);rect(c,0,y-1.3,w,.28,GOLD)
    top=L-12
    rect(c,0,top,w,12,a)
    for i in range(11):
        x=i*w/10;ln(c,[(x,top),(cx+(x-cx)*.43,L)],GOLD if i%2 else b,.24)
    rect(c,0,top,w,1.15,GOLD);rect(c,0,top+1.35,w,.42,PAPER)
    if kind=='gate':
        for i in range(7):star(c,3+i*(w-6)/6,L-4,1.1,PAPER)
    if kind=='spire':
        circ(c,cx,L-6,2.05,b,GOLD,.25);star(c,cx,L-6,1.67,PAPER)
def face(c,p,s,rear=False):
    w,L=p['w'],p['L'];c.saveState();c.clipPath(drawpath(c,p['out']),stroke=0)
    if p['kind'] in ('grove','crown','bloom','fruit'):canopy(c,p)
    else:facade(c,p)
    pen(c,GOLD,.46);c.drawPath(drawpath(c,p['out']),stroke=1,fill=0)
    # Marks on the outside face line up under real child hinges.
    for b in s['parts']:
        if b['parent']!=p['id']:continue
        a=b['x']-p['x']+(b['w']-b['foot'])/2;z=b['q'];v=b['foot']
        rect(c,a,z-s['pad'],v,s['pad'],INK,GOLD,.12)
        if rear:c.saveState();c.translate(2*a+v,0);c.scale(-1,1)
        tx(c,a+v/2,z-2.9,b['id'],2.23,GOLD,'DB','center')
        if rear:c.restoreState()
    rect(c,(w-p['foot'])/2,0,p['foot'],3,INK);tx(c,w/2,.62,p['id'],2.35,PAPER,'DB','center')
    c.restoreState()
def medallion(c,x,y,r):
    for i in range(48):
        a=i*math.pi/24;b=a+.048
        poly(c,[(x+math.cos(a)*r*.62,y+math.sin(a)*r*.62),(x+math.cos(b)*r*(1 if i%2 else 1.12),y+math.sin(b)*r*(1 if i%2 else 1.12)),(x+math.cos(a+.096)*r*.62,y+math.sin(a+.096)*r*.62)],GOLD if i%2 else '#cca967')
    for m in [1,.91,.74,.66]:circ(c,x,y,m*r,None,GOLD,.34)
    circ(c,x,y,r*.70,TEAL,CREAM,.3);botanical(c,x,y-r*.61,r*1.52,r*1.14,74,True)
def tile(c,x,y,r,tone):
    poly(c,[(x,y+r),(x+r,y),(x,y-r),(x-r,y)],tone)
    star(c,x,y,r*.72,CREAM,8)
def cover(c,s,inside,rear):
    # Leaf X from left, local Y from outer edge towards the gutter.
    W=s['width'];D=s['depth'];x=W/2
    c.saveState();c.clipPath(drawpath(c,[(0,0),(W,0),(W,D),(0,D)]),stroke=0)
    rect(c,0,0,W,D,TEAL if inside else DEEP)
    rng=random.Random(77+int(rear))
    if not inside:
        for a in [-1,1]:
            for j in range(5):
                v=17+18*j
                ln(c,[(x+a*70,v),(x+a*112,v+12),(x+a*147,v+11),(x+a*224,v+27)],'#225559',.42)
            for j in range(5):
                u=x+a*(80+31*j)
                for y in [24,135]:
                    star(c,u,y,3,GOLD,8);circ(c,u,y,5,None,TEAL,.4)
        for j in range(320):star(c,rng.uniform(10,W-10),rng.uniform(10,D-10),rng.uniform(.15,.84),GOLD)
        for xx in [42,W-42,105,W-105]:
            botanical(c,xx,40,56,73,int(xx),True)
        rect(c,x-70,19,140,126,DEEP)
        medallion(c,x,102,32)
        tx(c,x,49,'The Orchard of Light',12.4,PAPER,'Times-Roman','center')
        tx(c,x,34,'R E V E L A T I O N     2 2 : 2',3.2,GOLD,'DB','center')
    else:
        for u in range(0,W,20):
            for v in range(8,D,20):
                tile(c,u+(v//20%2)*10,v,9.8,'#1a7775' if (u//20)%2 else '#186864')
                circ(c,u+(v//20%2)*10,v,2.5,TEAL)
        for j in range(12):
            cy=42+j*9
            for a in [1,-1]:
                ln(c,[(x+math.sin(yy*.047)*13+a*cy*.36,yy)for yy in range(0,D+3,3)],GOLD,.25)
        for a in [1,-1]:
            for k in range(4):
                u=x+a*(64+44*k);v=55+13*(k%2)
                circ(c,u,v,21,INK,GOLD,.37);circ(c,u,v,18.5,TEAL,GOLD,.26)
                star(c,u,v,16,CREAM,8);star(c,u,v,11,GOLD,8);circ(c,u,v,6,RED,PAPER,.36)
                star(c,u,v,4.5,PAPER)
        river=[(x+math.sin(i*.047)*13+sign*16,i)for sign in [-1,1]for i in (range(0,D+3,2) if sign==-1 else reversed(range(0,D+3,2)))]
        poly(c,river,'#247b99',PAPER,.46)
        for i in range(80):
            q=rng.uniform(3,D);u=x+math.sin(q*.047)*13+rng.uniform(-12,12)
            ln(c,[(u-2,q),(u,q+.6),(u+2,q)],'#98d8d6',.31)
        rect(c,14,10,W-28,18,INK,GOLD,.43)
        if rear:c.saveState();c.translate(0,38);c.scale(1,-1)
        text='The leaves of the tree were for the healing of the nations.' if not rear else 'On either side of the river, was there the tree of life.'
        tx(c,x,16.1,text,7.45,PAPER,'Times-Italic','center')
        for a in [-1,1]:
            for j in range(6):star(c,x+a*(129+14*j),19,2.55,GOLD,8)
        if rear:c.restoreState()
        for p in s['parts']:
            if p['parent']:continue
            xx=p['x']+(p['w']-p['foot'])/2;v=D-p['q']+s['start']
            rect(c,xx,v,p['foot'],s['pad'],INK,CREAM,.2)
            if rear:c.saveState();c.translate(0,2*v+4);c.scale(1,-1)
            tx(c,xx+p['foot']/2,v+.95,p['id'],2.4,PAPER,'DB','center')
            if rear:c.restoreState()
    for k in (6.1,7.6):
        rect(c,k,k,W-2*k,D-2*k,None,GOLD,.41 if k<7 else .22)
    for u in [12,W-12]:
        for v in [12,D-12]:star(c,u,v,4,GOLD,8)
    c.restoreState()

