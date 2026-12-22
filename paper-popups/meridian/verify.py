"""Geometry, fabrication, print and adversarial checks. Run after art.py and printkit.py."""
from printkit import *
from collections import Counter
from copy import deepcopy
import numpy as np
def prior():
    old=[]
    for f in ('rosewater','riviera','alpenglow','field-studies/heart','field-studies/clipper','field-studies/summit'):
        z=json.loads((ROOT.parent/f/'model.json').read_text())
        a,b,c=z[2:5] if isinstance(z,list) else (z['panels'],z['links'],z['legs'])
        old.append([f,len(a),len(b),len(c)])
    assert [sum(t[i] for t in old) for i in range(1,4)]==[36,55,12]
    return old
def check(data):
    pp=data['panels'];ll=data['links'];kk=data['legs']
    d=data['d'];a=data['arm'];tt=data['tab'];f=data['foot']
    assert d>0 and a>d and f>0
    solids={k:material(p) for k,p in pp.items()}
    keys=list(pp)+[u['id'] for u in ll+kk]
    assert len(keys)==len(set(keys))
    pads=[];s0=set();adj=defaultdict(set);edge=[];braces=[]
    for k,p in pp.items():
        x,w,h,b=p['x'],p['w'],p['h'],p['b']
        assert p['id']==k and b==d+p['row']*14 and b+h<=DEPTH and x>=0 and x+w<=WIDTH and p['feet'],k
        assert all(-.005<=u<=w+.005 and 0<=v<=h+.005 for u,v in p['rings'][0]),k
        assert len(solids[k].buffer(-.53).polys())==1,k
        assert len(solids[k].polys(0)[0])==len(p['rings']),k
        for l,r in p['feet']:
            assert 0<=l<r<=w and onpart(p,solids[k],l+x,r-l,0,.5,0),(k,l,r)
            pads.append((x+l,x+r,b,b+f))
    for a1,a2 in combinations(pp.values(),2):
        if a1['b']==a2['b']:
            assert a1['x']+a1['w']<=a2['x'] or a2['x']+a2['w']<=a1['x']
    for l in kk:
        q=pp[l['q']];x,w=l['x'],l['w']
        assert q['b']==d and onpart(q,solids[l['q']],x,w,a,a+data['top'])
        s0.add(l['q']);braces.append((x,x+w))
    assert len(braces)==len(s0)*2
    for l,r in combinations(braces,2):assert min(l[1],r[1])<=max(l[0],r[0])
    for l in ll:
        u,v=l['src'],l['dst'];p=pp[u];q=pp[v];x,w,h=l['x'],l['w'],l['h']
        assert 0<l['l']==q['b']-p['b'] and w>0 and h-tt>f,l
        assert onpart(p,solids[u],x,w,h-tt,h) and onpart(q,solids[v],x,w,h,h+tt),l
        for t in pp.values():
            if p['b']<t['b']<q['b']:
                assert t['x']+t['w']<=x or x+w<=t['x'],l
        adj[u].add(v);adj[v].add(u)
        edge.append((x,x+w,p['b'],q['b']))
    for seq in (pads,edge):
        for (x1,X1,b1,B1),(x2,X2,b2,B2) in combinations(seq,2):
            assert max(x1,x2)>=min(X1,X2) or max(b1,b2)>=min(B1,B2)
    seen=set(s0);seen2={min(pp)}
    for _ in range(len(ROWS)):
        seen|={l['dst'] for l in ll if l['src'] in seen}
    for _ in range(len(pp)):
        nxt=seen2.union(*(adj[x] for x in seen2))
        if seen2==nxt:break
        seen2=nxt
    assert len(seen)==len(seen2)==len(pp)
    assert len(pp)>=360 and len(kk)+len(ll)>=670
    worst=0
    for theta in range(181):
        s,c=sin(pi*theta/360),cos(pi*theta/360)
        n=-d*s/a;z=math.sqrt(1-n*n)
        def at(b,h):return (b*s+h*n,b*c+h*z)
        for item in kk:
            target=at(pp[item['q']]['b'],a)
            worst=max(worst,abs(math.dist((-d*s,d*c),target)-a))
        for l in ll:
            t=at(pp[l['src']]['b'],l['h']);r=at(pp[l['dst']]['b'],l['h'])
            worst=max(worst,abs(math.dist(t,r)-l['l']))
        for p in pp.values():
            worst=max(worst,abs(math.dist(at(p['b'],0),at(p['b'],p['h']))-p['h']))
    assert worst<1e-8
    return dict(angles=181,worst_mm=worst,panel_feet=len(pads),reachable=len(seen),component_size=len(seen2),
        unique_pairs=len(set((l['src'],l['dst']) for l in ll)),spans=dict(Counter(l['l'] for l in ll)),
        connections=len(ll)+len(kk),strips=len(ll),supports=len(kk),uprights=len(pp),total=len(keys),
        holes=sum(len(p['rings'])-1 for p in pp.values()),max_reach_mm=max(p['b']+p['h'] for p in pp.values()))
def falsify():
    cuts={
      'wrong span':lambda d:d['links'][0].update(l=13),
      'glue in clock aperture':lambda d:next(z for z in d['links'] if z['src']=='C11').update(x=538,h=165),
      'missing driver pair':lambda d:d.update(legs=d['legs'][2:]),
      'wrong row':lambda d:d['panels']['B01'].update(b=21),
      'overhanging leaf':lambda d:d['panels']['S09'].update(h=116),
      'duplicate numbered part':lambda d:d['links'][1].update(id='001'),
      'two crossing bearers':lambda d:d['links'][1].update(**dict(d['links'][0],id='002')),
      'bad foot':lambda d:d['panels']['J12'].update(feet=[(12,48)]),
      'missing transfer to flagship':lambda d:d.update(links=[z for z in d['links'] if z['dst']!='S09'])}
    for label,bad in cuts.items():
        test=deepcopy(m);bad(test)
        try:check(test)
        except AssertionError:continue
        raise ValueError('undetected '+label)
    return list(cuts)
