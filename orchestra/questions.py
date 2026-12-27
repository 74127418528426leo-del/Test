"""A bounded ARC-Easy diagnostic. All choices are scored as continuations."""
from pathlib import Path
import subprocess
import numpy as np
from reference import digest

REV = "16644173ab25fa007c815e3204a8b59a4034ba1b"
SHA = "4160597d618ae851c7eb04e281574f3f654776216ac6b6641588d64527b47177"


def questions(tok, count=192, seed=41):
    import pyarrow.parquet as pq
    dest = Path(".cache/arc.parquet")
    dest.parent.mkdir(exist_ok=True)
    url = (f"https://huggingface.co/datasets/allenai/ai2_arc/resolve/{REV}/"
           "ARC-Easy/test-00000-of-00001.parquet")
    if not dest.exists():
        subprocess.run(["curl", "-fsSL", "--proto", "=https", "--retry", "3", "--max-time", "90",
                        "-o", str(dest), url], check=True)
    if digest(dest) != SHA:
        raise ValueError("ARC checksum")
    rows = pq.read_table(dest).to_pylist()
    examples, gold, ids = [], [], []
    for idx in np.random.default_rng(seed).permutation(len(rows)):
        row = rows[idx]
        choices = row["choices"]
        if len(choices["label"]) != 4 or row["answerKey"] not in choices["label"]:
            continue
        prompt = "Question: " + row["question"].strip() + "\nAnswer:"
        prefix = tok.encode(prompt, add_special_tokens=False).ids
        for c, completion in enumerate(choices["text"]):
            suffix = tok.encode(" " + completion.strip(), add_special_tokens=False).ids
            assert suffix and len(suffix)+len(prefix) <= 2048
            examples.append((len(gold), c, prefix+suffix, len(prefix)))
        gold.append(choices["label"].index(row["answerKey"]))
        ids.append(row["id"])
        if len(gold) == count:
            break
    if len(gold) < count:
        raise ValueError("insufficient ARC questions")
    return sorted(examples, key=lambda e: len(e[2])), np.array(gold), ids


def score(model, questions):
    import torch
    examples, gold, _ = questions
    table = np.full((len(gold), 4), np.nan)
    for j in range(0, len(examples), 16):
        batch = examples[j:j+16]
        # Causal attention means right padding cannot affect the real tokens.
        x = torch.zeros((len(batch), max(len(e[2]) for e in batch)), dtype=torch.long)
        mask = torch.zeros_like(x, dtype=torch.bool)
        for i, (_, _, ids, first) in enumerate(batch):
            x[i, :len(ids)] = torch.tensor(ids)
            mask[i, first:len(ids)] = True
        hidden = model.model(x[:, :-1], use_cache=False).last_hidden_state
        active = mask[:, 1:]
        logits = model.lm_head(hidden[active])
        y = x[:, 1:][active]
        costs = torch.nn.functional.cross_entropy(logits, y, reduction="none")
        lengths = active.sum(1)
        scores = torch.zeros(len(batch)).scatter_add_(0, active.nonzero()[:, 0], costs) / lengths
        for (question, choice, _, _), value in zip(batch, scores.tolist()):
            table[question, choice] = value
    if not np.isfinite(table).all():
        raise ValueError("missing choice")
    return table.argmin(1)


def changes(gold, original, candidate):
    right, new = original == gold, candidate == gold
    effect = new.astype(float)-right.astype(float)
    indices = np.random.default_rng(901).integers(len(gold), size=(4000, len(gold)))
    bounds = np.percentile(100*effect[indices].mean(1), [2.5, 97.5])
    return {"n": len(gold), "correct": int(new.sum()), "lost": int((right & ~new).sum()),
            "gained": int((~right & new).sum()), "switches": int((candidate != original).sum()),
            "paired_ci95_pp": bounds.tolist()}
