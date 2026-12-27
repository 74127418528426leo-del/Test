"""Run the pinned SmolLM2 package offline. Verify every original byte before use."""
import argparse
import ctypes
import hashlib
import os
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import weights


HEADER_SHA256="8df07d8c3eecdbd18af25d05f43a6768a859d98afd2ae459228bd8f4d39a3c49"
TILE_ROOT="17ea8ec2e9c491a5777d316926648f3982f2394c9d71ea14187d5fb0e50e6c76"
RESIDENT=("strict-whole","strict-stripe","strict-parallel")


def verified_metadata(path):
    """Verify all header fields and both model metadata files before tokenization.
    The selected reader must verify the weights before returning any prediction.
    """
    with path.open("rb") as f:
        _,meta=weights.directory(f)
    if hashlib.sha256(meta["header"]).hexdigest()!=HEADER_SHA256:
        raise ValueError("wrong original header")
    return meta["tokenizer.json"]


def verify_file(path,threads=1):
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
        def expand(entry):
            _,_,count,size,pos=entry
            packed=os.pread(src.fileno(),size,pos)
            raw=ctypes.create_string_buffer(count*2)
            if len(packed)!=size or dll.expand_tile(packed,size,raw,count)!=0:
                raise ValueError("undecodable archive block")
            return raw
        if not 1<=threads<=16:
            raise ValueError("choose 1 to 16 threads")
        ordered=sorted(index,key=offset)
        if threads==1:
            for entry in ordered:
                check.update(expand(entry))
        else:
            from concurrent.futures import ThreadPoolExecutor
            from collections import deque
            # Bound decoded bytes awaiting the ordered digest.
            jobs=min(threads,4)
            with ThreadPoolExecutor(jobs) as pool:
                todo=deque()
                for entry in ordered:
                    todo.append(pool.submit(expand,entry))
                    if len(todo)>=jobs+1:
                        check.update(todo.popleft().result())
                while todo:
                    check.update(todo.popleft().result())
        if check.hexdigest()!=weights.EXPECTED[weights.WEIGHTS]:
            raise ValueError("original weight digest does not match")
        return meta["tokenizer.json"]


def reference_tokens(path,ids,count,workers=1):
    # Preserve the original computation for applications sensitive to rounding.
    import torch
    import reference
    with TemporaryDirectory() as tmp,torch.inference_mode():
        folder=Path(tmp)/"original"
        if workers==1:
            weights.restore(path,folder)
        else:
            from storage.restore_parallel import restore
            restore(path,folder,workers)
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


def aligned_tokens(path,ids,count,mode,threads=1,*,verify_resident=False):
    kinds={"strict":"packed","strict-bf16":"bf16","strict-stream":"stream",
           "strict-fused":"fused","strict-prefix":"prefix","strict-whole":"whole","strict-tiled":"tiled","strict-window":"window",
           "strict-stripe":"stripe","strict-parallel":"parallel","strict-paged":"paged"}
    engine=weights.HOME/"strict/engine"
    if not engine.is_file():
        raise RuntimeError("Build the exact-order reader with python strict/build.py")
    if not 1<=threads<=16:
        raise ValueError("choose 1 to 16 threads")
    if mode in ("strict-whole","strict-stripe","strict-parallel","strict-paged") and not 1<=len(ids)<=512:
        raise ValueError("whole-prompt mode supports 1 to 512 input tokens. Use reference for longer prompts.")
    if mode in ("strict-stream","strict-window","strict-paged"):
        # Re-decoding entropy-coded weights for each token is prohibitively slow.
        with path.open("rb") as f:
            index,_=weights.directory(f)
            for _,_,n,size,off in index:
                f.seek(off+size-1)
                if n>576 and f.read(1)!=b"\x02":
                    raise ValueError("the streaming readers require the fast archive")
    with TemporaryDirectory() as tmp:
        inputs=Path(tmp)/"input.txt"
        inputs.write_text(" ".join(map(str,ids))+"\n")
        argv=[engine,kinds[mode],path,inputs,str(count),"0","-",str(threads)]
        env=dict(os.environ,OMP_NUM_THREADS=str(threads),MKL_NUM_THREADS=str(threads))
        if verify_resident:
            if mode not in RESIDENT:
                raise ValueError("unsupported resident verification")
            argv.append("--verify-resident")
        out=json.loads(subprocess.check_output(argv,text=True,env=env))
    if verify_resident and out.get("verified_root")!=TILE_ROOT:
        raise ValueError("worker did not confirm the original weights")
    result=out["samples"][0]["ids"]
    if len(result)!=count or any(type(v) is not int or not 0<=v<49152 for v in result):
        raise ValueError("invalid token stream")
    return result


def visible(tokens):
    return tokens[:tokens.index(0)] if 0 in tokens else tokens


def checked_tokens(path,ids,count,threads=1):
    """A correctness check, charged for both evaluations. Never emit a draft."""
    try:
        draft="strict-whole" if len(ids)<=512 else "strict"
        attempt=visible(aligned_tokens(path,ids,count,draft,threads))
    except (OSError,RuntimeError,ValueError,subprocess.CalledProcessError):
        attempt=None
    source=visible(reference_tokens(path,ids,count))
    if attempt!=source:
        print("Using the original prediction. The candidate differed or was unavailable.",file=sys.stderr)
    else:
        print("All visible token IDs agree with the original generation.",file=sys.stderr)
    return source


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("prompt",nargs="?")
    cli.add_argument("--mode",choices=("reference","checked","strict","strict-bf16","strict-stream","strict-fused","strict-whole","strict-prefix","strict-tiled","strict-window","strict-stripe","strict-parallel","strict-paged","packed","stream","bf16","dense"),default="reference")
    cli.add_argument("--threads",type=int,default=1,help="strict reader threads or reference restoration workers")
    cli.add_argument("--tokens",type=int,default=32)
    cli.add_argument("--verify-only",action="store_true")
    args=cli.parse_args()
    if args.verify_only:
        verify_file(args.archive,args.threads)
        print("Verified original weights, tokenizer and configuration.")
        raise SystemExit(0)
    if not args.prompt or not 1<=args.tokens<=512:
        cli.error("provide text and choose a length of 1 to 512 tokens")
    # Avoid decoding all matrices twice. The reference restores and checks
    # the complete original files. Resident readers check each decoded tile
    # during loading. Other modes use the full preflight as before.
    if args.mode=="reference" or args.mode in RESIDENT:
        verified=verified_metadata(args.archive)
    else:
        verified=verify_file(args.archive,args.threads)
    from tokenizers import Tokenizer
    tok=Tokenizer.from_str(verified.decode())
    original=tok.encode(args.prompt,add_special_tokens=False).ids
    if not original or len(original)+args.tokens>8192:
        cli.error("use a nonempty input and stay within the 8,192-token context")
    if args.mode in ("strict-whole","strict-stripe","strict-parallel","strict-paged") and len(original)>512:
        cli.error("whole-prompt readers support up to 512 prompt tokens. Use reference for longer prompts.")
    if not 1<=args.threads<=16:
        cli.error("choose 1 to 16 threads")
    if args.mode=="reference":
        more=reference_tokens(args.archive,original,args.tokens,args.threads)
    elif args.mode=="checked":
        more=checked_tokens(args.archive,original,args.tokens,args.threads)
    elif args.mode.startswith("strict"):
        more=aligned_tokens(args.archive,original,args.tokens,args.mode,args.threads,
                            verify_resident=args.mode in RESIDENT)
    else:
        more=native_tokens(args.archive,original,args.tokens,args.mode)
    print(tok.decode(original+visible(more)))