def atlascheck():
    ix=json.loads(Path('plates/map.json').read_text());px=4
    pixels={}
    for j in set(a[0] for a in ix['parts'].values()):
        pm=fitz.Pixmap(f'plates/p{j}.png')
        assert pm.n==4 and pm.width==ix['W']*px and pm.height==ix['H']*px
        pixels[j]=np.frombuffer(pm.samples,dtype=np.uint8).reshape(pm.height,pm.width,4)[::-1,:,3].copy()
    tally=[]
    def contact(key,x,y,w,h):
        pg,u,v,_,_=ix['parts'][key];X=u+x-P[key]['x'];Y=v+y
        x0=math.ceil(px*X-.5);y0=math.ceil(px*Y-.5)
        x1=math.floor(px*(X+w)-.5);y1=math.floor(px*(Y+h)-.5)
        sample=pixels[pg][y0:y1+1,x0:x1+1]
        assert sample.min()>=245,(key,x,y,sample.min())
        tally.append(sample.size)
    layers=np.zeros((DEPTH,WIDTH),np.int32)
    def lay(x,y,w,h):
        x0,y0=math.ceil(x-.5),math.ceil(y-.5)
        x1,y1=math.ceil(x+w-.5),math.ceil(y+h-.5)
        layers[y0:y1,x0:x1]+=1
    for k,q in P.items():
        pg,u,v,w,h=ix['parts'][k]
        assert (w,h)==(q['w'],q['h'])
        x0=math.ceil(q['x']-.5);x1=math.ceil(q['x']+w-.5)
        xx=((np.arange(x0,x1)+.5-q['x']+u)*px).astype(int)
        yy=((np.arange(h)+.5+v)*px).astype(int)
        layers[q['b']:q['b']+h,x0:x1]+=pixels[pg][np.ix_(yy,xx)]>=128
        for ring in q['rings'][1:]:
            x,y=np.mean(ring,axis=0);assert pixels[pg][int((v+y)*px),int((u+x)*px)]==0,k
        for l,r in q['feet']:lay(q['x']+l,q['b'],r-l,FOOT)
    for z in L:
        x,w,h=z['x'],z['w'],z['h']
        contact(z['src'],x,h-TAB,w,TAB);contact(z['dst'],x,h,w,TAB)
        lay(x,P[z['src']]['b']+h-TAB,w,z['l']+2*TAB)
    for z in K:
        contact(z['q'],z['x'],ARM,z['w'],TOP)
        lay(z['x'],SUP,z['w'],ARM+TOP);lay(z['x'],SUP,z['w'],FOOT)
    cy,cx=np.unravel_index(layers.argmax(),layers.shape)
    return dict(opaque_rectangles=len(tally),contact_pixel_centers=sum(tally),px_per_mm=px,
        max_layers_1mm_grid=int(layers.max()),sample_xy_mm=[float(cx)+.5,float(cy)+.5])
def pdfproof(plan,guide=False):
    parts=0;files={};sheets=set()
    for nm in list(plan)+['Base','Pilot']+(['Guide'] if guide else []):
        d=fitz.open(nm+'.pdf');files[nm]=len(d)
        for page in d:
            idx=page.number+1
            assert abs(page.rect.width-792)<.01 and abs(page.rect.height-612)<.01
            z=1.6
            pm=page.get_pixmap(matrix=fitz.Matrix(z,z))
            assert len(pm.samples)>0
            pm.save(f'tmp/{nm}-{idx:02}.png')
            if nm=='Guide':continue
            text=page.get_text();assert '1 in' in text
            item=page.get_drawings()[0]['items'][0]
            assert item[0]=='l' and abs(item[2].x-item[1].x-72)<.002
            if nm not in plan:continue
            sheet=letter(nm)+'-'+str(idx).zfill(2);assert sheet in text
            items=[(k,t[1:]) for k,t in plan[nm].items() if t[0]==idx]
            assert items
            for k,(x,y,w,h,rot) in items:
                assert k not in sheets and x>=11.99 and y>=16.8 and x+w<=267.41 and y+h<=198.55,(k,x,y,w,h)
                sheets.add(k);parts+=1
                assert k in text,(nm,k,text[:360])
                if k in P:
                    assert len(P[k]['feet'])<=text.count(k),(k,text[:500])
                    for l in donors[k]:assert l['id']+' A' in text,l
                elif k.isdigit():assert k+' A' in text and k+' B' in text,k
                else:assert k+' F' in text and k+' T' in text
            for (j,(x,y,w,h,_)),(k,(a,b,u,v,_)) in combinations(items,2):
                assert min(x+w,a+u)+2.59<=max(x,a) or min(y+h,b+v)+2.59<=max(y,b),(nm,idx,j,k)
    assert parts==1133
    return files
def run():
    raw=json.loads(Path('model.json').read_text())
    assert raw==json.loads(json.dumps(m))
    plan=json.loads(Path('layout.json').read_text());assert plan==layout()
    info=dict(earlier=prior(),geometry=check(raw),atlas=atlascheck(),rejected=falsify())
    print(info,flush=True)
    info['letter_pages']=pdfproof(plan,Path('Guide.pdf').exists())
    Path('Checks.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info['letter_pages'])
if __name__=='__main__':run()
