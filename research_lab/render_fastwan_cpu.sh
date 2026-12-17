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
fetch_checked diffusion.safetensors \
  'https://huggingface.co/FastVideo/FastWan2.1-T2V-1.3B-Diffusers/resolve/25e7ed7f41fd8ce2fdd108688c65e8caf0ce3aef/transformer/diffusion_pytorch_model.safetensors?download=true' \
  b01c847916349edb53f93338142b78077277140a8247332e354bcf6a00840b49
# Quantize before loading the encoder to limit peak disk and memory.
timeout 6m sd/sd-cli -M convert --diffusion-model diffusion.safetensors --type q8_0 -o fastwan.gguf
rm -- diffusion.safetensors
fetch_checked text.gguf \
  'https://huggingface.co/city96/umt5-xxl-encoder-gguf/resolve/0c43bb1a509c07e7af8df1f785333a4d105ae917/umt5-xxl-encoder-Q5_K_M.gguf?download=true' \
  eaea358bb438c5d211721a4feecc162000e3636e9cb96f51e216f1f44ebd12ce
fetch_checked vae.safetensors \
  'https://huggingface.co/Comfy-Org/Wan_2.1_ComfyUI_repackaged/resolve/617a7633e636506f850e043bc4605f290a466a8e/split_files/vae/wan_2.1_vae.safetensors?download=true' \
  2fc39d31359a4b0a64f55876d8ff7fa8d780956ae2cb13463b0223e15148976b
plan="$out/video-plan.json"
prompt="$(jq -er '.prompt' "$plan")"
read -r w h frames fps steps seed < <(jq -r '[.width,.height,.frames,.fps,.steps,.seed] | @tsv' "$plan")
echo "Starting FastWan CPU render"
start=$SECONDS
/usr/bin/time -v timeout --kill-after=10s 35m sd/sd-cli -M vid_gen --backend cpu \
  --diffusion-model fastwan.gguf --vae vae.safetensors --t5xxl text.gguf \
  --sampling-method lcm --steps "$steps" --cfg-scale 1 --sigmas 1,0.757,0.522,0 \
  --flash-attn off,diffusion=on --offload-to-cpu \
  --video-frames "$frames" --fps "$fps" -W "$w" -H "$h" -s "$seed" -t 4 \
  -p "$prompt" -o result.avi
printf 'Inference wall time: %s seconds\n' "$((SECONDS - start))"
ffmpeg -nostdin -v error -xerror -i result.avi -map 0:v:0 -an \
  -vf "setpts=N/($fps*TB)" -r "$fps" -c:v libx264 -preset medium -crf 16 \
  -pix_fmt yuv420p -movflags +faststart -y "$out/Galilee_FastWan.mp4"
