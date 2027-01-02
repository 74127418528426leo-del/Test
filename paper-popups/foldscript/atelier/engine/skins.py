"""Original double spread and board illustrations, in print coordinates."""
from math import sin, cos, pi
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from design import ROOT, read, validate

cfg=read()
ink,dark,blue,jade,mint,gold,lemon,white=['#'+s for s in cfg['colors']]
tints=[ink,dark,blue,jade,mint,gold,lemon,white]
body='jost/Jost_400Regular.ttf'
serif='cormorant-garamond/CormorantGaramond_700Bold.ttf'
italic='cormorant-garamond/CormorantGaramond_400Regular_Italic.ttf'
S=10


def generate(which):
    inside=which=='Spread'
    w=386 if inside else 193
    cx=w/2
    rng=random.Random(37)
    y,x=np.ogrid[:204*S,:w*S]
    r=np.sqrt(((x/S-cx)/(w*.57))**2+((y/S-91)/136)**2)
    glow=np.maximum(0.,1-r)**1.2
    start,target=(ink,jade) if inside else (ink,blue)
    cols=lambda s:np.array(list(bytes.fromhex(s[1:])),float)
    a=cols(start)
    pixels=a+glow[:,:,None]*(cols(target)-a)
    im=Image.fromarray(np.uint8(np.clip(pixels,0,255)))
    d=ImageDraw.Draw(im)
    def pts(ps):return [(round(x*S),round(y*S))for x,y in ps]
    def trace(ps,c,t=.16):d.line(pts(ps),fill=c,width=max(1,round(t*S)),joint="curve")
    def disc(x,y,r,c,outline=None,t=.17):
        d.ellipse(pts([(x-r,y-r),(x+r,y+r)]),fill=c,outline=outline,width=round(t*S))
    def poly(ps,c):d.polygon(pts(ps),fill=c)
    def star(x,y,r,c,n=4,phase=0):
        poly([(x+r*(.27 if j%2 else 1)*sin(j*pi/n+phase),y-r*(.27 if j%2 else 1)*cos(j*pi/n+phase))for j in range(2*n)],c)
    def label(x,y,t,size,font,color,maxw):
        scale=round(size*S)
        while True:
            kind=ImageFont.truetype(str(ROOT/'fonts'/font),scale)
            if kind.getlength(t)<maxw*S:break
            scale-=1
            if scale<25: raise ValueError("Title or greeting too wide for cover")
        d.text((x*S,y*S),t,font=kind,fill=color,anchor="mm")
    def rosette(x,y,r):
        disc(x,y,r,ink,gold,.26)
        for i in range(16):
            a=pi*i/8
            def tip(r1,t):return x+r1*r*sin(a+t),y-r1*r*cos(a+t)
            poly([tip(.12,0),tip(.63,-.15),tip(.9,0),tip(.63,.15)],mint if i%2 else gold)
            poly([tip(.37,0),tip(.65,.08),tip(.9,0)],jade)
        star(x,y,.66*r,white,8)
        disc(x,y,r*.17,gold)
    def arcwork(cx,cy,rad):
        for i in range(96):
            a=i*pi/48
            def offset(dist,lat=0):return cx+sin(a)*dist+cos(a)*lat,cy-cos(a)*dist+sin(a)*lat
            r=rad+(8 if i%4==0 else 4 if i%2==0 else 2)
            poly([offset(rad-1),offset(rad,.66),offset(r),offset(rad,-.66)],gold)
            if i%4==0:disc(*offset(r+1.75),.37,lemon)
        for j,c in enumerate([gold,mint,lemon]):
            disc(cx,cy,rad-2-j*1.2,None,c,.26 if j!=1 else .13)
    for i in range(1250 if inside else 650):
        xx=rng.uniform(6,w-6);yy=rng.uniform(6,198)
        if i%11:disc(xx,yy,rng.uniform(.062,.24),[mint,gold,white][i%3])
        else:star(xx,yy,rng.uniform(.46,1.64),lemon)
    for i,c in enumerate([gold,lemon,mint,gold]):
        gap=[2.9,3.6,5.05,5.6][i]
        d.rounded_rectangle(pts([(gap,gap),(w-gap,204-gap)]),radius=55,outline=c,width=2 if i%2 else 3)
    for j in (-1,1):
        x=11 if j<0 else w-11
        for v in (11,193):
            rosette(x,v,6.8)
            for k in range(8):
                star(x-j*(8+k*2.6),v,1.2-k*.11,gold)
        if inside:
            # The central axis remains free of text. Gold registration comes from the print exporter.
            for q in range(7):
                rx=cx+j*(48+q*7)
                disc(rx,92,36+q*7,None,gold if q%3==0 else jade,.12)
            for n in range(9):
                trace([(cx+j*t,28+n*16+8*sin(t*.064+n*.78)+1.7*sin(t*.32))for t in np.arange(0,185,.6)],mint if n%3 else gold,.12)
            for i in range(8):
                x1=cx+j*(169 if i<5 else 130-36*(i-5))
                y1=35+i*31 if i<5 else 23
                for k in range(3):disc(x1,y1,8+k*2,None,lemon if k==0 else mint,.12)
                for k in range(10):
                    a=k*pi/5
                    def pet(r,t=0):return x1+r*sin(a+t),y1-r*cos(a+t)
                    poly([pet(0),pet(4,-.33),pet(9),pet(4,.33)],[mint,"#ed6470",lemon][i%3])
                    poly([pet(0),pet(4,-.28),pet(8)],white)
                star(x1,y1,4.5,gold,7)
                disc(x1,y1,1.25,ink)
            middle=cx+j*95.5
            d.rounded_rectangle(pts([(middle-73,181),(middle+73,196)]),radius=23,fill=ink,outline=gold,width=4)
            label(middle,188.1,cfg['greeting'][(j+1)//2],9.7,italic,white,136)
    if which=='Jacket':
        arcwork(cx,79,48)
        for i in range(12):
            v=i*pi/6
            star(cx+36*sin(v),79-36*cos(v),3 if i%3==0 else 1.7,lemon)
        for j in range(16):
            a=j*pi/8
            def u(r,t=0):return cx+r*sin(a+t),79-r*cos(a+t)
            poly([u(4),u(20,-.20),u(32),u(20,.20)],jade if j%2 else gold)
            poly([u(4),u(20,.2),u(32)],blue if j%2 else lemon)
        rosette(cx,79,17)
        label(cx,151,cfg['title'],14,serif,white,163)
        trace([(36,164),(157,164)],gold,.2)
        star(cx,164,2.8,lemon)
        label(cx,174,'  '.join(cfg['subtitle'].upper()),4.7,body,lemon,158)
    elif which=='Colophon':
        arcwork(cx,79,28)
        rosette(cx,79,20)
        for i,t in enumerate(cfg['greeting']):label(cx,129+10*i,t,9.3,italic,white,158)
    im.save(ROOT/'art'/(which+'.jpg'), quality=95,subsampling=0)


if __name__=="__main__":
    import shutil
    reference=validate({"subject":"garden"})
    for image in ("Jacket","Colophon","Spread"):
        if all(cfg[k]==reference[k] for k in ("subject","title","greeting","subtitle","colors")):
            shutil.copyfile(ROOT/'river-art'/(image+'.jpg'),ROOT/'art'/(image+'.jpg'))
        else:
            generate(image)
