#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 4 ]]; then
    printf 'Usage: %s STATE_JSON STATE_REVISION PROOF_DIR RUNTIME_DIR\n' "$0" >&2
    exit 2
fi
lab="$(cd "$(dirname "$0")" && pwd)"
state="$1"
revision="$2"
proof="$3"
runtime="$4"
config="$lab/inkling-runtime.json"
mkdir -p "$proof" "$runtime/bin"
model="$(jq -er .model "$config")"
weights="$runtime/$(jq -er .filename "$config")"
weight_bytes="$(jq -er .weight_bytes "$config")"
llama_archive="$runtime/llama-$(jq -er .llama_build "$config").tar.gz"
context="$(jq -er .context_tokens "$config")"

fetch_verified() {
    local url="$1" checksum="$2" file="$3" limit="$4" max_bytes="$5"
    if [[ -f "$file" ]]; then
        printf '%s  %s\n' "$checksum" "$file" | sha256sum --check
    else
        curl --disable -fsSL --retry 1 --retry-max-time "$limit" --connect-timeout 20 --max-time "$limit" \
            --max-filesize "$max_bytes" "$url" -o "$file.part"
        printf '%s  %s\n' "$checksum" "$file.part" | sha256sum --check
        mv "$file.part" "$file"
    fi
}

memory_kib="$(awk '/^MemAvailable:/ {print $2}' /proc/meminfo)"
if (( memory_kib * 1024 < weight_bytes + 536870912 )); then
    printf 'Inkling needs additional available RAM to load the verified weights.\n' >&2
    exit 1
fi
if [[ ! -f "$weights" ]]; then
    disk_bytes="$(df --output=avail -B1 "$runtime" | tail -1)"
    if (( disk_bytes < weight_bytes + 268435456 )); then
        printf 'Inkling needs additional disk space for the GGUF download.\n' >&2
        exit 1
    fi
fi

SECONDS=0
fetch_verified "$(jq -er .llama_url "$config")" "$(jq -er .llama_sha256 "$config")" "$llama_archive" 90 67108864
fetch_verified "$(jq -er .weights_url "$config")" "$(jq -er .weights_sha256 "$config")" "$weights" 420 "$weight_bytes"
[[ "$(stat --format=%s "$weights")" == "$weight_bytes" ]]
tar -xzf "$llama_archive" --strip-components=1 -C "$runtime/bin"
setup_seconds="$SECONDS"

"$runtime/bin/llama-server" --model "$weights" --alias "$model" --host 127.0.0.1 --port 18081 \
    --ctx-size "$context" --parallel 1 --threads 4 --n-gpu-layers 0 --jinja \
    --reasoning off --no-ui >"$proof/llama-server.log" 2>&1 &
server=$!
trap 'kill "$server" 2>/dev/null || true; wait "$server" 2>/dev/null || true' EXIT
ready=false
for attempt in {1..60}; do
    if curl --disable --noproxy 127.0.0.1 -fsS --max-time 2 http://127.0.0.1:18081/health >/dev/null 2>&1; then
        ready=true
        break
    fi
    kill -0 "$server" 2>/dev/null || break
    sleep 2
done
if [[ "$ready" != true ]]; then
    tail -n 35 "$proof/llama-server.log" >&2
    exit 1
fi

timeout --kill-after=5s 8m python3 "$lab/inkling_review.py" --state "$state" \
    --state-revision "$revision" --setup-seconds "$setup_seconds" --output "$proof/review.json"
