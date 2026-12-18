#!/usr/bin/env bash
# Run from the repository root. Isolate model downloads in RUNNER_TEMP.
set -euo pipefail
dir="$RUNNER_TEMP/v4"
mkdir -p "$dir"
cd "$dir"
asset() {
  curl -fsSL --retry 2 --connect-timeout 20 --max-time 360 "$2" -o "$1"
  echo "$3  $1" | sha256sum --check
}
asset wan_vae.py 'https://raw.githubusercontent.com/Wan-Video/Wan2.2/1ea34ff48f87168174e12956e200b1d908b1c5ff/wan/modules/vae2_2.py' eab5ce4aa1ce03af2978f2a8e8364c419f5fbb8535d265ac86b0b02ddcf0c1f6
asset taehv.py 'https://raw.githubusercontent.com/madebyollin/taehv/9055eee0391548d1787938d040a161cbe396bf98/taehv.py' 99545f093b36c16297ad182ce18a5dce2ebc98bb611f5e8dfa2dce431ba39ce2
if [[ "${ONLY_PREVIEW:-no}" != yes ]]; then
asset wan.safetensors \
 'https://huggingface.co/Comfy-Org/Wan-2.2/resolve/e291a0da71012f6b8453da2150845153edf0cd92/vae/wan2.2_vae.safetensors?download=true' \
 e40321bd36b9709991dae2530eb4ac303dd168276980d3e9bc4b6e2b75fed156
fi
asset taew2_2.safetensors \
 'https://huggingface.co/lightx2v/Autoencoders/resolve/b42886995deccb94b8c65b7c89e7eaf1fd95e0a9/taew2_2.safetensors?download=true' \
 5243c5c9d77ecf2d74800d672bac3678c0d72462899f1b3b10aa1bbc11eae461
if ! command -v ffmpeg; then
  sudo apt-get update -qq
  sudo apt-get install -y --no-install-recommends ffmpeg
fi
python3 -m venv .cpu
.cpu/bin/pip install --no-cache-dir torch==2.7.1+cpu --index-url https://download.pytorch.org/whl/cpu
.cpu/bin/pip install --no-cache-dir numpy==2.2.6 opencv-python-headless==4.12.0.88 safetensors==0.5.3 einops==0.8.1 tqdm==4.67.1
echo "$dir/.cpu/bin" >> "$GITHUB_PATH"
echo "DECODER_ASSETS=$dir" >> "$GITHUB_ENV"
