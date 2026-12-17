"""Original procedural SFX + music (numpy/scipy synthesis, no samples => no copyright risk).

All generators are deterministic (seeded). Sample rate 48 kHz, float32 in [-1, 1].
"""
from __future__ import annotations

import numpy as np
from scipy import signal

SR = 48000


def _rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def env_adsr(n: int, a=0.005, d=0.1, s=0.0, r=0.2, sr=SR) -> np.ndarray:
    t = np.arange(n) / sr
    e = np.zeros(n)
    a_n = min(n, int(a * sr))
    d_n = min(n - a_n, int(d * sr))
    r_n = min(n // 2, int(r * sr))
    e[:a_n] = np.linspace(0, 1, a_n, endpoint=False) if a_n else 0
    e[a_n:a_n + d_n] = np.linspace(1, s, max(1, d_n))[:len(e[a_n:a_n + d_n])]
    e[a_n + d_n:] = s
    if r_n and s > 0:
        e[-r_n:] *= np.linspace(1, 0, r_n)
    return e


def expdecay(n, tau, sr=SR):
    return np.exp(-np.arange(n) / (tau * sr))


def bandpass(x, lo, hi, order=2, sr=SR):
    sos = signal.butter(order, [lo, hi], btype="band", fs=sr, output="sos")
    return signal.sosfilt(sos, x)


def lowpass(x, f, order=2, sr=SR):
    return signal.sosfilt(signal.butter(order, f, btype="low", fs=sr, output="sos"), x)


def highpass(x, f, order=2, sr=SR):
    return signal.sosfilt(signal.butter(order, f, btype="high", fs=sr, output="sos"), x)


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) or 1.0
    return (x / m * peak).astype(np.float32)


# ---------------- SFX ----------------
def footstep(seed=1, heavy=1.0):
    r = _rng(seed)
    n = int(0.18 * SR)
    noise = r.standard_normal(n)
    thud = lowpass(noise, 300 + 200 * r.random()) * expdecay(n, 0.03 * heavy)
    click = highpass(noise, 2500) * expdecay(n, 0.004) * 0.3
    tone = np.sin(2 * np.pi * (70 + 30 * r.random()) * np.arange(n) / SR) * expdecay(n, 0.04) * 0.6
    return norm(thud + click + tone, 0.5 * heavy)


def hoof(seed=1):
    r = _rng(seed)
    n = int(0.12 * SR)
    noise = r.standard_normal(n)
    x = bandpass(noise, 400, 2200) * expdecay(n, 0.012) + np.sin(2 * np.pi * 180 * np.arange(n) / SR) * expdecay(n, 0.02) * 0.5
    return norm(x, 0.55)


def gallop(seconds, seed=3):
    out = np.zeros(int(seconds * SR))
    t, i = 0.0, 0
    pattern = [0.0, 0.09, 0.19, 0.3]
    while t < seconds - 0.2:
        for k, off in enumerate(pattern):
            s = int((t + off) * SR)
            h = hoof(seed + i * 4 + k)
            out[s:s + len(h)] += h[:len(out) - s]
        t += 0.42
        i += 1
    return norm(out, 0.6)


def metal_clash(seed=2, bright=1.0):
    r = _rng(seed)
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    base = 900 + 400 * r.random()
    for k, ratio in enumerate([1.0, 1.47, 2.09, 2.56, 3.17, 4.11, 5.4]):
        f = base * ratio * (1 + 0.01 * r.standard_normal())
        x += np.sin(2 * np.pi * f * t + r.random() * 6) * expdecay(n, 0.5 / (1 + k * 0.5)) / (1 + k * 0.4)
    hit = highpass(r.standard_normal(n), 1500) * expdecay(n, 0.01) * 1.5
    return norm((x * bright + hit) * env_adsr(n, 0.001, 1.3, 0, 0), 0.85)


def impact_boom(seed=4):
    r = _rng(seed)
    n = int(1.8 * SR)
    t = np.arange(n) / SR
    f = 90 * np.exp(-t * 2.2) + 32
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * expdecay(n, 0.45)
    crack = lowpass(r.standard_normal(n), 1800) * expdecay(n, 0.05)
    return norm(boom + 0.5 * crack, 0.95)


