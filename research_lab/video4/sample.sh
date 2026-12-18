#!/usr/bin/env bash
# Single bounded integration test. No inference key, paid fallback or remote inference.
set -euo pipefail
out="$(realpath "$1")"
lab=$(realpath "$(dirname "$0")")
plan="$(realpath "${2:-$lab/../video3/fixtures/video-plan.json}")"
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

python3 "$lab/graph.py" "$plan" > sample.dgl
sd/sd-cli -M dgl --script sample.dgl --check
/usr/bin/time -v timeout 42m sd/sd-cli -M dgl --script sample.dgl -t 4 --backend cpu --tensor latent "$out/scene.npy"
cp sample.dgl "$out/"
size=$(stat -c %s "$out/scene.npy")
test "$size" -gt 2419200 && test "$size" -lt 2420224 || exit 1
(cd "$out" && sha256sum scene.npy > SHA256SUMS)
