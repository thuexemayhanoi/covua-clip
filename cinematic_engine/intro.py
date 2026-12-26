"""The channel's 10 s opening (web/intro) with its own soundtrack: steel armies form up, charge, duel and become the board.

    python -m cinematic_engine.intro --out <intro.mp4> [--music <owner's 10 s track>]
Every hit sits on MARKS, the same moments as NHAC in web/intro/intro.js. Without --music the score below is synthesised, so
nothing third-party is used; with --music that track replaces the score and the steel sounds stay under it.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from audio import mixer, steel
from audio import synth as S
from cinematic_engine.v3_render import layer_slices

ROOT = Path(__file__).resolve().parents[1]
SECONDS, FPS, BEAT = 10, 30, 0.4
MARKS = {"cuts": [0, 1.6, 3.2, 4.8, 6.4, 7.05, 7.8, 8.52], "knights": 6.8, "queens": 7.37, "queens2": 7.62, "kings": 8.33, "title": [8.6, 8.92, 9.37]}
TAIL = 1.4                                      # the last chord rings on over whatever follows


def _put(out: np.ndarray, x: np.ndarray, t: float, gain: float) -> None:
    a = max(0, int(t * S.SR))
    x = x[:max(0, len(out) - a)]
    out[a:a + len(x)] += gain * x


def score() -> np.ndarray:
    """D minor, 150 bpm: a low call, an ostinato that climbs into the charge, a held breath, then three chords for the name."""
    out = np.zeros(int((SECONDS + TAIL) * S.SR))
    D, Bb, C, A, Dmaj = [73.4, 146.8, 220.0], [58.3, 116.5, 174.6], [65.4, 130.8, 196.0], [55.0, 110.0, 164.8], [73.4, 146.8, 220.0, 293.7, 370.0]
    for t, ch, g in ((0, D, 0.55), (1.6, Bb, 0.5), (3.2, C, 0.55), (4.8, D, 0.65), (6.4, A, 0.7)):
        _put(out, S.brass(ch, 1.75, seed=int(t * 10) + 3, bright=0.35 + 0.05 * t), t, g)
    roots = {0: 146.8, 1.6: 116.5, 3.2: 130.8, 4.8: 146.8, 6.4: 110.0}
    for i in range(int(7.8 / (BEAT / 2))):     # eighth notes: root, fifth, octave, fifth
        t = i * BEAT / 2
        f = roots[max(k for k in roots if k <= t + 1e-6)] * (2, 3, 4, 3)[i % 4]
        n = int(0.17 * S.SR)
        x = np.arange(n) / S.SR
        saw = sum((x * f * d) % 1 * 2 - 1 for d in (0.997, 1.0, 1.004)) / 3
        _put(out, S.lowpass(saw, 900 + 260 * t) * np.exp(-x * 13) * np.minimum(1, x / 0.004), t, 0.13 + 0.022 * t)
    beats = [0, 0.8, 1.6, 2.4, 2.8, 3.2, 4.0, 4.4] + [4.8 + k * BEAT / 2 for k in range(8)] + [6.4, 6.6, 6.8, 7.05, 7.2, 7.37, 7.62]
    for k, t in enumerate(beats):
        _put(out, S.drum(20 + k, low=t in MARKS["cuts"] or k % 2 == 0), t, 0.75 if t in MARKS["cuts"] else 0.42 + 0.03 * t)
    _put(out, S.whoosh(0.42, seed=8), 7.8, 0.12)        # the held breath stays quiet, so the kings' blow is the loudest thing here
    for t, ch, g, sec in ((MARKS["kings"], D[:1], 0.5, 0.3), (MARKS["title"][0], Bb, 0.75, 0.34), (MARKS["title"][1], C, 0.8, 0.42), (MARKS["title"][2], Dmaj, 1.0, 1.9)):
        _put(out, S.brass(ch, sec, seed=int(t * 100), bright=0.85), t, g)
        _put(out, S.drum(int(t * 100), low=True), t, 0.95)
    _put(out, S.shimmer(1.6, seed=5, base=880), MARKS["title"][2], 0.4)
    return out


def effects() -> np.ndarray:
    out = np.zeros(int((SECONDS + TAIL) * S.SR))
    for k in range(6):                          # the ranks beat time with their bases
        for j in range(3):
            _put(out, steel.plate_step(300 + k * 3 + j, 1.4), 0.8 * k + 0.018 * j, 0.22)
    for t in (1.75, 3.35):                      # blades catch the light as the camera passes
        _put(out, steel.draw(int(t * 100), 0.5), t, 0.3)
    _put(out, S.crowd(2.2, seed=31, excite=0.9), 4.75, 0.35)
    _put(out, S.gallop(2.1, seed=12), 4.85, 0.6)
    for k in range(7):
        _put(out, steel.plate_step(340 + k, 1.2), 4.9 + 0.21 * k, 0.32)
        _put(out, S.whoosh(0.35, seed=50 + k), 4.95 + 0.17 * k, 0.16)
    for k in range(4):                          # the front ranks meet
        _put(out, steel.sword(80 + k, 0.85 + 0.08 * k), 6.08 + 0.075 * k, 0.42)
    _put(out, steel._before_blow(steel.neigh(7), MARKS["knights"] - 1.0, MARKS["knights"]), MARKS["knights"] - 1.0, 0.5)
    _put(out, steel.sword(11, 1.15), MARKS["knights"], 1.0)
    _put(out, steel.draw(12, 0.3), 7.07, 0.35)
    _put(out, steel.sword(13, 0.86), MARKS["queens"], 0.95)
    _put(out, steel.sword(14, 0.8), MARKS["queens2"], 0.85)
    _put(out, steel.draw(15, 0.36), 7.82, 0.28)
    _put(out, steel.sword(16, 1.5), MARKS["kings"], 1.4)
    _put(out, S.impact_boom(17), MARKS["kings"], 0.9)
    for k in range(8):                          # sixteen bases land on the board
        _put(out, steel.plate_step(360 + k, 1.6), 8.6 + 0.022 * k, 0.3)
    return out


def soundtrack(music: Path | None = None) -> np.ndarray:
    """Mono, SECONDS + TAIL long, not mastered yet."""
    fx = effects()
    if music:
        x, sr = sf.read(music, always_2d=True)
        if sr != S.SR:
            raise ValueError(f"{music}: {sr} Hz, convert it to {S.SR} Hz first")
        bed = np.zeros(len(fx))
        x = x.mean(axis=1)[:len(fx)]
        bed[:len(x)] = x / max(1e-6, np.abs(x).max())
        mix = bed + 0.35 * fx
    else:
        mix = 0.8 * score() + 0.75 * fx
    n = int(0.9 * S.SR)
    mix[-n:] *= np.linspace(1, 0, n) ** 1.5
    return mix / np.abs(mix).max() * 0.9


def picture(work: Path, workers: int = 4) -> Path:
    work.mkdir(parents=True, exist_ok=True)
    plan = work / "intro.json"
    plan.write_text(json.dumps({"width": 1920, "height": 1080, "fps": FPS, "duration": SECONDS}))
    return layer_slices(plan, "intro", work / "frames", 0, SECONDS * FPS, workers)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--work", type=Path, default=ROOT / "work" / "intro")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--music", type=Path)
    a = ap.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    video, raw, wav = picture(a.work, a.workers), a.work / "raw.wav", a.work / "intro.wav"
    x = soundtrack(a.music)[:SECONDS * S.SR]
    n = int(0.12 * S.SR)
    x[-n:] *= np.linspace(1, 0, n)
    sf.write(raw, x, S.SR, subtype="FLOAT")
    info = mixer.master_for_aac(raw, wav)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-i", str(wav), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-t", str(SECONDS), "-movflags", "+faststart", str(a.out)], check=True)
    print(json.dumps({"out": str(a.out), **info}))


if __name__ == "__main__":
    main()
