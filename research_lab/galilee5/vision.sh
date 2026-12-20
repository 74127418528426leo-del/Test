#!/usr/bin/env bash
# Reuse the renderer's CPU venv when available.
set -euo pipefail
dir="$RUNNER_TEMP/clip5"
mkdir -p "$dir"
if ! python -c 'import torch,cv2,numpy' 2>/dev/null; then
  python -m venv "$dir/env"
  source "$dir/env/bin/activate"
  echo "$dir/env/bin" >> "$GITHUB_PATH"
  python -m pip install -q --no-cache-dir torch==2.7.1+cpu --index-url https://download.pytorch.org/whl/cpu
  python -m pip install -q --no-cache-dir numpy==2.2.6 opencv-python-headless==4.12.0.88
fi
python -m pip install -q --no-cache-dir ftfy==6.3.1 regex==2024.11.6
cd "$dir"
base='https://raw.githubusercontent.com/openai/CLIP/d05afc436d78f1c48dc0dbf8e5980a9d471f35f6/clip'
for f in model.py simple_tokenizer.py bpe_simple_vocab_16e6.txt.gz; do
  curl -fsSL --connect-timeout 20 --max-time 120 --retry 2 "$base/$f" -o "$f"
done
hash=40d365715913c9da98579312b702a82c18be219cc2a73407c4526f58eba950af
for endpoint in openaipublic.blob.core.windows.net openaipublic.azureedge.net; do
  if curl -fsSL --retry 1 --max-time 300 --connect-timeout 20 "https://$endpoint/clip/models/$hash/ViT-B-32.pt" -o clip.pt; then break; fi
done
echo "$hash  clip.pt" | sha256sum --check
echo "CLIP_ASSETS=$dir" >> "$GITHUB_ENV"
