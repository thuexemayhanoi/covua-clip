"""Sound effects of the steel piece set (3D board in the middle of the frame): every piece has its own voice.

Pawn = plated footsteps / sword on shield · Knight = hooves / neigh + steel · Bishop = heavy steps / elephant trumpet + steel
Rook = iron wheels / cannon-like ram · Queen = drawn blade / two quick cuts · King = slow heavy steps / greatsword
All synthesised here (numpy/scipy, seeded, no samples). The 2D board makes no sound.
"""
from __future__ import annotations

import numpy as np

from audio import synth as S

SR = S.SR
ATTACK_WIN = (0.35, 0.66)      # choreo.js
ATTACK_IMPACT = {"p": 0.5, "r": 0.52, "b": 0.5, "q": 0.5, "k": 0.52, "n": 0.55}   # steel.js CHAM = broadcast.py
STRIDE = 1.1                   # steel.js: stride 1 x scale CO


def _t(s: float) -> np.ndarray:
    return np.arange(int(s * SR)) / SR


def _curve(t: np.ndarray, pts: list[tuple[float, float]]) -> np.ndarray:
    return np.interp(t, [p[0] for p in pts], [p[1] for p in pts])


def _voiced(f0: np.ndarray, n_harm: int, tilt: float) -> np.ndarray:
    ph = 2 * np.pi * np.cumsum(f0) / SR
    return sum(np.where(k * f0 < 15000, np.sin(k * ph + 0.7 * k), 0) / k ** tilt for k in range(1, n_harm + 1))


def neigh(seed: int = 1, seconds: float = 1.15) -> np.ndarray:
    """Horse: a quick rise, then a long fall with a widening shake, ending in a snort."""
    r, t = S._rng(seed), _t(seconds)
    u, p = t / seconds, 1 + 0.06 * r.standard_normal()
    f0 = _curve(u, [(0, 620), (0.12, 1180), (0.3, 1060), (0.7, 700), (1, 430)]) * p
    rate = 11 + 2 * r.random()
    shake = np.sin(2 * np.pi * rate * t) * _curve(u, [(0, 0), (0.15, 0.03), (0.5, 0.11), (1, 0.14)])
    jitter = S.lowpass(r.standard_normal(len(t)), 40) * 0.25
    x = _voiced(f0 * (1 + shake + 0.02 * jitter), 14, 0.9)
    x = 0.5 * x + 1.4 * S.bandpass(x, 900, 1700) + 1.1 * S.bandpass(x, 2300, 3600)
    breath = S.bandpass(r.standard_normal(len(t)), 1500, 6000) * 0.35
    am = 1 - 0.55 * _curve(u, [(0, 0), (0.25, 0.3), (1, 1)]) * (0.5 + 0.5 * np.sin(2 * np.pi * rate * t + 1.2))
    x = (S.norm(x, 1) + breath) * am * _curve(u, [(0, 0), (0.06, 1), (0.65, 0.8), (1, 0)])
    ts = _t(0.32)
    snort = S.bandpass(r.standard_normal(len(ts)), 250, 2600) * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 27 * ts))) * np.exp(-ts / 0.1)
    out = np.zeros(len(t) + int(0.22 * SR))
    out[:len(t)] += x
    k = len(out) - len(ts)
    out[k:] += 0.45 * S.norm(snort, 1)
    return S.norm(out, 0.85)


def trumpet(seed: int = 1, seconds: float = 1.3) -> np.ndarray:
    """Elephant: a brassy blast that bends up, tears in the middle and falls off, over a chest rumble."""
    r, t = S._rng(seed), _t(seconds)
    u, p = t / seconds, 1 + 0.05 * r.standard_normal()
    f0 = _curve(u, [(0, 290), (0.1, 430), (0.35, 560), (0.6, 530), (0.85, 420), (1, 300)]) * p
    rough = S.lowpass(r.standard_normal(len(t)), 90)
    rough /= np.max(np.abs(rough))
    f = f0 * (1 + 0.035 * rough + 0.012 * np.sin(2 * np.pi * 6.5 * t))
    x = _voiced(f, 26, 0.55)
    x = np.tanh(1.8 * S.norm(x, 1))                                   # lip-buzz overdrive
    x = 0.6 * x + 1.5 * S.bandpass(x, 700, 1500) + 1.3 * S.bandpass(x, 2200, 4200)
    tear = 1 - _curve(u, [(0, 0.15), (0.35, 0.5), (0.7, 0.55), (1, 0.2)]) * (0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(52 + 14 * rough) / SR))
    air = S.bandpass(r.standard_normal(len(t)), 900, 5000) * 0.22
    rumble = np.sin(2 * np.pi * np.cumsum(46 + 10 * u) / SR) * 0.22
    x = (S.norm(x, 1) * tear + air) * _curve(u, [(0, 0), (0.07, 0.9), (0.4, 1), (0.8, 0.75), (1, 0)]) + rumble * _curve(u, [(0, 0), (0.3, 1), (1, 0)])
    return S.norm(_hall(x, seed, 0.22), 0.9)


