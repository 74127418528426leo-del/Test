"""Reproduce the exact-match and restricted code-family experiment."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse,subprocess,sys,json
import numpy as np

HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME.parent))
import weights
from reference import digest
FAMILIES=['embed_tokens','q_proj','k_proj','v_proj','o_proj','up_proj','gate_proj','down_proj']

def build(exe):
    subprocess.run(['g++','-std=c++17','-O3','-Wall','-Wextra',HOME/'coverage.cpp','-o',exe],check=True)


def measure(folder,tmp,parts):
    if any(digest(folder/k)!=v for k,v in weights.EXPECTED.items()):
        raise ValueError('source digest')
    model=folder/weights.WEIGHTS
    with model.open('rb') as f:
        head=f.read(8)
        head+=f.read(int.from_bytes(head,'little'))
    fields=weights.load_header(head)
    layout=tmp/'layout'
    with layout.open('w') as out:
        print(len(head),file=out)
        for k,row in sorted(fields.items(),key=lambda pair:pair[1]['data_offsets'][0]):
            shape=row['shape']
            if len(shape)==1:shape=[1,shape[0]]
            key=k.split('.')[-2]
            # Normalization vectors share the embedding context category.
            code=FAMILIES.index(key) if key in FAMILIES else 0
            print(row['data_offsets'][0]//2,*shape,code,file=out)
    exe=tmp/'coverage'
    build(exe)
    mask=tmp/'mask'
    result=json.loads(subprocess.check_output([exe,model,layout,str(parts),mask]))
    result.update(source_sha256=weights.EXPECTED[weights.WEIGHTS],mask_sha256=digest(mask),
                  source_bytes=sum((folder/k).stat().st_size for k in weights.EXPECTED),
                  categories=['embedding_and_norms',*FAMILIES[1:]])
    result['target_bytes']=result['source_bytes']//10
    result['minimum_integer_bytes']=(result['total']['integer_bits']+7)//8
    if int(np.memmap(mask,dtype='u1',mode='r').sum())!=result['free_words']:
        raise ValueError('coverage mask')
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model',type=Path)
    parser.add_argument('--partitions',type=int,default=4,choices=range(1,33))
    a=parser.parse_args()
    with TemporaryDirectory() as td:
        print(json.dumps(measure(a.model,Path(td),a.partitions),indent=2))
