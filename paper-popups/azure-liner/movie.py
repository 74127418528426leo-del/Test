"""Encode the rendered motion and explicitly label manual panel installation."""
import subprocess,os
from pathlib import Path
R=Path(__file__).resolve().parent;os.chdir(R)
font=(R/'fonts/dm-sans/DMSans_700Bold.ttf').resolve()
serif=(R/'fonts/fraunces/Fraunces_400Regular.ttf').resolve()
def txt(text,size,x,y,f=font,col='white'):
 return f"drawtext=fontfile={f}:text='{text}':fontsize={size}:fontcolor={col}:x={x}:y={y}"
def title(kicker,title,sub):
 return (f"color=c=0x203746:s=1200x750:r=20:d=2.2,"
  "drawbox=x=70:y=212:w=90:h=4:color=0xd8ad69:t=fill,"
  +txt(kicker,23,70,160,col='0xd8ad69')+','+txt(title,64,70,260,serif)+','+txt(sub,27,72,363,col='0xe9e5dd'))
def tag(t):
 return "drawbox=x=0:y=0:w=iw:h=64:color=0x203746@0.82:t=fill,"+txt(t,25,26,17)
filters=[
 '[0:v]drawbox=x=70:y=212:w=90:h=4:color=0xd8ad69:t=fill,'+txt('PAPER ENGINEERING / 3D SIMULATION',23,70,160,col='0xd8ad69')+','+txt('Azure Meridian',64,70,260,serif)+','+txt('A folding cruise ship - 13,915 cut pieces',27,72,363,col='0xe9e5dd')+',fps=20,format=yuv420p[a]',
 '[1:v]fps=20,'+tag('01  /  Opening linkage - end panels removed')+',format=yuv420p[b]',
 title('PAPER ENGINEERING','Fit the end panels','At 180 degrees, attach the removable bow and stern panels by hand.')+',format=yuv420p[c]',
 '[2:v]fps=20,'+tag('02  /  Full-open orbit - end panels fitted')+',format=yuv420p[d]',
 title('BEFORE CLOSING','Remove the end panels','Support the walls while the rear leaf folds back.')+',format=yuv420p[e]',
 '[3:v]reverse,fps=20,'+tag('03  /  Closing linkage - end panels removed')+',format=yuv420p[f]',
 '[a][b][c][d][e][f]concat=n=6:v=1:a=0[out]'
]
cmd=['ffmpeg','-y','-hide_banner','-loglevel','error','-filter_complex_threads','2',
 '-f','lavfi','-i','color=c=0x203746:s=1200x750:r=20:d=2.2',
 '-framerate','10','-i','frames/open%03d.png','-framerate','10','-i','frames/orbit%03d.png',
 '-framerate','10','-i','frames/open%03d.png','-filter_complex',';'.join(filters),
 '-map','[out]','-c:v','libx264','-threads','3','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart','output/Azure_Liner.mp4']
subprocess.run(cmd,check=True)