def _hall(x: np.ndarray, seed: int, wet: float, tail: float = 0.7) -> np.ndarray:
    r, n = S._rng(seed + 900), int(tail * SR)
    ir = S.bandpass(r.standard_normal(n), 200, 5000) * S.expdecay(n, tail / 4)
    y = np.fft.irfft(np.fft.rfft(x, len(x) + n) * np.fft.rfft(ir, len(x) + n), len(x) + n)
    y = y / (np.max(np.abs(y)) or 1) * wet * np.max(np.abs(x))
    y[:len(x)] += x
    return y


def plate_step(seed: int = 1, heavy: float = 1.0) -> np.ndarray:
    """An iron statue set down on wood: thud, plate rattle, a short ring."""
    r, n = S._rng(seed), int(0.32 * SR)
    t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * np.cumsum((95 - 25 * min(heavy, 1.6)) * np.exp(-t * 9) + 45) / SR) * S.expdecay(n, 0.05 * heavy)
    wood = S.bandpass(r.standard_normal(n), 180, 900) * S.expdecay(n, 0.022 * heavy) * 0.8
    ring = sum(np.sin(2 * np.pi * f * (1 + 0.03 * r.standard_normal()) * t + 6 * r.random()) * S.expdecay(n, d) for f, d in ((1720, 0.03), (2610, 0.045), (3980, 0.03)))
    rattle = np.zeros(n)
    for _ in range(4):
        k = int(r.uniform(0.004, 0.09) * SR)
        m = min(n - k, int(0.02 * SR))
        rattle[k:k + m] += S.highpass(r.standard_normal(m), 3000) * S.expdecay(m, 0.004) * r.uniform(0.3, 0.8)
    return S.norm(1.1 * heavy * thud + wood + 0.13 * ring / heavy + 0.35 * rattle, 0.8)


def wheels(seconds: float, seed: int = 1) -> np.ndarray:
    """Siege tower on iron wheels: low rumble, a clack per spoke, a thin squeal of the axle."""
    r, t = S._rng(seed), _t(max(0.3, seconds))
    u, n = t / t[-1], len(t)
    speed = np.sin(np.pi * np.clip(u, 0, 1)) ** 0.6
    x = S.lowpass(r.standard_normal(n), 170, 3) * 6 * (0.75 + 0.25 * np.sin(2 * np.pi * np.cumsum(9 * speed) / SR))
    grind = S.bandpass(r.standard_normal(n), 700, 2600) * 0.28 * (0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(23 * speed) / SR))
    squeal = np.sin(2 * np.pi * np.cumsum(1450 + 120 * np.sin(2 * np.pi * 3.1 * t) + 40 * S.lowpass(r.standard_normal(n), 25)) / SR) * 0.09 * np.clip(np.sin(2 * np.pi * 2.3 * t), 0, 1)
    x = (S.norm(x, 0.8) + grind + squeal) * speed
    ph = np.floor(np.cumsum(10 * speed) / SR)
    for k in np.flatnonzero(np.diff(ph)):
        m = min(n - k, int(0.05 * SR))
        x[k:k + m] += S.bandpass(r.standard_normal(m), 300, 1800) * S.expdecay(m, 0.008) * 0.8
    return S.norm(x * np.minimum(1, np.minimum(t, t[-1] - t) / 0.05), 0.8)


def ram(seed: int = 1) -> np.ndarray:
    """The tower rams: a cannon-like report (crack + falling boom) and bending plate."""
    r, n = S._rng(seed), int(1.7 * SR)
    t = np.arange(n) / SR
    crack = S.lowpass(r.standard_normal(n), 3500) * S.expdecay(n, 0.028) * 1.2
    boom = np.sin(2 * np.pi * np.cumsum(125 * np.exp(-t * 6) + 38) / SR) * S.expdecay(n, 0.34) * 1.3
    roll = S.lowpass(r.standard_normal(n), 220) * S.expdecay(n, 0.4) * 2.2
    plate = S.metal_clash(seed, 1.0)[:n]
    x = crack + boom + roll
    x[:len(plate)] += 0.35 * S.lowpass(plate, 3000)
    return S.norm(np.tanh(1.3 * x), 0.95)


