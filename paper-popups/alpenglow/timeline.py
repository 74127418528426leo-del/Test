"""Encode the 97 rendered Aurora opening frames and detail holds. Run from alpenglow/."""
from pathlib import Path
import subprocess
out=Path('out'); seq=Path('seq'); dest=Path('Aurora_Fold.mp4')
if dest.exists(): raise SystemExit('Move the existing movie aside before rebuilding.')
seq.mkdir(exist_ok=True)
if any(seq.iterdir()): raise SystemExit('Use an empty seq directory.')
def hold(name,n):
    p=out/('s'+name+'.png')
    subprocess.run(['convert',str(out/(name+'.png')),'-resize','1080x720',str(p)],check=True)
    return [p]*n
opening=[out/f'v{i:03d}.png' for i in range(97)]
frames=hold('hero',30)+opening
for name,n in [('full',29),('dashboard',34),('wheel',25),('bay',24),('side',29)]:
    frames+=hold(name,n)
frames+=opening[::-1]+[opening[0]]*8
for i,p in enumerate(frames):
    if not p.is_file():raise SystemExit(f'Missing {p}')
    (seq/f'{i:03d}.png').symlink_to(p.resolve())
subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-framerate','20','-i','seq/%03d.png',
                '-vf','hqdn3d=5:4:4:3,format=yuv420p','-c:v','libx264','-crf','24',
                '-preset','medium','-movflags','+faststart',str(dest)],check=True)
print(len(frames),'frames saved to',dest)
