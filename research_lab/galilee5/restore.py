"""Lossless packing of the sparse fitted head. Reproduce the SHA of the original .npy payload."""
import base64
import hashlib
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent


def restore(folder=Path("fit")):
    src = HERE/'weights'
    info = json.loads((src/'fit.json').read_text())
    center,near,prev = np.frombuffer(base64.b64decode((src/'head.b64').read_bytes().strip(),
                                                     validate=True),'<f4').reshape(3,12,256)
    d = np.zeros((12,256,3,3,3),dtype='<f4')
    d[:,:,2,1,1],d[:,:,1,1,1] = center,prev
    for i,j in [(0,1),(2,1),(1,0),(1,2)]:
        d[:,:,2,i,j]=near
    assert hashlib.sha256(d.tobytes()).hexdigest()==info['delta_sha256']
    folder.mkdir(exist_ok=True)
    np.save(folder/'delta.npy',d,allow_pickle=False)
    (folder/'fit.json').write_text(json.dumps(info))
    return info


if __name__=='__main__':
    print('Verified',restore()['delta_sha256'])
