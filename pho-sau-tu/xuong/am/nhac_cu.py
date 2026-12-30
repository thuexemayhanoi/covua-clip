"""Bộ âm cơ bản tự tổng hợp cho Phố Sáu Tư: không dùng mẫu thu, cùng đầu vào thì ra cùng kết quả."""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, istft, lfilter, sosfilt, stft

SR = 48000
PI2 = 2 * np.pi
R = np.random.default_rng(64)
dat_hat = lambda s: globals().__setitem__("R", np.random.default_rng(s))
T = lambda d: np.arange(max(1, int(d * SR))) / SR
nhieu = lambda d: R.standard_normal(len(T(d)))
cv = lambda v, d: np.interp(np.linspace(0, 1, len(T(d))), np.linspace(0, 1, len(v)), v) if np.ndim(v) else np.full(len(T(d)), float(v))  # đường gấp khúc
sos = lambda y, lo, hi, b=2: sosfilt(butter(b, [max(20, lo), min(hi, SR * .49)], "band", fs=SR, output="sos"), y)
thap = lambda y, f, b=2: sosfilt(butter(b, f, "low", fs=SR, output="sos"), y)
cao = lambda y, f, b=2: sosfilt(butter(b, f, "high", fs=SR, output="sos"), y)
tat = lambda d, k, v=.002: np.exp(-T(d) * k) * np.minimum(1, T(d) / v)                       # gõ rồi tắt
vom = lambda d, a=.1, r=.2: np.minimum(1, T(d) / max(a, 1e-4)) * np.minimum(1, (d - T(d)) / max(r, 1e-4)).clip(0)  # lên, giữ, xuống
sin = lambda f, d: np.sin(PI2 * np.cumsum(cv(f, d)) / SR)
rang = lambda f, d, n=24: sum(np.sin(PI2 * k * np.cumsum(cv(f, d)) / SR) / k * (k * cv(f, d) < 15000) for k in range(1, n))     # sóng răng cưa không chồng phổ
vuong = lambda f, d, n=24: sum(np.sin(PI2 * k * np.cumsum(cv(f, d)) / SR) / k * (k * cv(f, d) < 15000) for k in range(1, n, 2))


def tron(*q, dai=None):
    """Trộn [(tiếng, giây bắt đầu, độ lớn)]."""
    q = [(x if isinstance(x, tuple) else (x, 0, 1)) for x in q]; q = [(x[0], x[1], x[2] if len(x) > 2 else 1) for x in q]
    n = int(dai * SR) if dai else max(int(a * SR) + len(y) for y, a, _ in q); o = np.zeros(n)
    for y, a, g in q:
        i = int(a * SR); y = y[: max(0, n - i)]; o[i : i + len(y)] += y * g
    return o


def quet(d, f, rong=.5, k=1.0):
    """Tiếng gió: nhiễu trắng qua cửa sổ tần số chạy theo đường f, rong tính theo quãng tám."""
    F, t, Z = stft(nhieu(d + .1), SR, nperseg=1024); c = np.interp(t, np.linspace(0, d, len(np.atleast_1d(f))), np.atleast_1d(f)); w = np.interp(t, np.linspace(0, d, len(np.atleast_1d(rong))), np.atleast_1d(rong))
    y = istft(Z * np.exp(-.5 * (np.log2(np.maximum(F, 1)[:, None] / c) / w) ** 2), SR, nperseg=1024)[1][: len(T(d))]
    return k * y / (np.abs(y).max() + 1e-9)


go_mode = lambda f, d, ds: sum(a * np.sin(PI2 * f * r * T(d) + i) * np.exp(-T(d) * k) for i, (r, a, k) in enumerate(ds)) * np.minimum(1, T(d) * 900)
GO = [(1, 1, 38), (2.57, .55, 60), (4.95, .3, 95), (7.1, .16, 140)]            # gỗ
KIM = [(1, 1, 5), (1.51, .6, 6), (2.76, .7, 8), (4.07, .45, 10), (5.4, .4, 13), (8.2, .25, 18)]  # tôn, xoong
CHUONG = [(1, 1, 3.2), (2, .5, 4.5), (2.76, .5, 6), (5.4, .28, 11), (8.9, .12, 18)]
SU = [(1, 1, 22), (1.83, .7, 26), (2.71, .6, 30), (4.3, .4, 38), (6.2, .3, 48)]                     # sành sứ
go = lambda f=420, v=1, d=.22: v * (go_mode(f, d, GO) + .35 * sos(nhieu(d), f * 2, f * 9) * tat(d, 160))
kim = lambda f=700, v=1, d=.9: v * (go_mode(f, d, KIM) + .3 * cao(nhieu(d), 4000) * tat(d, 120))
chuong = lambda f=1320, v=1, d=1.4: v * go_mode(f, d, CHUONG)
su = lambda f=1900, v=1, d=.35: v * (go_mode(f, d, SU) + .5 * cao(nhieu(d), 5000) * tat(d, 90))
bich = lambda f=95, v=1, d=.3, k=16: v * (np.sin(PI2 * (f * T(d) + f * .11 * (1 - np.exp(-T(d) * 38)))) * tat(d, k) + .3 * thap(nhieu(d), 900) * tat(d, 70))
tach = lambda f=2400, v=1, d=.05: v * (np.sin(PI2 * f * T(d)) + .6 * np.sin(PI2 * f * 1.47 * T(d))) * tat(d, 130, .0004)
giot = lambda f=900, v=1, d=.14: v * sin([f * .55, f * .8, f * 1.9], d) * tat(d, 26, .003)
vang = lambda y, d=.6, w=.3, toi=6000: np.concatenate([y, np.zeros(int(d * SR))]) + w * thap(fftconvolve(np.concatenate([y, np.zeros(int(d * SR))]), nhieu(d) * np.exp(-T(d) * 6.5 / d) / np.sqrt(d * SR / 13)), toi)[: len(y) + int(d * SR)]


