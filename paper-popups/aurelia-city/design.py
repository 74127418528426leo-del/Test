"""Aurelia. All dimensions are millimetres. x runs along the spine, b away from it."""
import math, random, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
L=1680
D=710
PITCH=112
ROW=60
FLOOR=8
TAB=1.6
SPAN=3.5
RAIL=4.6
DRIVE=28
H=200
ROOTB=(2,10)
DISTRICTS=['Quays','Lantern Quarter','Garden Ward','Copper Market','Crown District','Arts Reach','Transit Park','Terrace Ward','Hill Gardens']
STYLES=['glass','copper','terrace','twin','civic','needle','brick']
# Each plot has its own deterministic height and footprint. Selected public plots stay low.
def style_for(side,row,col):
    seed=side*901+row*109+col*29+17
    r=random.Random(seed)
    if (row,col) in {(1,2),(7,3)}:return 'fair'
    if (row,col) in {(2,11),(3,5),(5,10),(8,12)}:return 'arena'
    if (row,col) in {(0,3),(0,11),(2,4),(3,12),(4,1),(5,5),(6,9),(7,8),(8,1),(8,8),(1,8),(6,3)}:return 'garden'
    if (row,col) in {(2,7),(3,2),(4,7),(4,12),(5,2),(5,7),(7,12),(0,7)}:return 'crown'
    if (row,col) in {(3,4),(4,3),(4,8),(5,12),(4,13)}:return 'spire'
    if row in (0,8):
      return r.choice(['garden','museum','market','station','brick'])
    if row in (1,7):
      return r.choice(['market','brick','terrace','museum','garden','copper'])
    if row in (2,6):
      return r.choice(['station','market','civic','garden','glass','brick'])
    if row==4:return r.choice(['needle','glass','twin','copper'])
    return r.choice(STYLES[:5])
def intervals(style,level):
    shapes={
      'glass': [[(14,98)],[(17,95)],[(23,89)],[(31,81)],[(40,72)]],
      'copper':[[(14,98)],[(14,92)],[(20,84)],[(28,76)],[(38,66)]],
      'terrace':[[(14,98)],[(17,98)],[(24,94)],[(34,88)],[(48,82)]],
      'twin':[[(14,98)],[(17,95)],[(18,52),(60,94)],[(22,48),(64,90)],[(26,43),(69,86)]],
      'civic':[[(14,98)],[(20,92)],[(27,85)],[(35,77)],[(43,69)]],
      'brick':[[(14,98)],[(14,98)],[(19,93)],[(26,86)],[(34,78)]],
      'needle':[[(14,98)],[(20,92)],[(29,83)],[(39,73)],[(49,63)]],
      'crown':[[(14,98)],[(18,94)],[(25,87)],[(35,77)],[(47,65)]],
      'garden':[[(14,24),(31,43),(50,64),(72,84),(91,99)],
                [(17,21),(34,40),(53,61),(75,81),(93,97)],
                [(18,20),(36,38),(55,59),(77,79)]],
      'spire':[[(14,98)],[(20,92)],[(30,82)],[(45,67)],[(53,59)]],
      'station':[[(14,98)],[(16,96)],[(18,36),(76,94)],[(22,32),(80,90)],[(25,29),(83,87)]],
      'museum':[[(14,98)],[(16,96)],[(25,87)],[(34,78)],[(42,70)]],
      'market':[[(14,98)],[(15,97)],[(18,46),(51,78),(83,96)],[(23,40),(55,73)],[(28,35),(60,68)]],
      'arena':[], 'fair':[],
    }
    a=shapes[style]
    return a[min(level,len(a)-1)] if a else []
def outline(rects):
    # Union of connected axis-aligned rectangles, with exact integer coordinates.
    xs=sorted({x for a,b,c,d in rects for x in (a,c)})
    ys=sorted({y for a,b,c,d in rects for y in (b,d)})
    edges=set()
    def edge(a,b):
        if (b,a) in edges:edges.remove((b,a))
        else:edges.add((a,b))
    for i in range(len(xs)-1):
      for j in range(len(ys)-1):
        a,c=xs[i:i+2];b,d=ys[j:j+2];x=(a+c)/2;y=(b+d)/2
        if not any(l<=x<=r and u<=y<=v for l,u,r,v in rects):continue
        for p,q in [((a,b),(c,b)),((c,b),(c,d)),((c,d),(a,d)),((a,d),(a,b))]:edge(p,q)
    nxt=dict(edges)
    assert len(nxt)==len(edges)
    p=min(nxt);out=[p];p=nxt[p]
    while p!=out[0]:
        out.append(p);p=nxt[p]
        assert len(out)<=len(edges)
    assert len(out)==len(edges), 'Unexpected hole or disconnected outline'
    return [p for i,p in enumerate(out) if (p[0]-out[i-1][0])*(out[(i+1)%len(out)][1]-p[1]) != (p[1]-out[i-1][1])*(out[(i+1)%len(out)][0]-p[0])]
