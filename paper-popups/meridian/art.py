"""Meridian | One set of vector faces for print, the assembly maps and the film."""
from city import *
sys.path.insert(0,str(ROOT.parent/'rosewater'))
import garden as g
from garden import begin,end,shape,trace,paint,oval,rec,grad,txt,line,path,clip,dot,mix,doc,start,eop,save,M,pm
import fitz
ink='#102B41'; gold='#EBA85A'; sun='#FFD987'; cream='#FFF0CC'; aqua='#73DFCF';wine='#AB343C';teal='#13727A'
walls=['#EC7E50','#FFC375','#F5CF9B','#D45A45','#F6A472','#DB8460','#F2C581','#DF9976','#FFF0CF','#F4B760']
roofs=['#178F8A','#103E5D','#0B6965','#136A98','#218F9A','#A73338','#A54443','#235B81']
def fade(x,y,w,h,c,d,side=False):
    g.C.linearGradient(x,y,x+w if side else x,y if side else y+h,[g.color(c),g.color(d)],extend=True)
def star(x,y,r,col=sun,n=4,inset=.26,angle=0):
    shape([(x+r*(1 if j%2==0 else inset)*sin(j*pi/n+angle),y+r*(1 if j%2==0 else inset)*cos(j*pi/n+angle)) for j in range(2*n)],col)
def medallion(x,y,r):
    begin(x,y,r/74)
    for sz,col in [(74,ink),(72,gold),(70,ink),(50,teal),(48,gold),(47,'#142D49'),(36,gold),(34,'#124962'),(30,'#123456')]:dot(0,0,sz,col)
    for i in range(60):
        g.C.rotate(6)
        line(0,64 if i%5 else 62,0,69,sun,.52 if i%5 else 1.28)
        if i%5==0:
            star(0,32,1.8,cream)
            dot(0,51,1,sun)
            line(0,36,0,47,gold,1.8)
    for i,val in enumerate(['XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI']):
        begin(0,0,1,1,-i*30);txt(0,54,val,9.9,cream,'title','mid');end()
    for a in range(12):
        g.C.rotate(30);oval(0,13,6,15,None,gold,.44)
        star(0,23,3,gold,5)
    dot(-12,-8,6,cream);dot(-10.4,-6.1,5.5,'#123456')
    for a,l in [(59,29),(-56,43)]:
        begin(0,0,1,1,a);shape([(0,-9),(-2.4,4),(-1,l-7),(-2.8,l-8),(0,l),(2.8,l-8),(1,l-7),(2.4,4)],sun,ink,.48);end()
    star(0,0,11,gold,16,.68);dot(0,0,6,'#F67C35',sun,1);dot(0,0,2.5,cream);end()
def window(x,y,w,h,r):
    col=r.choice([sun,cream,'#FFA943','#FFD98B','#367582','#FCC164'])
    shape(arch(x,y,w,h),ink,'#FFF0C3',.46)
    a=w*.17
    shape(arch(x+a,y+.63,w-2*a,h-1.6),col)
    line(x+w/2,y+.6,x+w/2,y+h-.64,ink,.43)
    line(x+a,y+.62*h,x+w-a,y+.62*h,ink,.49)
    rec(x-.7,y-.5,w+1.4,.68,'#904A3F')
def facade(x,w,h,wall,r,base=10):
    rec(x,-1,w,h+1,wall)
    rec(x,-1,w*.12,h,mix(wall,wine,.48));rec(x+w*.82,0,w*.18,h,mix(wall,ink,.3))
    for t in (x+.7,x+w-1.5):rec(t,base,.74,max(1,h-base),cream)
    rows=max(1,int((h-base)/15));cols=max(1,int(w/10.6))
    if w>6 and h>base+5:
        for j in range(rows):
            v=(h-base)/rows
            yy=base+j*v
            if j>0:rec(x,yy,w,1.4,cream);line(x,yy,x+w,yy,ink,.43)
            bw=(w-4)/cols
            for k in range(cols):
                window(x+2+(k+.21)*bw,yy+.18*v,.58*bw,min(v*.67,bw*1.4),r)
            if j%2 and w>15:
                rec(x,yy+1.1,w,1.85,'#964337');line(x,yy+3,x+w,yy+3,sun,.6)
                for i in range(1,int(w/2)):line(x+i*2,yy+1,x+i*2,yy+3,cream,.4)
    rec(x-1,h-2,w+2,1.3,ink);rec(x-1,h-.8,w+2,1,sun)
