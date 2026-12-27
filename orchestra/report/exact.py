"""Build an offline reader. Keep each mode bound to the run that measured it."""
import json
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from strict_audit import read,E,strict
from storage_audit import verify
from generate_audit import audit as whole_audit
from conditional_audit import audit as latest_audit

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
report['latest']=[]
examples=read(E,'completions.json')
if examples['tokenizer']!=read(E,'conditional-profile.json')['checkpoint_sha256']['tokenizer.json']:
    raise ValueError('wrong tokenizer in examples')
report['examples']=examples['samples']
for record in ('comparison','parallel'):
    recent=read(E,record+'.json')
    viewdata=latest_audit(verbose=False,followup=(record=='parallel'))
    viewdata.update(record=record,cpu=recent['cpu'],run=recent['run'],archives=recent['files'],
                            host_s=recent['reference']['load_s'],digest=recent['reference']['raw_sha256'],
                            original=recent['source_bytes'],samples=len(recent['reference']['samples']))
    for name,entry in recent['readers'].items():
        view=viewdata['rows'][name]
        view.update(file=entry['file'],hash=entry['raw_sha256'],prompts=[])
        for inp,out in zip(recent['reference']['samples'],entry['samples'],strict=True):
            view['prompts'].append(dict(length=len(inp['input']),tokens=len(inp['ids']),scores=out['same_scores'],
                                  reference=sum(inp['seconds'])/len(inp['seconds']),
                                  measured=sum(out['seconds'])/len(out['seconds'])))
    viewdata['same_examples']=all(r['ids']==eg['ids'] for r,eg in
        zip(recent['reference']['samples'],report['examples'],strict=True))
    if record=='comparison' and not viewdata['same_examples']:
        raise ValueError('output decode mismatch')
    report['latest'].append(viewdata)
html=(here/'exact.html').read_text().replace('__DATA__',json.dumps(report,allow_nan=False).replace('<','\\u003c'))
Path('Orchestra-Exact.html').write_text(html)
