"""Compare identical pose sets with an unchanged reference from the study ZIP.
No private archive or arbitrary Python module is imported from the checkout."""
from pathlib import Path
import hashlib, io, json, os, platform, statistics, subprocess, sys, tempfile, time, zipfile
import numpy
ROOT=Path(__file__).resolve().parents[1]
REF={
'work/integrated-cascade.py':'9c50d78d8c5255f38b53b7ae603535f91c30ff7f198253293e1c45e70725ee16',
'work/binding-solids.py':'415a19c275e26ded20c7ede9358883ce9e2e03aed5c8f9a8bcba194b865e0d18',
'work/binding-search.json':'2ecc942d9c7d98eea245f70ffc4ec00ccc20adbaaf370325fcb0ca8965ed775e',
'work/enclosed-binding.py':'ca49caa3d656266ab385020db27e0ee0452d126b19a30b26e0182c6a97ca08ba',
'work/full-cycle.py':'213fcd81ac47b4c24043f4b6b7eee0783ca7eeba3ade44988866553d37acc2c7',
'prior/FoldScript_V5_Evidence/slotted-cascade.py':'faa5c3919d2efe7b61e69726e1aea39239ddfd18f60770d87bf1091f4e3b3101'}
# These traces are untimed. Both engines recompute each pose, including reverse.
generate="""
import importlib.util,json
spec=importlib.util.spec_from_file_location('ref','next-pass/work/integrated-cascade.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
grid=[j*.25 for j in range(721)]
poses=grid+grid[::-1]+[(j+.5)*.25 for j in range(720)]
solids,_=m.assemble(0)
pairs=[[p['id'],q['id']] for i,p in enumerate(solids) for q in solids[:i]
 if not m.exempt(p,q) and min(p['x'][1],q['x'][1])-max(p['x'][0],q['x'][0])>1e-7]
rows=m.run(poses)
m.s.radius=.51
m.s.slot_half=.49
broken=m.run(grid)
print(json.dumps(dict(pairs=pairs,rows=rows,broken=broken),allow_nan=False))
"""
extract="""
const {compile,cycles,grid}=require(process.argv[1]),e=compile(),b=compile({pinRadius:.51,slotHalf:.49});
const rows=Object.values(cycles).flat().map(t=>e.pose(t)),broken=grid.map(t=>b.pose(t));
console.log(JSON.stringify({pairs:e.pairs.map(x=>[x.a.id,x.b.id]),rows,broken}));
"""
def compare(x,y,stats,where=''):
    if isinstance(x,dict):
        for k,v in x.items():compare(v,y[k],stats,where+'/'+k)
    elif isinstance(x,list):
        if len(x)!=len(y):raise ValueError('Length mismatch at '+where)
        for a,b in zip(x,y):compare(a,b,stats,where)
    elif isinstance(x,float):
        if not isinstance(y,(int,float)) or not abs(x-y)<1e-9:raise ValueError(str((where,x,y)))
        stats['max_abs_error']=max(stats['max_abs_error'],abs(x-y));stats['values']+=1
    elif x!=y:raise ValueError(str((where,x,y)))
def run(cmd,folder):
    t=time.perf_counter()
    result=subprocess.run(cmd,cwd=folder,capture_output=True,check=True,env={**os.environ,'OPENBLAS_NUM_THREADS':'1'})
    return time.perf_counter()-t,result.stdout
def benchmark(archive,n):
    if n<1:raise ValueError('Need a positive repeat count')
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)
        with zipfile.ZipFile(archive) as z:
            for name,h in REF.items():
                key='next-pass/'+name
                if z.getinfo(key).file_size>50000:raise ValueError(name)
                data=z.read(key)
                if hashlib.sha256(data).hexdigest()!=h:raise ValueError('Wrong reference '+name)
                (out/key).parent.mkdir(exist_ok=True,parents=True)
                (out/key).write_bytes(data)
        a=[];b=[];stats={'max_abs_error':0,'values':0}
        for i in range(n):
            # Alternate the order. Include startup, construction, all loops and JSON output.
            for label in (['ref','fast'] if i%2==0 else ['fast','ref']):
                if label=='ref':
                    dt,_=run([sys.executable,'-I','next-pass/work/full-cycle.py'],tmp)
                    data=json.loads((out/'next-pass/work/full-cycle.json').read_text())
                    a.append(dt)
                else:
                    dt,result=run(['node',str(ROOT/'fast.cjs'),'replay'],tmp)
                    fast=json.loads(result)
                    b.append(dt)
            compare(data,fast,stats)
            print('Round',i+1,'seconds',a[-1],b[-1],file=sys.stderr,flush=True)
        ref=json.loads(run([sys.executable,'-I','-c',generate],tmp)[1])
        actual=json.loads(run(['node','-e',extract,str(ROOT/'fast.cjs')],tmp)[1])
        compare(ref,actual,stats)
        result={'python':platform.python_version(),'numpy':numpy.__version__,'node':subprocess.check_output(['node','--version'],text=True).strip(),
        'platform':platform.system()+' '+platform.machine(),'reference_sha256':REF,'fast_sha256':hashlib.sha256((ROOT/'fast.cjs').read_bytes()).hexdigest(),
        'timed_work':'Cold child processes including runtime launch, 53 solids, 721 forward, 721 reverse, 720 midpoints and summary output. File extraction and extra parity tests excluded.',
        'python_s':a,'node_s':b,'median_speedup':statistics.median(a)/statistics.median(b),
        'conservative_ratio_min_python_over_max_node':min(a)/max(b),
        'included_eligible_pairs':len(ref['pairs']),'nominal_poses':len(ref['rows']),'deliberately_colliding_poses':sum(bool(r['hits']) for r in ref['broken']),'numeric_comparisons':stats}
        return result
if __name__=='__main__':
    print(json.dumps(benchmark(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 3),indent=2))
