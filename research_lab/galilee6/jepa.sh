#!/usr/bin/env bash
set -euo pipefail
d="$RUNNER_TEMP/jepa6"
mkdir -p "$d"
if ! python -c 'import torch,cv2' 2>/dev/null; then
  python -m venv "$d/env"
  source "$d/env/bin/activate"
  echo "$d/env/bin" >> "$GITHUB_PATH"
  python -m pip install -q --no-cache-dir torch==2.7.1+cpu --index-url https://download.pytorch.org/whl/cpu
  python -m pip install -q --no-cache-dir numpy==2.2.6 opencv-python-headless==4.12.0.88
fi
python -m pip install -q --no-cache-dir transformers==4.57.3 safetensors==0.5.3
cd "$d"
url=https://huggingface.co/facebook/vjepa2-vitl-fpc64-256/resolve/995ed017ecd861661bf87bf134adf0e76927198c
for f in config.json model.safetensors; do
  curl --retry 3 --connect-timeout 25 --max-time 560 -fsSL "$url/$f?download=true" -o "$f"
done
echo '25466aef85727d16546c6cf8c99f12fcfad9cbca8225d45f23685e2e025b786b  model.safetensors' | sha256sum --check
echo "JEPA_DIR=$d" >> "$GITHUB_ENV"
