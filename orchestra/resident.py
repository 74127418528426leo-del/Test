"""Keep lossless weight codes in RAM and expand one projection per reference matmul."""
import ctypes
from pathlib import Path
import numpy as np


def kernel():
    fn = ctypes.CDLL(str(Path(__file__).with_name("unpack.so").resolve())).expand_bf16
    data = np.ctypeslib.ndpointer(dtype=np.uint8,flags="C_CONTIGUOUS")
    out = np.ctypeslib.ndpointer(dtype=np.float32,flags="C_CONTIGUOUS")
    fn.argtypes = [data,data,out,ctypes.c_int,ctypes.c_int]
    fn.restype = None
    return fn


class Matrix:
    def __init__(self, raw, fn):
        words = np.asarray(raw)
        if words.dtype != np.dtype("<u2") or words.ndim!=2 or not words.size or words.size%64:
            raise ValueError("aligned BF16 matrix required")
        self.shape = words.shape
        words = words.reshape(-1,64)
        # Store sign and mantissa exactly. Choose the densest 15-exponent interval.
        self.sm = ((words >> 8 & 128) | (words & 127)).astype(np.uint8)
        exp = ((words>>7) & 255).astype(np.int16)
        bins = np.bincount(exp.ravel(),minlength=256)
        self.first = int(np.convolve(bins,np.ones(15,dtype=int),mode="valid").argmax())
        e = exp-self.first
        rare = (e < 0) | (e >= 15)
        self.ids = np.flatnonzero(rare).astype(np.int32)
        self.values = words[rare].astype(np.uint32) << 16
        e[rare] = 0
        self.ex = (e[:,:32] | (e[:,32:]<<4)).astype(np.uint8)
        self.fn = fn
        self.nbytes = sum(a.nbytes for a in [self.sm,self.ex,self.ids,self.values])

    def float32(self):
        out = np.empty(self.shape, dtype=np.float32)
        self.fn(self.sm,self.ex,out,len(self.sm),self.first)
        out.view(np.uint32).ravel()[self.ids] = self.values
        return out


def open_model(path):
    import torch
    from torch import nn
    from torch.nn import functional as F
    from safetensors import safe_open
    from transformers import LlamaConfig, LlamaForCausalLM
    from transformers.models.llama.modeling_llama import LlamaRotaryEmbedding
    from progressive import EXPECTED, WEIGHTS
    from reference import digest
    from runtime import inventory

    for key, expected in EXPECTED.items():
        if digest(path/key)!=expected:
            raise ValueError("use an exact restoration of the pinned checkpoint")
    fn = kernel()

    class Projection(nn.Module):
        def __init__(self, code):
            super().__init__()
            self.code = code
            self.out_features, self.in_features = code.shape

        def forward(self, x):
            return F.linear(x,torch.from_numpy(self.code.float32()))

    config=LlamaConfig.from_json_file(str(path/"config.json"))
    config._attn_implementation="eager"
    with torch.device("meta"):
        model=LlamaForCausalLM(config)
    model.model.rotary_emb=LlamaRotaryEmbedding(config,device="cpu")
    expected=inventory()
    stats={"packed_matrices":0,"exceptions":0,"resident_weight_bytes":0,"max_scratch_bytes":0}
    with safe_open(path/WEIGHTS,framework="pt",device="cpu") as tensors:
        if set(tensors.keys()) != set(expected):
            raise ValueError("unexpected tensor names")
        for name,shape in expected.items():
            w = tensors.get_tensor(name)
            if w.dtype!=torch.bfloat16 or tuple(w.shape)!=shape:
                raise ValueError("unexpected tensor format")
            slot=name.removesuffix(".weight")
            if len(shape)==1 or name=="model.embed_tokens.weight":
                param=nn.Parameter(w.float(),requires_grad=False)
                model.get_submodule(slot).weight=param
                stats["resident_weight_bytes"]+=param.numel()*4
                continue
            code=Matrix(w.view(torch.uint16).numpy(),fn)
            if not torch.equal(torch.from_numpy(code.float32()),w.float()):
                raise ValueError("inexact projection reconstruction")
            stats["packed_matrices"]+=1
            stats["exceptions"]+=len(code.ids)
            stats["resident_weight_bytes"]+=code.nbytes
            stats["max_scratch_bytes"]=max(stats["max_scratch_bytes"],4*w.numel())
            parent,field=slot.rsplit(".",1)
            setattr(model.get_submodule(parent),field,Projection(code))
    model.lm_head.weight=model.model.embed_tokens.weight
    if any(t.is_meta for t in list(model.parameters())+list(model.buffers())):
        raise ValueError("uninitialized model state")
    return model.eval(),stats


if __name__=="__main__":
    import argparse
    from tokenizers import Tokenizer
    import torch
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    cli.add_argument("prompt")
    cli.add_argument("--tokens",type=int,default=32)
    a=cli.parse_args()
    net,info=open_model(a.folder)
    tok=Tokenizer.from_file(str(a.folder/"tokenizer.json"))
    ids=tok.encode(a.prompt,add_special_tokens=False).ids
    if not ids or not 1<=a.tokens<=512 or len(ids)+a.tokens>8192:
        cli.error("use a nonempty prompt and 1 to 512 new tokens within 8192 tokens")
    with torch.inference_mode():
        x=torch.tensor([ids])
        y=net.generate(x,attention_mask=torch.ones_like(x),do_sample=False,
                       max_new_tokens=a.tokens,pad_token_id=net.config.eos_token_id)
    print(tok.decode(y[0].tolist()))
