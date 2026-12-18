#!/usr/bin/env bash
set -euo pipefail
cd "$DECODER_ASSETS"
curl -fsSL --retry 2 --connect-timeout 20 --max-time 300 \
  'https://raw.githubusercontent.com/madebyollin/taehv/9055eee0391548d1787938d040a161cbe396bf98/safetensors/taew2_2_super.safetensors' \
  -o taew2_2_super.safetensors
sha256sum taew2_2_super.safetensors