def crown(x,w,y,h,c,roundtop):
    cx=x+w/2
    rec(x-1,y,w+2,h-y+1,c)
    for j in range(9):
        t=(j/8-.5)*w
        vx=cx+t
        if roundtop:
            path([(vx,y),(cx+t,y+(h-y)*.36,cx+t*.18,y+(h-y)*.76,cx,h-4)],mix(c,cream,.54),.59)
        else:line(vx,y,cx,h-3,mix(c,cream,.43),.48)
    for i in range(1,int((h-y)/4)):
        frac=i*4/(h-y); v=y+i*4
        line(x,v,x+w,v,mix(c,ink,.38),.5)
        if i%3==1:
            for j in range(1,10):
                star(cx+(j-5)*w*.119*(1-frac),v-1.7,.91,sun)
    rec(x,y,w,1.1,gold);rec(x,h-5,w,5,sun);dot(cx,h-5,2,gold)
def face(p):
    w,h,k,o=p['w'],p['h'],p['kind'],p['opt']
    r=random.Random(p['seed']+426);m=w/2
    wall=r.choice(walls);rf=r.choice(roofs)
    outer,*holes=p['rings']
    clip(outer,holes)
    rec(-1,-1,w+2,h+2,ink)
    if k in ('sun','halo','clock'):
        y=o['cy'];rad=o['rad']
        facade(0,w,100,'#D88A47',r)
        if k=='clock':
            dot(m,y,82,'#AA4D32');dot(m,y,77,sun)
            medallion(m,y,rad-.8)
        else:
            dot(m,y,rad+7,wine if k=='sun' else '#103F5E',gold,2)
            begin(m,y)
            for j in range(64):
                g.C.rotate(360/64);shape([(-1,22),(1,22),(3,rad+9),(-2,rad+5)],gold if j%2 else sun)
            dot(0,0,rad-19,'#EF8D37' if k=='sun' else '#7C2630',cream,1)
            for j in range(32):
                g.C.rotate(360/32);star(0,rad-10,3,ink)
            end()
    elif k=='peak':
        fade(0,0,w,h,'#252652','#717FB1')
        for j,(x,y) in enumerate(outer[1:-1]):
            shape([(x,y),(x+w*.23,y-h*.45),(x+2,y-h*.7)],'#344578')
            shape([(x,y),(x+w*.083,y-h*.16),(x+2,y-10),(x-3,y-20),(x-5,y-9),(x-14,y-h*.15)],r.choice(['#FADDC4','#FCB683','#DEABC3']))
        for j in range(24):star(r.random()*w,r.random()*h,r.uniform(.55,1.7),cream)
    elif k=='balloon':
        rec(0,0,w,h,'#AD4233')
        rec(0,0,w,h-1.18*w,ink)
        for j in range(-4,4):
            t=j/4;u=(j+1)/4
            shape([(m,h),(m+t*w*.72,h-5,m+t*w*.63,h-.77*w,m+t*.14*w,h-1.2*w),(m+u*.14*w,h-1.2*w),(m+u*w*.63,h-.77*w,m+u*w*.72,h-5,m,h)],sun if j%2 else wine,cream,.5)
        rec(0,h-.6*w,w,6,teal)
        for j in range(12):star((j+.5)/12*w,h-.6*w+3,2.45,sun)
        rec(0,h-w*1.23,w,6,gold)
    elif k in ('tower','mast','campanile','spire','light','lantern','beacon','house','dome','duomo'):
        y=o['y'];c=o.get('c',m)
        if k in ('light','beacon','lantern','mast'):
            rec(0,0,w,y,ink)
            for i in range(0,int(y),7):shape([(m-c,i),(m+c,i+3),(m+c,i+6),(m-c,i+3)],wine if k in ('light','beacon') else teal)
            gh=min(y*.4,16,c*1.55)
            rec(m-.8*c,y-gh,1.6*c,gh-.9,sun)
            for v in [-.55,0,.55]:line(m+c*v,y-gh,m+c*v,y,ink,.63)
            star(m,y-gh/2,min(gh*.54,c),cream)
            rec(m-c,y-gh-1.4,c*2,1.3,gold)
        else:
            facade(m-c,2*c,y,wall,r)
        crown(m-c,2*c,y,h,rf,k in ('dome','duomo','tower'))
        if k=='house':
            rec(w*.79,h-12,w*.10,11,wine);rec(w*.76,h-4,w*.16,2,sun)
            dot(m,y+(h-y)*.32,min(w*.067,(h-y)*.24),ink,cream,.5)
        if k=='campanile':
            shape(holes[0],None,gold,2.6);dot(m,y-46,8,ink,cream,1)
            path([(m-4,y-43),(m,y-46),(m+1,y-40)],sun,1)
    elif k in ('court','palace','gate','bridge','stairs','quay'):
        y=o.get('y',h-5)
        fade(0,0,w,h,'#893A3F' if k!='bridge' else '#A55139',wall)
        for i in range(0,int(h),4):
            line(0,i,w,i,mix(wall,cream,.38),.35)
            for j in range(i%8,int(w),10):line(j,i,j,i+4,mix(wall,cream,.38),.3)
        for ring in holes:shape(ring,None,ink,3.4);shape(ring,None,sun,1.8)
        if k=='bridge':
            n=o['arches'];aw=(w-36-12*(n-1))/n
            for j in range(n):
                pts=arch(18+j*(aw+12),0,aw,round(.42*h))
                path(pts,ink,8);path(pts,cream,5.5);path(pts,gold,2)
        if k=='stairs':
            for v in range(0,32,4):
                rec(0,v,w,1.8,sun);rec(0,v,w,.66,ink)
        rec(0,y-9,w,9,ink);rec(0,y-9,w,1.3,gold);rec(0,y-1.5,w,1.5,sun)
        for j in range(2,int(w),5):
            rec(j,y-8,1.62,8,cream);dot(j+.81,y-4.7,1.4,gold)
        rec(0,y,w,h-y,rf if k!='bridge' else '#CB6A42')
        star(m,y+3.5,3.4,sun)
        for x in [w*.045,w*.95]:rec(x-1.2,y,2.4,h-y,cream);dot(x,y+3,1.6,gold)
    elif k in ('pine','palm','bloom'):
        col=r.choice(['#17766C','#135C64','#247C76','#135151']) if k!='bloom' else r.choice(['#B73B40','#CE603E','#AD334E'])
        fade(0,0,w,h,ink,col)
        if k=='pine':
            for j in range(5):
                x=.072*j*w;y=16+(h-16)*j/6
                shape([(x,y),(m,y+(h-16)*.34),(w-x,y),(m,y+3)],mix(col,aqua,.1+j*.07))
                line(x,y,m,y+3,gold,.37)
        else:
            for j in range(58):
                x=m+r.uniform(-.37,.37)*w;y=r.uniform(12,h)
                dot(x,y,r.uniform(.65,3.6),mix(col,sun if k=='bloom' else aqua,r.random()*.68))
            for j in range(21):star(m+r.uniform(-.33,.33)*w,r.uniform(13,h),r.uniform(.68,2.1),cream if k=='bloom' else sun)
        line(m,0,m,h*.75,gold,.65)
        for sign in [-1,1]:
            for i in range(4):line(m,11+i*h*.125,m+w*.21*sign,14+(i+1)*h*.125,sun,.41)
    elif k=='mill':
        facade(.13*w,.74*w,h*.59,wall,r)
        begin(m,h-.466*w)
        for j in range(4):
            g.C.rotate(90);begin(0,0,1,1,39)
            rec(-.06*w,0,.135*w,.59*w,cream,gold,.33)
            for a in range(1,8):rec(-.065*w,.068*a*w,.14*w,1,teal)
            rec(-.064*w,0,1.5,.58*w,wine);end()
        dot(0,0,5,wine,sun,1.25);end()
    elif k=='fountain':
        fade(0,0,w,h,teal,aqua)
        for y in [17,36,57]:
            for u in range(-5,6):
                path([(m,y+18),(m+u*4,y+28,m+u*4,y+3,m+u*6,y-2)],cream,.68)
            oval(m,y,(h-y)*.57,4,ink,sun,1.53)
        star(m,h-9,7,cream)
    elif k in ('boat','sail','ship','hull'):
        deck=24 if k!='hull' else h-5
        rec(0,0,w,deck+6,'#743444')
        rec(0,3,w,deck-7,'#0D3550')
        for v in [3,7,deck-5,deck-2,deck+2]:rec(0,v,w,1.16,gold if v!=deck-2 else cream)
        for i in range(5,int(w),8):dot(i,deck-9,1.75,sun,cream,.42)
        for j,(a,c,t,dx) in enumerate(o.get('sails',[])):
            rec(c-1.4,deck,2.8,t-deck,gold)
            shape([(a,24),(c-1,t-5),(c-1,24)],cream if (j%2==0)==(k!='sail') else '#E7794B',gold,.7)
            for frac in [.23,.5,.77]:
                path([(c-1,24+(t-29)*frac),(a+(c-a)*.75,22+(t-29)*frac,a+(c-a)*.67,22+(t-29)*frac,a+(c-a)*frac,24+(t-29)*frac)],'#BB7645',.61)
            star(c-(c-a)*.23,24+.32*(t-28),min((t-24)*.15,dx*.135),wine if j%2==0 else ink,8,.38)
            shape([(c+1,t-3),(a+dx,t-5),(c+1,t-10)],wine)
    elif k=='market':
        facade(0,w,h-6,wall,r)
        for j in range(8):
            a=w*j/8;b=w/8
            col=cream if j%2 else rf
            rec(a,h-13,b,13,col);oval(a+b/2,h-13,b/2,2,col)
        for j in range(19):dot(r.random()*w,h-19+r.random()*3,1.4,r.choice([wine,gold,sun]))
    else:raise KeyError(k)
    # A cut-stone band unifies the separate footings at water level.
    rec(0,0,w,7,ink);rec(0,5,w,.8,gold);rec(0,2,w,.48,teal)
    for j in range(4,int(w),8):dot(j,3.5,.68,sun)
    end()
    for ring in p['rings']:shape(ring,None,ink,.29)