def whoosh(seconds=0.7, seed=5, up=True):
    r = _rng(seed)
    n = int(seconds * SR)
    noise = r.standard_normal(n)
    out = np.zeros(n)
    blocks = 24
    for b in range(blocks):
        a, z = b * n // blocks, (b + 1) * n // blocks
        frac = b / blocks if up else 1 - b / blocks
        fc = 300 + 3500 * frac
        out[a:z] = bandpass(noise[a:z], fc * 0.6, min(fc * 1.6, 20000))
    e = np.sin(np.pi * np.linspace(0, 1, n)) ** 1.5
    return norm(out * e, 0.6)


def shimmer(seconds=1.6, seed=6, base=880.0):
    r = _rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k in range(9):
        f = base * (1.5 ** (k % 5)) * (1 + 0.003 * r.standard_normal())
        start = int(r.random() * 0.6 * n)
        seg = np.zeros(n)
        seg[start:] = np.sin(2 * np.pi * f * t[: n - start]) * expdecay(n - start, 0.35)
        x += seg * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t))
    return norm(x * env_adsr(n, 0.05, seconds - 0.1, 0, 0), 0.5)


def brass(freqs, seconds, seed=7, bright=0.6):
    """Brass-like chord: detuned saws through a swelling low-pass."""
    r = _rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f in freqs:
        for d in (-0.004, 0.0, 0.005):
            ph = r.random()
            x += signal.sawtooth(2 * np.pi * f * (1 + d) * t + ph)
    e = env_adsr(n, 0.08, 0.3, 0.8, 0.5)
    y = lowpass(x * e, 900 + 2500 * bright)
    return norm(y, 0.7)


def horn_alert(seed=8):
    a = brass([146.8, 220.0], 0.9, seed, 0.5)
    return norm(a * env_adsr(len(a), 0.03, 0.5, 0.6, 0.3), 0.6)


def fanfare(seed=9):
    notes = [(0.0, [293.7, 440.0]), (0.28, [293.7, 440.0]), (0.5, [349.2, 523.3]), (0.9, [440.0, 587.3, 698.5])]
    out = np.zeros(int(3.2 * SR))
    for t0, ch in notes:
        dur = 2.2 if t0 > 0.8 else 0.3
        b = brass(ch, dur, seed + int(t0 * 10), 0.8)
        s = int(t0 * SR)
        out[s:s + len(b)] += b
    return norm(out, 0.8)


def crowd(seconds, seed=10, excite=0.0):
    """Arena crowd: many band-limited noise voices with slow random swells (+ cheers when excite>0)."""
    r = _rng(seed)
    n = int(seconds * SR)
    out = np.zeros(n)
    t = np.arange(n) / SR
    for v in range(10):
        lo = 250 + r.random() * 500
        band = bandpass(r.standard_normal(n), lo, lo * (1.8 + r.random()))
        lfo = 0.6 + 0.4 * np.sin(2 * np.pi * (0.1 + 0.3 * r.random()) * t + r.random() * 6)
        out += band * lfo
    if excite > 0:
        cheer = bandpass(r.standard_normal(n), 600, 3500) * excite
        swell = np.clip(np.sin(np.pi * np.linspace(0, 1, n)) * 1.3, 0, 1)
        out += cheer * swell * 3
    return norm(out, 0.5)


def torch_crackle(seconds, seed=11):
    r = _rng(seed)
    n = int(seconds * SR)
    x = lowpass(r.standard_normal(n), 900) * 0.15
    pops = np.zeros(n)
    for _ in range(int(seconds * 9)):
        p = int(r.random() * (n - 2000))
        pops[p:p + 400] += highpass(r.standard_normal(400), 2000) * expdecay(400, 0.002) * r.random()
    return norm(x + pops, 0.35)


# ---------------- music ----------------
SCALE_D_MINOR = [146.83, 164.81, 174.61, 196.00, 220.00, 233.08, 261.63, 293.66]


