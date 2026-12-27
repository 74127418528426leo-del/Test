"""Collect numerical fingerprints of the actual FP32 projections on this CPU."""
import json
from pathlib import Path
import numpy as np


def examples(cols):
    rng=np.random.default_rng(8554+cols)
    # Exact BF16 training-independent values and normal FP32 activations.
    x=rng.standard_normal(cols,dtype=np.float32)
    w=rng.standard_normal((192,cols),dtype=np.float32)
    w.view('u4')[:] &= np.uint32(0xffff0000)
    return x,w


def fingerprint():
    import torch
    import torch.nn.functional as F
    from transformers.models.llama import modeling_llama as llama
    torch.set_num_threads(1)
    out={'torch':torch.__version__,'capability':torch.backends.cpu.get_cpu_capability(),
         'cpu':next(line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines()
                    if line.startswith('model name'))}
    for n,shapes in [(576,[192,576,1536,49152]),(1536,[576])]:
        x,w=examples(n)
        a=torch.from_numpy(x).view(1,1,-1)
        for m in shapes:
            weight=torch.from_numpy(w).repeat(m//192,1)
            y=F.linear(a,weight).reshape(-1,192).numpy()
            if not np.array_equal(y,np.broadcast_to(y[0],y.shape)):
                raise ValueError('Row grouping changes arithmetic')
            out[str(m)+'x'+str(n)]=y[0].view('u4').tolist()
        # Treat each partial sum as a tree. Two opposite large values
        # swallow the unit inputs until their partial sums meet.
        # Each result measures how many leaves fall inside their common node.
        sizes={}
        for anchor in [0,1,2,3,15,31,64,n//2+1,n-1]:
            result=[]
            for start in range(0,n,576):
                width=min(576,n-start)
                row=torch.ones(576,n)
                row[:,anchor]=2**40
                row[torch.arange(width),torch.arange(start,start+width)]=-2**40
                sums=F.linear(torch.ones(1,1,n),row).view(-1)[:width]
                result.extend((n-sums).int().tolist())
            result[anchor]=1
            sizes[anchor]=result
        out['clusters'+str(n)]=sizes
        print('NODE',n, sizes[0][:24],sizes[0][-8:])
        # A large cancellation and a single 1 identify which lanes meet first.
        # The unit survives if it joins the two cancelling terms after they meet.
        rows=torch.zeros(576,n)
        b=torch.ones(1,1,n)
        pos=[1,2,4,8,16,32,64,128,256,512]
        if n>1024:pos+=[1024]
        triples=[(p,q) for p in pos for q in pos if p<q]
        for i,(p,q) in enumerate(triples):
            for j,(l,r,k) in enumerate([(0,p,q),(0,q,p),(p,q,0)]):
                rows[3*i+j,l]=2**40
                rows[3*i+j,r]=-2**40
                rows[3*i+j,k]=1
        hits=F.linear(b,rows).flatten()[:3*len(triples)].view(-1,3).tolist()
        out['order'+str(n)]={str(p)+'/'+str(q):row.index(1) if sum(row)==1 else -1
                             for (p,q),row in zip(triples,hits)}
    out['inv_freq']=llama.LlamaRotaryEmbedding(
        llama.LlamaConfig(hidden_size=576,num_attention_heads=9,rope_theta=100000.)
    ).inv_freq.numpy().view('u4').tolist()
    return out


if __name__=='__main__':
    root=Path('strict-out')
    root.mkdir(exist_ok=True)
    doc=fingerprint()
    (root/'probe.json').write_text(json.dumps(doc))
    print(doc['cpu'],doc['capability'],doc['order576'])
