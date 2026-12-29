#!/usr/bin/env python3
"""Run the Braided Vault numerical screen. No third-party Python packages."""
import argparse
import collections
import io
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import time
import zipfile

import studies as st
from studies import require, sha, line, read

ROOT = Path(__file__).resolve().parent
FLAGS = ['-std=c++17', '-O3', '-ffp-contract=off', '-pthread']
SOURCES = ('kinematics.hpp', 'stock.hpp', 'engine.cpp', 'studies.py', 'run.py')
STATUS = dict(scope='Sampled rigid model only', physicalBuilds=0, certified=False, inventionCredit=0)


def dump(obj):
    return (json.dumps(obj, separators=(',', ':'), allow_nan=False)+'\n').encode()


def worker():
    compiler = shutil.which('g++') or shutil.which('clang++')
    require(compiler, 'Install a C++17 compiler or run on a Linux C++ runner')
    version = subprocess.check_output([compiler, '--version']).splitlines()[0].decode()
    sources = {key: sha((ROOT/key).read_bytes()) for key in SOURCES}
    manifest = dict(sources=sources, compiler=version, flags=FLAGS, machine=platform.machine(),
                    os=platform.system(), python=platform.python_version())
    # Cache a compiled program in the current user's private directory only.
    # A research archive never supplies code, paths or compiler flags.
    cache = Path.home()/'.cache'/'foldscript-vault'
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    s = cache.lstat()
    require(stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid() and not (s.st_mode & 0o077),
            'Expected an owner-only program cache')
    key = sha(dump(manifest))
    binary, digest = cache/key, cache/(key+'.sha256')
    built = False
    if not binary.is_file() or not digest.is_file() or sha(binary.read_bytes()) != digest.read_text():
        with tempfile.TemporaryDirectory(dir=cache) as stage:
            exe = Path(stage)/'solve'
            subprocess.run([compiler,*FLAGS,str(ROOT/'engine.cpp'),'-o',str(exe)],check=True)
            expected = Path(stage)/'digest'
            expected.write_text(sha(exe.read_bytes()))
            exe.replace(binary)
            expected.replace(digest)
            built = True
    manifest.update(compiled=built, executable=sha(binary.read_bytes()))
    return binary, manifest


class Inputs:
    """Read allowlisted data only. No extraction, no imported user modules."""
    def __init__(self, path):
        self.archive = None
        self.hashes = {}
        p = Path(path)
        if p.suffix.lower() == '.zip':
            self.archive = zipfile.ZipFile(p)
            choices = [x for x in self.archive.namelist() if x == 'third-stage/design.json'
                       or x.endswith('/third-stage/design.json')]
            if len(choices)!=1:
                self.archive.close()
                raise ValueError('Expected one third-stage/design.json')
            self.base = choices[0][:-len('design.json')]
        else:
            if p.is_dir():
                p = p/'third-stage' if (p/'third-stage').is_dir() else p
                p = p/'design.json'
            self.design = p
            self.base = p.parent

    def load(self, member):
        limit = 200000 if member == 'design.json' else 8000000
        if self.archive:
            name = self.base + member
            require(self.archive.namelist().count(name)==1, 'Missing or duplicate '+member)
            info = self.archive.getinfo(name)
            require(info.file_size <= limit, 'Oversized '+member)
            with self.archive.open(name) as f:
                data = f.read(limit+1)
            require(len(data)==info.file_size, 'Size mismatch')
            obj, fingerprint = st.parse(data)
        else:
            obj, fingerprint = read(self.design if member=='design.json' else self.base/member, limit)
        self.hashes[member] = fingerprint
        return obj


def run_batch(program, config, jobs, mode, workers, subdivision=1):
    # Never fetch precomputed reports. Every row is actually solved.
    jobs = list(jobs)
    header = (line([len(jobs),workers,subdivision,mode]) + config).encode()
    # Preserve all submitted doubles. Only the small configuration is text.
    pack = struct.Struct('=37d').pack
    data = header + b''.join(pack(*values) for _, values in jobs)
    out = subprocess.run([str(program)], input=data, stdout=subprocess.PIPE, check=True)
    rows = [json.loads(x) for x in out.stdout.splitlines()]
    if mode == 2:
        require(len(rows) == 720*subdivision+1+sum(1 for x in (.001,.01,.05,.125,179.875,179.95,179.99,179.999)
                                                 if not (4*x*subdivision).is_integer()), 'Incomplete trajectory')
        return rows
    require(len(rows) == len(jobs), 'Incomplete study')
    results = []
    for (meta, values), r in zip(jobs, rows):
        moves = r.pop('moves', {})
        poses = {k:r.pop(k) for k in ['reachPoses','solidPoses','pieces']}
        if r['ok']:
            r['stage'] = '16-pose-solid-screen' if mode==0 else 'sampled-solid-screen'
        results.append(dict(**meta, result=r, moves=moves, tested=poses))
    return results


