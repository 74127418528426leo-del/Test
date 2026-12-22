"""A square-rigged ship with four articulated sections and an optional in-plane thread plan."""
from workshop import *
masts=[(91,150),(142,157),(193,147)]
sail='#f6edda'; bone='#e4d5bc'; rope='#33292a'; copper='#834728'; navy='#162233'
def hullform():
    return bezier([(41,34),(51,30,81,26,110,26),(173,26),(194,26,221,29,238,31),(233,16),(221,11),
        (217,0),(64,0),(47,2,51,21,41,34)])
def body(k):
    r=random.Random(84)
    grad(33,0,208,40,'#4d281c','#ad6740')
    for i in range(135):
        x=r.uniform(43,222);y=r.uniform(0,22)
        line(x,y,x+r.uniform(5,27),y+r.uniform(-.5,.3),r.choice(['#6e3620','#a96238','#784328']),r.uniform(.1,.45))
    shape([(41,28),(240,26),(241,14),(192,4,106,2,45,16)],navy)
    shape([(41,22),(114,12,196,13,239,23),(239,21),(170,12,110,12,41,20)],'#405268')
    shape([(41,32),(239,31),(239,21),(193,13,86,14,41,24)],'#e0ddd3')
    for y,w,c in [(20,.83,'#faf9f1'),(19,.34,'#969495'),(23.5,1.64,'#f5f0dd'),(25.5,.65,'#a5a6a2'),(26.3,.65,'#fffdf6')]:
        path([(40,y+7),(88,y-2,193,y-4,240,y+5)],c,w)
    for j in range(24):
        x=46+j*8
        z=26.6+5*((x-144)/97)**2
        rec(x,z-4.6,6.2,2.5,'#594030' if k!='N' else '#343640')
        line(x,z-4.7,x+6.2,z-4.7,'#fff9eb',.36)
    for x in [59,78,105,132,161,186,210,222]:
        line(x,3,x+2,20,'#4d3c32',.3)
    for x in [62,216]:
        for j in range(3):dot(x+j*3.5,17.7,1,'#c49455');dot(x+j*3.5,17.7,.65,navy)
    path([(62,26),(62,15)],'#ac8b56',1)
    path([(57,20),(57,12,67,12,67,20)],'#988064',.65)
def house(x,y,w,h):
    rec(x,y,w,h,'#6a321d','#431b13',.3)
    grad(x+.4,y+.3,w-.8,h-1,'#542311','#ab5933',18)
    rec(x-.5,y+h-1.4,w+1,1.4,'#3b241b')
    for z in range(1,int(w-1),4):
        rec(x+z,y+h*.39,2.35,h*.37,'#2b2321','#c58546',.2)
    line(x,y+.9,x+w,y+.9,'#d28b4e',.38)
def lifebelt(x,y):
    dot(x,y,2.65,'#b52916','#772518',.2);dot(x,y,1.4,'#4c2518')
    for i in range(4):
        a=i*pi/2+.42
        line(x+1.6*cos(a),y+1.6*sin(a),x+2.4*cos(a),y+2.4*sin(a),'#fff9ea',1.03)
def canvas_sail(poly_,index,band=False):
    clip(poly_)
    xx,yy=zip(*poly_);x=min(xx);u=max(xx);y=min(yy);z=max(yy)
    grad(x,y,u-x+.3,z-y+.3,'#dfccb1','#fffbf2',35)
    for i in range(1,6):
        a=x+(u-x)*i/6
        path([(a,y),(a-2,(z+y)*.5,a-1,z-4,a,z)],'#e8d9c7',.2)
    end()
    shape(poly_,None,'#c2ac8f',.31)
    if band:
        path([poly_[0],poly_[1]],'#7e6952',.6)
def mast(x,h):
    rec(x-2.5,25,5,h-25,rope)
    for j,c in enumerate(['#5a301b','#824122','#9f5125','#ba6e37','#c5864b','#a75a29','#894020','#713316']):
        rec(x-1.89+j*.47,26,.51,h-26,c)
    for y in [34,47,63,h-75,h-52,h-27,h-10]:
        rec(x-2.5,y,5,1.2,'#49332a');rec(x-2.5,y+.88,5,.36,'#efbf73')
    for y in [h-56,h-36]:
        rec(x-4,y-1,8,2,'#694128');line(x-4,y+.6,x+4,y+.6,'#cdaa76',.58)