def subtract(a,b):
    out=[]
    for l,r in a:
        cur=l
        for u,v in sorted(b):
            if v<=cur or u>=r:continue
            if u>cur:out.append((cur,min(u,r)))
            cur=max(cur,v)
        if cur<r:out.append((cur,r))
    return out
def floor_counts(style,side,row,col):
    r=random.Random(1000+side*367+row*79+col*11)
    if style=='garden':return [2,1,0,0,0]
    if style in ('arena','fair'):return [0]*5
    if style=='station':return [2,1,1,1,0]
    if style=='museum':return [2,1,1,1,0]
    if style=='market':return [2,2,1,1,0]
    if style=='spire':return [5,5,5,5,4]
    if style=='crown':return [6,5,5,4,4] if row==4 else [5,4,4,3,3]
    n=r.randint(14,21) + (2 if row in (3,4,5) else -1 if row==8 else 0)
    weights=[.34,.27,.20,.12,.07]
    counts=[max(1,int(n*w)) for w in weights]
    for i in range(n-sum(counts)):counts[i%5]+=1
    return counts
def plot(side,row,col):
    style=style_for(side,row,col)
    rr=random.Random(9000+side*1009+row*101+col*17)
    x=col*PITCH
    blo=27+row*ROW+rr.randint(0,3)
    bhi=blo+rr.choice([22,24,26])
    counts=floor_counts(style,side,row,col)
    ident=('F' if side==0 else 'R')+f'{row+1:02d}-{col+1:02d}'
    rects=[(8,0,104,6)]
    tiers=[];z=6
    for i,n in enumerate(counts):
        if not n:continue
        spans=intervals(style,i)
        end=z+FLOOR*n
        for a,b in spans:rects.append((a,z,b,end))
        tiers.append(dict(z=z,top=end,n=n,spans=spans))
        z=end
    if style=='arena':
        # Open field at h=6, with two cut grandstand silhouettes at its edges.
        rects.extend([(19,6,93,14),(28,14,84,22)])
    poly=outline(rects)
    return dict(id=ident,side=side,row=row,col=col,x=x,lo=blo,hi=bhi,style=style,tiers=tiers,poly=poly,top=max(h for _,h in poly))
def make():
    return [plot(s,r,c) for s in range(2) for r in range(9) for c in range(15)]
def bays(p):
    if p['style'] in ('garden','fair'):return
    if p['style']=='arena':
      for z,l,r in [(6.5,19,93),(14.5,28,84)]:
       n=round((r-l)/8.5);pitch=(r-l)/n
       for j in range(n):
        for face in (0,1):
         yield dict(x=round(l+j*pitch+.4,4),w=round(pitch-.8,4),h=z,face=face,style='arena',inward=True)
      return
    for t in p['tiers']:
      for z in range(t['z'],t['top'],FLOOR):
       for l,r in t['spans']:
        n=max(1,round((r-l)/8.5))
        pitch=(r-l)/n
        for j in range(n):
         a=l+j*pitch+.40;w=pitch-.80
         for face in (0,1):
          bs={'needle':'glass','twin':'glass','crown':'glass','spire':'glass',
              'station':'civic','museum':'civic','market':'brick'}
          yield dict(x=round(a,4),w=round(w,4),h=z,face=face,style=bs.get(p['style'],p['style']))
def roofs(p):
    prev=[(8,104)]
    if p['style']=='fair':
      yield (6,8,104,'fair')
      return
    if p['style']=='arena':
        yield (6,8,104,'field')
        return
    for i,t in enumerate(p['tiers']):
        h=t['z'];current=t['spans']
        for l,r in subtract(prev,current):
            if r-l>.2:yield (h,l,r,'garden' if p['style']=='garden' else 'terrace')
        prev=current
    for l,r in prev:yield (p['top'],l,r,'garden' if p['style']=='garden' else 'crown')
def caps(p):
    # Exposed vertical edges of the silhouette, including the plinth.
    poly=p['poly']
    for (x,z),(xx,zz) in zip(poly,poly[1:]+poly[:1]):
        if x!=xx or z==zz:continue
        a,b=sorted((z,zz))
        if p['style']=='arena' and a>=6:continue
        yield (x,a,b)
def links(ps):
    by={(p['side'],p['row'],p['col']):p for p in ps}
    for s in range(2):
     for c in range(15):
      prev=10
      for r in range(9):
       p=by[s,r,c]
       for b in (p['lo'],p['hi']):
        yield (s,c,prev,b)
        prev=b
      yield (s,c,2,10)
def motion(theta):
    s=math.sin(math.radians(theta/2));c=math.cos(math.radians(theta/2))
    ny=-2/28*s;nz=math.sqrt(1-ny*ny)
    return s*ny+c*nz,s*nz-c*ny
