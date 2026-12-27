"""Verify recorded counts, certificate dimensions and corrective payload totals."""
import math
from pathlib import Path
from audit import read,check,equivalent
from runtime import inventory
from progressive import EXPECTED,WEIGHTS

E=Path(__file__).resolve().parent/'evidence'


def verify(folder=E):
    shapes=inventory()
    matrices={k:list(v) for k,v in shapes.items() if len(v)==2}
    parameters=sum(math.prod(v) for v in shapes.values())
    matrix_words=sum(math.prod(v) for v in matrices.values())
    profile=read(folder,'adaptive.json')
    cov=read(folder,'coverage.json')
    rank=read(folder,'rank.json')
    trial=read(folder,'factors.json')
    check(cov['source_sha256']==rank['source']==trial['source']==EXPECTED[WEIGHTS],'same checkpoint')
    check(profile['archive_sha256']==trial['archive'],'same archive')
    check(cov['source_bytes']==profile['source_bytes'] and cov['target_bytes']==profile['target_bytes'],'budget')
    check(cov['words']==parameters==profile['parameters'],'total count')
    check(cov['windows']==sum((math.prod(v)-3)*len(v) for v in shapes.values()),'scan windows')
    check(0<=cov['free_words']<=cov['free_windows']*4,'duplicate coverage')
    check(cov['duplicate_keys']*2<=cov['free_windows']<=cov['windows'],'duplicate windows')
    total=cov['total']
    for k,v in total.items():
        equivalent(v,sum(item[k] for item in cov['by_family']))
    check(total['mandatory_words']+cov['free_words']==parameters,'coverage partition')
    check(total['integer_bits']<=total['entropy_bits']<=total['prefix_bits'],'coding costs')
    check(cov['minimum_integer_bytes']==(total['integer_bits']+7)//8,'integer floor')
    check(cov['minimum_integer_bytes']>cov['target_bytes'],'restricted codec exclusion')
    check(len(matrices)==rank['total']==rank['certified']==trial['matrices']==211,'matrix count')
    check(rank['parameters']==trial['matrix_words']==matrix_words,'matrix entries')
    check(rank['modulus']==65521 and rank['scale_power']==133,'dyadic scaling')
    check(set(matrices)==set(rank['minors'])==set(trial['records']),'matrix inventory')
    factor_words=0
    for name,shape in matrices.items():
        r=rank['minors'][name]
        check(r['shape']==shape and r['order']==min(shape),'minor dimension')
        check(all(a>=0 and a+r['order']<=b for a,b in zip(r['start'],shape,strict=True)),'minor range')
        check(0<r['determinant_mod']<rank['modulus'],'nonzero minor')
        factor_words+=r['order']*sum(shape)
    check(factor_words==rank['dense_factor_entries'],'factor elements')
    records=list(trial['records'].values())
    common=profile['archive_bytes']-sum(row['adaptive'] for row in records)
    check(common==trial['unchanged_bytes'] and trial['baseline_bytes']==profile['archive_bytes'],'nonmatrix costs')
    check(set(trial['summary'])=={'rank1','rank4','budget'},'trials')
    for label,summary in trial['summary'].items():
        rows=[]
        for name,shape in matrices.items():
            rec=trial['records'][name]
            a=rec[label]
            target={'rank1':1,'rank4':4,'budget':max(1,math.prod(shape)//(5*(sum(shape)+4)))}[label]
            check(rec['words']==math.prod(shape) and a[0]==target and 0<=a[2]<=rec['words'],'factor representation')
            check(min(a[1],a[3],a[4])>0 and a[5]==5+a[1]+min(a[3],a[4]),'all payloads included')
            rows.append(a)
        expected=dict(factors=sum(r[1] for r in rows),different=sum(r[2] for r in rows),
            xor=sum(r[3] for r in rows),distance=sum(r[4] for r in rows),
            best_residual=sum(min(r[3],r[4]) for r in rows),
            projected_bytes=common+sum(r[5] for r in rows),
            better_matrices=sum(d[label][5]<d['adaptive'] for d in records))
        check(summary==expected,'correction totals')
    minimum=common+sum(min([row['adaptive']]+[row[k][5] for k in trial['summary']]) for row in records)
    check(minimum==trial['oracle_bytes_before_selection_table'],'lower envelope')
    check(trial['verified_roundtrips']==len(records)*2*len(trial['summary']),'recovery trials')
    print(f"{cov['windows']:,} windows, {total['mandatory_words']:,} mandatory words, {rank['certified']} full-rank minors.")
    print(f"{trial['verified_roundtrips']:,} matrix recoveries. Best estimated package including the prior method {minimum:,} bytes.")


if __name__=='__main__':
    verify()
