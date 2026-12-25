"""Episode audio: narration + event SFX + crowd/torch ambience + original music, with
ducking under the voice and a two-pass EBU R128 master (-14 LUFS, true peak <= -1.5 dBTP).

    python -m audio.mixer --episode work/episodes/EP.json --narration work/episodes/EP.narration.json --out work/audio/EP.wav
narration.json = [{"t": start_seconds, "wav": path}, ...]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from audio import synth as S

SR = S.SR


def _place(buf: np.ndarray, x: np.ndarray, t: float, gain: float = 1.0) -> None:
    s = int(round(t * SR))
    if s >= len(buf) or s + len(x) <= 0:
        return
    if s < 0:
        x, s = x[-s:], 0
    e = min(len(buf), s + len(x))
    buf[s:e] += x[: e - s] * gain


WHOOSH_LEAD_S, WHOOSH_GAIN = 0.56, 0.45   # Season 01 (paced): see sfx_stem
BOOM_LAG_S = 0.06   # V3.1 paced episodes: the low boom of a decisive capture lands just after the clash


def sfx_stem(ep: dict, impact_at: dict[int, float] | None = None) -> np.ndarray:
    """impact_at: ply -> visual impact time from the V3 master timeline; without it the V1/V2 estimate is used.
    In a paced (V3.1) episode the boom of a decisive capture lands BOOM_LAG_S after the clash: on the same sample the
    boom drove the master's peak limiter, whose gain reduction flattened the clash attack, so the loudest rise of a
    decisive hit came from the whoosh 0.1 s before the picture (measured: 10.Nxb5 -129 ms, 13.Rxd7 -97 ms in
    V31EP001 r2; with the lag -4 ms and -2 ms, the clash as loud). V1/V2/V3 mixes are unchanged."""
    paced = bool((ep.get("pacing") or {}).get("think"))
    n = int((ep["duration"] + 1) * SR)
    out = np.zeros(n, dtype=np.float32)
    types = {p["id"]: p["type"] for p in ep["pieces"]}
    k = 0
    for p in ep["plies"]:
        if p["t0"] < 0:
            continue
        D = p["t1"] - p["t0"]
        mv = p["moves"][0]
        ptype = types.get(mv["id"], "p")
        heavy = {"r": 1.4, "k": 1.2, "q": 1.1}.get(ptype, 1.0)
        if p["capture"]:
            t_imp = (impact_at or {}).get(p.get("ply"), p["t0"] + D * (0.35 + 0.31 * 0.5))
            if ptype == "n":
                _place(out, S.gallop(D * 0.3, seed=k), p["t0"] + D * 0.1, 0.5)
            else:
                for j in range(3):
                    _place(out, S.footstep(k + j, heavy), p["t0"] + D * (0.12 + j * 0.07), 0.6)
            # the whoosh ends ~60 ms before the clash and sits under it: after the master limiter a whoosh running
            # into the hit flattened the clash attack (QA av_sync: 1-2 captures per episode at -55..-149 ms; WCL003
            # remix test 5/21 off -> 0/21, offsets -7..-3 ms)
            _place(out, S.whoosh(0.5, seed=k, up=True), t_imp - (WHOOSH_LEAD_S if paced else 0.45), WHOOSH_GAIN if paced else 0.55)
            _place(out, S.metal_clash(seed=k, bright=1.0), t_imp, 0.8)
            if p.get("decisive"):
                _place(out, S.impact_boom(seed=k), t_imp + (BOOM_LAG_S if paced else 0.0), 0.9)
            _place(out, S.shimmer(1.4, seed=k, base=660 if p["color"] == "b" else 880), t_imp + D * 0.12, 0.45)
        elif ptype == "n":
            _place(out, S.whoosh(0.6, seed=k, up=True), p["t0"] + D * 0.15, 0.4)
            _place(out, S.hoof(k), p["t0"] + D * 0.18, 0.5)
            _place(out, S.hoof(k + 1), p["t0"] + D * 0.82, 0.6)
            _place(out, S.hoof(k + 2), p["t0"] + D * 0.88, 0.5)
        else:
            travel = D * 0.7
            steps = max(2, int(travel / 0.32))
            for j in range(steps):
                _place(out, S.footstep(k * 31 + j, heavy), p["t0"] + D * 0.15 + j * travel / steps, 0.45)
            if p["kind"] == "castle":
                _place(out, S.brass([146.8, 220.0], 0.8, seed=k, bright=0.3), p["t0"] + D * 0.5, 0.3)
        if p.get("promotion"):
            _place(out, S.shimmer(2.0, seed=k + 5, base=1046), p["t0"] + D * 0.6, 0.6)
            _place(out, S.brass([293.7, 440.0, 587.3], 1.6, seed=k, bright=0.7), p["t0"] + D * 0.7, 0.35)
        if p.get("mate"):
            _place(out, S.impact_boom(seed=k + 9), p["t1"], 0.8)
            _place(out, S.fanfare(seed=k), p["t1"] + 0.3, 0.7)
        elif p.get("check"):
            _place(out, S.horn_alert(seed=k), p["t1"] - 0.1, 0.45)
        k += 1
    # gentle whooshes on hard cuts into dynamic shots
    for s in ep.get("shots", []):
        if s["shot"] in ("capture_close", "dolly_in", "king_close", "low_hero") and s["t0"] > 1:
            _place(out, S.whoosh(0.45, seed=int(s["t0"] * 10), up=False), s["t0"] - 0.2, 0.2)
    return out


def ambience_stem(ep: dict) -> np.ndarray:
    dur = ep["duration"] + 1
    n = int(dur * SR)
    out = np.zeros(n, dtype=np.float32)
    bed = S.crowd(min(dur, 30.0), seed=10)
    reps = int(np.ceil(dur / 30.0))
    loop = np.tile(bed, reps)[:n]
    # crossfade-free loop: crowd is broadband noise, seams are inaudible after low gain
    crowd_track = ep.get("crowd") or [[0, 0.15]]
    tt = np.arange(n) / SR
    level = np.interp(tt, [a for a, _ in crowd_track], [b for _, b in crowd_track])
    out += loop * (0.10 + 0.25 * level)
    for p in ep["plies"]:
        if p["t0"] >= 0 and (p["capture"] or p.get("check")):
            amp = 0.9 if p.get("mate") else (0.6 if p.get("decisive") else 0.3)
            _place(out, S.crowd(3.5, seed=int(p["t0"] * 7), excite=amp), p["t0"] + (p["t1"] - p["t0"]) * 0.5, 0.35 * amp)
    if ep.get("env") != "night_hall":
        out += np.tile(S.torch_crackle(20.0, seed=11), int(np.ceil(dur / 20.0)))[:n] * 0.05
    return out


def music_stem(ep: dict, seed: int = 42) -> np.ndarray:
    dur = ep["duration"] + 1
    key = [(0, 0.35), (max(1.0, ep.get("intro_s", 5)), 0.3)]
    for p in ep["plies"]:
        if p["t0"] < 0:
            continue
        if p.get("decisive") or p.get("mate"):
            key += [(p["t0"] - 4, 0.45), (p["t0"], 0.85), (p["t1"] + 6, 0.5)]
        elif p["capture"]:
            key += [(p["t0"], 0.55), (p["t1"] + 3, 0.35)]
    key.append((dur, 0.3))
    key.sort()
    return S.music_bed(dur, key, seed=seed)


def narration_stem(ep: dict, narr: list[dict]) -> np.ndarray:
    n = int((ep["duration"] + 1) * SR)
    out = np.zeros(n, dtype=np.float32)
    for item in narr:
        x, sr = sf.read(item["wav"], dtype="float32")
        if x.ndim > 1:
            x = x.mean(axis=1)
        assert sr == SR, f"narration must be {SR} Hz"
        _place(out, x, item["t"], 1.0)
    return out


def duck(bed: np.ndarray, voice: np.ndarray, depth_db: float = 12.0, attack: float = 0.03, release: float = 0.45) -> np.ndarray:
    """Envelope follower on the voice drives gain reduction on the bed (sidechain ducking)."""
    hop = 480
    frames = len(voice) // hop + 1
    v = np.pad(voice, (0, frames * hop - len(voice)))
    rms = np.sqrt(np.mean(v.reshape(frames, hop) ** 2, axis=1) + 1e-12)
    target = np.clip((20 * np.log10(rms + 1e-9) + 50) / 20, 0, 1)   # 0 when silent, 1 when speaking
    g = np.zeros(frames)
    a_c, r_c = np.exp(-hop / (attack * SR)), np.exp(-hop / (release * SR))
    cur = 0.0
    for i, x in enumerate(target):
        c = a_c if x > cur else r_c
        cur = c * cur + (1 - c) * x
        g[i] = cur
    gain = 10 ** (-depth_db * g / 20)
    gain = np.repeat(gain, hop)[: len(bed)]
    return bed * gain


def loudnorm(in_wav: Path, out_wav: Path, I: float = -14.0, TP: float = -2.0, LRA: float = 11.0, tol: float = 0.3) -> dict:
    """Loudness master: gain to the integrated target, then a 4x-oversampled peak limiter (true-peak safe),
    measured with ebur128 and corrected (limiting costs loudness) until |I - target| <= tol (max 4 passes)."""
    m0 = measure(in_wav)
    gain = I - m0["integrated_lufs"]
    lim = 10 ** ((TP - 0.3) / 20)
    passes = []
    for _ in range(4):
        af = (f"volume={gain:.2f}dB,aresample=192000,alimiter=limit={lim:.4f}:attack=2:release=60:level=false:asc=1,"
              f"aresample=48000")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(in_wav), "-af", af, "-ar", str(SR),
                        "-c:a", "pcm_s16le", str(out_wav)], check=True)
        m = measure(out_wav)
        passes.append({"gain_db": round(gain, 2), **m})
        if abs(m["integrated_lufs"] - I) <= tol and m["true_peak_dbtp"] <= TP + 0.2:   # AAC adds up to ~0.8 dB: final MP4 stays <= -1 dBTP (QA WCL002: -0.4)
            break
        gain += I - m["integrated_lufs"]
    return m | {"input": m0, "passes": passes}


def measure(wav: Path) -> dict:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(wav), "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    tail = r.stderr[r.stderr.rfind("Summary:"):]
    I = float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1))
    LRA = float(re.search(r"LRA:\s+(-?[\d.]+) LU", tail).group(1))
    TPk = float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail).group(1))
    return {"integrated_lufs": I, "lra": LRA, "true_peak_dbtp": TPk}


THINK_BED_DB = -9.0     # V3.1 pacing: the bed under the silent "think" pause stays near its level under speech


def think_gain(ep: dict, n: int, ramp: float = 0.4) -> np.ndarray | None:
    """Gain on the bed for a paced episode (episode["pacing"]["think"]): during each silent pause before a think move
    the bed is held THINK_BED_DB down, ramped in and out over `ramp` s, so the music does not swell to fill the
    silence the viewer is given to think. None for any other episode (V1/V2/V3 mixes are unchanged)."""
    think = ((ep.get("pacing") or {}).get("think")) or []
    if not think:
        return None
    t = np.arange(n) / SR
    depth = np.zeros(n)
    for w in think:
        a, b = w["silent_t0"], w["t0"]
        up = np.clip((t - (a - ramp)) / ramp, 0, 1)
        down = np.clip(((b + ramp) - t) / ramp, 0, 1)
        depth = np.maximum(depth, np.minimum(up, down))
    return (10 ** (THINK_BED_DB * depth / 20)).astype(np.float32)


def stems(ep: dict, narr: list[dict], music_seed: int = 42, impact_at: dict[int, float] | None = None) -> dict[str, np.ndarray]:
    """The three mixed stems before the master: voice, ducked bed (music + ambience), ducked SFX.
    Deterministic (seeded), so QA can rebuild them to measure ducking and voice-to-bed balance."""
    voice = narration_stem(ep, narr)
    thep = ep.get("piece_set") == "steel"          # V3.2: steel pieces, each with its own sound (audio/steel.py)
    if thep:
        from audio import steel
        sfx = steel.sfx(ep, impact_at).astype(np.float32)
    else:
        sfx = sfx_stem(ep, impact_at)
    amb = ambience_stem(ep)
    mus = music_stem(ep, music_seed)
    n = len(voice)
    sfx, amb, mus = (np.pad(x, (0, max(0, n - len(x))))[:n] for x in (sfx, amb, mus))
    bed = duck(mus * 0.42 + amb * 0.8, voice, depth_db=11.0)
    tg = think_gain(ep, n)
    if tg is not None:
        bed = bed * tg
    return {"voice": voice, "bed": bed,
            "bed_dry": mus * 0.42 + amb * 0.8, "music": mus * 0.42, "sfx": duck(sfx * 0.55, voice, depth_db=7.0) if thep else duck(sfx * 0.9, voice, depth_db=5.0)}


def build(ep: dict, narr: list[dict], out: Path, music_seed: int = 42, impact_at: dict[int, float] | None = None) -> dict:
    out.parent.mkdir(parents=True, exist_ok=True)
    st = stems(ep, narr, music_seed, impact_at)
    voice, bed, sfx_d = st["voice"], st["bed"], st["sfx"]
    mix = voice * 1.0 + bed + sfx_d
    mix = mix / max(1.0, float(np.max(np.abs(mix))) / 0.98)
    raw = out.with_suffix(".premaster.wav")
    sf.write(raw, mix.astype(np.float32), SR, subtype="FLOAT")
    stats = master_for_aac(raw, out)
    raw.unlink()
    return stats


def aac_true_peak(wav: Path) -> float:
    """True peak of the WAV after the same AAC encode the composite uses (192k, 48 kHz, stereo):
    the encoder overshoots on sharp SFX transients (QA WCL003: WAV -1.8 dBTP, MP4 +1.4 dBTP)."""
    m4a = wav.with_suffix(".tpcheck.m4a")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(wav), "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-ac", "2", str(m4a)], check=True)
    try:
        return measure(m4a)["true_peak_dbtp"]
    finally:
        m4a.unlink(missing_ok=True)


def master_for_aac(raw: Path, out: Path, ceiling: float = -1.2, tries: int = 4) -> dict:
    """loudnorm, then lower the limiter until the AAC-encoded true peak is <= ceiling (final MP4 <= -1 dBTP)."""
    TP, hist = -2.0, []
    for _ in range(tries):
        stats = loudnorm(raw, out, TP=TP)
        aac_tp = aac_true_peak(out)
        hist.append({"limiter_tp": TP, "wav_tp": stats["true_peak_dbtp"], "aac_tp": aac_tp, "lufs": stats["integrated_lufs"]})
        if aac_tp <= ceiling:
            break
        TP -= (aac_tp - ceiling) + 0.3
    return stats | {"aac_true_peak_dbtp": aac_tp, "aac_passes": hist}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    ap.add_argument("--narration", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ep = json.loads(Path(a.episode).read_text())
    narr = json.loads(Path(a.narration).read_text())
    print(json.dumps(build(ep, narr, Path(a.out))))


if __name__ == "__main__":
    main()
