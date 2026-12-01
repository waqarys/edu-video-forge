#!/usr/bin/env bash
# Download local models once (macOS / Linux). Windows: scripts\fetch_models.ps1. Never deletes caches.
#  * kokoro-onnx model files into ${KOKORO_DIR:-~/.cache/edu-video-forge/kokoro}
#  * optional: faster-whisper model (own/camera alignment) into the Hugging Face cache
set -euo pipefail
cd "$(dirname "$0")/.."
KD="${KOKORO_DIR:-$HOME/.cache/edu-video-forge/kokoro}"
mkdir -p "$KD"
base=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
[ -f "$KD/kokoro-v1.0.onnx" ] || curl -L -o "$KD/kokoro-v1.0.onnx" "$base/kokoro-v1.0.onnx"
[ -f "$KD/voices-v1.0.bin" ] || curl -L -o "$KD/voices-v1.0.bin" "$base/voices-v1.0.bin"
if [ "${1:-}" = "--whisper" ]; then
  uv run python -c "from faster_whisper import WhisperModel; WhisperModel('${2:-small.en}', device='cpu', compute_type='int8'); print('whisper ready')"
fi
echo "models ready ($KD)"
