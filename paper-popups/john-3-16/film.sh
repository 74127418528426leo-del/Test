#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 - <<'PY'
from pathlib import Path
assert all(Path(f'renders/frame{i:03}.png').is_file() for i in range(4,41))
PY
# Begin at 15 degrees. The ideal zero-thickness model overlaps at zero.
ffmpeg -hide_banner -loglevel error -y -framerate 10 -start_number 4 -i renders/frame%03d.png \
 -filter_complex "[0:v]hqdn3d=2:1.5:1:1,split[a][b];[b]reverse,trim=start_frame=1,setpts=PTS-STARTPTS[r];[a]tpad=stop_mode=clone:stop_duration=1.5[f];[f][r]concat=n=2:v=1:a=0,tpad=stop_mode=clone:stop_duration=1,format=yuv420p[v]" \
 -map "[v]" -c:v libx264 -crf 19 -movflags +faststart output/Fold.mp4
