"""Exact, standalone weight archives for SmolLM2-135M with a bounded tile size."""
import argparse
import ctypes
import hashlib
import json
import math
import lzma
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import zlib

import tokenizer_codec
from progressive import EXPECTED, WEIGHTS
from reference import digest, REV
from runtime import inventory

HOME=Path(__file__).resolve().parent
MAGIC=b"ORCHBW01"
ENTRY=struct.Struct("<IIQ")
MODES={"compact":1,"fast":2,"adaptive":3,"bpe":3}
META=("header","config.json","tokenizer.json","LICENSE","NOTICE")
LIMIT=4*1024*1024


def codec():
    lib=ctypes.CDLL(str(HOME/"native/codec.so"))
    for fn in (lib.compress_tile,lib.expand_tile):
        fn.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_void_p,ctypes.c_uint]
        fn.restype=ctypes.c_int
    return lib


def tiles():
    for k,shape in inventory().items():
        count=math.prod(shape)
        # 1024 rows per tile of the shared input and output table.
        for i in range(48 if k=="model.embed_tokens.weight" else 1):
            if k=="model.embed_tokens.weight":
                yield k, i*576*1024, 576*1024
            else:
                yield k,0,count


def load_header(raw):
    if int.from_bytes(raw[:8],"little")!=len(raw)-8:
        raise ValueError("header size")
    fields=json.loads(raw[8:])
    fields.pop("__metadata__",None)
    inv=inventory()
    if set(fields)!=set(inv):
        raise ValueError("tensor inventory")
    cursor=0
    for k,d in sorted(fields.items(),key=lambda kv:kv[1]["data_offsets"][0]):
        if d["dtype"]!="BF16" or d["shape"]!=list(inv[k]):
            raise ValueError("wrong layout")
        end=cursor+math.prod(inv[k])*2
        if d["data_offsets"]!=[cursor,end]:
            raise ValueError("offset mismatch")
        cursor=end
    return fields


def pack(folder, output, mode):
    if any(digest(folder/f)!=sha for f,sha in EXPECTED.items()):
        raise ValueError("unexpected source")
    lib=codec()
    layout=list(tiles())
    with (folder/WEIGHTS).open("rb") as stream, output.open("xb") as out:
        head=stream.read(8)
        head+=stream.read(int.from_bytes(head,"little"))
        fields=load_header(head)
        out.write(MAGIC+struct.pack("<I",len(layout)))
        out.write(bytes(len(layout)*ENTRY.size))
        entries=[]
        for k,j,n in layout:
            stream.seek(len(head)+fields[k]["data_offsets"][0]+2*j)
            raw=stream.read(n*2)
            if len(raw)!=n*2:
                raise ValueError("weight count")
            buf=ctypes.create_string_buffer(2*n+1)
            tag=4 if MODES[mode]==3 and k.endswith("down_proj.weight") else MODES[mode]
            size=lib.compress_tile(raw,n,buf,tag)
            if not 0<size<=len(buf):
                raise ValueError("encoder failed")
            entries.append(ENTRY.pack(n,size,out.tell()))
            out.write(buf.raw[:size])
        metadata=[head,(folder/"config.json").read_bytes(),(folder/"tokenizer.json").read_bytes(),
                  (HOME/"APACHE-2.0.txt").read_bytes(),
                  (f"Hugging Face SmolLM2-135M {REV}. Reversibly encoded by Orchestra.\n"
                   "https://huggingface.co/HuggingFaceTB/SmolLM2-135M\n").encode()]
        for name,data in zip(META,metadata,strict=True):
            if name=="tokenizer.json" and mode=="bpe":
                packed=tokenizer_codec.encode(data)
            elif name=="tokenizer.json" and mode=="adaptive":
                packed=lzma.compress(data,preset=6)
            else:
                packed=zlib.compress(data,9)
            out.write(struct.pack("<I",len(packed)))
            out.write(packed)
        out.seek(12)
        out.write(b"".join(entries))


def directory(f):
    layout=list(tiles())
    if f.read(12)!=MAGIC+struct.pack("<I",len(layout)):
        raise ValueError("archive signature")
    entries=[]
    cursor=12+ENTRY.size*len(layout)
    for key,j,count in layout:
        n,size,offset=ENTRY.unpack(f.read(ENTRY.size))
        if offset!=cursor or count!=n or not 0<size<=n*2+1:
            raise ValueError("invalid block table")
        entries.append((key,j,n,size,offset))
        cursor+=size
    f.seek(cursor)
    metadata={}
    for name in META:
        size,=struct.unpack("<I",f.read(4))
        if size>LIMIT:
            raise ValueError("metadata too large")
        packed=f.read(size)
        if len(packed)!=size:
            raise ValueError("truncated metadata")
        if name=="tokenizer.json" and packed.startswith(tokenizer_codec.MAGIC):
            metadata[name]=tokenizer_codec.decode(packed)
            continue
        if packed.startswith(b"\xfd7zXZ\x00"):
            dec=lzma.LZMADecompressor(memlimit=32*1024*1024)
        else:
            dec=zlib.decompressobj()
        raw=dec.decompress(packed,LIMIT)
        if not dec.eof or dec.unused_data:
            raise ValueError("malformed metadata")
        metadata[name]=raw
    if f.read(1):
        raise ValueError("trailing data")
    for k in ("config.json","tokenizer.json"):
        if hashlib.sha256(metadata[k]).hexdigest()!=EXPECTED[k]:
            raise ValueError("wrong tokenizer or config")
    return entries,metadata


def restore(archive,dest):
    """Expand in the original byte order and publish only after every digest matches."""
    if dest.exists():
        raise FileExistsError(dest)
    dest.parent.mkdir(exist_ok=True,parents=True)
    lib=codec()
    with archive.open("rb") as f, TemporaryDirectory(dir=dest.parent) as temp:
        folder=Path(temp)
        entries,metadata=directory(f)
        head=metadata.pop("header")
        fields=load_header(head)
        for name,payload in metadata.items():
            (folder/name).write_bytes(payload)
        with (folder/WEIGHTS).open("xb") as out:
            out.write(head)
            for k,j,n,size,offset in entries:
                f.seek(offset)
                packed=f.read(size)
                data=ctypes.create_string_buffer(n*2)
                if len(packed)!=size or lib.expand_tile(packed,size,data,n)!=0:
                    raise ValueError("bad tile")
                out.seek(len(head)+fields[k]["data_offsets"][0]+j*2)
                out.write(data.raw)
        if any(digest(folder/k)!=v for k,v in EXPECTED.items()):
            raise ValueError("nonidentical restoration, discarding result")
        if dest.exists():
            raise FileExistsError(dest)
        folder.rename(dest)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["pack","restore","verify"])
    p.add_argument("source",type=Path)
    p.add_argument("destination",type=Path,nargs="?")
    p.add_argument("--mode",choices=MODES,default="compact")
    args=p.parse_args()
    if args.action=="verify":
        with TemporaryDirectory() as tmp:
            restore(args.source,Path(tmp)/"model")
        print("All three source files restored exactly.",digest(args.source))
    elif args.destination is None:
        p.error("choose a new destination")
    elif args.action=="pack":
        pack(args.source,args.destination,args.mode)
        print(args.destination.stat().st_size, digest(args.destination))
    else:
        restore(args.source,args.destination)
