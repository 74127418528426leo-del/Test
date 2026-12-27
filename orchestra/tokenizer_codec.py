"""Lossless representation of a causal, ordered string-pair BPE vocabulary."""
import json
import lzma
import struct

MAGIC=b'ORCBPE01'
LIMIT=4*1024*1024
HEADER=struct.Struct('<II')


def encode(data):
    root=json.loads(data)
    model=root['model']
    vocab=model['vocab']
    merges=model.pop('merges')
    if model.get('type')!='BPE' or len(vocab)>65536 or len(merges)>=len(vocab):
        raise ValueError('unsupported tokenizer')
    if list(vocab.values())!=list(range(len(vocab))):
        raise ValueError('vocabulary IDs must be consecutive')
    base=len(vocab)-len(merges)
    model['vocab']=list(vocab)[:base]
    stub=json.dumps(root,ensure_ascii=False,separators=(',',':')).encode()
    raw=bytearray(4*len(merges))
    for j,pair in enumerate(merges):
        left,right=pair.split(' ')
        if vocab.get(left+right)!=base+j or max(vocab[left],vocab[right])>=base+j:
            raise ValueError('vocabulary does not follow merge order')
        for side,index in enumerate([vocab[left],vocab[right]]):
            raw[(side*2)*len(merges)+j]=index&255
            raw[(side*2+1)*len(merges)+j]=index>>8
    result=MAGIC+lzma.compress(HEADER.pack(len(stub),len(merges))+stub+raw,preset=6)
    if decode(result)!=data:raise ValueError('source formatting is not reversible')
    return result


def decode(packet):
    if not packet.startswith(MAGIC):raise ValueError('tokenizer marker')
    dec=lzma.LZMADecompressor(memlimit=32*1024*1024)
    try:
        payload=dec.decompress(packet[len(MAGIC):],LIMIT)
    except lzma.LZMAError as e:
        raise ValueError('invalid tokenizer data') from e
    if not dec.eof or dec.unused_data or len(payload)<HEADER.size:
        raise ValueError('truncated or trailing data')
    size,n=HEADER.unpack_from(payload)
    offset=HEADER.size+size
    if offset+4*n!=len(payload) or size>65536 or n>65535:
        raise ValueError('invalid merge count')
    root=json.loads(payload[HEADER.size:offset])
    model=root['model']
    tokens=model['vocab']
    if (model.get('type')!='BPE' or not isinstance(tokens,list) or not tokens
        or n+len(tokens)>65536 or not all(isinstance(t,str) and 0<len(t)<=256 for t in tokens)):
        raise ValueError('invalid base vocabulary')
    if len(set(tokens))!=len(tokens):raise ValueError('duplicate base IDs')
    pairs=[]
    data=payload[offset:]
    used=0
    for j in range(n):
        a=data[j]|(data[n+j]<<8)
        b=data[2*n+j]|(data[3*n+j]<<8)
        if max(a,b)>=len(tokens):raise ValueError('noncausal merge')
        word=tokens[a]+tokens[b]
        used+=len(word.encode())
        if len(word)>256 or used>LIMIT:raise ValueError('expansion too large')
        tokens.append(word)
        pairs.append(tokens[a]+' '+tokens[b])
    model['vocab']={s:i for i,s in enumerate(tokens)}
    if len(model['vocab'])!=len(tokens):raise ValueError('duplicate token')
    model['merges']=pairs
    result=json.dumps(root,ensure_ascii=False,indent=2).encode()
    if len(result)>LIMIT:raise ValueError('metadata too large')
    return result
