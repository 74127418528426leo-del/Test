#!/usr/bin/env bash
set -euo pipefail
mkdir -p work
cd work
curl -fsSL --retry 3 --connect-timeout 25 --max-time 900 'https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1117-0d71f96/sd-master-0d71f96-bin-Linux-Ubuntu-26.04-x86_64.zip' -o sd.zip
echo 'c710c9413aac5b3cab4a2a0260b1e5488d0abd8659254466523d2433c3cba421  sd.zip' | sha256sum -c
unzip -q sd.zip -d sd
curl -fsSL --retry 3 --connect-timeout 25 --max-time 900 'https://huggingface.co/Green-Sky/FastWan2.2-TI2V-5B-FullAttn-GGUF/resolve/39379840ffee52911e7783c1bba67d6750c5eb0e/FastWan2_2-TI2V-5B-q8_0.gguf?download=true' -o fastwan.gguf
echo 'b62f50ff87c4dfa2910c6883d45015e05b709366581698b302e259e7f25c9208  fastwan.gguf' | sha256sum -c
curl -fsSL --retry 3 --connect-timeout 25 --max-time 900 'https://huggingface.co/city96/umt5-xxl-encoder-gguf/resolve/0c43bb1a509c07e7af8df1f785333a4d105ae917/umt5-xxl-encoder-Q5_K_M.gguf?download=true' -o text.gguf
echo 'eaea358bb438c5d211721a4feecc162000e3636e9cb96f51e216f1f44ebd12ce  text.gguf' | sha256sum -c
ln -s "$DECODER_ASSETS/wan.safetensors" wan.safetensors