def draw(seed: int = 1, seconds: float = 0.42) -> np.ndarray:
    """Blade leaving the scabbard: a rising scrape, then a clean ring."""
    r, t = S._rng(seed), _t(seconds + 0.5)
    n, m = len(t), int(seconds * SR)
    u = np.clip(t / seconds, 0, 1)
    nz = r.standard_normal(n)
    x = (S.bandpass(nz, 1800, 4000) * (1 - u) + S.bandpass(nz, 4000, 9500) * u) * np.where(t < seconds, 0.3 + 0.7 * u ** 2, np.exp(-(t - seconds) / 0.02))
    ring = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((3150, 1), (4730, 0.6), (6890, 0.35))) * np.where(t < seconds, 0.35 * u ** 3, np.exp(-(t - seconds) / 0.14) * 0.35)
    return S.norm(x + ring, 0.6)


def sword(seed: int = 1, size: float = 1.0) -> np.ndarray:
    """Steel on steel; size > 1 is a heavier, lower blade."""
    x = S.metal_clash(seed, 1.0).astype(float)
    if size != 1.0:
        k = np.arange(0, len(x) - 1, 1 / size)
        x = np.interp(k, np.arange(len(x)), x)
    return S.norm(x, 0.85)


def shield(seed: int = 1) -> np.ndarray:
    r, x = S._rng(seed), sword(seed, 1.15)
    n = int(0.3 * SR)
    x[:n] += 0.9 * S.bandpass(r.standard_normal(n), 120, 700) * S.expdecay(n, 0.04) / 0.35 * 0.5
    return S.norm(x * np.exp(-np.arange(len(x)) / (0.35 * SR)), 0.85)


def topple(seed: int = 1, heavy: float = 1.0) -> np.ndarray:
    """The beaten statue hits the board and rocks to rest."""
    out = np.zeros(int(0.75 * SR))
    for k, (at, g) in enumerate(((0, 1), (0.13, 0.4), (0.22, 0.2))):
        x = plate_step(seed + k, heavy * 1.2)
        i = int(at * SR)
        out[i:i + len(x)] += g * x
    return S.norm(out, 0.8)


HEAVY = {"p": 0.8, "n": 1.0, "b": 1.25, "r": 1.6, "q": 0.95, "k": 1.5}
STEP_GAIN = {"p": 0.34, "n": 0.5, "b": 0.5, "q": 0.36, "k": 0.6}


def _before_blow(cry: np.ndarray, start: float, hit: float) -> np.ndarray:
    """An animal's cry that leaves room for the steel: its top (over 2.8 kHz) is held 10 dB down and the voice falls away
    over the last quarter second before the blow. Otherwise the cry covered the clash (QA sfx_sync: rise 2-4 dB, needs 6)."""
    low = S.lowpass(cry, 2800)
    x = low + 0.32 * (cry - low)
    t = start + np.arange(len(x)) / SR
    return x * np.clip(1 - (t - (hit - 0.3)) / 0.25, 0.12, 1)


def _roar(x: np.ndarray) -> np.ndarray:
    """The trumpet with its brass over 2.8 kHz held 18 dB down by a steep zero-phase filter. That band is where steel rings: the
    clash rose only 5.0 dB in the mix (WCL079 move 28…Bxg4, needs 6). The gentle filter of _before_blow leaks there, so lowering
    its top changes nothing; the roar keeps its loudness."""
    low = S.signal.sosfiltfilt(S.signal.butter(4, 2800, btype="low", fs=SR, output="sos"), x)
    return low + 0.12 * (x - low)


def _put(out: np.ndarray, x: np.ndarray, t: float, gain: float) -> None:
    i = int(round(t * SR))
    if i < 0:
        x, i = x[-i:], 0
    m = min(len(x), len(out) - i)
    if m > 0:
        out[i:i + m] += gain * x[:m]


def footfalls(dist: float, t0: float, t1: float, run: bool) -> list[float]:
    """Moments the rocking base touches down (choreo.js: smoothstep travel, two touches per stride)."""
    half, ts = STRIDE * (1.6 if run else 1) / 2, []
    u = np.linspace(0, 1, 600)
    s = dist * u * u * (3 - 2 * u)
    for k in range(1, int(dist / half + 1e-6) + 1):
        ts.append(t0 + (t1 - t0) * float(np.interp(k * half, s, u)))
    if not ts or t1 - ts[-1] > 0.08:
        ts.append(t1 - 0.03)
    return [b for a, b in zip([-9.0] + ts, ts) if b - a > 0.09]


def impact_time(p: dict, impact: float = 0.5) -> float:
    D = (p["t1"] - p["t0"]) * (0.72 if p.get("promotion") else 1.0)   # capture-promotion: the capture comes first (choreo.js)
    return p["t0"] + D * (ATTACK_WIN[0] + (ATTACK_WIN[1] - ATTACK_WIN[0]) * impact)


