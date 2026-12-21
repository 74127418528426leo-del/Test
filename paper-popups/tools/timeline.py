"""Assemble the rendered RGB frames. Invoke from inside a fresh design copy."""
import sys
from pathlib import Path
from subprocess import run

if len(sys.argv)!=2 or sys.argv[1] not in ('riviera','rosewater'):
    raise SystemExit('Usage from the card directory: python ../tools/timeline.py riviera|rosewater')
car=sys.argv[1]=='riviera'
dst=Path('Moonrise_Fold.mp4' if car else 'Rosewater_Fold.mp4')
if dst.exists(): raise SystemExit(f'Move {dst} aside first')
out=Path('out')
seq=Path('seq')
seq.mkdir(exist_ok=True)
if list(seq.glob('*.png')): raise SystemExit('Use an empty seq directory')
def hold(name,n):
    target=out/('s'+name+'.png')
    run(['convert',str(out/(name+'.png')),'-resize','1080x720',str(target)],check=True)
    return [target]*n
move=[out/f'v{i:03d}.png' for i in range(97 if car else 84)]
parts=([('full',29),('dashboard',34),('wheel',25),('bay',24),('side',29)] if car else
       [('display',24),('tree',22),('bridge',22),('house',22)])
frames=hold('hero',30 if car else 27)+move
for name,n in parts: frames.extend(hold(name,n))
frames+=move[::-1]+[move[0]]*8
for i,frame in enumerate(frames):
    if not frame.is_file(): raise SystemExit('Missing '+str(frame))
    (seq/f'{i:03d}.png').symlink_to(frame.resolve())
denoise='5:4:4:3' if car else '3.2:2.5:3.2:3.1'
def encode(src,dest,denoise,crf,preset):
    run(['ffmpeg','-v','error','-nostdin','-n',*src,'-vf','hqdn3d='+denoise+',format=yuv420p',
         '-c:v','libx264','-crf',str(crf),'-preset',preset,'-movflags','+faststart',str(dest)],check=True)
encode(['-framerate','20','-i','seq/%03d.png'],dst,denoise,24 if car else 16,'medium' if car else 'fast')
if not car:
    encode(['-i',str(dst)],'Rosewater_Web.mp4','5:4:4:3',23,'medium')
print('Frames',len(frames),'bytes',dst.stat().st_size)
