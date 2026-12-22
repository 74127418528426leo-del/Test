"""Fail a release on a disconnected sheet, a gap under a glue pad or an incompatible link."""
from pathlib import Path
from math import radians,cos,sin,sqrt,hypot
from itertools import combinations
from copy import deepcopy
import json,sys,fitz
import numpy as np
from contour import poly, move,rectangle,area
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'tools'))
from check_cards import Mask,collision,need
MM=72/25.4
def apart(a,b,gap=0):
    x,y,w,h=a;u,v,s,t=b
    return x+w+gap<=u or u+s+gap<=x or y+h+gap<=v or v+t+gap<=y
def check(d,ms,full=True):
    p=d['panels'];links=d['links'];legs=d['legs']
    t=d['tab'];lk=d['arm'];b0=d['offset']
    reach=0;worst=0;allpads=[]
    for k,q in p.items():
        x,w,h=q['box'];b=q['b']
        need(0<=x<x+w<=254 and b>=b0,'leaf')
        need(h+b<184,'closed edge '+k)
        if full:
            rings=q['rings']
            # Require a continuous part after removing 0.5 mm all the way around.
            mat=poly(rings[0])
            for hole in rings[1:]:mat=mat.minus(poly(hole))
            need(len(mat.polys())==1 and len(mat.buffer(-.5).polys())==1,'narrow neck '+k)
            need(max(y for x,y in rings[0])<=h,'height '+k)
        for u,z in q['feet']:
            ms[k].contact(k+' foot',u,z,0,1)
            allpads.append([u,b,z-u,d['foot']])
    for a,b in combinations(allpads,2):need(apart(a,b),'foot pads')
    for k,j in combinations(p,2):
        if p[k]['b']==p[j]['b']:need(not collision(ms[k],ms[j]),'row overlap')
    hit=set()
    for k,x,y in legs:
        need(p[k]['b']==b0,'K foot')
        ms[k].contact(k+' K',x,y,lk,lk+d['top'])
        hit.add(k)
    for _ in p:hit.update(r[2] for r in links if r[1] in hit)
    need(hit==set(p),'orphan')
    contacts=[]
    for n,k,j,x,y,h,l,skin in links:
        need(l==p[j]['b']-p[k]['b'] and l>0,'span '+str(n))
        need(h>=t+d['foot'],'foot clearance')
        ms[k].contact('A'+str(n),x,y,h-t,h)
        ms[j].contact('B'+str(n),x,y,h,h+t)
        contacts.extend([[k,'A',x,h-t,y-x,t],[j,'B',x,h,y-x,t]])
        need(p[j]['b']+h+t<184,'transfer')
        for key,q in p.items():
            if p[k]['b']<q['b']<p[j]['b']:
                a,w,_=q['box']
                need(a>=y or a+w<=x,'intervening panel')
    for a,b in combinations(contacts,2):
        if a[:2]==b[:2]:need(apart(a[2:],b[2:]),'pads overlap')
    for a,b in combinations(links,2):
        if a[5]==b[5]:
            need(apart([a[3],p[a[1]]['b'],a[4]-a[3],a[6]],[b[3],p[b[1]]['b'],b[4]-b[3],b[6]]),'strip collision')
    for k,x,y,u,v,w in d['threads']:
        for a,b in [(x,y),(u,v)]:
            ms[k].contact('rigging',a-.7,a+.7,b-.7,b+.7)
            for Q,side,X,Y,W,H in contacts:
                if k==Q and side=='B':need(apart([a-.7,b-.7,1.4,1.4],[X,Y,W,H]),'thread over glue')
    if d['key']=='heart':
        stem=ms['B']
        stem.contact('pendant stem',96,98,71,111)
        for x,y in [(97,58),(84,72),(110,72),(92,85),(102,85)]:
            need(not stem.data[int((stem.h-y)*stem.rows),int((x-stem.x)*stem.cols)],'pendant clearance')
    for i,(a,b,ang,color) in enumerate(d['petals']):
        side=1 if i%3==0 else -1
        m=ms['D']
        for x,y in move([(side*u,v) for u in np.arange(.7,3.24,.14) for v in np.arange(4.,7.01,.14)],a,b,ang):
            need(m.data[int((m.h-y)*m.rows),int((x-m.x)*m.cols)],'leaf anchor')
        for x,y in move(rectangle(-6,0,12,10.4),a,b,ang):
            need(0<=x<=254 and 0<=y+p['D']['b']<184,'leaf edge')
    for theta in range(181):
        s=sin(radians(theta/2));c=cos(radians(theta/2));ny=-b0*s/lk;nz=sqrt(1-ny*ny)
        def pos(key,z):return p[key]['b']*s+ny*z,p[key]['b']*c+nz*z
        for k,q in p.items():
            h=q['box'][2];y,z=pos(k,h);b=q['b']
            reach=max(reach,hypot(y,z))
            worst=max(worst,abs(hypot(y-b*s,z-b*c)-h))
        for k,a,b in legs:
            y,z=pos(k,lk)
            worst=max(worst,abs(y),abs(hypot(y+b0*s,z-b0*c)-lk))
        for _,k,j,a,b,h,l,skin in links:
            y,z=pos(k,h);v,w=pos(j,h)
            worst=max(worst,hypot(v-y-l*s,w-z-l*c))
    need(worst<1e-8 and reach<184,'kinematic sweep')
    for sheet in d['sheets']:
        for k,x,y,w,h in sheet['parts']:
            need(x>9 and x+w<270 and y>14 and y+h<199,'margin '+k)
        for a,b in combinations(sheet['parts'],2):need(apart(a[1:],b[1:],1.5),'packing '+a[0]+' '+b[0])
    return worst,reach
