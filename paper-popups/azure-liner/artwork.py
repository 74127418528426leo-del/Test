"""Original artwork shared by printed templates and the 3D preview."""
from PIL import Image,ImageDraw,ImageFont,ImageOps
from pathlib import Path
import random,math,functools
from design import *
A=ROOT/'art';A.mkdir(exist_ok=True)
FONT=ROOT/'fonts/dm-sans/DMSans_700Bold.ttf'
MONO=ROOT/'fonts/dm-mono/DMMono_400Regular.ttf'
@functools.lru_cache(None)
def font(size,mono=False):
    return ImageFont.truetype(str(MONO if mono else FONT),max(6,int(size)))
def rgb(h):return tuple(bytes.fromhex(h.strip('#')))
class Paint:
    def __init__(self,w,h,scale=3,bg='#ffffff'):
        self.s=scale;self.w=w;self.h=h
        self.im=Image.new('RGB',(round(w*scale),round(h*scale)),rgb(bg));self.d=ImageDraw.Draw(self.im)
    def p(self,x,y):return (round(x*self.s),round((self.h-y)*self.s))
    def rect(self,x,y,w,h,c):
        self.d.rectangle([self.p(x,y+h),self.p(x+w,y)],fill=c)
    def round(self,x,y,w,h,r,c):
        self.d.rounded_rectangle([self.p(x,y+h),self.p(x+w,y)],radius=max(1,round(r*self.s)),fill=c)
    def line(self,pts,c,w=.3):
        self.d.line([self.p(x,y) for x,y in pts],fill=c,width=max(1,round(w*self.s)),joint='curve')
    def poly(self,pts,c):
        self.d.polygon([self.p(x,y) for x,y in pts],fill=c)
    def oval(self,x,y,w,h,c):
        self.d.ellipse([self.p(x,y+h),self.p(x+w,y)],fill=c)
    def text(self,x,y,t,size,c,mirror=False,mono=False):
        f=font(round(size*self.s),mono);box=f.getbbox(t);w=box[2]-box[0]+4;h=box[3]-box[1]+4
        a=Image.new('RGBA',(w,h));d=ImageDraw.Draw(a);d.text((2-box[0],2-box[1]),t,font=f,fill=c)
        if mirror:a=ImageOps.mirror(a)
        xx,yy=self.p(x,y);self.im.paste(a,(xx-a.width//2,yy-a.height),a)
    def save(self,name):self.im.save(A/(name+'.png'),optimize=True)
def window(p,x,y,w,h,r=1):
    p.round(x-.45,y-.4,w+.9,h+.8,.7,'#9ba8ac')
    p.round(x,y,w,h,.65,'#203a49')
    p.rect(x+.45,y+.45,w-.9,h*.53,'#456f82')
    p.poly([(x+.5,y+h-.55),(x+w*.60,y+h-.55),(x+.5,y+h*.48)],'#7598a5')
    p.line([(x+w*.52,y+.35),(x+w*.52,y+h-.35)],'#c1c8c4',.45)
def wall(b):
    p=Paint(L,H,3,'#f4f1e8');mirror=b<102
    # Inboard faces retain a light structural finish.
    for h in range(0,H,16):
        p.line([(0,h),(L,h)],'#e3dfd4',.45)
    p.rect(0,0,L,2.5,'#b34c40')
    p.rect(0,2.5,L,12,'#203746')
    p.rect(0,14.5,L,1.4,'#c7b99c')
    p.rect(0,16,L,24,'#f1eee4')
    p.rect(0,37,L,2,'#bfc9c6')
    p.rect(0,39,L,1,'#fbfaf1')
    for j in range(190):
        x=25+j*9.25
        for y in [18.8,32.8]:
            p.round(x,y,3.1,2.4,.9,'#a3aca9')
            p.round(x+.35,y+.35,2.4,1.7,.65,'#344d5a')
    p.text(900,6,'AZURE  MERIDIAN',7,'#f6eee0',mirror)
    # Wraparound hull striping and repeated cabin doors on the tier faces.
    for t,pair in enumerate(SIDE):
        if b not in pair:continue
        lo,hi=X0[t],X1[t];base=T[t];top=T[t+1]
        p.rect(lo,base,hi-lo,top-base,'#f5f1e8')
        for j in range(5):
            y=base+16*j
            lo,hi=bounds(t,j)
            p.rect(lo,y,hi-lo,1.15,'#9baeb0')
            p.rect(lo,y+1.2,hi-lo,.8,'#ffffff')
            for n in range(N):
                pitch=(hi-lo-24)/N;x=lo+12+n*pitch+.45;w=pitch-.9
                if j==0:
                    window(p,x+.7,y+4,w-1.4,7)
                else:
                    # The unpainted lower and upper strips accept the paper tabs.
                    window(p,x+1.15,y+4,w-2.3,6.6)
                    p.line([(x+.6,y+3.4),(x+.6,y+12.4)],'#b4b8ae',.4)
                p.line([(x+w+.4,y+1.8),(x+w+.4,y+15.1)],'#d2cfc4',.28)
        p.rect(lo,top-1.2,hi-lo,1.2,'#c5c8bc')
    if b in [66,90,102,114,138]:
        p.rect(350,360,225,24,'#efeee4')
        p.rect(351,365,223,2,'#9eaeb0')
        for x in range(352,571,8):
            window(p,x,368,7.3,11.2)
        p.rect(350,381,225,2.4,'#d6d3c6')
    if b in [90,102,114]:
        for x in [990,1240]:
            p.rect(x,360,90,50,'#eee9db')
            p.rect(x,386,90,9,'#be513e')
            p.rect(x,395,90,3,'#e5a45f')
            p.rect(x,398,90,12,'#293b44')
            for xx in range(x+3,x+87,5):
                p.line([(xx,400),(xx,407)],'#536369',1)
    p.save('wall'+str(b))
def sea(rear=False):
    p=Paint(L,D,2,'#8bd6dd');r=random.Random(718 if rear else 119)
    # Smooth printed water and distant shore, entirely original.
    for y in range(D):
        t=y/D
        if rear:
            c=tuple(round(a+(z-a)*t) for a,z in zip((104,204,218),(238,245,232)))
        else:
            c=tuple(round(a+(z-a)*t) for a,z in zip((34,166,191),(73,195,204)))
        p.rect(0,y,L,1,c)
    if rear:
        pts=[(0,D),(L,D)]+[(x,D-85+17*math.sin(x/102)+12*math.sin(x/53)) for x in range(L,-1,-8)]
        p.poly(pts,'#e1c998')
        for x in range(0,L,14):
            y=D-85+17*math.sin(x/102)+12*math.sin(x/53)
            if r.random()<.42:
                p.line([(x,y-4),(x-2,y+5),(x-5,y+9)],'#658b61',1.1)
                p.line([(x-2,y+3),(x+1,y+8),(x+4,y+10)],'#75996c',.9)
    for n in range(8300 if not rear else 3100):
        x=r.uniform(0,L);y=r.uniform(0,D-115 if rear else D)
        le=r.uniform(.7,10)*(0.55+0.8*y/D)
        col=r.choice(['#63c6d1','#a5e1e0','#38aebf','#78d1d5','#d3e9db'])
        p.line([(x,y),(x+le*.52,y+r.uniform(-.45,.45)),(x+le,y)],col,r.uniform(.12,.43))
    if not rear:
        # Wake ripples lie along the hull, with white wash around the bow.
        for i in range(1700):
            x=r.uniform(65,1760);y=r.choice([r.gauss(205,2.8),r.gauss(1,1.3)])
            le=r.uniform(1,14)
            p.line([(x,y),(x+le,y+.5)],r.choice(['#c6e9e4','#91dada','#edf3dd']),r.uniform(.22,.65))
    p.save('rear' if rear else 'water')
def deck():
    p=Paint(L,204,3,'#e5ddc9')
    for y in range(0,204,2):
        p.line([(0,y),(L,y)],'#b8ac92',.23)
        for x in range((y%8)*21,L,84):p.line([(x,y),(x,y+2)],'#b8ac92',.22)
    p.save('deck')
    p.round(85,77,53,50,5,'#657c7c');p.round(87,79,49,46,4,'#e5e1c9')
    p.text(111,94,'H',17,'#627a7b')
    p.round(690,84,98,36,6,'#b6b3a5');p.round(693,87,92,30,5,'#f2f1df')
    p.round(696,90,86,24,4,'#36adc3')
    for i in range(10):p.line([(700,92+i*2),(778,92+i*2)],'#7dd1d4',.35)
    for x in range(685,800,10):
        for y in [78,124]:p.round(x,y,6,2.2,1,'#eae6d9')
    p.save('decktop')
def motifs():
    for kind in ['floor','canopy','rail','boat']:
        p=Paint(12,11 if kind in ['rail','boat'] else 6,18,'#e9e2d1')
        if kind in ['floor','canopy']:
            p.rect(0,0,p.w,p.h,'#d1b995' if kind=='floor' else '#e8e6da')
            for y in range(1,60):
                yy=y*.15
                if yy<p.h:p.line([(0,yy),(p.w,yy)],'#ad987e' if kind=='floor' else '#d4d1c5',.055)
            p.line([(0,.3),(12,.3)],'#e8d6b4',.25)
        elif kind=='rail':
            p.rect(0,0,12,11,'#ebe8dd')
            p.rect(0,2,12,8.3,'#537f8e')
            for i in range(12):
                col=(int(65+i*2),int(104+i*2),int(121+i*2))
                p.rect(0,2+i*.66,12,.68,col)
            p.poly([(1,2.7),(2.4,2.7),(8.4,10),(7,10)],'#83a5ad')
            for x in [0,4,8,11.7]:
                p.rect(x,1.6,.3,9,'#cad4cf')
            p.rect(0,9.8,12,1.2,'#f7f3e6');p.rect(0,1.1,12,.75,'#b2b9af')
        else:
            p.rect(0,0,12,11,'#eceadd')
            p.round(.25,2.0,11.5,7.2,3.4,'#ac5136')
            p.round(.4,3.0,11.2,6.8,3.3,'#f18335')
            p.round(1,5.0,10,3.9,1.9,'#f7a34d')
            for x in [2,4.2,6.4,8.6]:p.round(x,5.9,1.4,1.5,.5,'#294b58')
            p.line([(.8,4.0),(11.2,4)],'#f4c171',.35)
        p.save(kind)
if __name__=='__main__':
    for b in B:wall(b)
    sea();sea(True);deck();motifs()
    print('Artwork created',len(list(A.glob('*.png'))))