def match_reference(rows, evidence):
    ref = evidence['rows']
    require(len(rows)==len(ref) and evidence['fields']==st.FIELDS and
            evidence['targetFields']==st.STOPS, 'Different reference settings')
    maximum = 0.
    for i, (a,b) in enumerate(zip(rows,ref)):
        msg = f'Reference mismatch at row {i}'
        require(set(a)-{'tested'}==set(b), msg)
        for k in b:
            if k not in ('result','moves'):
                require(a[k]==b[k], msg+' on '+k)
                continue
            require(a[k].keys()==b[k].keys(), msg+' on '+k)
            for field, val in b[k].items():
                actual = a[k][field]
                if k=='moves' or field=='depth':
                    diff = abs(actual-val)
                    require(diff <= 1e-8, msg+' on '+field)
                    maximum = max(maximum, diff)
                else:
                    require(actual==val, msg+' on '+field)
    return dict(matched=len(rows), maxDepthOrAdjustmentDifferenceMm=maximum)


def match_stocks(rows, archive):
    require(len(archive['rows'])==len(rows) and archive['samples']==729, 'Incomplete stock grid')
    error = 0.
    for i,(x,y) in enumerate(zip(rows, archive['rows'])):
        r = x['result']
        require(all(x[k]==y[k] for k in ('paper','flexureAndGlue','laminateGlue','cover','outsideMm','withinFive')),
                'Stock inputs diverged')
        require((y['first'] is None)==r['ok'], f'Stock decision mismatch {i}')
        if y['first']:
            require(all(r[k]==y['first'][k] for k in ('parts','angle')), f'Stock contact mismatch {i}')
            diff=abs(r['depth']-y['first']['depth'])
            require(diff<=1e-8, f'Stock depth mismatch {i}')
            error=max(diff,error)
    return dict(matched=len(rows),maxDepthDifferenceMm=error)


def match_trace(points, ref):
    require(len(points)==len(ref), 'Independent pose count differs')
    worst=0.
    for pose, other in zip(points,ref):
        require(pose['angle']==other['angle'] and pose['joints'].keys()==other['joints'].keys(),
                'Independent sample changed')
        for k,v in pose['joints'].items():
            error=st.math.dist(v,other['joints'][k])
            require(error<=1e-8,'Independent reconstruction disagreed on '+k)
            worst=max(worst,error)
    return dict(poses=len(ref), maxJointDifferenceMm=worst)


def stats(rows):
    return dict(rows=len(rows),clear=sum(r['result']['ok'] for r in rows),
                stages=dict(collections.Counter(r['result']['stage'] for r in rows)),
                reachPoses=sum(r['tested']['reachPoses'] for r in rows),
                solidPoses=sum(r['tested']['solidPoses'] for r in rows))


def counts(rows, keys):
    totals={}
    for row in rows:
        key=tuple(row[k] for k in keys)
        item=totals.setdefault(key,dict(zip(keys,key),clear=0,rows=0))
        item['rows']+=1
        item['clear']+=int(row['result']['ok'])
    return list(totals.values())


