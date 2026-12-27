"""Recompute full-prompt ID agreement, throughput and checks from the saved run."""
from pathlib import Path
import math
from audit import read,check,equivalent
from progressive import EXPECTED

E=Path(__file__).resolve().parent/'evidence'


def validate(doc,p,verbose=False,vector=False):
    check(doc['archive']==p['archive_sha256'] and doc['archive_bytes']==p['archive_bytes'],'full-prompt package')
    check(p['restored_bytewise'] and doc['source']==EXPECTED==p['checkpoint_sha256'],'original identity')
    ref=doc['reference']
    inputs=ref['samples']
    check(len(inputs)==len({tuple(r['input']) for r in inputs})==16,'16 distinct prompts')
    check(doc['maximum']==24 and ref['threads']==4,'whole-prompt plan')
    expected={'prefix','scalar','whole'} if vector else {'prefix','whole'}
    check(set(doc['readers'])==expected,'comparison paths')
    total=sum(len(r['ids']) for r in inputs)
    seconds=sum(r['seconds'] for r in inputs)
    check(len(bytes.fromhex(ref['raw_sha256']))==32 and ref['peak_kib']>0,'reference measurements')
    for a in inputs:
        check(0<len(a['input'])<=512 and all(0<=v<49152 for v in a['input']+a['ids']),'reference IDs')
        check(0<len(a['ids'])<=24 and (len(a['ids'])==24 or a['ids'][-1]==0),'termination')
        check(0 not in a['ids'][:-1] and math.isfinite(a['seconds']) and a['seconds']>0,'natural stop')
    if verbose:print(f'Framework generate, {total} tokens in {seconds:.4f}s, {total/seconds:.2f} tokens/s.')
    passed=[]
    for name,row in doc['readers'].items():
        check(row['mode']==name and row['threads']==ref['threads'],'reader identity')
        check(row['peak_kib']>0 and row['cache_bytes']>=0,'memory')
        tokens=matches=scores=0
        elapsed=0.
        for a,b in zip(inputs,row['samples'],strict=True):
            n=len(a['ids'])
            check(b['positions']==n and len(b['ids'])==24,'output count')
            check(all(0<=v<49152 for v in b['ids']),'candidate IDs')
            same=sum(x==y for x,y in zip(a['ids'],b['ids'][:n],strict=True))
            check(same==b['same_ids'] and 0<=b['same_scores']<=n*49152,'sample agreement')
            check(len(b['seconds'])==1 and math.isfinite(b['seconds'][0]) and b['seconds'][0]>0,'timing')
            elapsed+=b['seconds'][0]
            tokens+=same
            matches+=int(same==n)
            scores+=b['same_scores']
        check(row['choices']==tokens and row['matching_prompts']==matches,'prediction total')
        check(row['scores']==49152*total and row['identical']==scores,'score total')
        check(0<=row['equal_rows']<=total and row['equal_rows']*49152<=scores,'complete score rows')
        check(len(bytes.fromhex(row['raw_sha256']))==32 and math.isfinite(row['max_delta']),'numerics')
        exact=scores==49152*total
        check(exact==(row['raw_sha256']==ref['raw_sha256'])==(row['equal_rows']==total),'fingerprints')
        if exact:check(row['max_delta']==0 and tokens==total,'raw score identity')
        equivalent(row['effective_tokens_s'],total/elapsed,'reference-equivalent rate')
        equivalent(row['effective_speedup'],seconds/elapsed,'full-prompt speedup')
        if (exact and tokens==total and row['effective_speedup']>=10 and 10*doc['archive_bytes']<=p['source_bytes']
                and 10*(row['peak_kib']*1024+row['cache_bytes'])<=ref['peak_kib']*1024):
            passed.append('generate/'+name)
        if verbose:print(f"{name} matched {matches}/16 prompts, {tokens}/{total} tokens, "
                         f"{scores:,}/{row['scores']:,} scores at {row['effective_tokens_s']:.2f} tokens/s, "
                         f"{row['effective_speedup']:.2f}x, peak {row['peak_kib']/1024:.2f} MiB.")
    return passed


def audit(folder=E,verbose=True):
    p=read(folder,'refit-profile.json')
    doc=read(folder,'generate.json')
    more=read(folder,'vector.json')
    check([s['input'] for s in doc['reference']['samples']]==
          [s['input'] for s in more['reference']['samples']],'common prompt ids')
    initial=validate(doc,p,verbose)
    updated=validate(more,p,verbose,vector=True)
    return initial+updated


if __name__=='__main__':
    print('Whole-prompt joint sample successes',audit())
