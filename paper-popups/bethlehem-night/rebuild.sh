#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
mkdir -p output
python3 render.py --movie
python3 printkit.py
python3 guide.py
python3 validate.py
