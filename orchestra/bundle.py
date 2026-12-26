"""Portable, fixed-overhead packages. Load them with a standard CPU Llama model."""
import json
from pathlib import Path
import zipfile

import torch
import codec
import reference


def members(model):
    return {"weights/"+name: p for name, p in model.named_parameters()}


def write(path, model, plan, grams, source):
    notice = (f"Based on {reference.MODEL} revision {reference.REV}, Hugging Face Smol Models.\n"
              "Modified by Orchestra. Grouped quantization of matrix weights.\n"
              "See https://huggingface.co/HuggingFaceTB/SmolLM2-135M for model limitations.\n")
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_STORED) as z:
        def add(name, payload):
            z.writestr(zipfile.ZipInfo(name), payload)
        for item in ["config.json", "tokenizer.json"]:
            add(item, (source / item).read_bytes())
        add("LICENSE", Path(__file__).with_name("APACHE-2.0.txt").read_bytes())
        add("NOTICE", notice.encode())
        for name, param in model.named_parameters():
            upper = codec.factor(grams[name]) if name in grams else None
            bits = plan[name] if param.ndim == 2 else 0
            add("weights/"+name, codec.encode(param.detach().numpy(), bits, upper))


@torch.no_grad()
def apply(model, path):
    weights = members(model)
    with zipfile.ZipFile(path) as z:
        expected = set(weights) | {"LICENSE", "NOTICE", "config.json", "tokenizer.json"}
        if set(z.namelist()) != expected or len(z.namelist()) != len(expected):
            raise ValueError("Unexpected bundle inventory")
        for name, tensor in weights.items():
            item = z.getinfo(name)
            if item.compress_type != zipfile.ZIP_STORED or item.file_size > tensor.numel()*4 + 9:
                raise ValueError("Unexpected tensor payload")
            tensor.copy_(torch.from_numpy(codec.decode(z.read(name), tensor.shape)))
    return model


def load(path):
    from tokenizers import Tokenizer
    from transformers import LlamaConfig, LlamaForCausalLM
    with zipfile.ZipFile(path) as z:
        config = LlamaConfig(**json.loads(z.read("config.json")))
        tok = Tokenizer.from_str(z.read("tokenizer.json").decode())
    config._attn_implementation = "eager"
    net = LlamaForCausalLM(config).float().eval().requires_grad_(False)
    if net.lm_head.weight is not net.model.embed_tokens.weight:
        raise ValueError("missing weight tie")
    return apply(net, path), tok


if __name__ == "__main__":
    import argparse

    cli = argparse.ArgumentParser(description="Local greedy continuation from an Orchestra archive.")
    cli.add_argument("archive", type=Path)
    cli.add_argument("prompt")
    cli.add_argument("--tokens", type=int, default=32)
    args = cli.parse_args()
    net, tok = load(args.archive)
    ids = tok.encode(args.prompt, add_special_tokens=False).ids
    if not ids or not 1 <= args.tokens <= 256 or len(ids)+args.tokens > net.config.max_position_embeddings:
        cli.error("Use a nonempty prompt and 1 to 256 new tokens within the context limit.")
    x = torch.tensor([ids])
    with torch.inference_mode():
        out = net.generate(x, attention_mask=torch.ones_like(x), do_sample=False,
                           max_new_tokens=args.tokens, pad_token_id=net.config.eos_token_id)
    print(tok.decode(out[0].tolist()))