def flags():
    shape([(142,155),(165,149),(159,146),(164,140),(142,146)],'#f7ecdf','#b49a81',.25)
    shape([(142,155),(154,152),(149,148),(154,143),(142,146)],'#e8322d')
    shape([(142,155),(149,153),(145.2,150),(149,144.2),(142,146)],'#1c3469')
    for i in range(13):rec(229,69+i*.69,18,.71,'#ba3430' if not i%2 else '#fbf2e4')
    rec(229,73.08,8.2,4.94,'#192c56')
    for i in range(5):
        for j in range(5):dot(229.7+1.54*j+.35*(i%2),73.7+i*.89,.23,'#fff7df')
def contours(parts,minimum=24):
    shapes=merge(parts).buffer(.38).buffer(-.38).polys(.08)
    assert len(shapes)==1,[(area(p[0]),min(p[0])) for p in shapes]
    return [[(x,max(y,0) if y>.1 else 0) for x,y in r] for r in shapes[0] if area(r)>minimum]
def far():
    shapes=[hullform()]
    cabs=[(59,23,25,14),(102,22,23,12),(155,21,34,16),(202,23,23,13)]
    for x,y,w,h in cabs:shapes.append(rectangle(x,y,w,h))
    def paintfar():
        body('R')
        for e in cabs:house(*e)
        for x in [71,113,175,210]:lifebelt(x,29)
    panel('R','Far hull',3,[(68,109),(173,213)],contours(shapes),paintfar,copper)
def tall(meta):
    parts=[hullform(),bar(51,23.32,4,53,3.3)]
    aft=[(193,76),(230,87),(240,37),(192,40)]
    flag=[(142,155),(165,149),(159,146),(164,140),(142,146)]
    parts.extend([aft,flag,rectangle(229,69,18,9)])
    sails=[]
    for x,h in masts:
        parts.append(rectangle(x-2.1,23,4.2,h-23))
        for j in range(4):
            z=h-12-j*20.5;w=12+j*1.7
            # Curved, partly furled sails held close to the masts.
            p=bezier([(x,z),(x-w*.7,z-4,x-w*1.3,z-14,x-w*.76,z-18),(x-w*.45,z-21,x-3.8,z-20,x,z-20),
                      (x,z-16),(x-10,z-15,x-8,z-8,x,z-5)])
            sails.append(p);parts.append(p)
        parts.append(bar(x-1.5,33,x-6,91,2.75))
    for x,y,X,Y in [(91,141,142,149),(142,149,193,135),(193,135,230,85),(91,141,6,52)]:
        meta['threads'].append(['M',x,y,X,Y,.68])
    for i,(x,h) in enumerate(masts):
        for j in range(4):
            meta['threads'].append(['M',x,h-22-j*8.2,min(225,x+42-j*7.7),23.1,.84])
        for j in range(2):
            meta['threads'].append(['M',x,h-30-j*19,(18+j*13 if i==0 else x-44+j*7),(44-j*8 if i==0 else 23.1),.69])
    parts+=[bar(230,87,233,25,2.4)]
    def main():
        rec(0,0,254,162,'#ede2cd')
        body('M')
        line(4,53,51,23.32,'#7e4b2b',3.2)
        line(4.2,53.5,42,30,'#ddbd8d',.63)
        for q in sails:canvas_sail(q,1)
        canvas_sail(aft,1,True)
        line(193,76,230,87,rope,1.48)
        line(194,40,240,37,'#b09b86',.88)
        line(230,87,233,25,rope,.59)
        flags()
        for x,h in masts:mast(x,h)
        for x in [76,106,164,214]:house(x,19,14,9)
    panel('M','Masts and pennant',19,[(66,111),(167,213)],contours(parts,26),main,'#67331b')
