"""Four graduated heart boughs, a silhouetted turn, folded leaves and raised lettering."""
from workshop import *
CENTER=97
reds=['#860d25','#b62134','#c60b35','#ed1d42','#ff3d52','#fd5169','#fb7882','#ff8998','#ffafae','#f9bcb9']
def dancers():
    # Coordinates reconstructed from the outline of the raised hands, the flaring skirt and the man's crossed feet.
    right=[(194,0),(194,2),(195,4),(195.7,15),(195.5,36),(194,47),(193,52),(191,48),(190.5,43),(191,37),
           (192,35),(191,32),(189,33),(188.5,36),(188,43),(186.7,45),(188,54),(189,58),(191,60),
           (195,61),(197,61),(197,63),(196,65),(194.6,69),(195.4,71.3),(197.6,72.4),(200,72),(203.6,70),(205,68),
           (204.2,66.6),(204.8,65.5),(205.5,64.6),(204.6,64.2),(204.3,62.4),(202,62),(202.1,60.4),
           (205.4,60.6),(210.6,62.8),(212,63.8),(215.5,64.2),(219,66.4),(221.5,68.1),(223,68),
           (225.1,66.8),(225,65.8),(226.8,60.6),(228.5,56.4),(230.5,55),(234,50.4),(238,48),(241.8,46.8),
           (244.5,44.4),(241,45),(243,42.4),(237.3,44.1),(237.6,42.1),(234,43.6),
           (233,41),(232,43),(230,40.7),(228.5,36.8),(228.5,34.2),(232.4,29),(237,22),(242.6,17.5),
           (238,17.6),(239,15),(235,15.2),(233,9),(235,6),(232,6),(230,8),(228,4),(228.5,1.5),(228,0),
           (220,0),(220,1.6),(223,3.5),(222,9),(220,15.5),(211,22),(214,28),(219,34),(220.1,37.4),
           (216,34.5),(211,32.6),(210,31),(208.2,31.5),(208,34),(210,35.8),(215,38),(218,41.1),(219,45),(221,46.6),
           (222.6,45),(224.4,47.8),(223.4,48.8),(221.7,49.4),(221.6,51.8),(220.8,52.4),(221.8,54.2),(222.1,55.5),
           (225.3,56.5),(223.1,65.1),(221.7,65.4),(216.7,61),(209.5,56.3),(206.4,53.4),(206.4,40),(207.6,32),
           (208.2,20.4),(207,11),(210.7,6.2),(209,5.8),(204.6,7.1),(203.4,9.6),(201,5.4),(201.4,2.4),(202,0)]
    # A single connected silhouette. Two open spaces in the legs can be left black for an easier cut.
    holes=[[(198,10),(199,21),(201.4,14.6)],[(224.2,14),(227.8,13.2),(225.5,5.6)]]
    panel('W','The dancers',6,[(194,202),(220,228)],[right]+holes,lambda:rec(185,0,64,78,'#211f29'),'#27232c')
def word():
    p=[rectangle(11,7,87,2.5),rectangle(15,8,3.6,12),rectangle(15,8,10,3.5),
       bezier([(26,14),(26,23,39,23,39,14),(39,5,26,5,26,14)]),
       [(39,20),(42.5,20),(46,11),(49.5,20),(53,20),(48,8),(44,8)],
       rectangle(57,8,3.2,12),rectangle(57,17.5,11,2.5),rectangle(57,12.7,9.5,2.7),rectangle(57,8,11,2.3)]
    for x in [14,25,39,52,66,73]:
        p.append(move(bezier(hp(0,0,5,4)),x,6,18 if x%2 else -26))
    return p
def fork(t):
    if t<=.57:
        u=t/.57
        return 1-(1-u)**1.48, .71*u+.105*u*(1-u)*(1-2*u)
    v=(t-.57)/.43
    return 1-v**1.62, .71+.30*math.sin(pi*v*.965)+.068*v