def ks(f, d, v=1, sang=.5, giu=.996):
    """Dây gảy Karplus–Strong bằng bộ lọc hồi tiếp."""
    n = max(2, int(SR / f - .5)); x = np.zeros(len(T(d))); b = R.uniform(-1, 1, n); b = b - b.mean(); x[: min(n, len(x))] = (thap(b, 1500 + 9000 * sang) if n > 12 else b)[: len(x)]; a = np.zeros(n + 2); a[0] = 1; a[n], a[n + 1] = -giu * .5, -giu * .5
    return v * lfilter([1], a, x) * np.minimum(1, (d - T(d)) * 60)


NGAM = dict(a=(820, 1250, 2650), ă=(760, 1450, 2600), e=(560, 1900, 2600), ê=(400, 2150, 2850), i=(290, 2350, 3100), o=(560, 880, 2500), ô=(430, 760, 2500), u=(330, 720, 2350), ơ=(520, 1350, 2500), m=(260, 1000, 2200), ư=(340, 1400, 2400))


def giong(f0, am, d, hoi=.04, dau=1.0, rung=0, a=.03, r=.06, nh=46):
    """Giọng hoạt hình: họa âm nhân với các đỉnh cộng hưởng của nguyên âm; am = chuỗi nguyên âm, dau = cỡ khoang miệng."""
    t = T(d); f = cv(f0, d) * (1 + rung * np.sin(PI2 * 5.6 * t)); ph = PI2 * np.cumsum(f) / SR; F = np.array([[x * dau for x in NGAM[c]] for c in am]); o = np.zeros(len(t))
    P = [cv(F[:, j], d) for j in range(3)]; B = (110, 140, 210); G = (1, .62, .34)
    for k in range(1, nh):
        h = k * f; A = sum(g / (1 + ((h - p) / b) ** 2) for p, b, g in zip(P, B, G)) / k ** .35 * (h < 9000)
        o += A * np.sin(k * ph + k * k * .3)
    n = nhieu(d); o = o / (np.abs(o).max() + 1e-9) + hoi * 3.5 * sum(sos(n, max(80, np.mean(p) - 250), np.mean(p) + 250, 1) for p in P[:2])
    return o * vom(d, a, r)


def ghi(p, y):
    y = np.atleast_2d(np.asarray(y).T).T; Path(p).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(p), "wb") as f:
        f.setnchannels(y.shape[1]); f.setsampwidth(2); f.setframerate(SR); f.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())


def loc_k(y):
    """Bộ lọc K của ITU-R BS.1770 ở 48 kHz."""
    return lfilter([1, -2, 1], [1, -1.99004745483398, .99007225036621], lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585], y, axis=0), axis=0)


def do_lon(y, cua=.4):
    """Độ lớn tức thời lớn nhất (LUFS, cửa sổ 400 ms)."""
    z = loc_k(np.atleast_2d(np.asarray(y).T).T); n = int(cua * SR); z = np.vstack([z, np.zeros((max(0, n - len(z)), z.shape[1]))]); c = np.vstack([np.zeros((1, z.shape[1])), np.cumsum(z ** 2, 0)]); m = (c[n:] - c[:-n]) / n
    return -.691 + 10 * np.log10(m.sum(1).max() * (2 if z.shape[1] == 1 else 1) + 1e-12)


def lufs(y):
    """Độ lớn trung bình có cổng theo BS.1770."""
    z = loc_k(np.atleast_2d(np.asarray(y).T).T); n, b = int(.4 * SR), int(.1 * SR); q = np.array([(z[i : i + n] ** 2).mean(0).sum() for i in range(0, max(1, len(z) - n + 1), b)]) * (2 if z.shape[1] == 1 else 1); l = -.691 + 10 * np.log10(q + 1e-12); g = q[l > -70]
    if not len(g): return -99.0
    g = g[-.691 + 10 * np.log10(g) > -.691 + 10 * np.log10(g.mean()) - 10]
    return float(-.691 + 10 * np.log10(g.mean()))


def dinh4(y):
    """Đỉnh thật ước bằng nội suy bốn lần (dBTP)."""
    from scipy.signal import resample_poly
    return float(20 * np.log10(np.abs(resample_poly(y, 4, 1, axis=0)).max() + 1e-9))


def chuan(y, muc=-20.0, dinh=-1.5):
    """Bỏ lệch nền, đưa về cùng độ lớn, chặn đỉnh mềm, vuốt hai đầu."""
    y = np.asarray(y, float); y = y - y.mean(0); y = y * 10 ** ((muc - do_lon(y)) / 20); g = 10 ** (dinh / 20) * .97
    if np.abs(y).max() > g: y = np.where(np.abs(y) > g * .7, np.sign(y) * (g * .7 + g * .3 * np.tanh((np.abs(y) - g * .7) / (g * .3))), y)
    if dinh4(y) > dinh: y = y * 10 ** ((dinh - dinh4(y) - .02) / 20)
    n = min(96, len(y) // 8); w = np.ones(len(y)); w[:n] = np.linspace(0, 1, n); m = min(480, len(y) // 4); w[-m:] *= np.linspace(1, 0, m)
    return y * (w if y.ndim == 1 else w[:, None])
