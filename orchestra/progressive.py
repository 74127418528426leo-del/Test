"""Bit-exact, progressive BF16 storage for the pinned SmolLM2 checkpoint.

Every matrix code contains the sign, a losslessly coded exponent stream and
a sensitivity-dependent number of high fraction bits. Two refinement sets
complete the fractions. No model download or original weights during decoding.
"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile
import zlib

import numpy as np

from reference import digest, SHA256, REV

WEIGHTS = "model.safetensors"
FILES = ("config.json", "tokenizer.json", WEIGHTS)
EXPECTED = {WEIGHTS: SHA256,
            "config.json": "1d556eab73b69c7f11f64c557a2f9c6f440bd4c6b89bb2584a6b498c92603843",
            "tokenizer.json": "9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c"}
STAGES = ("base", "fine", "exact")
HOME = Path(__file__).resolve().parent


def encode_exp(exponents):
    enc = zlib.compressobj(6, strategy=zlib.Z_HUFFMAN_ONLY)
    return enc.compress(exponents.tobytes()) + enc.flush()


def planes(raw, omitted):
    """Return a whole number of bytes per plane for the aligned model dimensions."""
    w = np.frombuffer(raw, dtype="<u2")
    if w.size % 8 or not 0 <= omitted <= 5:
        raise ValueError("unaligned block or invalid precision")
    exps = ((w >> 7) & 255).astype(np.uint8)
    # Zero and subnormal words retain an exponent of zero. All bits are reversible.
    def plane(k):
        return np.packbits((w >> k) & 1, bitorder="little").tobytes()
    tail = min(1, omitted)
    streams = [plane(15)] + [plane(i) for i in range(6, -1, -1)]
    return (encode_exp(exps), b"".join(streams[:8-omitted]),
            b"".join(streams[8-omitted:8-tail]), b"".join(streams[8-tail:]))


def recover(exps, bits, n):
    if n % 8 or n <= 0 or len(bits) % (n//8):
        raise ValueError("bad plane size")
    missing = 8-len(bits)//(n//8)
    if not 0 <= missing <= 5:
        raise ValueError("bad layer count")
    dec = zlib.decompressobj()
    raw = dec.decompress(exps, n+1)
    if len(raw) != n or not dec.eof or dec.unused_data:
        raise ValueError("exponent block length")
    w = np.frombuffer(raw, np.uint8).astype("<u2") << 7
    buf = np.frombuffer(bits, np.uint8).reshape(-1, n//8)
    for block, shift in zip(buf, [15, *range(6, missing-1, -1)], strict=True):
        w |= np.unpackbits(block, bitorder="little").astype("<u2") << shift
    if missing:
        # Alternate the two central BF16 neighbors using retained parity.
        # Keep zero exponents free of midpoint bias.
        active = (w & 0x7f80) != 0
        midpoint = (1 << (missing-1)) - ((w >> missing) & 1)
        w |= np.where(active, midpoint, 0).astype("<u2")
    return w.tobytes()


def layout(header):
    tensors = json.loads(header[8:])
    offset = 0
    chunks = []
    for name, value in sorted(((k,v) for k,v in tensors.items() if k != "__metadata__"),
                              key=lambda kv: kv[1]["data_offsets"][0]):
        start,end = value["data_offsets"]
        if value["dtype"] != "BF16" or start != offset or end <= start or end > 275_000_000:
            raise ValueError("unexpected safetensors layout")
        # Chunks fit in a small decoding workspace including the large tied embedding.
        for left in range(start,end,2**21):
            chunks.append((name,left,min(end,left+2**21)))
        offset = end
    return chunks


def add(z, name, data, compress=False):
    zi = zipfile.ZipInfo(name)
    zi.compress_type = zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED
    z.writestr(zi, data)


def pack(source, path):
    src, path = Path(source), Path(path)
    hashes = {name: digest(src / name) for name in FILES}
    if hashes != EXPECTED:
        raise ValueError("wrong source")
    allocation = json.loads((HOME/"evidence/plans.json").read_text())["mixed6_repair"]
    # Protect the sensitive matrices. Leave layer norms intact at every stage.
    dropped = {4:5, 5:4, 6:3, 8:2}
    with (src/WEIGHTS).open("rb") as f, zipfile.ZipFile(path, "x") as z:
        head = f.read(8)
        head += f.read(int.from_bytes(head, "little"))
        add(z,"header",head,True)
        for name in FILES[:2]:
            add(z,name,(src/name).read_bytes(),True)
        add(z,"LICENSE",(HOME/"APACHE-2.0.txt").read_bytes(),True)
        add(z,"NOTICE",("Hugging Face, SmolLM2-135M, revision "+REV+
            ". Orchestra progressive re-encoding. Only the exact tier is bit-identical.\n"
            "https://huggingface.co/HuggingFaceTB/SmolLM2-135M\n").encode())
        add(z,"manifest.json",json.dumps(dict(version=1, sha256=hashes),sort_keys=True).encode())
        for j,(name,left,right) in enumerate(layout(head)):
            raw = f.read(right-left)
            if len(raw) != right-left:
                raise ValueError("truncated source")
            pieces = planes(raw, dropped[allocation[name]] if name in allocation else 0)
            for key, data in zip(("exp",*STAGES), pieces, strict=True):
                if data:
                    add(z, f"{key}/{j}", data)
        if f.read(1):
            raise ValueError("unexpected trailing bytes")


def subset(path, dest, level):
    """Physically remove all extra streams. Measure the standalone subset on disk."""
    if level not in STAGES:
        raise ValueError("unknown level")
    omit = set(STAGES[STAGES.index(level)+1:])
    with zipfile.ZipFile(path) as src, zipfile.ZipFile(dest,"x") as out:
        for entry in src.infolist():
            if entry.filename.partition("/")[0] not in omit:
                add(out, entry.filename, src.read(entry), entry.compress_type != 0)


def restore(path, folder, level="exact"):
    if level not in STAGES:
        raise ValueError("unknown level")
    dest = Path(folder)
    if dest.exists():
        raise FileExistsError("choose a new output directory")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as temp, zipfile.ZipFile(path) as z:
        tmp = Path(temp)
        names = set(z.namelist())
        if len(names) != len(z.infolist()) or any(i.file_size > 6_000_000 for i in z.infolist()):
            raise ValueError("bad archive members")
        meta = json.loads(z.read("manifest.json"))
        if meta["version"] != 1 or meta["sha256"] != EXPECTED:
            raise ValueError("wrong checkpoint")
        for key in (*FILES[:2], "LICENSE", "NOTICE"):
            (tmp/key).write_bytes(z.read(key))
        for key in FILES[:2]:
            if digest(tmp/key) != meta["sha256"][key]:
                raise ValueError("metadata mismatch")
        header = z.read("header")
        if int.from_bytes(header[:8], "little") != len(header)-8:
            raise ValueError("bad header length")
        with (tmp/WEIGHTS).open("xb") as out:
            out.write(header)
            for j, (name, left, right) in enumerate(layout(header)):
                n = (right-left)//2
                keys = [f"{tier}/{j}" for tier in STAGES[:STAGES.index(level)+1]]
                bits = b"".join(z.read(k) for k in keys if k in names)
                expect = 0 if n < 1024 or level == "exact" else (1 if level == "fine" else None)
                if expect is not None and len(bits) != n*(8-expect)//8:
                    raise ValueError("missing refinement data")
                out.write(recover(z.read(f"exp/{j}"), bits, n))
        if level == "exact" and digest(tmp/WEIGHTS) != SHA256:
            raise ValueError("refusing to release a nonidentical restoration")
        if level != "exact":
            with (tmp/"NOTICE").open("a") as f:
                f.write("Approximate reconstruction at level "+level+".\n")
        if dest.exists():
            raise FileExistsError(dest)
        tmp.rename(dest)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["pack", "restore", "subset"])
    cli.add_argument("source", type=Path)
    cli.add_argument("destination", type=Path)
    cli.add_argument("--level", choices=STAGES, default="exact")
    args = cli.parse_args()
    if args.action == "pack":
        if args.level != "exact":
            cli.error("pack the full model first, then use subset for smaller packages")
        pack(args.source, args.destination)
    else:
        (restore if args.action == "restore" else subset)(args.source,args.destination,args.level)