def crown(k,idx,b,rad,base,height):
    rng=random.Random(902+idx)
    x=CENTER
    pieces=[];colors=[]
    rooted=bezier([(x-18,0),(x-27,12,x-9,16,x-14,36),(x-31,51),(x,47),(x+31,51),(x+13,33),(x+9,14,x+28,13,x+18,0)])
    pieces.append(rooted)
    patches=[rectangle(85,11,24,15), rectangle(44,77,14,18),rectangle(136,77,14,18)]
    pieces+=patches
    # An irregular heart-shaped wreath. Vary the fork depth, widest point and spacing on every layer.
    def pos(s,t):
        m,n=fork(t)
        return x+s*rad*m,base+(height-base)*n
    for s in [-1,1]:
        nodes=[pos(s,i/42) for i in range(43)]
        for (a,y),(c,z) in zip(nodes,nodes[1:]):pieces.append(bar(a,y,c,z,16))
        for i in range(1,34):
            a,y=pos(s,i/34)
            for j in range(3):
                xx=a+rng.uniform(-12,12); yy=y+rng.uniform(-11,11)
                if yy<27: yy=27
                w=rng.uniform(6,12.2);ang=rng.uniform(-36,36)
                pieces.append(bar(a,y,xx,yy+2,3.2))
                pieces.append(move(bezier(hp(0,0,w,w*.82),6),xx,yy-1,ang))
                colors.append((xx,yy-1,w,w*.82,rng.choice(reds[(1 if idx>=2 else 0):]),ang))
        for j in range(70):
            a,y=pos(s,rng.uniform(.015,.985))
            w=rng.uniform(3.7,8.8)
            colors.append((a+rng.uniform(-10.5,10.5),y+rng.uniform(-10,8),w,w*.82,rng.choice(reds),rng.uniform(-41,41)))
    # Crown-to-crown links pass through solid branch forks.
    for s in [-1,1]:
        a,z=pos(s,.5)
        pieces.append(bar(x+46*s,85,a,z,10))
    if idx==0:
        pieces+=[move(v,-8,-3) for v in word()]
    # Round narrow valleys and remove pinholes. Preserve the large central window.
    merged=merge(pieces).buffer(.89).buffer(-.89)
    if idx==1:
        relief=bezier([(97,54),(92,55,77,69,81,80),(82,87,111,87,113,80),(117,69,103,55,97,54)])
        merged=merged.minus(poly(relief)).plus(poly(rectangle(95.8,69,2.4,46))).plus(poly(bezier(hp(x,61,21,17))))
    if idx>0:
        for cx in (82.9,111.1):
            slot=[(cx+1.85*cos(i*pi/12),7.2+4.6*sin(i*pi/12)) for i in range(24)]
            merged=merged.minus(poly(slot))
    if idx==0:
        merged=merged.minus(poly(move(bezier([(29.3,14),(29.3,19.2,35.6,19.2,35.6,14),(35.6,9,29.3,9,29.3,14)]),-8,-3)))
    polys=merged.polys(.22)
    if len(polys)!=1:raise ValueError((k,'loose parts',list(map(lambda q:area(q[0]),polys))))
    rings=[polys[0][0]]+[r for r in polys[0][1:] if area(r)>22]
    rings[0]=[(u,0 if v<.15 else v) for u,v in rings[0]]
    def draw():
        grad(0,0,196,160,'#501e20','#7d0d21')
        for j in range(14):
            a=rng.uniform(-19,19)
            path([(x+a,0),(x+a*.42,15,x+a*.51,26,x+1.6*a,43)],rng.choice(['#46171e','#963e36','#b95745','#76292e']),rng.uniform(.42,2.2))
        for i,s in enumerate([-1,1]):
            path([(x+s*15,0),(x+5*s,34,x+10*s,35,x+44*s,59)],'#491921',2.15)
            path([(x+s*11,0),(x+4*s,28,x+14*s,38,x+41*s,58)],'#a54a43',.59)
        if idx==0:
            rec(1,1,68,19,'#f0344e')
            for a in [14,26,53,68]:
                heart(a,6,5,4,'#ffb6ba',20,False)
        for a,y,w,h,c,ang in colors:
            if y<27:continue
            heart(a+.18,y-.47,w+.35,h,'#80172d',ang,False)
            heart(a,y,w,h,c,ang,False)
        if idx==1:
            rec(95.8,73,2.4,36,'#8e333a')
            heart(x,61,21,17,'#ec1e49',0)
    # Each call draws identical printing and texture detail.
    state=rng.getstate()
    def repeat():
        rng.setstate(state);draw()
    panel(k,['Love and roots','Hanging heart','Middle branches','Front branches'][idx],b,[(80,114)],rings,repeat,'#70282b')
def build():
    meta=begin_card('heart','First Waltz','#ae2645',6,35)
    for i,args in enumerate([('A',6,65,43,129),('B',22,62,39,123),('C',38,59,38,118),('D',54,54,34,102)]):
        k,b,r,base,h=args;crown(k,i,b,r,base,h)
    dancers();leg('A',89,105);leg('W',196,205)
    for j,(k,f) in enumerate(zip('ABC','BCD')):
        tie(k,f,89,105,17,'root')
        tie(k,f,46,56,85,'leaf');tie(k,f,138,148,85,'leaf')
    # Glue one half only. Anchors chosen on the outer face of the short crown.
    for s in [-1,1]:
        for i in range(1,15):
            t=i/15
            m,n=fork(t)
            a=97+s*54*m;z=34+68*n
            meta['petals'].append([round(a,2),round(z-3.4,2),(i*25%49-24)*s,(i+int(s))%5])
    sheets()
    rowparts(3,[('A',19,33),('W',204,65)],'Keep LOVE joined to the root. Snip the heart center and the O. Cut around both dancers as one, keeping the raised hands joined.')
    rowparts(4,[('B',54,36)],'Work around the two rounded lobes. Leave the central red heart joined at the top by its narrow stem.')
    rowparts(5,[('C',53,40)],'The third layer has a shorter crown. For simpler cutting, round off tiny notches in the outer edge.')
    rowparts(6,[('D',62,46)],'D faces the viewer. Do not attach the extra leaves until the undecorated tree has opened and closed smoothly.')
    joinpage(7,True)
    finish()
if __name__=='__main__':build()
