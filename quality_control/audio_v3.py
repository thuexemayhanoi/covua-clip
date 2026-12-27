"""V3 sound and voice QA, measured on the real audio of the finished video (not judged from pictures).

    python -m quality_control.audio_v3 --ep V3S01 [--video out/V3S01.mp4]

Voice (what the viewer hears, from the final mix of the MP4):
  asr          every narration line is cut from the mix and transcribed offline (faster-whisper large-v3-turbo,
               quality_control/asr_worker.py); accuracy = 1 - syllable edit distance / reference syllables, after
               lower-casing, dropping punctuation, reading a lone digit as its word and chess file letters as letters
               ("đi" = d, "e" = e ...)
  rate         syllables per second of every TTS take
  overlap      no line may start before the previous one has ended (gate)
  balance      voice-to-bed level while the voice speaks, from the stems rebuilt with the same mixer code
  clipping     samples at full scale in the TTS takes
Sound:
  loudness     integrated -14 +/- 1 LUFS, true peak <= -1 dBTP on the MP4 audio (gate, as V1/V2)
  sfx_sync     the capture SFX transient (3-9 kHz rise) is found in the mix at every visual impact of the master
               timeline; audio may lead the picture by at most 40 ms and lag it by at most 60 ms (EBU R37) (gate)
  music        the music stem is audible (above -50 dBFS) over the video
  ducking      the bed drops while the voice speaks
  silence      no gap over 3 s where the mix falls below -50 dBFS

Scores are a written rubric over these measurements (no listening judge exists here); the penalties are fixed
below and recorded with the numbers, so a reader can recompute every score.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import unicodedata
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
ASR_PY = ROOT / ".cache" / "asr" / "venv" / "bin" / "python"
SR = 48000
LEAD_MS, LAG_MS = 40.0, 60.0          # EBU R37: audio early by more than 40 ms or late by more than 60 ms is detectable
RATE_WINDOW = (2.5, 6.0)              # syllables per second for a narrated line
SILENCE_DB, SILENCE_MAX_S = -50.0, 3.0

# chess file letters as a Vietnamese reader says them, and the ASR's spellings of them
LETTER_ALIASES = {
    "a": {"a"}, "b": {"b", "bê", "bi"}, "c": {"c", "xê", "xi", "si", "cê"}, "d": {"d", "đê", "đi", "dê", "di"},
    "e": {"e", "ê", "i"}, "f": {"f", "ép", "ef", "phờ"}, "g": {"g", "gờ", "gi", "giê"}, "h": {"h", "hát", "hắt", "ết"},
}
ALIAS = {v: k for k, vs in LETTER_ALIASES.items() for v in vs}
DIGITS = {"0": "không", "1": "một", "2": "hai", "3": "ba", "4": "bốn", "5": "năm", "6": "sáu", "7": "bảy", "8": "tám", "9": "chín"}
ALIAS.update({"bẩy": "bảy", "mốt": "một"})


# ------------------------------------------------------------------ text
def normalize(text: str) -> list[str]:
    t = unicodedata.normalize("NFC", text.lower())
    t = re.sub(r"(?<=\d)[.,](?=\d{3}\b)", "", t)            # 1.858 -> 1858
    t = re.sub(r"\b([a-h])([1-8])\b", r"\1 \2", t)          # e6 -> e 6
    t = re.sub(r"[^\w\s]", " ", t)
    # a lone digit is read as its word (ranks "thứ 2" = "thứ hai", "b 8" = "b tám"); years stay digits on both sides
    return [ALIAS.get(DIGITS.get(w, w), DIGITS.get(w, w)) for w in t.split()]


def edit_distance(a: list[str], b: list[str]) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, y in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y))
        prev = cur
    return prev[-1]


def accuracy(ref: str, hyp: str) -> float:
    r, h = normalize(ref), normalize(hyp)
    return max(0.0, 1.0 - edit_distance(r, h) / max(1, len(r)))


# ------------------------------------------------------------------ signal
def decode(video: Path, sr: int = SR) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-map", "0:a:0", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32)


def clipped_samples(video: Path, sr: int = SR) -> int:
    """Samples at full scale in the film's own channels. Not on decode()'s mono: ffmpeg folds float stereo as 0.707 * (L + R),
    so two channels at 0.69 and 0.745 read 1.017 (WCL085, 509.17 s: "clipped" at a true peak of -1.7 dBTP)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-map", "0:a:0", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return int(np.sum(np.abs(np.frombuffer(raw, dtype=np.float32)) >= 0.999))


