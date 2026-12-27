#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
g++ -std=c++17 -O3 -Wall -Wextra -march=native -fPIC -shared codec.cpp -o codec.so
g++ -std=c++17 -O3 -Wall -Wextra -mavx2 -mfma -ffp-contract=off engine.cpp -o engine