def strip(w,l,k):
    top={'stone':'#D89666','timber':'#924333','garden':'#18715D','roof':'#135D71','wake':'#188F9E','leg':'#153B5D'}[k]
    rec(0,0,w,l,top)
    for j in range(2,l,3):
        line(0,j,w,j,mix(top,cream,.25),.46)
        if k=='wake':line(w*.3,j+.8,w*.6,j+.8,cream,.32)
    for x in [1,w-1]:line(x,0,x,l,gold,.45)
    if k=='garden':
        for j in range(2,l,4):star(w/2,j,1.8,sun)
    if k=='leg':
        for j in range(5,l,9):star(w/2,j,2.5,sun)
def base(rear):
    w,h=WIDTH,DEPTH;r=random.Random(74)
    clip(rectangle(0,0,w,h))
    if rear:
        g.C.linearGradient(0,0,0,h,list(map(g.color,['#FFD096','#E57F60','#643157','#1F3458','#0B233A'])),[0,.20,.41,.72,1],extend=True)
        for i in range(94):
            x=r.uniform(-200,w);y=r.uniform(20,125)
            oval(x,y,r.uniform(11,94),r.uniform(.35,2.2),r.choice(['#FCAB6F','#FFC57C','#E68B66']))
        for i in range(680):
            x=r.uniform(0,w);y=r.uniform(50,h)
            if i%6:dot(x,y,r.uniform(.18,.92),r.choice([sun,cream,'#F29C75']))
            else:star(x,y,r.uniform(1,3.8),cream)
        for cx in (135,WIDTH-135):
            for rad in [73,78,142,147,194,201]:dot(cx,160,rad,None,'#EB9E65',.3)
            for i in range(48):
                a=i*pi/24
                line(cx+147*cos(a),160+147*sin(a),cx+152*cos(a),160+152*sin(a),gold,.58)
            star(cx,160,62,sun,8,.13);star(cx,160,38,wine,8,.16,pi/8);dot(cx,160,11,cream)
        for i in range(9):
            x=r.uniform(120,880);y=r.uniform(193,h-60)
            for j in range(5):
                u=x+r.uniform(17,34);v=y+r.uniform(-23,18)
                line(x,y,u,v,'#DEA575',.4);star(x,y,2.5,sun);x,y=u,v
        txt(w/2,308,'M  E  R  I  D  I  A  N',20,cream,'title','mid')
        txt(w/2,290,'T H E    C L O C K M A K E R ’ S    H A R B O R',6.5,sun,'bold','mid')
    else:
        fade(0,0,w,h,'#0B4657','#24B6B0')
        for i in range(2050):
            x=r.uniform(0,w);y=r.uniform(0,h);l=r.uniform(2,38)
            col=r.choice(['#54C6C1','#76D3BB','#F9C871','#1E7D86','#0C6470'])
            shape([(x,y),(x+l*.25,y+.94),(x+l,y),(x+l*.3,y-.37)],col)
        for x in [69,WIDTH-69]:
            for d in [16,19,25]:dot(x,32,d,None,sun,.55)
            star(x,32,27,sun,8,.19);star(x,32,13,ink,8,.27,pi/8)
        rec(359,10,290,28,ink,gold,1,12)
        txt(w/2,19,'M E R I D I A N',14.8,cream,'title','mid')
        for x in [395,613]:star(x,24,9,sun,8)
    for d in [3,6]:
        rec(d,d,w-2*d,h-2*d,None,gold,.78 if d==3 else .33)
    end()
