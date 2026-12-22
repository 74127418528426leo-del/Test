#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p output tmp
if [ "$#" -gt 0 ] && [ "$1" = "--movie" ]; then
  mkdir -p tmp/frames
  python3 render.py --movie
  ffmpeg -hide_banner -loglevel error -y -framerate 15 -i tmp/frames/%03d.png \
    -filter_complex "[0:v]split[a][b];[a]tpad=stop_mode=clone:stop_duration=1.2[hold];[b]reverse[rev];[hold][rev]concat=n=2:v=1:a=0,format=yuv420p[v]" \
    -map "[v]" -c:v libx264 -preset medium -crf 21 -movflags +faststart output/Still_Waters_Opening.mp4
else
  python3 render.py
fi
python3 printkit.py
python3 check.py
