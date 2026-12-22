#!/bin/bash
set -euo pipefail
cd "$1"
mkdir -p out
function render_paper_views {
  blender -b -t 6 --python-exit-code 1 -P ../render.py -- "$@" > "out/$4.log" 2>&1
}
render_paper_views 34 1680 1120 hero
convert out/hero.png -quality 91 Preview.jpg
render_paper_views 15 1200 800 detail rear first view
for shot in detail rear first view; do convert "out/$shot.png" -quality 86 "$shot.jpg"; done
render_paper_views 4 1080 720 movie
ffmpeg -nostdin -hide_banner -loglevel error -y -framerate 20 -i out/v%03d.png -loop 1 -framerate 20 -t 2 -i Preview.jpg -loop 1 -framerate 20 -t 2 -i detail.jpg -filter_complex "[0:v]hqdn3d=4:3:5:4,format=yuv420p,setsar=1,split=2[f][r];[r]reverse,setpts=PTS-STARTPTS[end];[1:v]scale=1080:720:in_range=full:out_range=tv,format=yuv420p,setsar=1[hero];[2:v]scale=1080:720:in_range=full:out_range=tv,format=yuv420p,setsar=1[detail];[f][hero][detail][end]concat=n=4:v=1:a=0,settb=1/20,setpts=N,format=yuv420p[final]" -map "[final]" -r 20 -threads 4 -c:v libx264 -crf 24 -preset slow -pix_fmt yuv420p -movflags +faststart Fold.mp4
ffprobe -v error -count_frames -show_entries stream=codec_name,nb_read_frames,nb_frames,duration,width,height,pix_fmt Fold.mp4
ffmpeg -v error -xerror -i Fold.mp4 -f null -
