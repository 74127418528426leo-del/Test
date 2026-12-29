"""Check all twenty closure perturbations independently using the original
Python solids and the originally specified lengths. No generated JS poses are fed
to Python. Run from this folder on a clean copy of the original evidence ZIP."""
import hashlib,json,sys,tempfile,zipfile,subprocess
from pathlib import Path
from parity import ROOT,REF
code="""
import importlib.util,json
spec=importlib.util.spec_from_file_location('ref','next-pass/work/integrated-cascade.py')
ic=importlib.util.module_from_spec(spec);spec.loader.exec_module(ic)
old=ic.m.init
original=old(ic.LINKS)
out=[]
for j in range(5):
 for i in [0,1]:
  for delta in [-.05,.05]:
   changes=[list(l) for l in ic.LINKS]
   if j<4: changes[i][j]+=delta
   def init(_):
    data=old(changes)
    return [(a,b,original[k][2]+(delta if j==4 and k==i else 0.)) for k,(a,b,ll) in enumerate(data)]
   ic.m.init=init
   pp,row=ic.assemble(0)
   pairs=[]
   for k,p in enumerate(pp):
    for q in pp[:k]:
     if ic.exempt(p,q):continue
     d=ic.s.penetration(p,q)
     if d>1e-7:pairs.append([p['id'],q['id'],float(d)])
   out.append(dict(origin=row['origin'],hits=pairs))
print(json.dumps(out))
"""
def check(archive):
    with zipfile.ZipFile(archive) as z, tempfile.TemporaryDirectory() as folder:
        for name,h in REF.items():
            key='next-pass/'+name
            if z.getinfo(key).file_size>50000:raise ValueError(name)
            data=z.read(key)
            if hashlib.sha256(data).hexdigest()!=h:raise ValueError(name)
            dest=Path(folder)/key
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
        orig=json.loads(subprocess.check_output([sys.executable,'-I','-c',code],cwd=folder))
    local=json.loads(subprocess.check_output(['node','-e',"""
const f=require(process.argv[1]),rows=f.stress().rows;
console.log(JSON.stringify(rows.map(r=>f.compile(f.shift({},r.linkIndex,r.field,r.delta)).pose(0))));
""",str(ROOT/'fast.cjs')]))
    if len(orig)!=20 or len(local)!=20:raise ValueError('Missing tests')
    peak=0
    for a,b in zip(orig,local):
        if [h[:2] for h in a['hits']]!=[h[:2] for h in b['hits']]:raise ValueError('different contact pairs')
        peak=max(peak,*(abs(x-y)for x,y in zip(a['origin'],b['origin'])),*(abs(x[2]-y[2])for x,y in zip(a['hits'],b['hits'])))
    if not peak<1e-9:raise ValueError(peak)
    print(json.dumps(dict(scope='Cross-check at zero degrees only',scenarios=len(orig),profilesWithCollision=sum(bool(r['hits']) for r in orig),
         stopsBelow4mm=sum(r['origin'][1]<4-1e-7 for r in orig),pairHits=sum(len(r['hits'])for r in orig),peakDifferenceMm=peak),indent=2))
if __name__=='__main__':check(sys.argv[1])
