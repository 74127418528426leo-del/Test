"""Shot-specific screening of untouched native frames. No evidence of perfect anatomy."""
from math import isfinite
from statistics import median

# Landmark centres are fixed before search in original cropped pixel coordinates.
# Order: two independent face patches, then the gesture anchors.
CENTRES={
    'Compass': ((253,265),(464,190),(367,367),(492,333)),
    'Boat': ((206,249),(60,379),(104,421),(174,482)),
    'Embrace': ((235,202),(348,110),(440,567),(581,529))
}
VERSION=1


def sample(scene,frames):
    import cv2 as cv
    import numpy as np
    import measure
    if len(frames)!=33 or any(f.shape[:2][::-1]!=measure.SHOTS[scene][2] for f in frames):
        raise ValueError('unexpected native frames')
    cv.setRNGSeed(71)
    cv.setNumThreads(1)
    start=np.array(CENTRES[scene],dtype=float)
    points=start.copy()
    trace=[]
    radius=26 if scene=='Boat' else 41
    for i,frame in enumerate(frames):
        gray=cv.cvtColor(frame,cv.COLOR_BGR2GRAY)
        if i:
            points,_=measure.follow(prev,gray,points,radius)
        prev=gray
        x,y,p,q=points
        distance=lambda a,b:float(np.linalg.norm(a-b)) if a is not None and b is not None else -1.
        row=[distance(x,y),distance(p,start[2]),distance(q,start[3])]
        # Color/area tests over known fixtures. Separate overlaid gold from skin,
        # and the moving object from the ordinary small brass objects on the table.
        if scene=='Compass':
            hsv=cv.cvtColor(frame,cv.COLOR_BGR2HSV)
            gold=cv.inRange(hsv,(14,96,68),(36,255,255)).astype(np.float32)/255
            cover=-1. if y is None else cv.getRectSubPix(gold,(62,58),(float(y[0]),float(y[1]+18))).mean()
            density=cv.blur(gold,(112,112))[237:557,300:576].max()
            row.extend((cover,density))
        if scene=='Embrace':
            # Hand resting on a fixed balcony rail. Test whether the original
            # sleeve/hand patch is still at home after the hug.
            if not i:
                templates=[gray[v-24:v+24,u-37:u+37] for u,v in CENTRES[scene][2:]]
            for (u,v),patch in zip(CENTRES[scene][2:],templates):
                local=gray[v-42:v+42,u-54:u+54]
                row.append(max(0.,cv.matchTemplate(local,patch,cv.TM_CCOEFF_NORMED).max()))
        if scene=='Boat':
            # Background water above and right of the bow may contain stone,
            # but a large new dry structure replaces the entire blue field.
            hsv=cv.cvtColor(frame,cv.COLOR_BGR2HSV)
            water=cv.inRange(hsv[110:247,290:440],(76,45,40),(125,255,255)).mean()/255.
            # Look for a warm wooden extension in a fan past the second grip.
            # Both moving grip patches must be observed. Missing evidence stays missing.
            shaft=-1.
            if p is not None and q is not None and 38<distance(p,q)<154:
                u=np.arctan2(*(q-p)[::-1])+np.linspace(-.84,.84,37)
                xy=q+np.stack((np.cos(u),np.sin(u)),axis=1)[:,None,:]*np.arange(18,110,2)[None,:,None]
                wood=cv.inRange(hsv,(3,75,32),(26,255,235))
                support=cv.dilate(wood,cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5)))
                shaft=cv.remap(support,xy.astype(np.float32),None,cv.INTER_NEAREST).mean(1).max()/255.
            # New wood running across the clear water ahead of the rower.
            # A stern grip can appear intact while a second paddle materializes.
            front=cv.inRange(hsv[155:395,375:447],(3,74,32),(29,255,255))
            segments=cv.HoughLinesP(front,1,np.pi/180,23,minLineLength=37,maxLineGap=5)
            intrusion=float(segments is not None)
            row.extend((water,shaft,intrusion))
        trace.append([round(float(t),4) for t in row])
    return dict(version=VERSION,scene=scene,trace=trace)


def summarize(scene,evidence):
    trace=evidence['trace']
    if (scene!=evidence['scene'] or evidence['version']!=VERSION or len(trace)!=33 or
            any(len(row)!=(6 if scene=='Boat' else 5) or
                not all(type(v) in (float,int) and isfinite(v) and (v==-1 or 0<=v<=960) for v in row)
                or any(v>1 for v in row[3:]) for row in trace)):
        raise ValueError('invalid geometry trace')
    def run(values):
        best=streak=0
        for hit in values:
            streak=streak+1 if hit else 0
            best=max(best,streak)
        return best
    a,b,c,*d=zip(*trace)
    m=dict(heads=sum(t>=0 for t in a),first=a[0],last=median(a[-6:]),
           move1=sorted(b)[-3],move2=sorted(c)[-3],both=sum(p>=0 and q>=0 for p,q in zip(b,c)))
    if scene=='Compass':
        m.update(cover=run(v>.11 for v in d[0]),gold=run(v>.43 for v in d[1]),
                 most=max(d[0]),dense=max(d[1]))
    elif scene=='Embrace':
        m.update(home1=median(d[0][-8:]),home2=median(d[1][-8:]),merged=run(0<=v<37 for v in a))
    elif scene=='Boat':
        m.update(front=run(v==1. for v in d[2]),dry=run(v<.57 for v in d[0]),shaft=sum(v>.67 for v in d[1]),
                 water=min(d[0]),lost=run(v<.52 for v in d[1]))
    return m


def warnings(scene,m):
    reasons=[]
    if m['heads']<27:
        reasons.append('two face tracks unconfirmed')
    if scene=='Compass':
        if m['cover']>=4:
            reasons.append('gold across face')
        if m['gold']>=4:
            reasons.append('oversized gold region')
        if m['move1']<20 or m['both']<12:
            reasons.append('compass gesture unconfirmed')
    if scene=='Boat':
        if m['dry']>=5:
            reasons.append('open water obstructed')
        if m['front']>=4:
            reasons.append('possible paddle near bow')
        if m['shaft']<15 or m['lost']>=13 or m['move2']<16:
            reasons.append('rear paddle unconfirmed')
    if scene=='Embrace':
        if m['merged']>=5:
            reasons.append('overlapping head tracks')
        if m['last']>.86*m['first'] or min(m['home1'],m['home2'])>.75:
            reasons.append('approach unconfirmed')
    return reasons
