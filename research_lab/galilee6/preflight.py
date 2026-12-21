"""Check the pinned DGL runtime and preview shape before a long generation."""
from pathlib import Path
import json
import subprocess
import torch
from decoders import tiny_model, to_pixels
from policy import ORIGINAL, SEEDS
from script import prepare,build


def validate(dgl):
    path=Path('work/probe.dgl')
    path.write_text(dgl)
    subprocess.run(['sd/sd-cli','-M','dgl','--script',path.name,'--check'],cwd='work',check=True)


@torch.inference_mode()
def test():
    decoder=tiny_model()
    shapes=set()
    for scene,seed in SEEDS.items():
        task=dict(scene=scene,seed=seed,cfg=ORIGINAL,pool=[0,1,2])
        prepare(task,'scout')
        w=Path('work')
        code=(w/'sample.dgl').read_text()
        m=json.loads((w/'action.json').read_text())
        validate(code)
        for i in range(5):
            for draft in (True,False):
                program,_=build(code,m,scene,i,draft)
                validate(program)
        h,width=m['H'],m['W']
        if (h,width) not in shapes:
            shapes.add((h,width))
            z=torch.zeros(1,9,48,h//16,width//16)
            frames=to_pixels(decoder.decode_video(z,parallel=False,show_progress_bar=False)[0])
            assert frames.shape==(33,h,width,3)
            print('Synthetic decoder shape test passed',frames.shape,flush=True)
            del frames


if __name__=='__main__':
    test()
