"""Meridian cut sheets. All boxes include the integral feet or all end tabs."""
from art import *
import csv
from collections import defaultdict
PW,PH=279.4,215.9
amber='#FFE8A6';cyan='#B6E9EA';fold='#1260A7';dark='#303F4B';paper='#FFFDF4'
m=build();P=m['panels'];L=m['links'];K=m['legs']
donors=defaultdict(list)
for a in L:donors[a['src']].append(a)
def new(p):
    doc(p);g.C.setTitle('Meridian   /   The Clockmaker’s Harbor    •    '+Path(p).stem)
    g.C.setAuthor('Paper Pop-up Workshop')
def head(page,what,tip):
    start()
    txt(12,202,'MERIDIAN    /    '+page,3.35,teal,'bold')
    txt(83,202,what,3.42,ink,'bold')
    txt(237.5,202,'1 in',3,ink,'mono','end')
    line(241,203,266.4,203,ink,.34)
    for x in [241,266.4]:line(x,201.6,x,204.4,ink,.3)
    txt(12,10,tip,3.15,ink)
    txt(267.4,10,'US LETTER     /     100%',2.92,teal,'mono','end')
def crease(x,v,w):
    line(x,v,x+w,v,cream,.76)
    line(x,v,x+w,v,fold,.42,[1.5,.85])
def patch(x,y,w,h,t,col=amber,size=2.53):
    rec(x,y,w,h,col,ink,.21)
    if t:
        assert pm.stringWidth(t,'mono',size)<w-.39,(t,w)
        txt(x+w*.5,y+h*.5-.32*size,t,size,ink,'mono','mid')
def panelpart(q,extra=None):
    face(q)
    for a,b in q['feet']:
        patch(a,-FOOT,b-a,FOOT,q['id'],amber,3.1)
        crease(a,0,b-a)
    for z in (donors[q['id']] if extra is None else extra):
        patch(z['x']-q['x'],z['h']-TAB,z['w'],TAB,z['id']+' A')
    # Leave the cut outline unobstructed. The colored boxes stay on the stock.
    for inner in q['rings'][1:]:
        shape(inner,'#FFFFFF',ink,.31)
        # A small cross identifies removable stock. No entry cut into a load-bearing side.
        cx=sum(x for x,y in inner)/len(inner);cy=sum(y for x,y in inner)/len(inner)
        for d in [-.82,.82]:line(cx-.82,cy-d,cx+.82,cy+d,wine,.23)
def stripart(z):
    w,l=z['w'],z['l']
    begin(0,TAB);strip(w,l,z['skin']);end()
    patch(0,0,w,TAB,z['id']+' A');patch(0,TAB+l,w,TAB,z['id']+' B',cyan)
    rec(0,0,w,l+2*TAB,None,ink,.26)
    for y in [TAB,TAB+l]:crease(0,y,w)
def legart(a):
    begin(0,FOOT);strip(15,ARM,'leg');end()
    patch(0,0,15,FOOT,a['id']+' F')
    patch(0,FOOT+ARM,15,TOP,a['id']+' T',cyan)
    for y in [FOOT,FOOT+ARM]:crease(0,y,15)
    rec(0,0,15,FOOT+ARM+TOP,None,ink,.27)
def pads(rear,items=None,d=DEPTH):
    for a in items if items is not None else (K if rear else P.values()):
        for l,r in ([(0,a['w'])] if rear else a['feet']):
            x=a['x']+l;w=r-l;y=SUP if rear else d-a['b']-FOOT
            crosses=[u for u in (252,504,756) if x<u<x+w]
            if crosses:
                patch(x,y,w,FOOT,None)
                u=crosses[0]
                lo,hi=max([(x,u),(u,x+w)],key=lambda ab:ab[1]-ab[0])
                # The narrow middle piers also have two outer feet labelled in full.
                if hi-lo>8:txt((lo+hi)/2,y+2.05,a['id'],3.05,ink,'mono','mid')
            else:patch(x,y,w,FOOT,a['id'],amber,3.05)
            crease(x,y if rear else y+FOOT,w)
