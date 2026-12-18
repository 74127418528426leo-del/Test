"""Independent video-to-latent-to-RGB diagnostic."""
import json
import time
from pathlib import Path
import numpy as np
from decoders import full_decode, preview, psnr, tiny_model

p = Path('probe')
p.mkdir(exist_ok=True)
z, full, elapsed, target = full_decode(Path('research_lab/video_example/Galilee_FastWan.mp4'))
np.save(p/'calibration.npy', z.cpu().numpy(), allow_pickle=False)
np.save(p/'reference.npy', full, allow_pickle=False)
print('full RGB PSNR',psnr(full,target),flush=True)
net = tiny_model()
t = time.monotonic()
quick = preview(net,z)
report = dict(quick_s=time.monotonic()-t,full_s=elapsed,shape=list(target.shape),
              full_db=psnr(full,target),tiny_db=psnr(quick,target),decoder_difference_db=psnr(quick,full))
print(report, flush=True)
(p/'probe.json').write_text(json.dumps(report,indent=2)+'\n')