def point(side,x,b,h,theta):
    k,m=motion(theta)
    y=b+h*k;z=h*m
    if side:
      a=math.radians(theta)
      y,z=y*math.cos(a)+z*math.sin(a),y*math.sin(a)-z*math.cos(a)
    return (x,y,z)

RAILROWS=(2,6)
BRIDGECOLS=(2,5,7,10,13)
def railrects():
    pillars=[(0,7),(14,21),(28,35),(42,49),(56,63),(70,77),(84,91),(98,105),(110,112)]
    cars=[(18,60),(66,99)]
    return pillars,cars
def assemblies(ps):
    out=[]
    for p in ps:
        out.append(dict(id=p['id'],side=p['side'],x=p['x'],lo=p['lo'],hi=p['hi'],
                        kind='plot',style=p['style'],poly=p['poly'],plot=p))
    for side in range(2):
      for col in range(15):
        x=col*PITCH
        out.append(dict(id=f'P{side+1}-{col+1:02d}',side=side,x=x,lo=2,hi=10,
                        kind='pier',style='pier',poly=[(8,0),(28,0),(28,28),(8,28)]))
      for row in RAILROWS:
       for col in range(15):
        pillars,cars=railrects()
        rects=[(l,0,r,5) for l,r in pillars]+[(0,5,112,10)]+[(l,10,r,18) for l,r in cars]
        lo=60*row+68
        out.append(dict(id=f'T{side+1}-{row+1}-{col+1:02d}',side=side,x=col*PITCH,
                        lo=lo,hi=lo+8,kind='rail',style='rail',col=col,
                        poly=outline(rects)))
    return out
def feet(a):
    if a['kind']=='plot':return [(10,14),(98,102)]
    if a['kind']=='pier':return [(9,13),(23,27)]
    return [(l+1,l+5) for l,r in railrects()[0] if r-l>=6]
def roof_specs(a):
    if a['kind']=='plot':
      for h,l,r,kind in roofs(a['plot']):yield (h,l,r,kind,'down')
    elif a['kind']=='pier':yield (28,8,28,'pier','down')
    else:
      pillars,cars=railrects()
      for l,r in subtract([(0,112)],cars):yield (10,l,r,'rail','down')
      for l,r in cars:yield (18,l,r,'train','down')
      for l,r in subtract([(0,112)],pillars):yield (5,l,r,'under','up')
def cap_specs(a):
    p=a['poly']
    for (x,z),(xx,zz) in zip(p,p[1:]+p[:1]):
      if x!=xx or z==zz:continue
      lo,hi=sorted((z,zz))
      if a['kind']=='plot' and a['style']=='arena' and lo>=6:continue
      if a['kind']=='rail' and ((x==0 and a['col']>0) or (x==112 and a['col']<14)):continue
      yield (x,lo,hi)
def street_links(ps):
    by={(p['side'],p['row'],p['col']):p for p in ps}
    for s in range(2):
     for c in range(15):
      occupied=[(2,10)]
      for r in range(9):
       p=by[s,r,c];occupied.append((p['lo'],p['hi']))
       if r in RAILROWS:occupied.append((60*r+68,60*r+76))
      occupied.sort()
      for (_,lo),(hi,_) in zip(occupied,occupied[1:]):
       assert hi>lo
       yield (s,c,lo,hi)
def drives():
    for s in range(2):
     for c in range(15):yield (s,c*PITCH+16,6)
def bridges(ps):
    by={(p['side'],p['row'],p['col']):p for p in ps}
    k,m=motion(180)
    for c in BRIDGECOLS:
      f=by[0,0,c];r=by[1,0,c]
      yield dict(id=f'B{c+1:02d}',x=c*PITCH+42,w=14,
                 front=f['lo']+6*k,rear=r['lo']+6*k,z=6*m)
def point(side,x,b,h,theta):
    k,m=motion(theta)
    y=b+h*k;z=h*m
    if side:
      a=math.radians(theta)
      y,z=y*math.cos(a)+z*math.sin(a),y*math.sin(a)-z*math.cos(a)
    return (x,y,z)
if __name__=='__main__':
    ps=make();aa=assemblies(ps)
    n=sum(sum(1 for _ in bays(p)) for p in ps)
    print('plots',len(ps),'styles',{k:sum(p['style']==k for p in ps) for k in STYLES+['crown','garden','arena']},'bays',n,'pieces',3*n)
    print('assemblies',len(aa),'roofs',sum(sum(1 for _ in roof_specs(a)) for a in aa),
          'caps',sum(sum(1 for _ in cap_specs(a)) for a in aa),'links',sum(1 for _ in street_links(ps)),
          'reach',max(a['hi']+max(h for x,h in a['poly']) for a in aa))
    (ROOT/'scene.json').write_text(json.dumps(ps,separators=(',',':')))
