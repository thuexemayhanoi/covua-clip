"""Offline Vietnamese narration with VieNeu-TTS v3 Turbo (Apache-2.0, ONNX int8, CPU).

Runs inside .cache/tts/venv (see tts/setup_voice.sh). Network is never needed at synthesis
time: model files are verified against tts/model.sha256 before loading.

    .cache/tts/venv/bin/python tts/vieneu_tts.py --lines lines.json --out work/tts/EP001 [--voice TEN]
lines.json = [{"id": "L001", "text": "..."}, ...]  ->  out/L001.wav (48 kHz mono) + out/manifest.json
Lines already synthesised (same text+voice hash) are reused, so reruns are free.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from giong import GIONG_KENH, lo_ten  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "tts"
SR = 48000


def verify_models() -> None:
    for row in (ROOT / "tts" / "model.sha256").read_text().splitlines():
        sha, rel = row.split()
        p = ROOT / rel
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        if h != sha:
            raise SystemExit(f"model file checksum mismatch: {rel}")


def load(threads: int):
    os.environ.update(HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1", DO_NOT_TRACK="1")
    from vieneu.v3turbo import V3TurboVieNeuTTS
    from vieneu._v3_turbo_engine.onnx_runtime_lite import OnnxV3LiteEngine
    OnnxV3LiteEngine._fetch = staticmethod(lambda *a: CACHE / "codec")
    return V3TurboVieNeuTTS(backbone_repo=str(CACHE / "model"), onnx_dir=str(CACHE / "model" / "onnx_int8"), threads=threads)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lines", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--voice", default=GIONG_KENH)
    ap.add_argument("--temperature", type=float, default=0.65)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--list-voices", action="store_true")
    ap.add_argument("--min-rate", type=float, default=2.0, help="ngưỡng chậm nhất (chữ/giây); câu một hai chữ tự nhiên chậm hơn, cho phép hạ riêng")
    a = ap.parse_args()
    if not a.list_voices and (bad := lo_ten(json.loads(Path(a.lines).read_text()))):
        raise SystemExit("lời đọc có tên giọng, không thu: " + "; ".join(bad))
    import numpy as np
    import soundfile as sf
    verify_models()
    model = load(a.threads)
    if a.list_voices:
        for attr in ("list_preset_voices", "list_voices", "voices"):
            if hasattr(model, attr):
                v = getattr(model, attr)
                print(v() if callable(v) else v)
        return
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    lines = json.loads(Path(a.lines).read_text())
    manifest_p = out / "manifest.json"
    manifest = json.loads(manifest_p.read_text()) if manifest_p.exists() else {}
    for i, ln in enumerate(lines):
        text = ln["text"].strip()
        key = hashlib.sha256(f"{a.voice}|{a.temperature}|{text}".encode()).hexdigest()[:16]
        wav = out / f"{ln['id']}.wav"
        if ln["id"] in manifest and manifest[ln["id"]]["key"] == key and wav.exists():
            continue
        t0 = time.time()
        words = len(text.split())
        for attempt in range(3):
            np.random.seed(1307 + 3 * i + attempt)
            x = np.asarray(model.infer(text, voice=a.voice, temperature=a.temperature, denoise=False), dtype=np.float32).flatten()
            dur = len(x) / SR
            rate = words / max(dur, 1e-3)
            # reject garbled takes: speaking-rate window + finite, non-silent signal
            if a.min_rate < rate < 6.6 and np.isfinite(x).all() and float(np.max(np.abs(x))) > 0.03:
                break
        else:
            raise SystemExit(f"TTS failed QA for line {ln['id']}: rate={rate:.2f}")
        sf.write(wav, x, SR, subtype="PCM_16")
        manifest[ln["id"]] = {"key": key, "file": wav.name, "seconds": round(dur, 3), "words": words, "rate_wps": round(rate, 2),
                              "attempts": attempt + 1, "synth_s": round(time.time() - t0, 2), "voice": a.voice}
        manifest_p.write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
        print(f"{ln['id']} {dur:.2f}s rate={rate:.2f} rtf={(time.time() - t0) / dur:.2f}", flush=True)
    print(json.dumps({"lines": len(lines), "total_s": round(sum(v["seconds"] for v in manifest.values()), 2)}))


if __name__ == "__main__":
    main()
