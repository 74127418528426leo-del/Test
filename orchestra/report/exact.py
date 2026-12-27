"""Build a standalone viewer of the audited, paired measurements."""
import json
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from strict_audit import read,E,validate

doc=read(E,'strict.json')
profile=read(E,'adaptive.json')
validate(doc,profile)
report={'run':doc['run'],'cpu':doc['cpu'],'storage':profile,'threads':[],
        'files':{k:a['size'] for k,a in doc['archives'].items()}}
for block in doc['runs']:
    src=block['reference']
    row={'n':src['threads'],'base':{'rate':src['generated_s'],'peak':src['peak_kib']/1024,
                                    'prompt':src['tokens_s']},'options':{}}
    for name,r in block['results'].items():
        total=sum(r[key]['scores'] for key in ('scores','continuation'))
        same=sum(r[key]['identical'] for key in ('scores','continuation'))
        row['options'][name]={'file':r['archive'],'rate':r['generated_s'],'peak':r['peak_kib']/1024,
            'prompt':r['tokens_s'],'raw':total,'same':same,'top':r['top_matches'],
            'new':r['greedy_matches'],'cache':r['cache_bytes']/2**20,'load':r['load_s'],
            'reduction':r.get('reduction','unrecorded'),'pass':r['joint_on_sample'],
            'delta':max(r[k]['max_delta'] for k in ('scores','continuation')),
            'times':r['generation_s'],'baselineTimes':src['generation_s']}
    report['threads'].append(row)

html=(here/'exact.html').read_text().replace('__DATA__',json.dumps(report,allow_nan=False).replace('<','\\u003c'))
Path('Orchestra-Exact.html').write_text(html)