def pdf(dir,d,manual):
    total=[]
    for name in ['Cut']+(['Guide'] if manual else []):
        with fitz.open(dir/(name+'.pdf')) as f:
            total.append(len(f))
            if name=='Cut':need(len(d['sheets'])==len(f),'sheet count')
            else:need(len(f)==len(d['panels'])+8,'guide count')
            for i,p in enumerate(f):
                w,h=(792,612) if name=='Cut' else (160*MM,232*MM)
                need(abs(p.rect.width-w)<.01 and abs(p.rect.height-h)<.01,'format')
                for b in p.get_text('blocks'):
                    need(0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h,'text bounds')
                if name=='Cut':
                    test=p.get_drawings()
                    need(any(abs(el[1].x-241.3*MM)<.02 and abs(el[2].x-el[1].x-72)<.02 and abs(el[1].y-el[2].y)<.02 for item in test for el in item['items'] if el[0]=='l'),'scale')
                    if i<2:
                        pads=[(a,b,d['offset']) for k,a,b in d['legs']] if i==1 else [(a,b,q['b']) for q in d['panels'].values() for a,b in q['feet']]
                        for a,b,u in pads:
                            y=15.3+(u if i==1 else 184-u-8)
                            expected=fitz.Rect((12.7+a)*MM,612-(y+8)*MM,(12.7+b)*MM,612-y*MM)
                            need(any(max(abs(v-z) for v,z in zip(item['rect'],expected))<.02 for item in test if item['fill']),'printed base pad')
    return total
def verify(name,manual):
    folder=root/name
    d=json.loads((folder/'model.json').read_text());ms={}
    for k,q in d['panels'].items():
        x,w,h=q['box'];ms[k]=Mask(folder,k,[x,0,w,h])
    error,reach=check(d,ms)
    def reject(label,mutate):
        bad=deepcopy(d);mutate(bad)
        try:check(bad,ms,False)
        except ValueError as exc:
            need(str(exc).startswith(label),str(exc)+' instead of '+label)
            return
        raise ValueError('fault accepted '+label)
    reject('span',lambda m:m['links'][0].__setitem__(6,1))
    reject('orphan',lambda m:m.update(legs=[]))
    reject('closed edge',lambda m:next(iter(m['panels'].values()))['box'].__setitem__(2,190))
    reject('void or cutout',lambda m:m['links'][0].__setitem__(5,{'heart':85,'summit':120,'clipper':34}[name]))
    reject('packing',lambda m:m['sheets'][2]['parts'].append(['bad']+m['sheets'][2]['parts'][0][1:]))
    totals=pdf(folder,d,manual)
    print(f"{name}: {len(ms)} panels, {len(d['links'])} strips, {len(d['legs'])} supports. PDF pages {totals}. 181 positions, residual {error:.3g} mm. Folded reach {reach:.2f} mm, clearance {184-reach:.2f} mm. Rejected 5 faults.")
if __name__=='__main__':
    for n in ['heart','clipper','summit']:verify(n,'--patterns' not in sys.argv)
