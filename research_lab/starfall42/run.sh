#!/usr/bin/env bash
set -euo pipefail
: "${SHOT:?}" "${HALF:?}"
lab=research_lab/starfall42
old=research_lab/starfall30
reset=0
: > work/list.txt
for ((k=0;k<5;k++)); do
  beat=$((5*HALF+k))
  if (( k==0 || k==2 || k==4 || reset==1 )); then
    python "$old/plan.py" init "$SHOT" 0
    python research_lab/starfall42/frame.py "$beat"
    cp work/reference.png work/original.png
    echo "$beat" > work/anchor
    reset=0
  fi
  python "$old/plan.py" plan "$SHOT" "$((beat/2))" "$((beat%2))"
  if [[ ${TEST_ONLY:-0} == 1 ]]; then
    python research_lab/starfall41/fixture.py
  else
    (cd work && rm -f scene.npy && sd/sd-cli -M dgl --script sample.dgl --check && timeout 60m sd/sd-cli -M dgl --script sample.dgl -t 4 --backend cpu --tensor latent scene.npy)
    PYTHONPATH=research_lab/video4 python "$lab/decode.py"
  fi
  size=$(python -c 'import json;m=json.load(open("work/meta.json"));print(m["w"],m["h"],sep="x")')
  python "$lab/finish.py" "$SHOT" | ffmpeg -loglevel error -y -filter_complex_threads 2 -f rawvideo -s "$size" -pix_fmt bgr24 -r 30 -i - -filter_complex "[0:v]split=2[a][b];[a]scale=480:270:force_original_aspect_ratio=increase,crop=480:270,boxblur=12:2,scale=1920:1080[bg];[b]scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,format=yuv420p" -an -c:v libx264 -threads 3 -preset veryfast -crf 17 "work/$k.mp4"
  if test -e work/reject; then reset=1; fi
  echo "file '$k.mp4'" >> work/list.txt
done
out="part-$SHOT-$HALF.mp4"
ffmpeg -v error -y -f concat -safe 0 -i work/list.txt -c copy -movflags +faststart "$out"
test "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$out")" = 450
