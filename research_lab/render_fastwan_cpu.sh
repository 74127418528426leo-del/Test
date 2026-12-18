#!/usr/bin/env bash
# Single bounded integration test. No inference key, paid fallback or remote inference.
set -euo pipefail
out="$(realpath "$1")"
runtime="$(mktemp -d "${RUNNER_TEMP:-/tmp}/fastwan.XXXXXXXX")"
trap 'rm -rf -- "$runtime"' EXIT
cd "$runtime"
fetch_checked() {
  local label="$1" url="$2" sum="$3"
  curl -fsSL --retry 1 --connect-timeout 20 --max-time 480 "$url" -o "$label"
  printf '%s  %s\n' "$sum" "$label" | sha256sum -c -
}
printf 'Test runner CPUs: %s\n' "$(nproc)"
lscpu | grep -m1 'Model name' || true
df -h .
fetch_checked sd.zip \
  'https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1117-0d71f96/sd-master-0d71f96-bin-Linux-Ubuntu-26.04-x86_64.zip' \
  c710c9413aac5b3cab4a2a0260b1e5488d0abd8659254466523d2433c3cba421
unzip -q sd.zip -d sd
fetch_checked fastwan.gguf \
  'https://huggingface.co/Green-Sky/FastWan2.2-TI2V-5B-FullAttn-GGUF/resolve/39379840ffee52911e7783c1bba67d6750c5eb0e/FastWan2_2-TI2V-5B-q8_0.gguf?download=true' \
  b62f50ff87c4dfa2910c6883d45015e05b709366581698b302e259e7f25c9208
fetch_checked text.gguf \
  'https://huggingface.co/city96/umt5-xxl-encoder-gguf/resolve/0c43bb1a509c07e7af8df1f785333a4d105ae917/umt5-xxl-encoder-Q5_K_M.gguf?download=true' \
  eaea358bb438c5d211721a4feecc162000e3636e9cb96f51e216f1f44ebd12ce
# TAEHV's 48-channel decoder is specific to Wan 2.2 TI2V 5B.
fetch_checked taew2_2.safetensors \
  'https://huggingface.co/lightx2v/Autoencoders/resolve/b42886995deccb94b8c65b7c89e7eaf1fd95e0a9/taew2_2.safetensors?download=true' \
  5243c5c9d77ecf2d74800d672bac3678c0d72462899f1b3b10aa1bbc11eae461
plan="$out/video-plan.json"
prompt="$(jq -er '.prompt' "$plan")"
read -r w h frames fps steps seed < <(jq -r '[.width,.height,.frames,.fps,.steps,.seed] | @tsv' "$plan")
echo "Starting FastWan CPU render"
start=$SECONDS
/usr/bin/time -v timeout --kill-after=10s 35m sd/sd-cli -M vid_gen --backend cpu \
  --diffusion-model fastwan.gguf --taesd taew2_2.safetensors --t5xxl text.gguf \
  --sampling-method lcm --steps "$steps" --cfg-scale 1 --sigmas 1,0.757,0.522,0 \
  --params-backend 'te=disk,diffusion=disk,vae=cpu' \
  --flash-attn off,diffusion=on --offload-to-cpu \
  --video-frames "$frames" --fps "$fps" -W "$w" -H "$h" -s "$seed" -t 4 \
  -p "$prompt" -o result.avi
printf 'Inference wall time: %s seconds\n' "$((SECONDS - start))"
ffmpeg -nostdin -v error -xerror -i result.avi -map 0:v:0 -an \
  -vf "setpts=N/($fps*TB)" -r "$fps" -c:v libx264 -preset medium -crf 16 \
  -pix_fmt yuv420p -movflags +faststart -y "$out/Galilee_FastWan.mp4"
