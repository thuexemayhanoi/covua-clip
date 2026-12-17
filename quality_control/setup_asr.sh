#!/usr/bin/env bash
# Offline ASR for the V3 voice QA, kept out of the main environment (V1/V2 pipelines are untouched).
# Installs faster-whisper (MIT) into .cache/asr/venv and downloads the large-v3-turbo CTranslate2 weights
# (MIT, about 1.6 GB) into .cache/asr/models. Nothing here is committed (.cache/ is ignored).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .cache/asr
[ -x .cache/asr/venv/bin/python ] || python3 -m venv .cache/asr/venv
.cache/asr/venv/bin/pip install -q "faster-whisper==1.2.1"
.cache/asr/venv/bin/python - <<'EOF'
from faster_whisper import WhisperModel
WhisperModel("large-v3-turbo", device="cpu", compute_type="int8", download_root=".cache/asr/models")
print("asr ready")
EOF
