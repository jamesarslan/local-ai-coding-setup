#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p "${MUSE_METAL_HOME:-$HOME/.local/share/muse-metal}"
cd "${MUSE_METAL_HOME:-$HOME/.local/share/muse-metal}"
slots=${1:-1}
case "$slots" in 1|2)  ;; *) echo 'Use 1 or 2 slots' >&2; exit 2 ;; esac
model=Muse-Glimmer-1.5-30B-Pi-Agent-v4-Q4_K_M.gguf
draft=dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf
vision=mmproj-Muse-Glimmer-1.5-30B-BF16.gguf
if [ ! -f "$model" ]; then hf download jamesarslan/Muse-Glimmer-1.5-30B-Pi-Agent-GGUF "$model" --revision f73671a5963e236a85e930ab0f79c266b904a475 --local-dir .; fi
if [ ! -f "$draft" ] || [ ! -f "$vision" ]; then
    hf download unsloth/Muse-Glimmer-1.5-30B-GGUF "$draft" "$vision" --revision 2f2d818a542e31d00203291df69713c8fbbf11bf --local-dir .
fi
shasum -a 256 -c - <<EOF
16938051fb3779dfae5ed8a3a330fd4e34d49a73714285c2442e2d9746a7546f  $model
06617fd223cfaaa9ced6eb06d926a63e28b91f3ddfe9601de39933203f0e4be9  $draft
96ae317bb6741636efe642451abe709c223b6d435977b0ba3134e0483ad2f057  $vision
EOF
exec llama-server -m "$model" --alias muse-glimmer --jinja -ngl 999 -fa on \
  --mmproj "$vision" --spec-draft-model "$draft" --spec-type draft-dflash --spec-draft-n-max 8 \
  -ctk q8_0 -ctv q8_0 -c 131072 -np "$slots" --temp 0.0 --host 127.0.0.1 --port 8081
