#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export PYTHONDONTWRITEBYTECODE=1
node tools/design.js
node lab.js record
python3 tools/print.py "$tmp"
node tools/pack.js "$tmp"
node tools/film.js "$tmp"
python3 tools/guide.py "$tmp"
node tools/build.js
node tools/film.js "$tmp" motion | ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgba -s 1440x900 -r 24 -i - -vcodec libx264 -crf 19 -preset fast -threads 5 -pix_fmt yuv420p -movflags +faststart "$tmp/master.mp4"
ffmpeg -loglevel error -y -i "$tmp/master.mp4" -vf scale=1088:680:flags=lanczos -c:v libx264 -crf 23 -maxrate 2450k -bufsize 2700k -threads 6 -preset medium -movflags +faststart -pix_fmt yuv420p site/Orchard.mp4
node --test tests/*.test.js
node lab.js audit
python3 tools/preflight.py
node tools/check-film.js