def skinid(link):
    return f"{link['skin']}-{link['w']}-{link['l']}"
def plates(m,scale=3.5):
    W,H=1020,742
    name='tmp/atlas.pdf'
    items={}
    doc(name,(W*M,H*M))
    start()
    for k,yy in [('front',4),('back',374)]:
        begin(6,yy);base(k=='back');end();items[k]=[0,6,yy,WIDTH,DEPTH]
    eop()
    requests={k:(p['w'],p['h'],lambda p=p:face(p)) for k,p in m['panels'].items()}
    for a in m['links']:
        requests[skinid(a)]=(a['w'],a['l'],lambda a=a:strip(a['w'],a['l'],a['skin']))
    requests['leg']=(15,28,lambda:strip(15,28,'leg'))
    y=H;x=2;pg=0;th=0
    for key,(w,h,fn) in sorted(requests.items(),key=lambda it:-it[1][1]):
        if x+w+2>W:y+=th+3;x=2;th=0
        if y+h+2>H:
            if pg:eop()
            start();pg+=1;x=y=2;th=0
        items[key]=[pg,x,y,w,h]
        begin(x,y);fn();end()
        th=max(th,h);x+=w+3
    eop();save()
    Path('plates/map.json').write_text(json.dumps(dict(W=W,H=H,parts=items)))
    for page in fitz.open(name):
        z=scale/M
        pm=page.get_pixmap(matrix=fitz.Matrix(z,z),alpha=True)
        pm.save(f'plates/p{page.number}.png')
        print(page.number,pm.width,pm.height,flush=True)
if __name__=='__main__':
    for k in ['out','proofs','tmp','plates']:Path(k).mkdir(exist_ok=True)
    m=build();Path('model.json').write_text(json.dumps(m,indent=1)+'\n')
    plates(m,4)