def trial():
    new('Pilot.pdf')
    head('PILOT  1 / 2','Two leaves    /    Cut the two blue rectangles only','Join the 126 mm gold edges on the white back. Place SKY above WATER with the gold edges together.')
    for j,rear in enumerate([True,False]):
        x=12.7+j*128
        begin(x,15.95)
        rec(0,0,126,184,ink if rear else teal)
        rec(1,1,124,182,None,gold,.35)
        v=0 if rear else 184
        line(0,v,126,v,gold,1.8)
        txt(63,18 if rear else 150,'S P I N E',3,sun,'bold','mid')
        if rear:
            star(63,118,32,sun,8);star(63,118,19,ink,8,.25,.4)
            for i in range(20):star(7+17*(i%7),65+31*(i//7),1.4,sun)
            txt(63,48,'S K Y',7,cream,'title','mid')
            pads(True,K[:2],184)
        else:
            for i in range(15):line(49,15+i*8,103+(i%4)*4,15+i*8,'#419A9B',.6)
            txt(84,53,'W A T E R',6,cream,'title','mid')
            pads(False,[P[k] for k in ['A01','B01','B02']],184)
        rec(0,0,126,184,None,ink,.25);end()
    eop()
    head('PILOT  2 / 2','Seven parts    /    Keep every gold and blue end','Use only this pair of sheets for the pilot. Leave the same IDs in the full kit untouched.')
    for x,k in [(13,'A01'),(140,'B01'),(165,'B02')]:
        begin(x,25);panelpart(P[k],L[:2] if k=='A01' else []);end()
    for j in range(2):
        begin(197+20*j,20);legart(K[j]);end()
        begin(197+20*j,74);stripart(L[j]);end()
    txt(195,166,'The west ridge',7.5,ink,'title')
    for i,t in enumerate(['1   Mount B01 and B02.','2   Fit 001 and 002 to A01.','3   Lower the mountain.','4   Fit Z01 and Z02.','5   Close, dry, then lift slowly.']):
        txt(196,151-i*8,t,3.8,teal)
    txt(196,103,'See the guide for glue faces.',3.5,wine,'bold')
    eop();save()
def basepages():
    new('Base.pdf')
    for j in range(4):
        rear=j<2
        for i in range(4):
            nm='R'+str(j+1) if rear else 'F'+str(j-1)
            label=nm+'-'+'1234'[i]
            head('BASE   '+label,('Sky' if rear else 'Water')+'    /    Column '+str(i+1)+' of 4    /    Top edge above', 'Trim the large rectangle only. Butt the edges and tape from behind. Copy this tile ID to the back before trimming.')
            x,y=13.7,16.95
            begin(x,y);clip(rectangle(0,0,252,182))
            begin(-i*252,-182 if j%2==0 else 0);base(rear);pads(rear);end();end()
            rec(0,0,252,182,None,ink,.26);end()
            eop()
    save()
# Guillotine-free MaxRects packing with an unprinted 2.6 mm aisle on each shared boundary.
def pack(seq,fw=255.4,fh=181.5,gap=2.6):
    pages=[];out={}
    for key,w,h in seq:
        best=None
        for pi,slots in enumerate(pages+[[(0,0,fw+gap,fh+gap)]]):
            for xx,yy,ww,hh in slots:
                for rot in [False,True]:
                    u,v=(h+gap,w+gap) if rot else (w+gap,h+gap)
                    if u>ww+.0001 or v>hh+.0001:continue
                    score=(pi,min(ww-u,hh-v),max(ww-u,hh-v),yy,xx,int(rot))
                    if best is None or score<best[0]:best=score,(xx,yy,u,v,rot,pi)
            if best:break
        assert best,(key,w,h)
        x,y,u,v,rot,pi=best[1]
        if pi==len(pages):pages.append([(0,0,fw+gap,fh+gap)])
        nxt=set()
        for a,b,c,d in pages[pi]:
            if x>=a+c-.0001 or y>=b+d-.0001 or x+u<=a+.0001 or y+v<=b+.0001:
                nxt.add((a,b,c,d));continue
            if a<x:nxt.add((a,b,x-a,d))
            if a+c>x+u:nxt.add((x+u,b,a+c-x-u,d))
            if b<y:nxt.add((a,b,c,y-b))
            if b+d>y+v:nxt.add((a,y+v,c,b+d-y-v))
        live=[]
        for a,b,c,d in sorted(nxt,key=lambda it:(-it[2]*it[3],it)):
            if min(c,d)<10:continue
            if not any(x0<=a and y0<=b and x0+dx>=a+c-.0001 and y0+dy>=b+d-.0001 for x0,y0,dx,dy in live):live.append((a,b,c,d))
        pages[pi]=live
        out[key]=[pi+1,round(x+12,3),round(y+16.9,3),round(u-gap,3),round(v-gap,3),rot]
    return out
def layout():
    # Pack front sections together so a builder can print one district at a time.
    plans={}
    sec=[('Quays','VUTSRQPON'),('Bridges','MLKJIH'),('Towers','GFED'),('Observatory','CBA')]
    for nm,rows in sec:
        boxes=[(k,p['w'],p['h']+FOOT) for k,p in P.items() if k[0] in rows]
        entries=pack(sorted(boxes,key=lambda z:(-max(z[1:]),-min(z[1:]),z[0])))
        plans[nm]=entries
    # Leave the links in order, in straight, separated rows.
    sheets={};n=1;x=12;y=17;dh=0
    for z in L:
        w,h=z['w'],z['l']+2*TAB
        if x+w>267.4 or (h>dh>0):
            x=12;y+=dh+2.6;dh=0
        if y+h>198.5:
            x=12;y=17;n+=1;dh=0
        sheets[z['id']]=[n,round(x,3),round(y,3),w,h,False]
        x+=w+2.6;dh=max(dh,h)
    plans['Links']=sheets
    plans['Supports']={a['id']:[1,19+j%9*27,36+j//9*72,15,39,False] for j,a in enumerate(K)}
    return plans
def letter(nm):return dict(Quays='Q',Bridges='B',Towers='T',Observatory='O',Links='L',Supports='Z')[nm]
def issue(plans):
    pages={}
    for nm,places in plans.items():
        mx=max(t[0] for t in places.values());print(nm,mx,len(places),flush=True)
        new(nm+'.pdf')
        for page in range(1,mx+1):
            sheet=letter(nm)+'-'+str(page).zfill(2)
            parts=[k for k,v in places.items() if v[0]==page]
            if nm=='Links':
                name='Links   '+parts[0]+' – '+parts[-1]
                tip='Cut the whole rectangle. Flex both dashed creases. Keep the center dry.'
            elif nm=='Supports':
                name='Rear supports    /    18 legs'
                tip='F is the foot. T is the top. Fold each F onto its print and flex the T crease both ways.'
            else:
                name=nm+'    /    '+str(len(parts))+' upright'+('s' if len(parts)>1 else '')
                tip='Trim the outer silhouette with every foot attached. Snip out white × holes. Fold blue dashes. Keep the gold boxes.'
            head('SHEET   '+sheet,name,tip)
            for k in parts:
                _,x,y,w,h,rot=places[k];pages[k]=sheet
                begin(x+w if rot else x,y,1,1,90 if rot else 0)
                if nm=='Links':stripart(L[int(k)-1])
                elif nm=='Supports':legart(K[int(k[1:])-1])
                else:
                    begin(0,FOOT);panelpart(P[k]);end()
                end()
            eop()
        save()
    Path('layout.json').write_text(json.dumps(plans,indent=1)+'\n')
    with open('Parts.csv','w',newline='') as f:
        wr=csv.writer(f);wr.writerow(['id','sheet','role','from','to','x_left_mm','width_mm','foot_b_mm','height_or_hinge_mm','free_span_mm','press_x_mm','press_from_spine_mm','feet_absolute_x_mm'])
        for r in reversed(ROWS):
            for k,q in P.items():
                if k[0]!=r:continue
                feet=' | '.join(f"{q['x']+u:g}..{q['x']+v:g}" for u,v in q['feet'])
                wr.writerow([k,pages[k],q['kind'],'front',k,q['x'],round(q['w'],2),q['b'],q['h'],'','','',feet])
                for z in donors[k]:
                    h=z['h'];x=z['x'];w=z['w']
                    wr.writerow([z['id'],pages[z['id']],z['skin'],k,z['dst'],x,w,'',h,z['l'],x+w/2,P[z['dst']]['b']+h+TAB/2,''])
        for z in K:
            wr.writerow([z['id'],'Z-01','drive','rear',z['q'],z['x'],15,SUP,ARM,ARM,z['x']+7.5,SUP+ARM+TOP/2,''])
if __name__=='__main__':
    trial();issue(layout());basepages()
