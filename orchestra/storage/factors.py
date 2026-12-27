"""Count exact bytes for SVD proposals after including all recovery information."""
import argparse
from pathlib import Path
import ctypes
import json
import math
import sys
import struct
import zlib
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import weights
from reference import digest
from run import verify_file


def signed_code(w):
    # Monotone unsigned integer ordering of finite BF16, including signed zero.
    return w^np.where(w&0x8000,0xffff,0x8000).astype('<u2')


def words(v):
    return v^np.where(v&0x8000,0x8000,0xffff).astype('<u2')


def delta(w,p):
    gap=(signed_code(w)-signed_code(p)).view('<i2').astype('<i4')
    return ((gap<<1)^(gap>>31)).astype('<u2')


def undo(v,p):
    gap=(v.astype('<i4')>>1)^-(v.astype('<i4')&1)
    return words(signed_code(p)+gap.astype('<u2'))


def decomposition(w):
    # Compute right singular directions in the smaller dimension.
    # The inverse never uses a matrix decomposition.
    x=(w.astype('<u4')<<16).view('<f4').astype('<f8')
    if not np.isfinite(x).all():raise ValueError('non-finite source')
    if len(x)<x.shape[1]:
        u=np.linalg.eigh(x@x.T)[1][:,::-1]
        return u,u.T@x
    v=np.linalg.eigh(x.T@x)[1][:,::-1]
    return x@v,v.T


def factors(a,b,r):
    l=a[:,:r]
    t=b[:r]
    ls=np.maximum(np.abs(l).max(axis=0),1e-24)/127
    rs=np.maximum(np.abs(t).max(axis=1),1e-24)/127
    g=np.rint((ls*rs)*2**30)
    if g.max()>2**31-1:raise ValueError('factor scale')
    payload=(struct.pack('<H',r)+g.astype('<u4').tobytes()+
             np.rint(l/ls).astype('i1').tobytes()+np.rint(t/rs[:,None]).astype('i1').tobytes())
    # Use the shorter representation, counting the format byte.
    compressed=zlib.compress(payload,1)
    return b'Z'+compressed if len(compressed)<len(payload) else b'R'+payload


def prediction(data,h,w):
    if data[:1] not in (b'R',b'Z'):raise ValueError('encoding')
    raw=zlib.decompress(data[1:]) if data[0]==90 else data[1:]
    rank,=struct.unpack_from('<H',raw)
    if rank<1 or rank>min(h,w) or len(raw)!=2+rank*(4+h+w):
        raise ValueError('invalid dimensions')
    g=np.frombuffer(raw,'<u4',count=rank,offset=2).astype('f8')
    if int(g.sum())*128**2>=2**53:raise ValueError('integer sum outside FP64')
    offset=2+4*rank
    l=np.frombuffer(raw,'i1',count=h*rank,offset=offset).reshape(h,rank)
    r=np.frombuffer(raw,'i1',offset=offset+h*rank).reshape(rank,w)
    # All multiplicands, products and partial sums are exact integers in FP64.
    scaled=((l*g)@r.astype('f8'))*(2.**-30)
    return (scaled.astype('<f4').view('<u4')>>16).astype('<u2')


def roundtrip(w,p,kind,lib):
    transform=delta(w,p) if kind=='distance' else np.bitwise_xor(w,p)
    z=np.ascontiguousarray(transform).ravel()
    total=0
    for start in range(0,z.size,576*1024):
        part=z[start:start+576*1024]
        packet=ctypes.create_string_buffer(2*part.size+1)
        size=lib.compress_tile(part.ctypes.data,part.size,packet,1)
        if size<=0:raise RuntimeError('encoding failure')
        # Reuse this array for the decoded correction.
        part.fill(0)
        if lib.expand_tile(packet,size,part.ctypes.data,part.size)!=0:
            raise ValueError('corrupt correction')
        total+=4+size
    restored=undo(z.reshape(w.shape),p) if kind=='distance' else np.bitwise_xor(z.reshape(w.shape),p)
    if restored.tobytes()!=w.tobytes():raise ValueError('lost weight')
    return total


def sweep(folder,archive):
    if any(digest(folder/f)!=h for f,h in weights.EXPECTED.items()):
        raise ValueError('unexpected source')
    verify_file(archive)
    with archive.open('rb') as f:
        entries,meta=weights.directory(f)
    field=weights.load_header(meta['header'])
    lib=weights.codec()
    labels=['rank1','rank4','budget']
    detail={}
    for key,shape in weights.inventory().items():
        if len(shape)!=2:continue
        h,w=shape
        ref=sum(size for k,_,_,size,_ in entries if key==k)
        raw=np.memmap(folder/weights.WEIGHTS,'<u2',mode='r',
             offset=len(meta['header'])+field[key]['data_offsets'][0],shape=(h,w))
        a,b=decomposition(raw)
        record={'adaptive':ref,'words':h*w}
        for label,r in zip(labels,[1,4,max(1,(h*w)//(5*(h+w+4)))],strict=True):
            payload=factors(a,b,r)
            pred=prediction(payload,h,w)
            diff=int(np.count_nonzero(pred!=raw))
            costs={mode:roundtrip(raw,pred,mode,lib) for mode in ('xor','distance')}
            # One mode byte, four bytes for the factor length and length-prefixed corrections.
            record[label]=[r,len(payload),diff,costs['xor'],costs['distance'],5+len(payload)+min(costs.values())]
            del pred
        detail[key]=record
        if len(detail)%25==0:print('verified',len(detail),'matrices',file=sys.stderr,flush=True)
    common=archive.stat().st_size-sum(d['adaptive'] for d in detail.values())
    summary={}
    for label in labels:
        rows=[d[label] for d in detail.values()]
        summary[label]=dict(factors=sum(d[1] for d in rows),different=sum(d[2] for d in rows),
            xor=sum(d[3] for d in rows),distance=sum(d[4] for d in rows),
            best_residual=sum(min(d[3],d[4]) for d in rows),projected_bytes=common+sum(d[5] for d in rows),
            better_matrices=sum(d[label][5]<d['adaptive'] for d in detail.values()))
    best=common+sum(min([d['adaptive']]+[d[label][5] for label in labels]) for d in detail.values())
    return dict(source=weights.EXPECTED[weights.WEIGHTS],archive=digest(archive),
          baseline_bytes=archive.stat().st_size,unchanged_bytes=common,matrices=len(detail),
          verified_roundtrips=len(detail)*len(labels)*2,
          matrix_words=sum(d['words'] for d in detail.values()),summary=summary,
          oracle_bytes_before_selection_table=best,records=detail)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('model',type=Path)
    cli.add_argument('archive',type=Path)
    a=cli.parse_args()
    print(json.dumps(sweep(a.model,a.archive),separators=(',',':')))
