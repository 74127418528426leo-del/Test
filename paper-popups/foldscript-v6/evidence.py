"""Content-addressed evidence, anomaly search and fail-closed reproduction checks."""
from common import *
import sqlite3, tempfile
import experiment as ex
import graph, shoe
from sweep import root_sweep

def inventory(folder):
    rows={}
    for x in sorted(Path(folder).rglob('*')):
        require(not x.is_symlink(),'Symlink in evidence')
        if x.is_file() and x!=Path(folder)/'receipt.json':
            rows[x.relative_to(folder).as_posix()]=[x.stat().st_size,digest(x)]
    return rows

def lock(folder):
    p=Path(folder)/'receipt.json'
    require(not p.exists(),'Existing receipt')
    items=inventory(folder)
    require(items,'Empty results')
    data=dict(schema='foldscript.evidence.1',files=items)
    with p.open('xb') as f:f.write(canonical(data))
    return digest(p)

def check(folder,expected):
    path=Path(folder)/'receipt.json'
    require(not path.is_symlink() and expected==digest(path),'Receipt hash differs')
    require(read(path)==dict(schema='foldscript.evidence.1',files=inventory(folder)),'Missing, extra or modified evidence')

def cases(full):
    keys=['small','same-direction','island','low-stiffness','high-friction','creep','shoe-only',
          'stock','blind-draw','reverse-drag']
    for suffix in ('-ab','-ba'):
        keys+=['seats-'+str(e)+suffix for e in (.005,.0095,.01,.011,.05,.5)]
        keys+=['blade-'+name+suffix for name in ('thin','wide')]
    if full:
        for k in ('locked','holdout','corners','free'):keys.extend([k,k+'-shift'])
        keys+=['transfer-to-stops']
    return set(keys)

def verify(folder,expected,quick=False):
    check(folder,expected)
    m=read(folder/'master.json')
    code=fingerprint(m)
    require(m['code']==versions(),'Wrong solver source')
    ex.source_check(m['printed'],m['fitted'],m['geometry'])
    require(m['rootOffsetsMm']==ex.patch_offsets(m['printed']),'Different root strip')
    s=read(folder/'summary.json')
    require(s['source']==code and all(s.get(k)==v for k,v in scope().items()),'Scope or promotion')
    require(set(s['tests'])==cases(not quick),'Wrong case inventory')
    frozen=read(folder/'frozen.json')
    require(s['frozen']==fingerprint(frozen),'Different preregistered draws')
    motion=read(folder/'motion.json')
    feedback=read(folder/'feedback.json')
    require(feedback['model']==motion['model']==code and feedback['residualsN'][-1]<1e-8,'Stale force or pose trace')
    tr=motion['trace']
    grid=ex.frames([[[0.,0.]]*721]*2)
    require(len(tr)==len(grid)==len(feedback['trail'])==2894 and all(
        r['angle']==a[0]==b[0] and r['direction']==a[1]==b[1] for r,a,b in zip(tr,grid,feedback['trail'])),
        'Incomplete motion or wrong direction')
    independent=graph.verify_motion(m['fitted'],tr)
    require(independent['poses']==s['curve']['poses'] and independent['jointErrorMm']<1e-8,'Motion mismatch')
    for r,a in zip(tr,feedback['trail']):
        require(all(abs(shoe.response(m['shoe'],i,0,0,a[2+i]+m['shoe']['directions'][i]*m['shoe']['drag'])['shift']
                        -r['offset'][i])<1e-9 for i in (0,1)),'Offset is not the spring response')
    loads=read(folder/'loads.json')
    for label,tag in [('control','oldLoad'),('candidate','newLoad')]:
        data=loads[label]
        require(len(data)==405 and s[tag]['worstRatio']==max(max(a['compressionOverEuler'].values()) for a in data)
            and s[tag]['over']==sum(max(a['compressionOverEuler'].values())>1 for a in data),'Wrong load count')
    require(s['newLoad']==m['loadModel'] and s['shoe']==m['shoe'],'Stale fit')
    contact=shoe.variation(m['shoe'],m['loadModel']['axialBoundsN'])
    require(not contact['rejected'] and abs(s['contact']['minReseatN']-contact['minReseatN'])<1e-9,'No reserve')
    require(root_sweep(m['printed']['reinforcementPatches']['RF']['start'],contact['maxAbsShiftMm'])['state']=='bounded',
            'Unresolved patch interval')
    count=lost=0
    for name,entry in s['tests'].items():
        data=read(folder/(name+'.json'))
        a,b=data['control'],data['candidate']
        require(data['model']==code and len(a)==len(data['stopErrors'])==len(data['plan']),'Truncated '+name)
        require([x['id'] for x in data['plan']]==[x['id'] for x in a],'Plan order '+name)
        require(all(y['ok']==(y['stage']=='clear') and (not y['ok'] or y['evaluated']==len(tr)) for y in b),
                'Incomplete clearance')
        if name=='blind-draw':require(frozen['plan']==data['plan'] and frozen['errors']==data['stopErrors'],'Draw changed')
        for k,v in ex.compare(a,b).items():require(entry[k]==v,'Recount mismatch '+name)
        count+=len(a);lost+=entry['lost']
    return dict(model=code,receipt=expected,poses=len(tr),pairedRows=count,lostRows=lost,
                release=False,note='Includes reused controls and stress tests. Rerun audit for computational reproduction.')

def index(folder,db,expected,quick=False):
    info=verify(folder,expected,quick)
    s=read(folder/'summary.json')
    with sqlite3.connect(db) as c:
        c.execute('CREATE TABLE IF NOT EXISTS runs(receipt TEXT PRIMARY KEY,model TEXT,versions TEXT)')
        c.execute('CREATE TABLE IF NOT EXISTS events(receipt TEXT, cohort TEXT, id TEXT, outcome TEXT, stage TEXT, parts TEXT, angle REAL, metric REAL, inputs TEXT, PRIMARY KEY(receipt,cohort,id))')
        c.execute('CREATE INDEX IF NOT EXISTS by_reason ON events(stage,outcome,cohort)')
        c.execute('INSERT INTO runs VALUES(?,?,?)',(expected,info['model'],json.dumps(versions())))
        for name in s['tests']:
            q=read(folder/(name+'.json'))
            def entries():
                for a,b,p,e in zip(q['control'],q['candidate'],q['plan'],q['stopErrors']):
                    tag=('retained' if a['ok'] else 'gain') if b['ok'] else ('loss' if a['ok'] else 'failed')
                    yield (expected,name,b['id'],tag,b['stage'],'/'.join(b['parts']),b['firstAngle'],b['witness'],
                           canonical(dict(conditions=p,stopError=e)).decode().strip())
            c.executemany('INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?)',entries())
    return info

def lookup(db,outcome='loss',cohort=None,limit=8):
    require(1<=limit<=100,'Pick 1 to 100 records')
    with sqlite3.connect(Path(db).resolve().as_uri()+'?mode=ro',uri=True) as c:
        c.row_factory=sqlite3.Row
        rows=c.execute('SELECT * FROM events WHERE outcome=? AND (? IS NULL OR cohort=?) ORDER BY cohort,id LIMIT ?',
                       (outcome,cohort,cohort,limit))
        return [dict(dict(row),inputs=json.loads(row['inputs'])) for row in rows]