def drum(seed, low=True):
    r = _rng(seed)
    n = int(0.9 * SR)
    t = np.arange(n) / SR
    f0 = (58 if low else 110) * (1 + 0.03 * r.standard_normal())
    f = f0 * (1 + 1.5 * np.exp(-t * 30))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * expdecay(n, 0.28 if low else 0.16)
    skin = lowpass(r.standard_normal(n), 2500) * expdecay(n, 0.02) * 0.4
    return norm(body + skin, 0.9)


def music_bed(seconds: float, intensity: list[tuple[float, float]], seed: int = 42, bpm: float = 84.0) -> np.ndarray:
    """Original epic bed in D minor: drone + pulsing strings + war drums + brass swells.
    intensity: [(t, 0..1)] keyframes controlling drums/brass density."""
    r = _rng(seed)
    n = int(seconds * SR)
    t = np.arange(n) / SR
    it = np.interp(t, [k for k, _ in intensity] or [0], [v for _, v in intensity] or [0.3])
    beat = 60.0 / bpm
    # drone (D2 + A2) with slow filter movement
    drone = sum(signal.sawtooth(2 * np.pi * f * t + r.random()) for f in (73.42, 73.6, 110.0))
    drone = lowpass(drone, 380) * 0.35
    # chord progression i - VI - III - VII (Dm, Bb, F, C), 2 bars each
    prog = [[146.83, 174.61, 220.0], [116.54, 146.83, 174.61], [130.81, 174.61, 220.0], [130.81, 164.81, 196.0]]
    bar = beat * 4
    strings = np.zeros(n)
    for i in range(int(seconds / (bar * 2)) + 1):
        ch = prog[i % 4]
        s0 = int(i * bar * 2 * SR)
        ln = int(bar * 2 * SR)
        if s0 >= n:
            break
        seg_t = np.arange(min(ln, n - s0)) / SR
        pulse = 0.55 + 0.45 * (np.sin(2 * np.pi * (2 / beat) * seg_t) > 0)   # eighth-note ostinato
        tone = sum(signal.sawtooth(2 * np.pi * f * 2 * seg_t + r.random()) for f in ch)
        e = np.minimum(1, seg_t / 0.4) * np.minimum(1, (seg_t[-1] - seg_t + 1e-3) / 0.4)
        strings[s0:s0 + len(seg_t)] += tone * pulse * e
    strings = lowpass(strings, 1600) * 0.18
    # drums on beats, density follows intensity
    drums = np.zeros(n)
    k = 0
    tb = 0.0
    while tb < seconds - 1:
        lvl = float(np.interp(tb, t[::4800], it[::4800]))
        pattern = [1, 0, 0.6, 0] if lvl < 0.5 else [1, 0.5, 0.8, 0.6]
        for j, v in enumerate(pattern):
            if v and lvl > 0.15:
                d = drum(seed + k * 7 + j, low=(j % 2 == 0)) * v * (0.4 + 0.6 * lvl)
                s = int((tb + j * beat) * SR)
                drums[s:s + len(d)] += d[: max(0, n - s)]
        tb += beat * 4
        k += 1
    # brass swells on the downbeat of every other phrase when intense
    br = np.zeros(n)
    for i in range(int(seconds / (bar * 4)) + 1):
        t0 = i * bar * 4
        lvl = float(np.interp(t0, t[::4800], it[::4800]))
        if lvl > 0.55 and t0 + bar * 2 < seconds:
            b = brass(prog[(i * 2) % 4], bar * 2, seed + i, 0.4 + 0.4 * lvl) * lvl
            s = int(t0 * SR)
            br[s:s + len(b)] += b[: n - s]
    mix = drone * (0.6 + 0.4 * it) + strings * (0.5 + 0.5 * it) + drums * 0.55 + br * 0.35
    # fade in/out
    f = int(min(3.0, seconds / 4) * SR)
    mix[:f] *= np.linspace(0, 1, f)
    mix[-f:] *= np.linspace(1, 0, f)
    return norm(mix, 0.8)
