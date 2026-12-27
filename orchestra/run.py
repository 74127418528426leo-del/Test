"""Run the pinned SmolLM2 package offline. Verify every original byte before use."""
import argparse
import ctypes
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import weights


def verify_file(path):
    # Check recovered bytes in the original on-disk order, using bounded buffers.
    # The digest covers the safetensors header as well as all weights.
    dll=weights.codec()
    with path.open("rb") as src:
        index,meta=weights.directory(src)
        head=meta["header"]
        tensors=weights.load_header(head)
        check=hashlib.sha256(head)
        def offset(entry):
            return tensors[entry[0]]["data_offsets"][0]+entry[1]*2
        for _,_,count,size,pos in sorted(index,key=offset):
            src.seek(pos)
            packed=src.read(size)
            raw=ctypes.create_string_buffer(count*2)
            if len(packed)!=size or dll.expand_tile(packed,size,raw,count)!=0:
                raise ValueError("undecodable archive block")
            check.update(raw)
        if check.hexdigest()!=weights.EXPECTED[weights.WEIGHTS]:
            raise ValueError("original weight digest does not match")
        return meta["tokenizer.json"]


def reference_tokens(path,ids,count):
    # Preserve the original computation for applications sensitive to rounding.
    import torch
    import reference
    with TemporaryDirectory() as tmp,torch.inference_mode():
        folder=Path(tmp)/"original"
        weights.restore(path,folder)
        net,_=reference.load(folder)
        x=torch.tensor([ids])
        generated=net.generate(x,attention_mask=torch.ones_like(x),do_sample=False,max_new_tokens=count,
                               pad_token_id=net.config.eos_token_id)
        return generated[0,len(ids):].tolist()


def native_tokens(path,ids,count,mode):
    with TemporaryDirectory() as tmp:
        inputs=Path(tmp)/"input.txt"
        inputs.write_text(" ".join(map(str,ids))+"\n")
        exe=weights.HOME/"native/engine"
        out=subprocess.check_output([exe,mode,path,inputs,str(count),"0","-"],text=True)
    return json.loads(out)["ids"]


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("prompt",nargs="?")
    cli.add_argument("--mode",choices=("reference","packed","stream","bf16","dense"),default="reference")
    cli.add_argument("--tokens",type=int,default=32)
    cli.add_argument("--verify-only",action="store_true")
    args=cli.parse_args()
    verified=verify_file(args.archive)
    if args.verify_only:
        print("Verified original weights, tokenizer and configuration.")
        raise SystemExit(0)
    if not args.prompt or not 1<=args.tokens<=512:
        cli.error("provide text and choose a length of 1 to 512 tokens")
    from tokenizers import Tokenizer
    tok=Tokenizer.from_str(verified.decode())
    original=tok.encode(args.prompt,add_special_tokens=False).ids
    if not original or len(original)+args.tokens>8192:
        cli.error("use a nonempty input and stay within the 8,192-token context")
    more=reference_tokens(args.archive,original,args.tokens) if args.mode=="reference" else \
         native_tokens(args.archive,original,args.tokens,args.mode)
    if 0 in more:
        more=more[:more.index(0)]
    print(tok.decode(original+more))