def run(args):
    start=time.perf_counter()
    source=Inputs(args.design)
    config=st.design_text(source.load('design.json'))
    program,manifest=worker()
    build=time.perf_counter()-start
    suite=args.suite
    audit=suite=='audit'
    require(not args.plan or suite=='custom', 'A plan requires --suite custom')
    require(not args.compare or suite in ('audit','replay'), 'Compare a replay or an audit')
    require(not args.compare or args.subdivide==1, 'Reference uses the original grid')
    require(not (suite=='replay' and args.subdivide!=1),'Replay uses its original grid')
    output=Path(tempfile.mkdtemp(prefix='vault-',dir=args.out)).resolve()
    report=dict(**STATUS, suite=suite, design=source.hashes['design.json'], workers=args.threads)
    files={}
    def save(name,data):
        data=dump(data)
        (output/name).write_bytes(data)
        files[name]=sha(data)
    def batch(name,jobs,mode=1):
        begin=time.perf_counter()
        rows=run_batch(program,config,jobs,mode,args.threads,args.subdivide if mode else 1)
        report[name]=stats(rows)
        report[name]['seconds']=round(time.perf_counter()-begin,6)
        for r in rows:
            if not r['result']['ok']:
                report[name]['exampleFailure']={k:v for k,v in r.items() if k not in ('moves','tested')}
                break
        return rows
    if suite in ('audit','trace'):
        points=run_batch(program,config,[],2,args.threads,args.subdivide)
        peak=max(points,key=lambda p:p['joints']['F3'][1])
        report['nominal']=dict(poses=len(points),pieces=points[0]['solids'],
                 testedPairsPerPose=points[0]['testedPairs'],peakMm=peak['joints']['F3'][1],
                 peakDeg=peak['angle'],closedProtrusionMm=points[0]['protrusionMm'],
                 firstContact=next((x['firstContact'] for x in points if x['firstContact']),None))
        if args.compare:
            report['independent']=match_trace(points,source.load('evidence/reference-poses.json'))
        save('trace.json',points)
    if suite in ('audit','replay'):
        old=batch('replay',st.historical(),0)
        if args.compare:
            report['reference']=match_reference(old,source.load('evidence/tolerance.json'))
        save('replay.json',old)
    if suite in ('audit','dense'):
        dense=batch('dense',st.historical())
        # A stop-only error has no physical meaning on a card with fixed feet.
        report['dense']['fixedActive']=counts([r for r in dense if r['mode']=='fixed'
                                                and r['family']!='single-stop'],['magnitude'])
        save('dense.json',dense)
        if audit:
            differences=[dict(index=i,coarse=a['result'],dense=b['result']) for i,(a,b) in enumerate(zip(old,dense))
                         if a['result']['ok']!=b['result']['ok'] or a['result'].get('angle')!=b['result'].get('angle')
                         or a['result'].get('parts')!=b['result'].get('parts')]
            report['dense']['changedWitnesses']=len(differences)
            report['dense']['changedDecisions']=sum(a['result']['ok']!=b['result']['ok'] for a,b in zip(old,dense))
            save('changes.json',differences)
    if suite in ('audit','stock'):
        stock=batch('stock',st.materials())
        for row in stock:
            row['outsideMm']=4+2*row['cover']
            row['withinFive']=row['outsideMm']<=5.
        report['stock']['clearAndWithinFive']=sum(r['withinFive'] and r['result']['ok'] for r in stock)
        if args.compare:
            report['stockReference']=match_stocks(stock,source.load('evidence/thickness.json'))
        save('stock.json',stock)
    if suite in ('audit','drift','pairing'):
        drift=batch('drift',st.drift())
        report['drift']['bySlip']=counts(drift,['mm'])
        save('drift.json',drift)
    if suite in ('audit','pairing'):
        begin=time.perf_counter()
        ranking=st.rank_pairs(drift)
        best=ranking['ranked'][0]
        report['pairing']=dict(policies=len(ranking['ranked']), sourceRows=len(drift),
            levels=ranking['levelsMm'], best=best,additionalSolvesForRanking=0,
            seconds=round(time.perf_counter()-begin,6))
        save('ranking.json',ranking)
        checks=batch('countertests',st.countertests(best['pairs']))
        report['countertests']['byLevel']=counts(checks,['mm','residual'])
        save('countertests.json',checks)
        save('sensitivity.json',batch('sensitivity',st.sensitivity()))
    if suite in ('audit','challenge'):
        # 32 separate sign columns, including slips independent of registration.
        cases=(case for m in st.MAGS for lock in (.001,.005,.025,.05,.1) for case in st.balanced(m,lock))
        rows=batch('challenge',cases)
        report['challenge']['at025mm']=counts([r for r in rows if r['lock']==.025],['magnitude'])
        save('challenge-counts.json',counts(rows,['magnitude','lock']))
        save('challenge.json',rows)
    if suite=='custom':
        require(args.plan,'Supply a data-only plan')
        plan,digest=read(args.plan,16000000)
        source.hashes['custom']=digest
        rows=batch('custom',st.custom(plan))
        for spec,row in zip(plan,rows):
            row['withinFive']=4+2*spec['stock'][3]<=5
        report['custom']['clearAndWithinFive']=sum(r['result']['ok'] and r['withinFive'] for r in rows)
        save('custom.json',rows)
    report.update(setupSeconds=round(build,6),compiled=manifest['compiled'],
                  elapsedSeconds=round(time.perf_counter()-start,6),
                  limits='A completed study can contain failures. Rigid sampled poses only. No reliability, force or novelty verdict.')
    save('summary.json',report)
    save('manifest.json',dict(**manifest, inputs=source.hashes,outputs=files,subdivision=args.subdivide))
    if args.brief:
        short={k:{i:v[i] for i in ('rows','clear')} for k,v in report.items()
               if isinstance(v,dict) and 'rows' in v}
        report=dict(**STATUS, suite=suite, results=short, compared=report.get('reference'),
                    elapsedSeconds=report['elapsedSeconds'], details='summary.json')
    print(json.dumps(dict(directory=str(output),**report),separators=(',',':')))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('design',help='design.json, study folder or Phase 3 ZIP')
    parser.add_argument('--suite',default='audit',choices=['audit','replay','dense','stock','drift','pairing','challenge','trace','custom'])
    parser.add_argument('--threads',type=int,choices=range(1,33),default=min(8,len(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else os.cpu_count() or 1))
    parser.add_argument('--subdivide',type=int,choices=(1,2,4,8,16),default=1)
    parser.add_argument('--plan',help='Additional data-only trial array')
    parser.add_argument('--brief',action='store_true',help='Print compact counts and preserve the full decision record')
    parser.add_argument('--compare',action='store_true',help='Fail on discrepancies with the supplied reference files')
    parser.add_argument('--out',type=Path,help='Existing parent for a new private results folder')
    run(parser.parse_args())


if __name__=='__main__':
    try:
        main()
    except (ValueError, KeyError, OSError, TypeError, OverflowError, subprocess.CalledProcessError,zipfile.BadZipFile) as e:
        sys.exit('No verified result: '+str(e))
