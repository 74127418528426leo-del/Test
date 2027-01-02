"""Check the assembly addresses before any rendering. This is a connectivity
test. It cannot establish unique mobility, stiffness or passive operation."""
from collections import defaultdict
import math


def graph(data):
    ribs, caps, garden = data['parts'],data['roofs'],data['banks']['parts']
    items = {r['id']:r for r in ribs+caps+garden}
    if len(items)!=len(ribs)+len(caps)+len(garden):
        raise ValueError("Duplicate part ID")
    edges = defaultdict(set)
    def need(ok,label,*msg):
        if not ok: raise ValueError(f"{label}: {' '.join(map(str,msg))}")
    def join(a,b):
        need(a in items and b in items and a!=b,a,"bad joint",b)
        edges[a].add(b)
        edges[b].add(a)
    def crease_count(r,n):
        need(len(r['tabs'])==len(r['scores'])==n,r['id'],"unpaired tabs")
    anchors={'R00','L00'}
    for r in ribs:
        tag=r['id']
        if tag in anchors:
            crease_count(r,4)
            need(not r['joins'],tag,'spurious joint')
            continue
        crease_count(r,len(r['joins']))
        targets=set()
        for (dest,tick,lo,hi,_),(points,kind) in zip(r['joins'],r['scores']):
            join(tag,dest)
            targets.add(dest)
            need(r['row']==tick and hi>lo,tag,'wrong tick or tab interval',tick)
            if r['kind']=='B':
                station=round(points[0][0]/(8*math.sqrt(2)))
                need(dest==f'R{station:02d}',tag,'wrong receiver',dest)
                length=max(x for x,y in items[dest]['body'][0])
                expected='V' if station==r['i'] and (tick+0.1)*8*math.sqrt(2)<length else 'M'
                need(kind==expected,tag,'wrong tab direction at',dest,'expected',expected)
            else:
                need(dest=='L00' and kind=='V',tag,'rib must join left anchor')
        i=r['i']
        expected={f'R{i:02d}',f'R{i+1:02d}'} if r['kind']=='B'else {'L00'}
        need(targets==expected,tag,"unpaired link ends")
    join('L00','R00')
    for r in garden:
        tag=r['id']
        if r['kind']=='bed':
            crease_count(r,3)
            anchors.add(tag)
        else:
            crease_count(r,2)
            for ch in [r['ch']-1,r['ch']]:
                dest=tag[0]+chr(64+ch) if ch else ('L00' if r['side']==-1 else 'R00')
                join(tag,dest)
            need(r['scores'][0][0][0][1]==18 and r['scores'][1][0][0][1]==0,
                 tag,'incorrect rail spacing')
        expected='M' if (r['side']==-1)==(r['kind']=='bed') else 'V'
        need(all(k==expected for _,k in r['scores']),tag,'wrong bank fold',expected)
    for r in caps:
        tag=r['id']
        a,b,n=r['a'],r['b'],r['n']
        # Each half contacts one continuous rib and n transverse intervals.
        i=a+n*r['far']
        j=b+n*r['far']
        join(tag,f'R{j:02d}')
        for m in range(b,b+n):
            join(tag,f'B{m:02d}-{i:02d}' if i else 'L00')
    seen=set()
    pending=['L00']
    while pending:
        part=pending.pop()
        if part in seen:continue
        seen.add(part)
        pending.extend(edges[part]-seen)
    need(set(items)==seen,'book','unreachable',sorted(set(items)-seen))
    return {"cover_input_count":1,"page_mounts":sorted(anchors),
            "neighbors":{tag:sorted(v)for tag,v in sorted(edges.items())}}
