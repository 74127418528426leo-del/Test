"""Recover the original full-size Rosewater movie from exact, ordered parts."""
from pathlib import Path
import hashlib
root=Path(__file__).resolve().parents[1]/'rosewater'
parts=[root/'original'/f'Rosewater_Fold.mp4.part{i:02d}' for i in range(4)]
data=b''.join(p.read_bytes() for p in parts)
if len(data)!=19140216 or hashlib.sha256(data).hexdigest()!='c961c480236e6efe859cb43ed5caffac1ade481bbdabf9aa32ee92d83b8ad801':
    raise SystemExit('Missing or altered movie data. Re-fetch the four parts.')
dest=root/'Rosewater_Fold.mp4'
if dest.exists() and dest.read_bytes()!=data:
    raise SystemExit(f'Refusing to replace a different {dest}')
if not dest.exists(): dest.write_bytes(data)
print(f'Restored and verified {dest.name}')
