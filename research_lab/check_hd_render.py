"""Verify the larger-grid CPU integration sample without ML dependencies."""
import hashlib
import json
import statistics
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

root = Path(sys.argv[1])
plan = json.loads((root / 'video-plan.json').read_text())
mp4 = root / 'Galilee_FastWan.mp4'
stream = json.loads(subprocess.check_output([
    'ffprobe', '-v','error','-select_streams','v:0','-show_streams','-of','json',str(mp4)
]))['streams'][0]
assert (stream['width'],stream['height'],Fraction(stream['avg_frame_rate'])) == (448,800,10)
small = subprocess.check_output([
    'ffmpeg','-v','error','-xerror','-i',str(mp4),'-vf','scale=56:100',
    '-pix_fmt','gray','-f','rawvideo','-'
])
frames = [small[k:k+5600] for k in range(0,len(small),5600)]
assert len(small) == 33*5600 and len(set(frames)) == 33
contrast = statistics.median(map(statistics.pstdev,frames))
delta = statistics.median(statistics.mean(abs(p-q) for p,q in zip(a,b))
                          for a,b in zip(frames,frames[1:]))
assert contrast > 5 and delta > .25
report = dict(frames=len(frames),sha256=hashlib.sha256(mp4.read_bytes()).hexdigest(),
              median_thumbnail_contrast=contrast, median_thumbnail_delta=delta,
              width=stream['width'],height=stream['height'],seed=plan['seed'])
print(report)
(root/'quality.json').write_text(json.dumps(report,indent=2)+'\n')
