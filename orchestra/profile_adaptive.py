"""Audit all bytes of the adaptive SmolLM2 archive and measure its low-bit stream."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import zlib
import numpy as np

import weights
from reference import digest


def entropy(counts):
    counts=counts.astype('f8')
    p=counts[counts>0]/counts.sum()
    return -float((p*np.log2(p)).sum())


def profile(src,archive):
    if {f:digest(src/f) for f in weights.EXPECTED}!=weights.EXPECTED:
        raise ValueError('source digest')
    with TemporaryDirectory() as tmp:
        restored=Path(tmp)/'recovered'
        weights.restore(archive,restored)
        for name in weights.EXPECTED:
            with (src/name).open('rb') as a,(restored/name).open('rb') as b:
                for block in iter(lambda:a.read(1<<20),b''):
                    if b.read(len(block))!=block:
                        raise ValueError('byte comparison failed')
                if b.read(1): raise ValueError('trailing source data')
    sizes=collections.Counter()
    formats=collections.Counter()
    lowhist=np.zeros(16,dtype='i8')
    pairs=np.zeros(256,dtype='i8')
    high_low=np.zeros(65536,dtype='i8')
    low_bytes=0
    trial=zlib.compressobj(level=9)
    compressed=0
    raw_hash=hashlib.sha256()
    with archive.open('rb') as f,(src/weights.WEIGHTS).open('rb') as model:
        entries,meta=weights.directory(f)
        head=meta['header']
        inv=weights.load_header(head)
        for key,j,n,size,pos in entries:
            f.seek(pos+size-1)
            codec=f.read(1)[0]
            label={0:'literal',1:'exponent',2:'lanes',3:'adaptive',4:'conditional'}[codec]
            formats[label]+=1
            sizes[key.split('.')[-2]]+=size
            model.seek(len(head)+inv[key]['data_offsets'][0]+j*2)
            words=np.fromfile(model,'<u2',n)
            low=words&15
            lo_bytes=(low[::2]|(low[1::2]<<4)).astype('u1').tobytes()
            raw_hash.update(lo_bytes)
            low_bytes+=len(lo_bytes)
            compressed+=len(trial.compress(lo_bytes))
            lowhist+=np.bincount(low,minlength=16)
            pairs+=np.bincount(low[1:]+low[:-1]*16,minlength=256)
            high_low+=np.bincount(words,minlength=65536)
    compressed+=len(trial.flush())
    raw_size=sum((src/f).stat().st_size for f in weights.EXPECTED)
    size=archive.stat().st_size
    count=int(lowhist.sum())
    target=raw_size//10
    return dict(archive_bytes=size,source_bytes=raw_size,target_bytes=target,
        remaining_to_remove_bytes=size-target,parameters=count,bits_per_parameter=size*8/count,
        target_bits_per_parameter=target*8/count,checkpoint_sha256=weights.EXPECTED,
        archive_sha256=digest(archive),restored_bytewise=True,formats=dict(formats),
        tile_bytes=dict(sizes),metadata_and_index_bytes=size-sum(sizes.values()),
        low_four=dict(raw_bytes=low_bytes,deflate_bytes=compressed,zlib=zlib.ZLIB_RUNTIME_VERSION,
                      sha256=raw_hash.hexdigest(),counts=lowhist.tolist(),marginal_bits=entropy(lowhist),
                      given_previous_bits=entropy(pairs)-entropy(pairs.reshape(16,16).sum(axis=1)),
                      given_high_bits=entropy(high_low)-entropy(high_low.reshape(-1,16).sum(axis=1))),
        limits='Empirical marginal and conditional distributions. No lower bound on general compression.')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('source',type=Path)
    cli.add_argument('archive',type=Path)
    args=cli.parse_args()
    print(json.dumps(profile(args.source,args.archive),indent=2))
