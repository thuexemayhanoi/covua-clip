#!/usr/bin/env bash
# Offline Vietnamese TTS runtime: VieNeu-TTS v3 Turbo (Apache-2.0), ONNX int8 on CPU.
# Pinned model revision; files verified against tts/model.sha256. Preset voices only
# (no voice cloning, no v2 CC BY-NC voices).
set -euo pipefail
cd "$(dirname "$0")/.."
C=.cache/tts
REV=b5daee790bf7f94da74232259b4d8388dd2b80a7
mkdir -p $C/model/onnx_int8 $C/codec
if [ ! -x $C/venv/bin/python ]; then
  python3 -m venv $C/venv
  $C/venv/bin/python -m pip install -q vieneu==3.8.7 soundfile
  $C/venv/bin/python -m pip install -q --no-deps tokenizers==0.22.2
fi
fetch(){ test -s "$1" || { curl --retry 3 -fLsS "https://huggingface.co/$2/resolve/$3/$4" -o "$1.part" && mv "$1.part" "$1"; }; }
for f in config.json tokenizer.json onnx_int8/{config.json,tokenizer.json,vieneu_acoustic_cached.onnx,vieneu_backbone_shared.data,vieneu_decode_step.onnx,vieneu_prefill.onnx,vieneu_v3_heads.npz}; do
  fetch $C/model/$f pnnbao-ump/VieNeu-TTS-v3-Turbo $REV "$f"
done
for f in moss_audio_tokenizer_decode_{full.onnx,shared.data,step.onnx} codec_browser_onnx_meta.json; do
  fetch $C/codec/$f OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX main "$f"
done
sha256sum -c tts/model.sha256
