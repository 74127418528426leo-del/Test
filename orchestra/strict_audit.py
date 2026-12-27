"""Check the arithmetic, identity checks and common thresholds of the CPU experiment."""
from pathlib import Path
import math
import statistics

from audit import check,equivalent,read
from progressive import EXPECTED

E=Path(__file__).resolve().parent/'evidence'


def rate(item,length,count):
    check(len(item['samples'])==count,'sample count')
    t=[v for s in item['samples'] for v in s['seconds']]
    check(len(t)==count and all(math.isfinite(v) and v>0 for v in t),'positive timings')
    check(all(len(s['ids'])==length for s in item['samples']),'positions per sample')
    return length/statistics.median(t)


def generated(item,gen,count):
    t=item['generation_s']
    check(len(t)==count and all(math.isfinite(v) and v>0 for v in t),'generation timings')
    check(len(item['greedy'])==gen*count,'generation count')
    return gen/statistics.median(t)


def storage(p):
    check(p['restored_bytewise'] and p['checkpoint_sha256']==EXPECTED,'source bytes')
    check(p['parameters']==134515008 and p['source_bytes']==271165812,'source size')
    check(p['archive_bytes']==sum(p['tile_bytes'].values())+p['metadata_and_index_bytes'],'index cost')
    check(p['target_bytes']==p['source_bytes']//10,'budget')
    check(p['remaining_to_remove_bytes']==p['archive_bytes']-p['target_bytes'],'gap')
    equivalent(p['target_bits_per_parameter'],8*p['target_bytes']/p['parameters'])
    equivalent(p['bits_per_parameter'],8*p['archive_bytes']/p['parameters'])
    check(sum(p['formats'].values())==319,'tile inventory')
    low=p['low_four']
    n=sum(low['counts'])
    check(n==p['parameters']==2*low['raw_bytes'],'four-bit stream')
    equivalent(low['marginal_bits'],-sum(v/n*math.log2(v/n) for v in low['counts'] if v))


def validate(doc,p,verbose=False,fusion=False,bpe=False,prefix=False):
    label="refit" if prefix else "bpe" if bpe else "adaptive"
    if prefix:
        check(bpe and fusion,'prefix plan')
        a=doc['ragged']
        check(a['lengths']==[1,2,7,9,15,17,23,43] and a['tokens']==7,'uneven prefix lengths')
        check(a['matched'] and len(bytes.fromhex(a['sha256']))==32,'boundary checks')
    storage(p)
    check(doc['original_bytes']==p['source_bytes'],'same reference size')
    check(doc['corruption_rejected'] and doc['cli']['checked_agrees'],'public launcher')
    check(doc['archives'][label]['size']==p['archive_bytes'],'archive size')
    check(doc['archives'][label]['sha256']==p['archive_sha256'],'local and runner file')
    for a in doc['archives'].values():
        check(a['restored']==EXPECTED and len(a['sha256'])==64,'all source files')
    n,m,k=doc['length'],doc['generated'],doc['samples']
    check((n,m,k,doc['repeats'])==(64,32,8,1),'test plan')
    if fusion:
        check(len(doc['runs'])==1 and doc['runs'][0]['reference']['threads']==4,'four-thread comparison')
    else:
        check(len(doc['runs'])>=1 and doc['runs'][0]['reference']['threads']==1,'single thread')
    passed=[]
    for group in doc['runs']:
        ref=group['reference']
        threads=ref['threads']
        check(len(ref['inputs'])==k and all(len(row)==n for row in ref['inputs']),'fixed inputs')
        check(len(set(tuple(row) for row in ref['inputs']))==k,'distinct samples')
        check(len(ref['sha256'])==len(ref['greedy_sha256'])==64,'reference fingerprints')
        equivalent(ref['tokens_s'],rate(ref,n,k),'reference timing')
        equivalent(ref['generated_s'],generated(ref,m,k),'generation timing')
        if not prefix:check({'packed','bf16','control'}<=set(group['results']),'comparators')
        if fusion:
            expected={'control','packed','fused','bf16'}
            if prefix:expected={'control','fused','prefix'}
            elif not bpe:expected.update(['tiled','window'])
            check(set(group['results'])==expected,'fusion sweep')
            check(all(r['reduction'] in ('separate4','fused16') for k,r in group['results'].items() if k!='control'),'BLAS order')
            if bpe:
                for mode,r in group['results'].items():
                    check(r['shared_groups']==(mode in ('fused','prefix') and not r['tiled']),'shared projections')
            else:
                check(group['results']['window']['tiled'] and group['results']['tiled']['tiled'],'tiled mode')
        for name,item in group['results'].items():
            check(threads==item['threads'] and name==item['mode'],'configuration identity')
            check(item['archive']==('fast' if name in ('stream','window') else label),'archive selection')
            equivalent(item['tokens_s'],rate(item,n,k),'token timing')
            equivalent(item['generated_s'],generated(item,m,k),'generated tokens')
            equivalent(item['speedup'],item['tokens_s']/ref['tokens_s'],'speed ratio')
            equivalent(item['generation_speedup'],item['generated_s']/ref['generated_s'],'generation ratio')
            check(item['peak_kib']>0 and item['cache_bytes']>=0,'memory sample')
            equivalent(item['peak_ratio'],ref['peak_kib']/item['peak_kib'],'peak memory')
            hits=sum(a==b for x,y in zip(ref['samples'],item['samples'],strict=True)
                     for a,b in zip(x['ids'],y['ids'],strict=True))
            continuation=sum(a==b for a,b in zip(ref['greedy'],item['greedy'],strict=True))
            check(item['top_matches']==hits and item['greedy_matches']==continuation,'token choices')
            same=True
            for field,rfield,count in [('scores','sha256',n*k),('continuation','greedy_sha256',m*k)]:
                s=item[field]
                check(s['scores']==count*49152 and 0<=s['identical']<=s['scores'],'logit count')
                eq=s['sha256']==ref[rfield]
                check(eq==(s['scores']==s['identical'])==(s['different_positions']==0),'raw score checks')
                if eq:check(s['max_delta']==0 and s['first'] is None,'zero drift')
                same=same and eq
            check(same==item['exact_test'],'test identity')
            if same:
                check(hits==n*k and continuation==m*k,'identical scores require identical choices')
            archive=doc['archives'][item['archive']]
            goals=dict(exact_weights=archive['restored']==EXPECTED,
                       size=archive['size']*10<=p['source_bytes'],
                       speed=item['speedup']>=10 and item['generation_speedup']>=10,
                       process_memory=item['peak_kib']*10<=ref['peak_kib'],
                       including_cache=10*(item['peak_kib']*1024+item['cache_bytes'])<=ref['peak_kib']*1024,
                       all_scores=same,all_choices=(hits==k*n and continuation==k*m))
            check(goals==item['tests'] and item['joint_on_sample']==all(goals.values()),'joint test')
            if all(goals.values()):passed.append(f'{threads}t/{name}')
            if verbose:
                print(f'{threads}t {name}, {item["generated_s"]:.2f} generated tokens/s, '
                      f'{item["peak_kib"]/1024:.2f} MiB, {hits+continuation}/{k*(m+n)} choices, '
                      f'{item["scores"]["identical"]+item["continuation"]["identical"]:,} equal raw scores.')
    return passed


def pilot(folder):
    doc=read(folder,'strict-pilot.json')
    check(doc['samples']==8 and doc['generated']==16 and doc['length']==64 and doc['repeats']==3,'pilot plan')
    check(doc['archives']['compact']['size']==178582740,'pilot file')
    check([r['reference']['threads'] for r in doc['runs']]==[1,4],'pilot threads')
    for group in doc['runs']:
        ref=group['reference']
        for row in [ref,*group['results'].values()]:
            durations=[t for sample in row['samples'] for t in sample['seconds']]
            check(len(durations)==24 and min(durations)>0,'pilot timing count')
            equivalent(row['tokens_s'],64/statistics.median(durations))
        for name,r in group['results'].items():
            check(r['threads']==ref['threads'] and name==r['mode'],'pilot budget')
            check(doc['archives'][r['archive']]['restored']==EXPECTED,'pilot recovery')
            equivalent(r['speedup'],r['tokens_s']/ref['tokens_s'])
            equivalent(r['peak_ratio'],ref['peak_kib']/r['peak_kib'])
            check([s['ids'] for s in r['samples']]==[s['ids'] for s in ref['samples']],'pilot choices')
            check(r['greedy']==ref['greedy'] and len(r['greedy'])==128,'pilot continuations')
            for part,key,rows in [('scores','sha256',512),('continuation','greedy_sha256',128)]:
                cmp=r[part]
                check(cmp['scores']==cmp['identical']==rows*49152,'pilot raw score count')
                check(cmp['max_delta']==0 and cmp['sha256']==ref[key],'pilot score digest')


def cross_cpu(a,b):
    # Both are the original framework. Different vendor libraries can use
    # different accumulation orders even for the same weights and token IDs.
    check(a['threads']==b['threads']==4,'CPU comparison thread count')
    check(a['inputs']==b['inputs'] and a['torch']==b['torch'] and
          a['transformers']==b['transformers'],'CPU comparison conditions')
    check(a['sha256']!=b['sha256'] and a['greedy_sha256']!=b['greedy_sha256'],'CPU score diagnostic')
    check([v['ids'] for v in a['samples']]==[v['ids'] for v in b['samples']]
          and a['greedy']==b['greedy'],'CPU choice diagnostic')


def strict(folder=E,verbose=False):
    pilot(folder)
    p=read(folder,'adaptive.json')
    first_doc=read(folder,'strict.json')
    first=validate(first_doc,p,verbose)
    sweep=validate(read(folder,'fusion.json'),p,verbose,fusion=True)
    new=read(folder,'bpe-profile.json')
    check(new['tile_bytes']==p['tile_bytes'] and new['low_four']['sha256']==p['low_four']['sha256'],'same weight streams')
    check(p['archive_bytes']-new['archive_bytes']==435844-153656,'tokenizer savings')
    second_doc=read(folder,'bpe.json')
    cross_cpu(first_doc['runs'][-1]['reference'],second_doc['runs'][0]['reference'])
    latest=validate(second_doc,new,verbose,fusion=True,bpe=True)
    opt=read(folder,'refit-profile.json')
    trace=read(folder,'refit.json')
    result=read(folder,'prefix.json')
    check(result['refit']==trace,'identical optimization on both machines')
    check(trace['parent']==new['archive_sha256'] and trace['archive']==opt['archive_sha256'],'refit chain')
    check(trace['parent_bytes']==new['archive_bytes'] and trace['archive_bytes']==opt['archive_bytes'],'refit sizes')
    check(new['low_four']['sha256']==opt['low_four']['sha256'],'low bits preserved')
    check(new['metadata_and_index_bytes']==opt['metadata_and_index_bytes'],'same overhead')
    sizes=trace['sizes']
    check(len(sizes)==319 and all(0<b<=a for a,b in sizes),'no increased packets')
    check(sum(a for a,b in sizes)==sum(new['tile_bytes'].values()),'all parent blocks')
    check(sum(b for a,b in sizes)==sum(opt['tile_bytes'].values()),'all refitted blocks')
    check(sum(a>b for a,b in sizes)==trace['smaller'],'improved blocks')
    check(trace['removed']==new['archive_bytes']-opt['archive_bytes'],'rate savings')
    last=validate(result,opt,verbose,fusion=True,bpe=True,prefix=True)
    return first+sweep+latest+last


if __name__=='__main__':
    print('Joint sample successes',strict(verbose=True))