def sails():
    parts=[hullform(),bar(49,30,8,51,3.7)]
    canvas=[]
    for i,(x,z,a,y,X,Y) in enumerate([(8,52,66,115,49,47),(24,44,72,94,57,39),(39,36,83,76,72,34)]):
        q=bezier([(x,z),(a,y),(a-8,y-14,X-2,Y+18,X,Y),(x,z)])
        parts.append(q);canvas.append(q)
    for x,h in masts[1:]:
        parts.append(rectangle(x-2.7,24,4.2,105))
        for j in range(2):
            y=h-31-j*41
            q=bezier([(x-37,y-39),(x,y),(x-9,y-20,x-9,y-25,x-3,y-43),(x-14,y-39,x-23,y-37,x-37,y-39)])
            parts.extend([q,bar(x-5,y-41,x,y-35,3)]);canvas.append(q)
    parts.append(bar(193,84,138,22,2.2))
    cabs=[(84,23,14,10),(110,22,18,16),(152,22,19,12),(205,24,16,13)]
    for a,b,w,h in cabs:parts.append(rectangle(a,b,w,h))
    def weather():
        rec(0,0,254,151,'#392820')
        for x,h in masts[1:]:
            line(x-1,27,x-1,129,'#74482b',3.5)
            line(x,27,x,129,'#dbc190',1)
        body('S')
        for j,q in enumerate(canvas):canvas_sail(q,j,True)
        line(48,30,8,51,'#ece0d6',3)
        for j in [14,23,39]:line(j,52-(j-8)*.51,j-2,48-(j-8)*.51,'#373338',.55)
        for e in cabs:house(*e)
        for x in [120,162]:lifebelt(x,28)
    panel('S','Jibs and staysails',33,[(66,103),(168,215)],contours(parts),weather,'#663b27')
def near():
    parts=[hullform()]
    shrouds=[]
    for x,h in masts:
        x+=12
        q=[(x-8,16),(x-3,82),(x,82),(x+9,16)]
        shrouds.append(q);parts.append(q)
    def draw():
        body('N')
        for x,h in masts:
            x+=12
            shape([(x-8,16),(x-3,82),(x,82),(x+9,16)],'#2f2927')
            for i in range(14):
                y=26+i*3.65;w=(82-y)/10+1.5
                x0=x-1.55*(y-16)/66
                for j in [-1,0,1]:
                    rec(x0+w*j*.59-w*.2,y,w*.39,2.23,'#c2af91' if j%2 else '#9a948a')
            for j in range(5):
                a=x-6+j*3.35;line(a,16.5,a+.5,22,'#cab7a2',.88)
                for b in (16.8,22.5):
                    oval(a,b,1.18,1.51,'#edd6b6','#49301e',.29)
                    dot(a,b,.38,'#733a24')
            for y in [30,46,65]:line(x-7,y,x+7,y,'#3b281e',.38)
    panel('N','Near hull',47,[(66,108),(164,213)],contours(parts),draw,'#79c9e0')
def yarnpage(meta):
    page(8,'Optional thread guide   /   Back of M at actual size')
    begin(12.7+254,32,-1,1)
    p=meta['panels']['M'];paint(outlines(p['rings']),'#e3e8e7','#9faeaf',.23)
    for k,x,y,u,v,w in meta['threads']:
        line(x,y,u,v,rope,.32)
        for a,b in [(x,y),(u,v)]:dot(a,b,.76,HOT)
    end()
    bottom('Keep this page whole. Lay thread on the lines, mark the red endpoints, then transfer each strand to the matching blank back.')
def build():
    meta=begin_card('clipper','Fair Wind','#224566',3,18)
    far();tall(meta);sails();near()
    leg('R',78,97);leg('R',179,198)
    for j,(a,b) in enumerate(zip('RMS','MSN')):
        tie(a,b,65,99,16,'deck')
        tie(a,b,111,162,13,'deck')
        tie(a,b,174,217,16,'deck')
    sheets()
    rowparts(3,[('R',34,104)],'Cut around the deckhouses. Fold the two feet. The two K supports attach behind this part when the book closes.')
    rowparts(4,[('M',17,31)],'Keep all three masts attached. Cut white gaps and follow the cream scallops. Use the full-size thread guide on sheet 8 if desired.')
    rowparts(5,[('S',22,42)],'Keep all three bow sails joined. Turn the paper as you cut the triangles. Leave the deckhouses attached.')
    rowparts(6,[('N',36,65)],'Cut around the three tapered ladders. The openings between rungs are printed. Keep the small blocks along their lower ends.')
    joinpage(7)
    yarnpage(meta)
    finish()
if __name__=='__main__':build()
