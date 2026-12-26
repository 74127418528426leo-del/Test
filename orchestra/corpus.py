"""Reproducible, non-overlapping WikiText-2 windows with separate split roles."""
import hashlib
from pathlib import Path
import subprocess
import numpy as np
from reference import digest

DATA_REV = "b08601e04326c79dfdd32d625aee71d232d685c3"
HASHES = {
    "train": "e83889baabc497075506f91975be5fac0d45c5290b6b20582c8cd1e853d0c9f7",
    "validation": "204929b7ff9d6184953f867dedb860e40aa69c078fc1e54b3baaa8fb28511c4c",
    "test": "5f1bea067869d04849c0f975a2b29c4ff47d867f484f5010ea5e861eab246d91",
}
WIDTH = 129


def sample(rows, tok, split, count, seed=824):
    # Draw distinct paragraphs before taking any tokens. Skip short fragments.
    rows = list(dict.fromkeys(line for line in rows if line and len(line) >= 350))
    rng = np.random.default_rng(seed)
    result = []
    for idx in rng.permutation(len(rows)):
        ids = tok.encode(rows[idx], add_special_tokens=False).ids
        if len(ids) >= WIDTH:
            start = int(rng.integers(0, len(ids)-WIDTH+1))
            result.append(ids[start:start+WIDTH])
            if len(result) == count:
                x = np.array(result, dtype="<i8")
                print(split, x.shape, hashlib.sha256(x.tobytes()).hexdigest())
                return x
    raise ValueError("Insufficient distinct long paragraphs")


def windows(tok, split, count, root=".cache"):
    import pyarrow.parquet as pq

    sha = HASHES[split]
    dest = Path(root) / (split + ".parquet")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        url = (f"https://huggingface.co/datasets/Salesforce/wikitext/resolve/{DATA_REV}/"
               f"wikitext-2-raw-v1/{split}-00000-of-00001.parquet")
        subprocess.run(["curl", "-fsSL", "--proto", "=https", "--retry", "3",
                        "--max-time", "90", "-o", str(dest), url], check=True)
    if digest(dest) != sha:
        raise ValueError("Dataset checksum mismatch for " + split)
    return sample(pq.read_table(dest, columns=["text"])["text"].to_pylist(), tok, split, count)


def disjoint(*splits):
    seen = set()
    for rows in splits:
        for row in rows:
            key = tuple(row)
            if key in seen:
                raise ValueError("repeated evaluation window")
            seen.add(key)
