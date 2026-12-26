"""Fetch a pinned, checksum-verified public reference and load only data files."""
from pathlib import Path
import hashlib
import subprocess

MODEL = "HuggingFaceTB/SmolLM2-135M"
REV = "93efa2f097d58c2a74874c7e644dbc9b0cee75a2"
SHA256 = "80521b40281d6ce74e35c9282c22539e75aa0ac8578892b2a59955ef78d55da1"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def download(root):
    root = Path(root)
    root.mkdir(exist_ok=True, parents=True)
    for name in ("config.json", "tokenizer.json", "model.safetensors"):
        dest = root / name
        if not dest.exists():
            part = dest.with_suffix(".part")
            subprocess.run(["curl", "-fsSL", "--proto", "=https", "--retry", "3",
                            "--max-time", "150", "-o", str(part),
                            f"https://huggingface.co/{MODEL}/resolve/{REV}/{name}"], check=True)
            part.replace(dest)
    if digest(root / "model.safetensors") != SHA256:
        raise ValueError("Unexpected weights checksum")
    return root


def load(root):
    from transformers import LlamaForCausalLM
    from tokenizers import Tokenizer
    import torch

    root = download(root)
    tok = Tokenizer.from_file(str(root / "tokenizer.json"))
    model, info = LlamaForCausalLM.from_pretrained(
        str(root), local_files_only=True, use_safetensors=True, dtype=torch.float32,
        attn_implementation="eager", output_loading_info=True)
    if any(info.get(k) for k in ("missing_keys", "unexpected_keys", "mismatched_keys", "error_msgs")):
        raise ValueError(str(info))
    if model.lm_head.weight is not model.model.embed_tokens.weight:
        raise ValueError("Expected a tied embedding and language model head")
    return model.eval().requires_grad_(False), tok


if __name__ == "__main__":
    import torch

    model, tok = load(".cache/smol")
    ids = torch.tensor([tok.encode("The capital of France is", add_special_tokens=False).ids])
    logits = model(ids, use_cache=False).logits[:, -1, :]
    assert torch.isfinite(logits).all()
    print(MODEL, REV, "unique parameters", sum(p.numel() for p in model.parameters()))
    print("Reference next token", repr(tok.decode([logits.argmax().item()])))
