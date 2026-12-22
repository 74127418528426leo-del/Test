"""Encode the ideal hinge simulation with explicit manual-part transitions."""
from pathlib import Path
import subprocess,os
R=Path(__file__).resolve().parent;os.chdir(R)
font=R/'fonts/dm-sans/DMSans_700Bold.ttf';serif=R/'fonts/fraunces/Fraunces_400Regular.ttf'
def txt(t,size,x,y,f=font,col='white'):
 return f"drawtext=fontfile={f}:text='{t}':fontsize={size}:fontcolor={col}:x={x}:y={y}"
def card(k,t,sub):
 return (''
  +txt(k,22,60,145,col='0xd8ad69')+','+txt(t,57,60,220,serif)+','+txt(sub,23,62,322,col='0xe9e5dd'))
def tag(t):
 return 'drawbox=x=0:y=0:w=iw:h=58:color=0x203746@0.85:t=fill,'+txt(t,22,20,15)
filters=[
 '[0:v]'+card('PAPER ENGINEERING / DIGITAL SIMULATION','Aurelia','City of Two Shores - 163,189 structural pieces')+',format=yuv420p[a]',
 '[1:v]fps=20,'+tag('Opening / linked city - removable parts off')+',format=yuv420p[b]',
 '[0:v]'+card('FULL OPENING / 180 DEGREES','Fit the removable parts','Add the end panels, five bridges and four wheels by hand.')+',format=yuv420p[c]',
 '[2:v]fps=20,'+tag('Full-open orbit / hand-fitted parts in place')+',format=yuv420p[d]',
 '[0:v]'+card('BEFORE CLOSING','Remove the loose parts','Support the walls while the two leaves close.')+',format=yuv420p[e]',
 '[3:v]reverse,fps=20,'+tag('Closing / removable parts off')+',format=yuv420p[f]',
 '[a][b][c][d][e][f]concat=n=6:v=1:a=0[out]'
]
cmd=['ffmpeg','-y','-hide_banner','-loglevel','error','-filter_complex_threads','2',
 '-f','lavfi','-i','color=c=0x203746:s=1050x788:r=20:d=2.5',
 '-framerate','10','-i','frames/open%03d.png','-framerate','10','-i','frames/orbit%03d.png',
 '-framerate','10','-i','frames/open%03d.png','-filter_complex',';'.join(filters),
 '-map','[out]','-c:v','libx264','-threads','4','-preset','slow','-crf','24',
 '-pix_fmt','yuv420p','-movflags','+faststart','output/Aurelia_Opening.mp4']
subprocess.run(cmd,check=True)
