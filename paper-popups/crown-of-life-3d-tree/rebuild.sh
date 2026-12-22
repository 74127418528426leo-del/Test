#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 validate.py
python3 check_sculpture.py
python3 printkit.py
python3 guide.py
python3 placement.py
python3 render.py --movie
