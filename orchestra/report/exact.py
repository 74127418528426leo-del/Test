"""Build an offline reader. Keep each mode bound to the run that measured it."""
import json
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from strict_audit import read,E,strict
from storage_audit import verify
from generate_audit import audit as whole_audit

strict()
verify()
report={'storage':read(E,'refit-profile.json'),'threads':[],'files':{},'digests':{}}
for key in ['strict','fusion','bpe','prefix']:
    doc=read(E,key+'.json')
    for name,a in doc['archives'].items():
        if report['digests'].setdefault(name,a['sha256'])!=a['sha256']:
            raise ValueError('two files share the same label')
        report['files'][name]=a['size']
    for block in doc['runs']:
        src=block['reference']
        cpu='Xeon' if 'INTEL' in doc['cpu'].upper() else 'EPYC'
        series={'strict':'Adaptive','fusion':'Fusion','bpe':'BPE','prefix':'Refit'}[key]
        row={'n':src['threads'],'cpu':doc['cpu'],'model':cpu,'series':series,
             'record':key,'run':doc['run'],'version':src['torch'],
             'base':{'rate':src['generated_s'],'peak':src['peak_kib']/1024,'prompt':src['tokens_s']},
             'options':{}}
        for name,r in block['results'].items():
            total=sum(r[k]['scores'] for k in ('scores','continuation'))
            same=sum(r[k]['identical'] for k in ('scores','continuation'))
            row['options'][name]={'file':r['archive'],'rate':r['generated_s'],'peak':r['peak_kib']/1024,
                'prompt':r['tokens_s'],'raw':total,'same':same,'top':r['top_matches'],
                'new':r['greedy_matches'],'cache':r['cache_bytes']/2**20,'load':r['load_s'],
                'reduction':r.get('reduction','unrecorded'),'pass':r['joint_on_sample'],
                'delta':max(r[k]['max_delta'] for k in ('scores','continuation')),
                'times':r['generation_s'],'baselineTimes':src['generation_s']}
        report['threads'].append(row)
whole_audit(verbose=False)
report['whole']=[]
for measurement in ('generate','vector'):
    generated=read(E,measurement+'.json')
    reference=generated['reference']
    rows=reference['samples']
    n=sum(len(s['ids']) for s in rows)
    seconds=sum(s['seconds'] for s in rows)
    detail=dict(run=generated['run'],cpu=generated['cpu'],positions=n,rate=n/seconds,
                peak=reference['peak_kib']/1024,readers={})
    for key,r in generated['readers'].items():
        detail['readers'][key]=dict(rate=r['effective_tokens_s'],gain=r['effective_speedup'],
            peak=r['peak_kib']/1024,cache=r['cache_bytes']/2**20,same=r['identical'],
            total=r['scores'],matches=r['matching_prompts'],choices=r['choices'],rows=r['equal_rows'])
    detail['record']=measurement
    report['whole'].append(detail)
html=(here/'exact.html').read_text().replace('__DATA__',json.dumps(report,allow_nan=False).replace('<','\\u003c'))
Path('Orchestra-Exact.html').write_text(html)
