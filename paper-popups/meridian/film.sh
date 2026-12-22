#!/bin/bash
set -euo pipefail
# Preserve all 101 actual opening positions. The return uses these positions in reverse.
inputs=(-framerate 20 -i out/m%03d.png)
fx='[0:v]hqdn3d=4:3:5:4,format=yuv420p,setsar=1,split=2[f][r];[r]reverse,setpts=PTS-STARTPTS[end];'
chain='[f]'
i=0
for shot in Preview proofs/clock proofs/port proofs/canal proofs/sky proofs/rear proofs/all ; do
  i=$((i+1))
  inputs+=(-loop 1 -framerate 20 -t 2 -i "$shot.jpg")
  fx+="[$i:v]scale=1200:720:in_range=full:out_range=tv:flags=lanczos,format=yuv420p,setsar=1[c$i];"
  chain+="[c$i]"
done
fx+="$chain[end]concat=n=9:v=1:a=0,settb=1/20,setpts=N,format=yuv420p[final]"
ffmpeg -nostdin -hide_banner -loglevel error -y "${inputs[@]}" -filter_complex "$fx" -map "[final]" -r 20 -threads 6 -c:v libx264 -crf 22 -preset slow -pix_fmt yuv420p -movflags +faststart out/Meridian.mp4
ffprobe -v error -count_frames -show_entries stream=codec_name,nb_read_frames,nb_frames,duration,width,height,pix_fmt -of json out/Meridian.mp4 | tee tmp/video.json
ffmpeg -v error -xerror -i out/Meridian.mp4 -f null -
ffmpeg -loglevel error -y -i out/Meridian.mp4 -vf "select='eq(n,481)'" -frames:v 1 tmp/last.png
python - <<'PY'
import json
v,=json.load(open('tmp/video.json'))['streams']
assert int(v['nb_read_frames'])==int(v['nb_frames'])==482
PY
# Smaller, frame-for-frame GitHub copy. Keep the full-resolution master for direct download.
ffmpeg -nostdin -v error -y -i out/Meridian.mp4 -vf scale=960:576:flags=lanczos -c:v libx264 -crf 25 -preset slow -pix_fmt yuv420p -movflags +faststart Fold.mp4
ffprobe -v error -count_frames -show_entries stream=codec_name,nb_read_frames,nb_frames,duration,width,height,pix_fmt -of json Fold.mp4
ffmpeg -v error -xerror -i Fold.mp4 -f null -
