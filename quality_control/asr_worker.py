"""Offline speech recognition for the voice QA: transcribe the narration as the viewer hears it (cut from the final
mix of the video, music and SFX included). Runs inside .cache/asr/venv (see quality_control/setup_asr.sh), never in
the main environment, and never needs the network once the model is on disk.

    .cache/asr/venv/bin/python quality_control/asr_worker.py --video out/EP.mp4 --segments seg.json --out asr.json
seg.json = [{"id": "L001", "t0": 12.3, "t1": 15.8}, ...]  ->  asr.json = {"model": ..., "lines": [{"id", "text"}, ...]}

Model: faster-whisper large-v3-turbo (CTranslate2 int8 on CPU). Whisper weights are MIT-licensed (OpenAI),
faster-whisper is MIT (SYSTRAN). Decoding is beam search (beam 5, temperature 0, no sampling), so a rerun gives the same text.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / ".cache" / "asr" / "models"
MODEL = "large-v3-turbo"
SR = 16000


def decode(video: Path):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-map", "0:a:0", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def model_revision() -> str | None:
    snap = MODELS / "models--mobiuslabsgmbh--faster-whisper-large-v3-turbo" / "snapshots"
    revs = sorted(p.name for p in snap.iterdir()) if snap.exists() else []
    return revs[0] if revs else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--segments", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--threads", type=int, default=4)
    a = ap.parse_args()
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    if model_revision():
        os.environ["HF_HUB_OFFLINE"] = "1"   # the model is on disk: no network at QA time
    from faster_whisper import WhisperModel
    t0 = time.time()
    m = WhisperModel(MODEL, device="cpu", compute_type="int8", cpu_threads=a.threads, download_root=str(MODELS))
    audio = decode(Path(a.video))
    segs = json.loads(Path(a.segments).read_text())
    out = []
    for s in segs:
        x = audio[max(0, int(s["t0"] * SR)): int(s["t1"] * SR)]
        parts, _ = m.transcribe(x, language="vi", beam_size=5, temperature=0.0, vad_filter=False,
                                condition_on_previous_text=False)
        out.append({"id": s["id"], "text": " ".join(p.text.strip() for p in parts).strip()})
    Path(a.out).write_text(json.dumps({"model": f"faster-whisper {MODEL}", "revision": model_revision(),
                                       "seconds": round(time.time() - t0, 1), "lines": out}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
