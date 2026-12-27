"""Recompute the comparison from counted bytes, per-prompt timings and raw score receipts."""
from pathlib import Path
from statistics import median
import math
import json
from audit import read, check, equivalent
from progressive import EXPECTED
from weights import tiles
from storage.conditional import priors

E=Path(__file__).resolve().parent/'evidence'


def storage(folder=E):
    s=read(folder,'conditional-profile.json')
    trace=read(folder,'conditional.json')
    prev=read(folder,'refit-profile.json')
    low=read(folder,'lowbits.json')
    check(s['checkpoint_sha256']==prev['checkpoint_sha256']==low['sha256']==EXPECTED,'source')
    check(s['restored_bytewise'] is True and s['archive_sha256']==trace['archive'],'verified file')
    check(s['source_bytes']==prev['source_bytes']==low['source_bytes']==271165812,'original bytes')
    check(s['target_bytes']==low['target_bytes']==s['source_bytes']//10,'archive goal')
    check(prev['archive_sha256']==trace['parent'] and prev['archive_bytes']==trace['parent_bytes'],'parent')
    check(s['archive_bytes']==trace['archive_bytes'] and
          trace['parent_bytes']-trace['archive_bytes']==trace['removed'],'savings')
    check(s['parameters']==low['words']==16*low['blocks']==134515008,'model size')
    check(s['low_four']['sha256']==prev['low_four']['sha256'],'low bits preserved')
    check(s['metadata_and_index_bytes']==prev['metadata_and_index_bytes'],'all metadata')
    old,new={},{}
    better=trials=0
    for i,((key,_,n),row) in enumerate(zip(tiles(),trace['sizes'],strict=True)):
        index,kind,original,selected,param,offers=row
        check(index==i and kind==key.split('.')[-2],'matrix order')
        check(0<selected<=original<=2*n+1,'packet size')
        check([a for a,b in offers]==(priors(key,i) if n>576 else []),'prior grid')
        choices=[(0,original)]+[(a,b) for a,b in offers if b is not None]
        check((param,selected)==min(choices,key=lambda p:p[1]),'best packet')
        old[kind]=old.get(kind,0)+original
        new[kind]=new.get(kind,0)+selected
        better+=selected<original
        trials+=len(offers)
    check(better==trace['smaller'] and trials==trace['trials'],'trial totals')
    check(new==s['tile_bytes'] and old==prev['tile_bytes'],'family totals')
    check(sum(new.values())+s['metadata_and_index_bytes']==s['archive_bytes'],'complete file')
    check(low['units_per_bit']==1024 and low['choices_evaluated']==496*low['blocks'],'search size')
    check(sum(r['words'] for r in low['by_family'].values())==low['words'],'all words')
    for i in range(3):
        check(sum(r['units'][i] for r in low['by_family'].values())==low['units'][i],'all code lengths')
    check([x//8192 for x in low['units']]==low['floor_bytes'],'rounded cost')
    check(low['units']==sorted(low['units'],reverse=True),'nested predictors')
    bit=read(folder,'bitcheck.json')
    check(bit['archive']==s['archive_sha256'] and 0<bit['archive_offset']<s['archive_bytes']
          and bit['weight_bits_changed']==1 and bit['decodable'] and bit['rejected']
          and bit['reason']=='original weight digest does not match','single-bit negative control')
    return s,trace,low


def validate(doc,s,earlier,followup=False):
    ref=doc['reference']
    cases=ref['samples']
    check(len(cases)==20 and doc['repeats']==2 and doc['maximum']==24,'test plan')
    check([p['input'] for p in cases[:16]]==[p['input'] for p in earlier['reference']['samples']],
          'reuse previous 16 prompts')
    check(len(set(tuple(p['input']) for p in cases))==len(cases),'distinct inputs')
    check(doc['source']==EXPECTED and doc['source_bytes']==s['source_bytes'],'original files')
    check(doc['files']['conditional']==dict(bytes=s['archive_bytes'],sha256=s['archive_sha256']),'archive')
    check(ref['peak_kib']>0 and ref['threads']==4 and len(bytes.fromhex(ref['raw_sha256']))==32,'reference')
    supported={'whole','stripe','paged'}
    if followup:
        supported.update(['parallel','refit'])
    check(set(doc['readers']) in [{'whole','paged'},supported],'reader list')
    def duration(rows):
        for r in rows:
            check(len(r['seconds'])==2 and all(0<v<1e5 for v in r['seconds']),'timing')
        return sum(median(r['seconds']) for r in rows)
    for r in cases:
        check(0<len(r['input'])<=512 and 0<len(r['ids'])<=24,'lengths')
        check(all(0<=v<49152 for v in r['input']+r['ids']),'tokens')
        check(0 not in r['ids'][:-1] and (len(r['ids'])==24 or r['ids'][-1]==0),'stopping')
    n=sum(len(p['ids']) for p in cases)
    ref_s=duration(cases)
    stats=dict(positions=n,ref_s=ref_s,rate=n/ref_s,peak=ref['peak_kib']/1024,rows={},passed=[])
    for name,r in doc['readers'].items():
        file={'paged':'fast','refit':'refit'}.get(name,'conditional')
        mode='parallel' if name=='refit' else name
        check(r['mode']==mode and r['threads']==ref['threads'] and r['file']==file,'reader + archive')
        check(r['load_s']>0 and r['peak_kib']>0 and r['cache_bytes']>=0,'memory and load')
        check(r['cache_bytes']<=doc['files'][file]['bytes']+4095,'cached pages')
        count=raw=positions=0
        for a,b in zip(cases,r['samples'],strict=True):
            k=len(a['ids'])
            check(b['positions']==k and len(b['ids'])==24,'candidate positions')
            check(all(0<=v<49152 for v in b['ids']),'candidate ids')
            same=sum(x==y for x,y in zip(a['ids'],b['ids'][:k],strict=True))
            check(same==b['same_ids'],'actual agreements')
            check(0<=b['equal_rows']*49152<=b['same_scores']<=k*49152,'total scores')
            check(math.isfinite(b['max_delta']) and b['max_delta']>=0,'numerical difference')
            if b['same_scores']==k*49152:check(b['max_delta']==0 and b['equal_rows']==same==k,'matching rows')
            count+=same
            raw+=b['same_scores']
            positions+=b['equal_rows']
        seconds=duration(r['samples'])
        equivalent(r['effective_speedup'],ref_s/seconds,'same-host ratio')
        equivalent(r['effective_tokens_s'],n/seconds,'warm rate')
        exact=(raw==n*49152)
        check(exact==(r['raw_sha256']==ref['raw_sha256'])==(positions==n),'raw hash')
        rss=r['peak_kib']*1024
        cache=r['cache_bytes']
        size=doc['files'][file]['bytes']
        ram=ref['peak_kib']*1024
        if (exact and count==n and 10*size<=doc['source_bytes'] and
            10*seconds<=ref_s and 10*(rss+cache)<=ram):
            stats['passed'].append(('parallel/' if followup else 'comparison/')+name)
        stats['rows'][name]=dict(rate=n/seconds,seconds=seconds,speedup=ref_s/seconds,bytes=size,
             peak=rss/2**20,cache=cache/2**20,ram_gain=ram/rss,budget_gain=ram/(rss+cache),
             choices=count,identical=raw,positions=positions,load_s=r['load_s'])
    return stats


def audit(folder=E,verbose=True,followup=False):
    s,trace,low=storage(folder)
    doc=read(folder,'parallel.json' if followup else 'comparison.json')
    if followup:
        initial=read(folder,'comparison.json')
        refit=read(folder,'refit-profile.json')
        check(doc['files']['refit']==dict(bytes=refit['archive_bytes'],sha256=refit['archive_sha256'])
              and refit['restored_bytewise'],'Refit archive')
        check([x['input'] for x in doc['reference']['samples']]==
              [x['input'] for x in initial['reference']['samples']],'all twenty common inputs')
        check(doc['run']!=initial['run'] and doc['commit']!=initial['commit'],'separate follow-up')
    fast=read(folder,'direct.json')
    check(doc['files']['fast']==dict(bytes=fast['sizes']['fast'],sha256=fast['hashes']['fast'])
          and fast['verified']['fast'] and fast['restored']['fast']==EXPECTED,'Fast archive')
    result=validate(doc,s,read(folder,'vector.json'),followup)
    if verbose:print(json.dumps(result,indent=2))
    return result


if __name__=='__main__':
    audit()
    audit(followup=True)
