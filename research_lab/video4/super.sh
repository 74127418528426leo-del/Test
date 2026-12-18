#!/usr/bin/env bash
set -euo pipefail
cd "$DECODER_ASSETS"
curl -fsSL --retry 2 --connect-timeout 20 --max-time 300 \
  'https://raw.githubusercontent.com/madebyollin/taehv/9055eee0391548d1787938d040a161cbe396bf98/safetensors/taew2_2_super.safetensors' \
  -o taew2_2_super.safetensors
echo '06503c1f388993e5314e2d1c7ab1276af57b4adab2f467196ceff100d3a216c4  taew2_2_super.safetensors' | sha256sum --check
