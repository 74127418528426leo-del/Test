"""Describe marginal byte costs for this checkpoint. This is not a universal lower bound."""
import argparse
import json
from pathlib import Path
import numpy as np
import weights
from reference import digest


def bits(a):
    freq=np.bincount(a.ravel())
    p=freq[freq>0]/a.size
    return -float((p*np.log2(p)).sum())*a.size


def describe(folder):
    if any(digest(folder/k)!=v for k,v in weights.EXPECTED.items()):
        raise ValueError("wrong reference")
    size=sum((folder/k).stat().st_size for k in weights.EXPECTED)
    costs=dict(word=0.,exponent=0.,sign_fraction=0.)
    count=0
    with (folder/weights.WEIGHTS).open("rb") as f:
        header=f.read(8)
        header+=f.read(int.from_bytes(header,"little"))
        for tensor in weights.load_header(header).values():
            a,b=tensor["data_offsets"]
            f.seek(len(header)+a)
            w=np.fromfile(f,"<u2",(b-a)//2)
            count+=w.size
            costs["word"]+=bits(w)
            costs["exponent"]+=bits((w>>7)&255)
            costs["sign_fraction"]+=bits(((w>>8)&128)|(w&127))
    return dict(parameters=count,original_bytes=size,target_bytes=size//10,
                target_bits_per_parameter=(size//10)*8/count,
                empirical_bits_per_parameter={k:v/count for k,v in costs.items()})


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    print(json.dumps(describe(cli.parse_args().source),indent=2))
