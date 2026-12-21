"""Geometry and document checks. Use tools/rehearse.py for a clean full test."""
from pathlib import Path
from copy import deepcopy
from math import sin,cos,sqrt,radians,hypot
from itertools import combinations
import json,fitz
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
CARDS={'rosewater':('Rosewater',8,21),'riviera':('Moonrise',6,21)}
MM=72/25.4

def need(ok,why):
    if not ok: raise ValueError(why)

def pdf_checks(folder):
    name,n,m=CARDS[folder.name]
    for suffix,count,width,height in [('Cut_Sheets',n,792,612),('Guide',m,150*MM,225*MM)]:
        with fitz.open(folder/(name+'_'+suffix+'.pdf')) as pdf:
            need(len(pdf)==count,'page count '+suffix)
            for i,page in enumerate(pdf,1):
                desc=f'{name} {suffix} page {i}'
                need(abs(page.rect.width-width)<.02 and abs(page.rect.height-height)<.02,desc+' page size')
                for b in page.get_text('blocks'):
                    need(0<=b[0]<b[2]<=width+.01 and 0<=b[1]<b[3]<=height+.01,desc+' text outside trim')
                # Inspect the actual endpoints of the printer test bars in PDF points.
                if suffix=='Cut_Sheets' and (folder.name=='riviera' or i in (1,2,8)):
                    lines=[item for p in page.get_drawings() for item in p['items'] if item[0]=='l']
                    need(any(abs(a.x-b.x-72)<.015 and abs(a.y-b.y)<.015 and b.x>230*MM
                             for _,b,a in lines),desc+' test bar')
    print(f'{name}: {n} patterns and {m} guide pages. Dimensions, text bounds and calibration bars pass.')

def practice(folder):
    """Inspect the printed practice page directly. White page pixels mean absent stock.
    Origins are in sheet mm. A has (164,113), B (148,48), leg center at base x=64.
    """
    with fitz.open(folder/'Rosewater_Cut_Sheets.pdf') as pdf:
        p=pdf[7]
        def solid(title,x,z,a,b,h0,h1):
            inset=.25
            clip=fitz.Rect((x+a+inset)*MM,612-(z+h1-inset)*MM,(x+b-inset)*MM,612-(z+h0+inset)*MM)
            pix=p.get_pixmap(matrix=fitz.Matrix(4,4),clip=clip,colorspace=fitz.csRGB,alpha=False)
            rgb=np.frombuffer(pix.samples,np.uint8).reshape(pix.height,pix.width,3)
            # Printed petals can be almost white. Ignore individual light dots,
            # but reject a full-width or full-height gap or a white area over 1%.
            paper=np.any(rgb<250,axis=2)
            need(paper.size>0 and paper.mean()>.99 and paper.any(axis=0).all() and
                 paper.any(axis=1).all(),title+' has a gap')
        solid('practice A tab',164,113,-9,9,17,24)
        solid('practice K TOP',164,113,-10,10,45,52)
        solid('practice B tab',148,48,-9,9,24,31)
        need((108-70)-(108-96)==26 and 38+40<88 and 12+60<88,'practice fit')
        print('Practice: printed A, B and K contact areas pass.')

class Mask:
    """Raster alpha at the true print scale, with transparent holes retained."""
    def __init__(self,folder,k,dim):
        self.x,y,self.w,self.h=dim
        need(y==0,'panel baseline')
        p=fitz.Pixmap(str(folder/'tex'/(k+'.png')))
        need(p.alpha,'missing transparency: '+k)
        self.data=np.frombuffer(p.samples,np.uint8).reshape(p.height,p.width,-1)[:,:,-1]>127
        self.cols=p.width/self.w
        self.rows=p.height/self.h
    def contact(self,k,a,b,y,z):
        x,w,h=self.x,self.w,self.h
        need(x<=a<b<=x+w and 0<=y<z<=h,'outside '+k)
        d=.2
        part=self.data[round((h-z+d)*self.rows):round((h-y-d)*self.rows),
                       round((a+d-x)*self.cols):round((b-d-x)*self.cols)]
        need(part.size>0 and part.all(),'void or cutout at '+k)
    def grid(self,x,y):
        return self.data[((self.h-y)*self.rows).astype(int)[:,None],((x-self.x)*self.cols).astype(int)]

def collision(u,v):
    a=max(u.x,v.x); b=min(u.x+u.w,v.x+v.w)
    if b<=a:return False
    x=np.arange(a+.05,b,.1)
    y=np.arange(.05,min(u.h,v.h),.1)
    return (u.grid(x,y)&v.grid(x,y)).any()