def _db(x: np.ndarray) -> np.ndarray:
    return 20 * np.log10(np.maximum(x, 1e-9))


def rms_frames(x: np.ndarray, hop: int, win: int | None = None) -> np.ndarray:
    win = win or hop
    n = max(0, (len(x) - win) // hop + 1)
    if n == 0:
        return np.zeros(0)
    idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
    return np.sqrt(np.mean(x[idx] ** 2, axis=1) + 1e-12)


def band(x: np.ndarray, lo: float, hi: float, sr: int = SR) -> np.ndarray:
    from scipy.signal import butter, sosfiltfilt
    return sosfiltfilt(butter(4, [lo, hi], btype="band", fs=sr, output="sos"), x).astype(np.float32)


def sfx_sync(mix: np.ndarray, impacts: list[dict], sr: int = SR) -> list[dict]:
    """Find the capture clash at each visual impact: the steepest rise of the 3-9 kHz envelope (5 ms hop) within
    +/-150 ms, kept only if it stands at least 6 dB over the level 0.6-0.2 s before the impact."""
    hi = band(mix, 3000, 9000, sr)
    hop = int(0.005 * sr)
    env = _db(rms_frames(hi, hop, 2 * hop))
    rows = []
    for e in impacts:
        c = int(e["t"] / 0.005)
        w0, w1 = max(1, c - 30), min(len(env) - 1, c + 30)
        b0, b1 = max(0, c - 120), max(1, c - 40)
        if w1 <= w0 or b1 <= b0:
            rows.append({**e, "found": False, "reason": "outside audio"})
            continue
        bg = float(np.median(env[b0:b1]))
        d = np.diff(env[w0 - 1:w1 + 1])
        k = int(np.argmax(d)) + w0
        peak = float(np.max(env[k:min(len(env), k + 12)]))
        rise = peak - bg
        off = (k * 0.005 - e["t"]) * 1000
        rows.append({**e, "found": rise >= 6.0, "rise_db": round(rise, 1), "offset_ms": round(off, 1),
                     "in_sync": rise >= 6.0 and -LEAD_MS <= off <= LAG_MS})
    return rows


def silence_gaps(mix: np.ndarray, sr: int = SR) -> list[list[float]]:
    r = _db(rms_frames(mix, int(0.1 * sr), int(0.4 * sr)))
    gaps, start = [], None
    for i, v in enumerate(list(r) + [0.0]):
        if v < SILENCE_DB and start is None:
            start = i
        elif v >= SILENCE_DB and start is not None:
            if (i - start) * 0.1 > SILENCE_MAX_S:
                gaps.append([round(start * 0.1, 1), round(i * 0.1, 1)])
            start = None
    return gaps


def stem_metrics(ep: dict, narr: list[dict], impact_at: dict[int, float]) -> dict:
    from audio import mixer
    st = mixer.stems(ep, narr, impact_at=impact_at)
    hop = int(0.05 * SR)
    v = rms_frames(st["voice"], hop)
    bed = rms_frames(st["bed"] + st["sfx"], hop)
    dry = rms_frames(st["bed_dry"], hop)
    bed_only = rms_frames(st["bed"], hop)
    mus = rms_frames(st["music"], int(SR), int(SR))
    speaking = _db(v) > -40
    if not speaking.any():
        return {"voice_frames": 0}
    vbr = _db(v[speaking]) - _db(bed[speaking])
    return {"voice_frames": int(speaking.sum()),
            "voice_to_bed_db_median": round(float(np.median(vbr)), 1),
            "voice_to_bed_db_p10": round(float(np.percentile(vbr, 10)), 1),
            "ducking_db": round(float(np.median(_db(dry[speaking]) - _db(bed_only[speaking]))), 1),
            "music_audible_pct": round(100 * float(np.mean(_db(mus) > SILENCE_DB)), 1)}


# ------------------------------------------------------------------ ASR
def run_asr(video: Path, segs: list[dict], cache_dir: Path) -> dict:
    if not ASR_PY.exists():
        return {"skipped": "offline ASR not installed (bash quality_control/setup_asr.sh)"}
    h = hashlib.sha256(video.read_bytes()).hexdigest()[:16]
    key = hashlib.sha256((h + json.dumps(segs, sort_keys=True)).encode()).hexdigest()[:16]
    cache_dir.mkdir(parents=True, exist_ok=True)
    out = cache_dir / f"asr_{key}.json"
    if not out.exists():
        sp = cache_dir / f"asr_{key}_segments.json"
        sp.write_text(json.dumps(segs))
        r = subprocess.run([str(ASR_PY), str(ROOT / "quality_control" / "asr_worker.py"), "--video", str(video),
                            "--segments", str(sp), "--out", str(out)], capture_output=True, text=True, cwd=ROOT)
        if r.returncode != 0 or not out.exists():
            return {"skipped": "ASR failed: " + r.stderr[-300:]}
    return json.loads(out.read_text())


# ------------------------------------------------------------------ rubric
def score_voice(m: dict) -> tuple[float | None, list[str]]:
    """10 minus fixed penalties. None when the ASR could not run (then nothing about the voice is claimed)."""
    if m.get("asr_skipped"):
        return None, [m["asr_skipped"]]
    pen, why = 0.0, []
    med = m["asr_accuracy_median"]
    for lim, p in ((0.85, 0.0), (0.75, 1.0), (0.65, 2.0), (0.5, 3.5)):
        if med >= lim:
            break
    else:
        p = 5.0
    if p:
        pen += p
        why.append(f"median ASR accuracy {med:.2f}: -{p}")
    bad = len(m["lines_below_half"])
    if bad:
        pen += min(2.0, 0.5 * bad)
        why.append(f"{bad} line(s) under 0.5 accuracy: -{min(2.0, 0.5 * bad)}")
    off = len(m["rate_outside"])
    if off:
        pen += min(1.5, 0.5 * off)
        why.append(f"{off} line(s) outside {RATE_WINDOW} syllables/s: -{min(1.5, 0.5 * off)}")
    vb = m.get("voice_to_bed_db_median")
    if vb is not None and vb < 10:
        p = 3.0 if vb < 6 else 1.5
        pen += p
        why.append(f"voice only {vb} dB over the bed: -{p}")
    clip = len(m["clipped_lines"])
    if clip:
        pen += min(1.0, 0.5 * clip)
        why.append(f"{clip} clipped TTS take(s): -{min(1.0, 0.5 * clip)}")
    return round(max(0.0, 10 - pen), 2), why


def score_sound(m: dict) -> tuple[float, list[str]]:
    pen, why = 0.0, []
    miss = [r["ply"] for r in m["sfx"] if not r["found"]]
    if miss:
        pen += min(3.0, 0.75 * len(miss))
        why.append(f"capture SFX not found at plies {miss}: -{min(3.0, 0.75 * len(miss))}")
    if m["music_audible_pct"] < 80:
        pen += 1.5
        why.append(f"music audible only {m['music_audible_pct']} % of the time: -1.5")
    if m["ducking_db"] < 6:
        pen += 1.0
        why.append(f"ducking only {m['ducking_db']} dB: -1")
    if m["silence_gaps"]:
        pen += min(2.0, 1.0 * len(m["silence_gaps"]))
        why.append(f"silent gaps {m['silence_gaps']}: -{min(2.0, 1.0 * len(m['silence_gaps']))}")
    if (m["loudness"].get("lra") or 0) > 15:
        pen += 0.5
        why.append(f"loudness range {m['loudness']['lra']} LU over 15: -0.5")
    return round(max(0.0, 10 - pen), 2), why


# ------------------------------------------------------------------ entry
def measure(ep_id: str, video: Path, window: tuple[float, float] | None = None) -> dict:
    """window (t0, t1): the video is a cut of the episode from t0 to t1 (a sample). Capture sounds and voice lines
    that lie wholly inside it are measured at their time minus t0; the stem metrics stay those of the episode plan."""
    from quality_control import qa as Q
    ep_dir = WORK / "episodes" / ep_id
    ep = json.loads((ep_dir / "episode.json").read_text())
    narr = json.loads((ep_dir / "narration.json").read_text())
    tl = json.loads((ep_dir / "v3" / "timeline.json").read_text())["events"]
    man = json.loads((ep_dir / "tts" / "manifest.json").read_text())
    script = {l["id"]: l["text"] for l in json.loads((ep_dir / "script.json").read_text())["lines"]}
    impact_at = {e["ply"]: e["impact_time"] for e in tl if e.get("captured_piece_id")}
    stems = stem_metrics(ep, narr, impact_at)
    if window:
        w0, w1 = window
        impact_at = {p: t - w0 for p, t in impact_at.items() if w0 + 0.3 <= t <= w1 - 0.5}
        narr = [dict(n, t=round(n["t"] - w0, 3)) for n in narr
                if n["t"] >= w0 and n["t"] + man[n["id"]]["seconds"] <= w1]
    mix = decode(video)
    loud = Q.check_loudness(video)
    loud["lra"] = _lra(video)
    sfx = sfx_sync(mix, [{"ply": p, "t": t} for p, t in sorted(impact_at.items())])
    clip_mix = clipped_samples(video)
    # voice
    items = sorted(narr, key=lambda n: n["t"])
    overlaps = []
    for a, b in zip(items, items[1:]):
        end = a["t"] + man[a["id"]]["seconds"]
        if end > b["t"] + 0.05:
            overlaps.append({"a": a["id"], "b": b["id"], "overlap_s": round(end - b["t"], 2)})
    segs = [{"id": n["id"], "t0": round(max(0.0, n["t"] - 0.05), 3), "t1": round(n["t"] + man[n["id"]]["seconds"] + 0.1, 3)} for n in items]
    asr = run_asr(video, segs, WORK / "qa" / f"{ep_id}_v3")
    lines, rate_out, clipped = [], [], []
    hyp = {x["id"]: x["text"] for x in asr.get("lines", [])}
    for n in items:
        info = man[n["id"]]
        rate = info["words"] / max(0.1, info["seconds"])
        if not RATE_WINDOW[0] <= rate <= RATE_WINDOW[1]:
            rate_out.append({"id": n["id"], "rate": round(rate, 2)})
        x, _ = sf.read(n["wav"], dtype="float32")
        if float(np.max(np.abs(x))) >= 0.999:
            clipped.append(n["id"])
        row = {"id": n["id"], "t": n["t"], "ref": script.get(n["id"], ""), "rate": round(rate, 2)}
        if n["id"] in hyp:
            row.update(asr=hyp[n["id"]], accuracy=round(accuracy(row["ref"], hyp[n["id"]]), 3))
        lines.append(row)
    accs = [l["accuracy"] for l in lines if "accuracy" in l]
    voice = {"lines": lines, "asr_model": asr.get("model"), "asr_revision": asr.get("revision"),
             "asr_skipped": asr.get("skipped"), "rate_outside": rate_out, "clipped_lines": clipped, "overlaps": overlaps,
             "asr_accuracy_median": round(float(np.median(accs)), 3) if accs else None,
             "asr_accuracy_mean": round(float(np.mean(accs)), 3) if accs else None,
             "lines_below_half": [l["id"] for l in lines if l.get("accuracy", 1) < 0.5],
             "voice_to_bed_db_median": stems.get("voice_to_bed_db_median"),
             "voice_to_bed_db_p10": stems.get("voice_to_bed_db_p10")}
    voice["score"], voice["penalties"] = score_voice(voice)
    voice["gates"] = {"no_overlap": not overlaps, "every_line_heard": None if asr.get("skipped") else all(hyp.get(l["id"]) for l in lines)}
    sound = {"loudness": loud, "sfx": sfx, "clipped_samples": clip_mix, "silence_gaps": silence_gaps(mix),
             "music_audible_pct": stems.get("music_audible_pct", 0.0), "ducking_db": stems.get("ducking_db", 0.0),
             "stems": stems}
    sound["score"], sound["penalties"] = score_sound(sound)
    sound["gates"] = {"loudness": loud.get("pass"), "sfx_sync": all(r.get("in_sync") for r in sfx) if sfx else True,
                      "no_clipping": clip_mix == 0}
    return {"sound": sound, "voice": voice}


def _lra(video: Path) -> float | None:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-map", "0:a:0", "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"LRA:\s+(-?[\d.]+) LU", r.stderr)
    return float(m[-1]) if m else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True)
    ap.add_argument("--video")
    a = ap.parse_args()
    video = Path(a.video) if a.video else ROOT / "out" / f"{a.ep}.mp4"
    m = measure(a.ep, video)
    for k in ("sound", "voice"):
        print(k, m[k]["score"], m[k]["gates"], m[k]["penalties"])
    print(json.dumps({"sfx": m["sound"]["sfx"], "stems": m["sound"]["stems"], "asr_median": m["voice"]["asr_accuracy_median"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
