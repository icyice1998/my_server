#!/bin/bash
# Installs the renderer and the offline voices (about 450 MB) next to this script.
set -e; cd "$(dirname "$0")"; npm install --no-audit --no-fund; mkdir -p voices; cd voices
B=https://github.com/k2-fsa/sherpa-onnx/releases/download
get() { [ -d "$2" ] || curl -fsSL "$B/$1/$2.tar.bz2" | tar xj; }
get tts-models vits-mms-tha & get tts-models kokoro-en-v0_19 & get asr-models sherpa-onnx-zipformer-thai-2024-06-20 & wait
[ -d venv ] || { python3 -m venv venv; venv/bin/pip -q install sherpa-onnx==1.12.40 soundfile numpy; }
echo ready