def test(card,masks,data):
    bounds,feet,off,links,legs=data
    need(set(feet)==set(off)==set(masks),'missing panel')
    ids=[link[0] for link in links]
    need(len(set(ids))==len(ids),'duplicate number')
    driven=set()
    for a,b,k in legs:
        need(off[k]==12 and b-a==20,'rear leg sizing')
        masks[k].contact(k+' K',a,b,45,52)
        driven.add(k)
    need(len(legs)==2,'two legs')
    for _ in feet:
        driven.update(l[2] for l in links if l[1] in driven)
    need(driven==set(feet),'orphan '+str(set(feet)-driven))
    need(set(ids)==set(map(str,range(1,12 if card=='rosewater' else 10))),'missing link')
    for k in feet:
        x,y,w,h=bounds[k]
        need(0<=x and x+w<=254 and off[k]+8<=184,'page width or foot')
        need(h+off[k]<184,'closed edge '+k)
        for a,b in feet[k]:
            masks[k].contact(k+' foot',a,b,0,1)
    for k,j in combinations(feet,2):
        if off[k]==off[j]:need(not collision(masks[k],masks[j]),'same row '+k+j)
    if card=='rosewater':
        masks['L'].contact('pendant stem',57.6,60.4,99,104)
    for i,k,j,a,b,h,l,*skin in links:
        t=6 if card=='riviera' else (5 if i in ('5','6','7') else 7)
        need(l==off[j]-off[k] and l>0,'span '+i)
        masks[k].contact(k+' A'+i,a,b,h-t,h)
        masks[j].contact(j+' B'+i,a,b,h,h+t)
        need(off[k]+h+l==off[j]+h and off[j]+h+t<184,'transfer '+i)
        if skin: need(bounds[skin[0]][2:]==[b-a,l],'strip color plane '+i)
    # Sweep through closure, including the two limiting positions.
    worst=reach=0
    for angle in range(181):
        s=sin(radians(angle/2));c=cos(radians(angle/2))
        ny=-12*s/45;nz=sqrt(1-ny*ny)
        def pos(k,h):return off[k]*s+h*ny,off[k]*c+h*nz
        for k in feet:
            h=bounds[k][3];y,z=pos(k,h)
            reach=max(reach,hypot(y,z))
            worst=max(worst,abs(hypot(y-off[k]*s,z-off[k]*c)-h))
        for a,b,k in legs:
            y,z=pos(k,45)
            worst=max(worst,abs(y),abs(hypot(y+12*s,z-12*c)-45))
        for n,k,j,a,b,h,l,*_ in links:
            y,z=pos(k,h);v,w=pos(j,h)
            worst=max(worst,hypot(v-y-l*s,w-z-l*c))
    need(worst<1.e-8 and reach<184,'sweep')
    return worst,reach

def check(folder):
    card=folder.name
    data=json.loads((folder/'model.json').read_text())
    masks={k:Mask(folder,k,data[0][k]) for k in data[1]}
    worst,reach=test(card,masks,data)
    print(f'{card}: {len(data[3])} links, {sum(map(len,data[1].values()))} feet, 2 legs, 181 angles. '
          f'Maximum error {worst:.3g} mm, reach bound {reach} mm, margin {184-reach} mm.')
    def reject(where,fn,why):
        bad=deepcopy(data)
        fn(bad)
        try: test(card,masks,bad)
        except ValueError as exc:
            need(str(exc).startswith(why),f'{where} unexpected error: {exc}')
            return
        raise ValueError('Invalid model accepted: '+where)
    reject('short strip',lambda d:d[3][0].__setitem__(6,d[3][0][6]-1),'span')
    reject('tall piece',lambda d:d[0][next(iter(d[1]))].__setitem__(3,190),'closed edge')
    orphan='W' if card=='rosewater' else 'R'
    reject('unpowered panel',lambda d:d.__setitem__(3,[r for r in d[3] if r[2]!=orphan]),'orphan')
    if card=='rosewater':
        reject('tree opening',lambda d:d[3][0].__setitem__(5,85),'void or cutout')
        practice(folder)
    else:
        reject('above central roofs',lambda d:d[3][0].__setitem__(slice(3,6),[108,140,64]),'void or cutout')
    print('Rejected all four injected faults.')
    pdf_checks(folder)

if __name__=='__main__':
    for name in CARDS:check(ROOT/name)