def sfx(ep: dict, impact_at: dict[int, float] | None = None) -> np.ndarray:
    """Effects of the whole episode, timed on the 3D board's own choreography (impact_at: ply -> measured blow)."""
    out = np.zeros(int((ep["duration"] + 1.5) * SR))
    types = {p["id"]: p["type"] for p in ep["pieces"]}
    sq = lambda s: np.array(["abcdefgh".index(s[0]), int(s[1])], float)
    for i, p in enumerate(ep["plies"]):
        if p["t0"] < 0:                          # played before the excerpt
            continue
        t0, D, seed = p["t0"], p["t1"] - p["t0"], 101 + 17 * i
        if p.get("promotion"):                   # the pawn walks (or strikes) first, then turns into the new piece
            _put(out, S.shimmer(1.6, seed=seed, base=1046), t0 + 0.6 * D if not p.get("capture") else t0 + 0.72 * D, 0.45)
            D *= 0.72 if p.get("capture") else 0.6
        for j, m in enumerate(p["moves"]):
            k, dist = types[m["id"]], float(np.linalg.norm(sq(m["to"]) - sq(m["from"])))
            if j == 0 and p.get("capture"):
                hit, vic = (impact_at or {}).get(p.get("ply"), impact_time(p, ATTACK_IMPACT[k])), types[p["capture"]["id"]]
                a, b = t0 + 0.1 * D, t0 + 0.35 * D
                if k == "n":
                    _put(out, _before_blow(neigh(seed), hit - 1.15, hit), hit - 1.15, 0.66)
                    for q, g in ((a, 0.4), (a + 0.07, 0.35), (b, 0.6), (b + 0.06, 0.5)):
                        _put(out, S.hoof(seed + int(q * 100)), q, g)
                    _put(out, sword(seed), hit, 0.8)
                elif k == "b":
                    _put(out, _before_blow(_roar(trumpet(seed)), hit - 1.2, hit), hit - 1.2, 0.78)
                    _put(out, sword(seed, 1.2), hit, 0.75)
                elif k == "r":
                    _put(out, wheels(b - a + 0.25, seed), a, 0.6)
                    _put(out, ram(seed), hit, 1.0)
                elif k == "q":
                    # her draw fades before the blow too: it ran up to it, so AAC split the first clash and QA took the second,
                    # deliberate slash 0.13 s later for the blow (WCL085 move 34…Qxc5: +128 ms)
                    _put(out, _before_blow(draw(seed), hit - 0.62, hit), hit - 0.62, 0.5)
                    _put(out, sword(seed, 0.86), hit, 0.75)
                    _put(out, sword(seed + 1, 0.8), t0 + D * (0.35 + 0.31 * 0.72), 0.7)
                elif k == "k":
                    # the scrape of the draw peaked 0.2 s before the blow and the low greatsword has little top: the clash rose
                    # only 5.7 dB (WCL063 move 53…Kxe2). The draw fades before the blow, and a bright edge rides on the blade.
                    _put(out, _before_blow(draw(seed, 0.5), hit - 0.95, hit), hit - 0.95, 0.42)
                    _put(out, sword(seed, 1.5), hit, 0.85)
                    _put(out, sword(seed + 1, 1.05), hit, 0.45)
                    _put(out, S.impact_boom(seed), hit + 0.02, 0.5)
                else:
                    _put(out, shield(seed), hit, 0.8)
                if k not in "nr":
                    reach = max(0.3, dist - 1.0)
                    for q in footfalls(reach, a, b, reach > 2.2):
                        _put(out, plate_step(seed + int(q * 100), HEAVY[k]), q, STEP_GAIN[k])
                _put(out, topple(seed + 5, HEAVY[vic]), hit + 0.4, 0.5)
            elif k == "n":
                _put(out, S.hoof(seed), t0 + 0.12 * D, 0.5)
                _put(out, S.hoof(seed + 1), t0 + 0.2 * D, 0.45)
                _put(out, S.hoof(seed + 2), t0 + 0.82 * D, 0.75)
                _put(out, S.hoof(seed + 3), t0 + 0.9 * D, 0.65)
                _put(out, plate_step(seed, 1.0), t0 + 0.83 * D, 0.35)
            elif k == "r":
                _put(out, wheels(0.74 * D, seed), t0 + 0.13 * D, 0.6)
                _put(out, plate_step(seed, 1.4), t0 + 0.86 * D, 0.35)
            else:
                if k == "q":
                    _put(out, draw(seed, 0.3), t0 + 0.05 * D, 0.26)
                run = dist / max(0.05, 0.7 * D) > 2.4
                for q in footfalls(dist, t0 + 0.15 * D, t0 + 0.85 * D, run):
                    _put(out, plate_step(seed + int(q * 100), HEAVY[k]), q, STEP_GAIN[k])
        if p.get("mate"):
            _put(out, topple(seed + 9, 1.7), p["t1"] + 1.25, 0.95)
            _put(out, S.impact_boom(seed), p["t1"] + 1.25, 0.6)
    return out
