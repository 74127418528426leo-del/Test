"""Select the least expensive complete, verified packet for every tile."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import ctypes
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import weights
from run import verify_file
from reference import digest


def build(directory):
    so = directory / 'conditional.so'
    subprocess.run(['g++', '-std=c++17', '-O3', '-march=native', '-Wall', '-Wextra',
                    '-shared', '-fPIC', HERE / 'conditional.cpp', '-o', so], check=True)
    fn = ctypes.CDLL(str(so)).improve_tile
    fn.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_int, ctypes.c_void_p]
    fn.restype = ctypes.c_int
    return fn


def priors(key, i):
    if 'embed_tokens' in key:
        return [576, 1152, 2048] if i < 4 else [1536, 2304, 3456]
    if 'q_proj' in key or 'k_proj' in key:
        return [16, 48, 128, 256, 448, 768, 1536]
    if 'v_proj' in key:
        return [288, 1024, 4096, 16384]
    if 'o_proj' in key:
        return [288, 576, 1152, 2304]
    return [1152, 2304, 4608, 12288]


def optimize(source, destination, jobs=4, replay=False):
    plan = None
    if replay:
        plan = json.loads((HERE.parent/'evidence/conditional.json').read_text())
    if not 1 <= jobs <= 16:
        raise ValueError('need 1 to 16 workers')
    if destination.exists():
        raise FileExistsError(destination)
    verify_file(source)
    lib = weights.codec()
    with TemporaryDirectory(dir=destination.parent) as name, source.open('rb') as src:
        temp = Path(name)
        improve = build(temp)
        entries, _ = weights.directory(src)
        tail = sum(entries[-1][3:])
        def encode(arg):
            i, (key, _, count, size, offset) = arg
            old = os.pread(src.fileno(), size, offset)
            if len(old) != size:
                raise ValueError('truncated input')
            best, chosen = old, 0
            trials = []
            if old[-1] == 3:
                dst = ctypes.create_string_buffer(size)
                options = priors(key, i) if plan is None else [plan['sizes'][i][4]]
                for prior in filter(None, options):
                    n = improve(old, size, count, prior, dst)
                    if n < 0 or n >= size:
                        raise ValueError('encoder failure')
                    trials.append([prior, n or None])
                    if 0 < n < len(best):
                        best, chosen = dst.raw[:n], prior
                a, b = (ctypes.create_string_buffer(2*count) for _ in range(2))
                if (lib.expand_tile(old, size, a, count) or
                    lib.expand_tile(best, len(best), b, count) or a.raw != b.raw):
                    raise ValueError(f'packet mismatch at {i}')
            return best, [i, key.split('.')[-2], size, len(best), chosen, trials]

        result = temp / 'new.orc'
        sizes, index = [], []
        with result.open('xb') as out, ThreadPoolExecutor(jobs) as pool:
            out.write(weights.MAGIC + struct.pack('<I', len(entries)))
            out.write(bytes(len(entries)*weights.ENTRY.size))
            for packet, row in pool.map(encode, enumerate(entries)):
                count = entries[row[0]][2]
                index.append(weights.ENTRY.pack(count, len(packet), out.tell()))
                out.write(packet)
                sizes.append(row)
                if len(sizes) % 40 == 0:
                    print('Verified', len(sizes), 'packets. Saved', sum(r[2]-r[3] for r in sizes),
                          'bytes.', file=sys.stderr, flush=True)
            src.seek(tail)
            shutil.copyfileobj(src, out)
            out.seek(12)
            out.write(b''.join(index))
        if digest(source) != 'b93c8220256d535b0620b5e300ffd21d2429b65928e0fab33bcc7a69339dc6f4':
            raise ValueError('use the verified Refit parent')
        if plan is not None and digest(result) != plan['archive']:
            raise ValueError('conditional rebuild mismatch')
        os.link(result, destination)
    return dict(parent=digest(source), archive=digest(destination), sizes=sizes,
                parent_bytes=source.stat().st_size, archive_bytes=destination.stat().st_size,
                smaller=sum(s[2] > s[3] for s in sizes), trials=sum(len(s[5]) for s in sizes),
                removed=sum(s[2]-s[3] for s in sizes))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('source', type=Path)
    p.add_argument('destination', type=Path)
    p.add_argument('--jobs', type=int, default=min(4, os.cpu_count() or 1))
    p.add_argument('--replay', action='store_true', help='use previously selected prior codes')
    args = p.parse_args()
    print(json.dumps(optimize(args.source, args.destination, args.jobs, args.replay), separators=(',', ':')))
