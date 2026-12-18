#!/usr/bin/env bash
set -euo pipefail
sub="$1"
PYTHONPATH=research_lab/video4 python research_lab/starfall30/decode.py
ffmpeg -v error -y -filter_complex_threads 2 -framerate 10 -i work/frames/%03d.png -filter_complex "[0:v]split=2[a][b];[a]scale=480:270:force_original_aspect_ratio=increase,crop=480:270,boxblur=12:2,scale=1920:1080[bg];[b]scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,fps=30,format=yuv420p" -an -c:v libx264 -threads 4 -preset fast -crf 18 -movflags +faststart "work/segment-$sub.mp4"
test "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "work/segment-$sub.mp4")" = 90
