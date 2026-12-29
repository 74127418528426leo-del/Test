#!/usr/bin/env python3
"""JSON console. No command can certify a physical object."""
from common import *
import argparse,time,contextlib,statistics,tempfile
import graph, shoe, study, experiment, bench, sweep, evidence

def bench_speed():
    clocks=[]
    with tempfile.TemporaryDirectory() as temp:
        t=time.perf_counter()
        experiment.compile_worker(Path(temp))
        compile_time=time.perf_counter()-t
    for n in [10,100,1000]:
        states={'r'+str(i):[0,0,0] for i in range(n)}
        g=dict(bodies=states,constraints=[graph.joint('weld','ground',b,angle=0) for b in states])
        rates=[]
        for _ in range(3):
            t=time.perf_counter()
            r=graph.Graph(g).inspect()
            rates.append(time.perf_counter()-t)
        clocks.append(dict(bodies=n,medianSeconds=statistics.median(rates),status=r['status'],
                           rows=r['rows'],nonzeros=r['sparseNonzeros']))
    return dict(compileSeconds=compile_time,graph=clocks,
       note='Independent fixed bodies. No coupling, collision check, AI timings or speedup claim.')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='action',required=True)
    for name in ['assemble','examples','benchmark']:sub.add_parser(name)
    for name in ['inspect','solve','compare','sweep','repair','template','measure','audit','verify','index','find']:
        f=sub.add_parser(name)
        if name=='sweep':
            f.add_argument('--shift',type=float,default=.0095)
            f.add_argument('--start',type=float,default=24.375)
            f.add_argument('--stack',type=float,default=.94)
            continue
        f.add_argument('source',type=Path)
        if name in ['compare','measure','audit','index']:f.add_argument('other',type=Path)
        if name in ['index','verify']:f.add_argument('--receipt',required=True)
        if name in ['audit','verify','index']:f.add_argument('--quick',action='store_true')
        if name=='audit':
            f.add_argument('--workers',type=int,default=8)
            f.add_argument('--seed',type=int,default=428630973)
        if name=='find':
            f.add_argument('--cohort')
            f.add_argument('--outcome',choices=['loss','gain','failed','retained'],default='loss')
            f.add_argument('--limit',type=int,default=3)
    a=p.parse_args()
    op=a.action
    if op=='benchmark':return bench_speed()
    if op=='examples':return graph.examples()
    if op=='assemble':return bench.plan()
    if op=='sweep':return sweep.root_sweep(a.start,a.shift,a.stack)
    path=a.source
    if op=='verify':return evidence.verify(path,a.receipt,a.quick)
    if op=='index':return evidence.index(path,a.other,a.receipt,a.quick)
    if op=='find':return evidence.lookup(path,a.outcome,a.cohort,a.limit)
    if op=='audit':
        a.other.mkdir(parents=True,exist_ok=False)
        with contextlib.redirect_stdout(sys.stderr):
            s=study.audit(path,a.other,not a.quick,a.workers,a.seed)
        receipt=evidence.lock(a.other)
        return dict(**evidence.verify(a.other,receipt,a.quick),decision=s['decision'])
    x=read(path)
    if op in ('inspect','solve'):return graph.Graph(x).inspect(op=='solve')
    if op=='compare':
        g,h=graph.Graph(x),graph.Graph(read(a.other))
        return dict(sameTopologyFilter=g.signature()==h.signature(),noveltyCertified=False)
    if op=='template':return bench.template(x)
    if op=='measure':return bench.evaluate(x,read(a.other))
    if op=='repair':
        # Model, budgets and all thresholds come from the frozen source.
        require(x['code']==versions(),'Use the original solver revision')
        force=x['loadModel']['axialBoundsN']
        start=x['printed']['reinforcementPatches']['RF']['start']
        result=shoe.optimize(x['shoe'],force,start)
        choice=result['candidate']
        return dict(source=fingerprint(x),screened=result['screened'],eligible=result['eligible'],
          proposed=choice,contact=shoe.variation(choice,force) if choice else None,release=False,
          required='Run a paired replay with reference cases, final stock, drift and strength checks.')
    raise ValueError('Unknown command')
if __name__=='__main__':
    try:print(canonical(main()).decode(),end='')
    except Exception as e:
        print(canonical(dict(error=str(e)[:500],status='blocked',release=False)).decode(),end='',file=sys.stderr)
        sys.exit(2)
