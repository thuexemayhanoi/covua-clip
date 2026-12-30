"""13 bài nhạc nền của Phố Sáu Tư: tự viết nốt, tự tổng hợp nhạc cụ bằng mã.

    python nhac.py [thư mục ra] [--ten "Rón rén bí ẩn"]

Bài lặp được: đuôi vang được gập về đầu bài. Hợp âm và câu nhạc viết trong BAI; WAV không đưa vào repo."""
from __future__ import annotations

import csv
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nhac_cu as N  # noqa: E402
from nhac_cu import *  # noqa: E402,F403

H = lambda m: 440 * 2 ** ((m - 69) / 12)
# ---- nhạc cụ: f(nốt midi, giây) → tiếng
mocc = lambda m, d: (np.sin(PI2 * H(m) * T(.7)) * tat(.7, 8) + .35 * np.sin(PI2 * H(m) * 3.93 * T(.7)) * tat(.7, 26) + .12 * np.sin(PI2 * H(m) * 9.2 * T(.7)) * tat(.7, 60)) * .9
duong = lambda m, d: sum(np.sin(PI2 * H(m) * k * (1 + .00035 * k * k) * T(max(.5, d * 1.5))) / k ** 1.25 * np.exp(-T(max(.5, d * 1.5)) * (1.6 + .7 * k + max(0, m - 60) * .035)) for k in range(1, 9)) * np.minimum(1, T(max(.5, d * 1.5)) * 260) * .5
gayy = lambda m, d: ks(H(m), max(.35, d * 1.2), .9, .45, .994)
clav = lambda m, d: ks(H(m), max(.4, d * 1.3), .7, 1, .997) + .45 * ks(H(m + 12), max(.4, d * 1.3), .7, 1, .995)
dandon = lambda m, d: (lambda e: sum(np.sin(PI2 * k * np.cumsum(H(m) * (1 + .012 * np.sin(PI2 * 5.2 * T(e)) * np.minimum(1, T(e) * 3) + .03 * np.exp(-T(e) * 22))) / SR) / k ** 1.5 for k in range(1, 7)) * tat(e, 2.3, .004))(max(.6, d * 1.3)) * .6
sao = lambda m, d: (np.sin(PI2 * np.cumsum(H(m) * (1 + .006 * np.sin(PI2 * 5.1 * T(d)) * np.minimum(1, T(d) * 3))) / SR) + .22 * np.sin(PI2 * 2 * H(m) * T(d)) + .08 * np.sin(PI2 * 3 * H(m) * T(d)) + .07 * quet(d, (H(m) * 2, H(m) * 2.2), .3)) * vom(d, .05, .07) * .55
kentram = lambda m, d: thap(vuong(H(m), d, 18) + .3 * rang(H(m), d, 12), 900) * vom(d, .018, .05) * np.exp(-T(d) * 1.2) * .7
kendong = lambda m, d: (lambda y: .6 * thap(y, 1400) + .4 * thap(y, 3600) * np.exp(-T(d) * 5))(rang(H(m) * (1 - .012 * np.exp(-T(d) * 30)), d, 20)) * vom(d, .022, .06) * .5
chthuy = lambda m, d: go_mode(H(m), max(1.6, d), [(1, 1, 2), (2.0, .3, 3), (3.01, .22, 4.5), (5.2, .1, 8)]) * .5
nen_ = lambda m, d: sum(np.sin(PI2 * H(m) * q * T(d) + p) for q, p in ((.997, 0), (1.003, 1), (2.0, 2), (.5, .4))) * vom(d, min(.8, d * .35), min(.9, d * .35)) * .16
tramm = lambda m, d: np.tanh(1.6 * np.sin(PI2 * H(m) * T(max(.2, d))) + .4 * np.sin(PI2 * 2 * H(m) * T(max(.2, d)))) * tat(max(.2, d), 5.5) * .8
tramtu = lambda m, d: (np.sin(PI2 * H(m) * T(d)) + .3 * np.sin(PI2 * 2 * H(m) * T(d)) + .12 * np.sin(PI2 * 3 * H(m) * T(d))) * vom(d, .06, .12) * .6
dayrung = lambda m, d: thap(sum(rang(H(m) * q, d, 14) for q in (.997, 1, 1.004)), 2600) * vom(d, .05, .08) * (.7 + .3 * np.sin(PI2 * 11 * T(d))) * .22
dientu = lambda m, d: thap(vuong(H(m), d, 14), 2400) * vom(d, .004, .03) * np.exp(-T(d) * 7) * .5
huyt = lambda m, d: sin(H(m) * (1 + .01 * np.sin(PI2 * 5.6 * T(d))), d) * vom(d, .035, .06) * .5 + .03 * quet(d, (H(m), H(m)), .15) * vom(d, .03, .05)
# ---- bộ gõ
kick = lambda v=1: v * np.sin(PI2 * (50 * T(.26) + 8 * (1 - np.exp(-T(.26) * 30)))) * tat(.26, 14, .001)
snare = lambda v=1: v * (.5 * np.sin(PI2 * 185 * T(.16)) * tat(.16, 26) + .55 * cao(nhieu(.16), 1400) * tat(.16, 28, .0006))
hat = lambda v=1: v * .4 * cao(nhieu(.05), 6500) * tat(.05, 85, .0005)
goc = lambda v=1, f=880: v * go_mode(f, .1, GO)
vtay = lambda v=1: v * tron(*[(sos(nhieu(.09), 900, 3200) * tat(.09, 45), a, 1) for a in (0, .011, .022)])
tda = lambda v=1, f=68: v * (np.sin(PI2 * (f * T(.5) + 7 * (1 - np.exp(-T(.5) * 24)))) * tat(.5, 7) + .2 * sos(nhieu(.5), 200, 1500) * tat(.5, 60))
lac_ = lambda v=1: v * .3 * cao(nhieu(.07), 4200) * vom(.07, .02, .04)
banh = lambda v=1, f=1500: v * .45 * go_mode(f, .09, [(1, 1, 60), (2.4, .6, 70), (4.1, .3, 90)])
tichh = lambda v=1, f=2100: v * .5 * tach(f)
keng3 = lambda v=1: v * .3 * go_mode(4200, .8, [(1, 1, 5), (1.52, .6, 7), (2.3, .4, 9)])
cym = lambda v=1: v * .5 * cao(nhieu(1.4), 4800) * tat(1.4, 3.4, .002)

CD = dict(M=(0, 4, 7), m=(0, 3, 7), d=(0, 3, 6), s=(0, 5, 7), M7=(0, 4, 7, 11), m7=(0, 3, 7, 10), D=(0, 4, 7, 10))
TEN = dict(C=0, Db=1, D=2, Eb=3, E=4, F=5, Gb=6, G=7, Ab=8, A=9, Bb=10, B=11)


def hopam(s):
    """'Am7' → (nốt gốc, các bậc)."""
    g = s[:2] if s[1:2] == "b" else s[:1]; q = s[len(g):]; return TEN[g], CD[{"": "M", "m": "m", "7": "D", "m7": "m7", "M7": "M7", "o": "d", "sus": "s"}[q]]


def cau(s, truong):
    """'0:1 2:.5 -:.5 4:1' → [(bậc trong giọng hoặc None, phách)]; dấu ' là lên quãng tám, , là xuống."""
    R_ = []
    for q in s.split():
        n, _, d = q.partition(":"); o = n.count("'") - n.count(","); n = n.strip("',"); thang = "#" in n; n = n.strip("#")
        R_.append((None if n == "-" else truong[int(n) % len(truong)] + 12 * (int(n) // len(truong) + o) + thang, float(d or 1)))
    return R_


class Bai:
    def __init__(self, bpm, o, phach=4, xoc=0.0):
        self.b, self.o, self.p, self.xoc = 60 / bpm, o, phach, xoc; self.dai = o * phach * self.b; self.L = np.zeros((int((self.dai + 3) * SR), 2)); self.ghi_ = []; self.v = None

    def dat(self, y, phach, v=1.0, pan=0.0):
        k = phach % 1; phach += self.xoc * (1 / 3 - .0) * .5 if abs(k - .5) < 1e-6 and self.xoc else 0
        i = int(phach * self.b * SR); y = y[: max(0, len(self.L) - i)]
        self.L[i : i + len(y), 0] += y * v * np.sqrt((1 - pan) / 2) * 1.414; self.L[i : i + len(y), 1] += y * v * np.sqrt((1 + pan) / 2) * 1.414

    def giai(self, nc, notes, tu, goc_, v=.5, pan=0.0, ngan=.95):
        t = tu
        for m, d in notes:
            if m is not None and self.v and t % 1 < .01 and (d >= 1 or t % self.p < .01):                   # nốt mạnh lệch hợp âm thì nhích về nốt gần nhất của hợp âm
                g, c = hopam(self.v[int(t // self.p)]); m = next((m + k for k in (0, -1, 1, -2, 2, -3, 3) if (goc_ + m + k - g) % 12 in c), m)
            if m is not None: self.ghi_.append((t, goc_ + m, d)); self.dat(nc(goc_ + m, d * self.b * ngan), t, v * (1.08 if (t % self.p) < .01 else 1), pan)
            t += d
        return t

    def xong(self, muc=-18.0, ngan_vang=.5, w=.16):
        CUOI['b'] = self
        L_ = np.stack([vang(self.L[:, k], ngan_vang, w)[: len(self.L)] for k in (0, 1)], 1); n = int(self.dai * SR); y = L_[:n].copy(); d = L_[n:]; y[: len(d)] += d[: len(y)]
        y -= y.mean(0); y *= 10 ** ((muc - N.lufs(y)) / 20); g = .86; y = np.where(np.abs(y) > g * .72, np.sign(y) * (g * .72 + g * .28 * np.tanh((np.abs(y) - g * .72) / (g * .28))), y); q = N.dinh4(y); return y * 10 ** (min(0, -1.2 - q) / 20)


TRUONG, THU, NGU, HOA, DOR = (0, 2, 4, 5, 7, 9, 11), (0, 2, 3, 5, 7, 8, 10), (0, 2, 4, 7, 9), (0, 2, 3, 5, 7, 8, 11), (0, 2, 3, 5, 7, 9, 10)
B_, CUOI = {}, {}
def bai(t, giong_): return lambda f: B_.__setitem__(t, (f, giong_)) or f


@bai("Phố ngày nhộn nhịp", (0, TRUONG))
def _():
    b = Bai(138, 32); vong_ = ["C", "Am", "F", "G"] * 2 + ["C", "Em", "F", "G"] + ["Am", "F", "G", "C"]; vong_ *= 2
    A1, A2 = "4:.5 2:.5 4:.5 5:.5 4:1 2:1 0:.5 1:.5 2:.5 4:.5 2:2", "5:.5 3:.5 5:.5 7:.5 5:1 3:1 4:.5 3:.5 1:.5 2:.5 1:2"; B1 = "7:1 6:.5 7:.5 4:1 -:1 6:1 5:.5 6:.5 4:1 -:1 5:.5 7:.5 9:.5 7:.5 5:1 3:1 4:.5 5:.5 6:.5 8:.5 7:2"
    b.v = vong_
    for i, h in enumerate(vong_):
        g, c = hopam(h); a = i * 4
        for k in (0, 2): b.dat(tramm(36 + g, .3), a + k, .55); b.dat(tramm(43 + g if g < 5 else 31 + g, .26), a + k + 1, .4)
        for k in range(4): [b.dat(gayy(60 + (g + q) % 12, .3), a + k + .5, .12, .3) for q in c[:3]]
        for k in range(8): b.dat(mocc(72 + (g + c[(k * 2 + i) % 3]) % 12, .2), a + k * .5, .1 + .06 * (k % 2 == 0), -.35)
        b.dat(kick(.6), a); b.dat(kick(.55), a + 2); b.dat(vtay(.3), a + 1); b.dat(vtay(.3), a + 3); [b.dat(lac_(.8 if k % 2 else .45), a + k * .5, 1, .5) for k in range(8)]
    for a, s in ((0, A1), (8, A2), (16, A1), (24, A2), (32, B1), (48, A1), (56, A2), (64, A1), (72, A2), (80, A1), (88, A2), (96, B1), (112, A1), (120, "5:.5 3:.5 5:.5 7:.5 5:1 3:1 1:.5 2:.5 1:.5 -1:.5 0:2")): b.giai(huyt if 64 <= a < 96 else mocc, cau(s, TRUONG), a, 72, .5 if 64 <= a < 96 else .62, .1)
    return b.xong()


@bai("Đêm hội lung linh", (9, THU))
def _():
    b = Bai(92, 20); v_ = ["Am", "F", "C", "G", "Am", "F", "Dm", "E"] + ["F", "G", "Em", "Am"] + ["Am", "F", "C", "G", "Dm", "F", "E", "Am"]
    b.v = v_
    for i, h in enumerate(v_):
        g, c = hopam(h); a = i * 4; [b.dat(nen_(57 + (g + q - 9) % 12, 4.2 * b.b), a, .55, p) for q, p in zip(c, (-.5, 0, .5))]; b.dat(tramtu(33 + (g - 9) % 12, 1.8 * b.b), a, .6); b.dat(tramtu(33 + (g + 7 - 9) % 12, 1.6 * b.b), a + 2, .42)
        for k in range(8): b.dat(chthuy(69 + (g + c[(0, 1, 2, 1, 2, 1, 0, 1)[k] % len(c)] - 9) % 12 + 12 * (k in (2, 4)), .4), a + k * .5, .17, .5 - k * .14)
        b.dat(tda(.4, 60), a); b.dat(lac_(.6), a + 1, 1, .4); b.dat(goc(.16, 700), a + 2.5, 1, -.4); b.dat(lac_(.6), a + 3, 1, .4)
    A = "4:1.5 2:.5 0:1 2:1 3:1.5 2:.5 0:2 2:1.5 4:.5 6:1 5:1 4:3 -:1"; C_ = "7:1 6:1 5:1.5 4:.5 6:1 5:1 4:2 4:1 3:1 2:1.5 1:.5 0:3 -:1"
    for a, s, nc in ((0, A, sao), (16, "4:1.5 2:.5 0:1 2:1 3:1.5 2:.5 0:2 3:1.5 4:.5 5:1 3:1 1:1 2:1 4:1 -:1", sao), (32, C_, mocc), (48, A, sao), (64, "3:1 4:1 5:1.5 3:.5 5:1 4:1 3:2 4:1 2:1 1:1 -1:1 0:3 -:1", sao)): b.giai(nc, cau(s, THU), a, 69, .5, -.1)
    return b.xong(ngan_vang=1.1, w=.28)


@bai("Rượt đuổi cuống cuồng", (2, HOA))
def _():
    b = Bai(150, 32); v_ = (["Dm"] * 2 + ["Gm", "Dm", "A7", "A7", "Dm", "A7"]) * 2 + (["Bb", "F", "C", "Dm", "Gm", "Dm", "E", "A7"]) * 1 + ["Dm"] * 2 + ["Gm", "Dm", "A7", "Bb", "A7", "Dm"]
    b.v = v_
    for i, h in enumerate(v_):
        g, c = hopam(h); a = i * 4; gk = 38 + (g - 2) % 12
        for k in range(8): b.dat(tramm(gk + (0, 0, 7, 0, 12, 0, 7, 5 if k == 7 and i % 2 else 0)[k] - (12 if gk > 45 else 0), .16), a + k * .5, .5 if k % 2 == 0 else .3)
        for k in range(16): b.dat(goc(.5 if k % 4 == 0 else .24, 1050 if k % 2 else 820), a + k * .25, .5, .5 if k % 2 else -.5)
        for k in range(4): b.dat(kick(.62), a + k); b.dat(snare(.4), a + k + .5); [b.dat(clav(62 + (g + q - 2) % 12, .12), a + k + .5, .09, .3) for q in c[:3]]
        if i % 8 == 7: [b.dat(snare(.18 + .05 * k), a + 2 + k * .25) for k in range(8)]
        if i % 16 == 0: b.dat(cym(.7), a, 1, .3)
    A = "0:.5 0:.25 1:.25 2:.5 0:.5 4:.5 2:.5 0:.5 2:.5 0:.5 0:.25 1:.25 2:.5 4:.5 7:1 4:1 3:.5 3:.25 4:.25 5:.5 3:.5 2:.5 3:.5 4:.5 2:.5 1:.5 6,:.5 1:.5 2:.5 1:1 6,:1"
    A2 = "4:.5 4:.25 5:.25 6:.5 4:.5 1:.5 4:.5 6:.5 5:.5 4:.5 2:.5 1:.5 6,:.5 4,:1 1:1 0:.5 0:.25 1:.25 2:.5 4:.5 7:.5 4:.5 2:.5 0:.5 6,:.5 1:.5 4:.5 1:.5 0:1 -:1"
    C_ = "7:1 5:.5 7:.5 9:1 7:1 8:1 4:.5 8:.5 9:1 -:1 8:.5 5:.5 8:.5 8:.5 8:1 4:1 7:.5 8:.5 5:.5 4:.5 2:2 5:.5 4:.5 3:.5 2:.5 3:1 5:1 4:.5 3:.5 2:.5 1:.5 0:2 1:1 3:1 5:1 3:1 4:.5 4:.25 4:.25 4:.5 6:.5 4:1 -:1"
    for a, s, nc in ((0, A, mocc), (16, A2, mocc), (32, A, kendong), (48, A2, kendong), (64, C_, mocc), (96, A, mocc), (112, A2, kendong)): b.giai(nc, cau(s, HOA), a, 74 if nc is mocc else 62, .6 if nc is mocc else .55, .1)
    return b.xong()


@bai("Rón rén bí ẩn", (4, HOA))
def _():
    b = Bai(96, 20, xoc=1); buoc_ = "0,:.5 -:.5 2,:.5 -:.5 3,:.5 -:.5 4,:.5 -:1.5 3,:.5 -:.5 2,:.5 -:1.5".split()
    v_ = ["Em", "Em", "Am", "Em", "C", "B", "Em", "B", "Em", "Em", "Am", "Em", "C", "B", "Em", "Em", "Am", "Em", "B", "Em"]
    cn = {"Em": (0, 2, 4, 3), "Am": (3, 5, 7, 5), "C": (5, 4, 3, 2), "B": (4, 3, 1, 6)}
    b.v = v_
    for i, h in enumerate(v_):
        g, c = hopam(h); a = i * 4
        for k, q in enumerate(cn[h]): b.dat(kentram(40 + HOA[q % 7] + 12 * (q // 7) - (12 if HOA[q % 7] > 7 else 0), .3), a + k, .8 if k % 2 == 0 else .6, -.2)
        b.dat(goc(.3, 640), a + 1, 1, .4); b.dat(goc(.3, 760), a + 3, 1, .4); b.dat(hat(.35), a + 1.5, 1, .5); b.dat(hat(.3), a + 3.5, 1, .5)
        if i % 4 == 3: [b.dat(gayy(64 + (g + q - 4) % 12, .2), a + 2.5, .22, .3) for q in c]; b.dat(keng3(.25), a + 3)
    A = "-:.5 7:.25 6:.25 7:.5 -:.5 4:.5 -:.5 2:.5 -:.5 -:.5 3:.25 2:.25 3:.5 -:.5 1:.5 -:.5 0:.5 -:.5 -:2 3:.5 5:.5 7:.5 -:.5 4:1.5 -:.5 2:.5 -:1.5"
    A2 = "-:.5 5:.5 4:.5 -:.5 3:.5 2:.5 -:1 4:.5 -:.5 3:.5 -:.5 1:.5 6,:.5 -:1 -:.5 0:.25 1:.25 2:.5 4:.5 7:1 -:1 6:.5 4:.5 1:.5 -:.5 0:.5 -:1.5"
    for a, s in ((0, A), (16, A2), (32, A), (48, A2)): b.giai(mocc if a < 32 else gayy, cau(s, HOA), a, 76 if a < 32 else 64, .5, .2, .6)
    b.giai(kentram, cau("7:.5 -:.5 6:.5 -:.5 5:.5 -:.5 4:.5 -:.5 3:.5 -:.5 2:.5 -:.5 1:.5 -:.5 0:.5 -:.5 4:.5 -:.5 1:.5 -:.5 6,:.5 -:.5 4,:.5 -:.5 0:.5 -:3.5", HOA), 64, 52, .5, .1)
    return b.xong(ngan_vang=.8, w=.2)


@bai("Ấm lòng quán trà", (7, TRUONG))
def _():
    b = Bai(76, 16); v_ = ["G", "Em", "C", "D", "G", "Bm", "C", "D7", "Em", "C", "G", "D", "C", "Bm", "D7", "G"]
    b.v = v_
    for i, h in enumerate(v_):
        g, c = hopam(h); a = i * 4; b.dat(duong(43 + (g - 7) % 12 - (12 if (g - 7) % 12 > 7 else 0), 2 * b.b), a, .5); b.dat(duong(43 + (g - 7) % 12 - (12 if (g - 7) % 12 > 7 else 0) + 7, 1.6 * b.b), a + 2, .3)
        for k in range(1, 8): b.dat(duong(55 + (g + c[(0, 2, 1, 2, 0, 2, 1, 2)[k] % len(c)] - 7) % 12, .7 * b.b), a + k * .5, .2, -.25)
        [b.dat(nen_(55 + (g + q - 7) % 12, 4.1 * b.b), a, .3, .4) for q in c[:3]]
    A = "4:1.5 5:.5 4:1 2:1 2:1.5 1:.5 0:2 3:1 2:.5 1:.5 2:1 4:1 1:3 -:1"; A2 = "4:1.5 5:.5 6:1 4:1 6:1.5 5:.5 3:2 5:1 4:.5 3:.5 2:1 3:1 1:3 -:1"; C_ = "2':1.5 1':.5 0':1 6:1 5:1.5 4:.5 2:2 4:1 2:1 1:.5 2:.5 4:1 1:3 -:1"; C2 = "5:1.5 4:.5 3:1 5:1 5:1 6:1 4:.5 3:.5 1:1 3:1 5:1 4:.5 3:.5 1:.5 6,:.5 0:3 -:1"
    for a, s, nc in ((0, A, duong), (16, A2, sao), (32, C_, sao), (48, C2, duong)): b.giai(nc, cau(s, TRUONG), a, 67, .62 if nc is duong else .42, .15)
    return b.xong(ngan_vang=1.0, w=.22)


@bai("Lớp học tinh nghịch", (5, TRUONG))
def _():
    b = Bai(126, 24, xoc=1); v_ = ["F", "F", "Bb", "C", "F", "Dm", "Gm", "C"] * 2 + ["Bb", "C", "Am", "Dm", "Gm", "C", "F", "F"]
    b.v = v_
    for i, h in enumerate(v_):
        g, c = hopam(h); a = i * 4
        for k in range(4): b.dat(gayy((41 + (g - 5) % 12 if k % 2 == 0 else 48 + (g - 5) % 12) - (12 if (g - 5) % 12 > 5 and k % 2 else 0), .3), a + k, .5); [b.dat(gayy(65 + (g + q - 5) % 12, .15), a + k + .5, .1, .35) for q in c]
        b.dat(vtay(.34), a + 1, 1, -.2); b.dat(vtay(.34), a + 3, 1, .2); b.dat(kick(.4), a); b.dat(kick(.35), a + 2); [b.dat(goc(.14, 1200), a + k + .5, 1, .5) for k in range(4)]
        if i % 8 == 7: b.dat(vtay(.3), a + 3.5)
    A = "0:.5 2:.5 4:.5 2:.5 5:1 4:1 0:.5 2:.5 4:.5 7:.5 4:2 3:.5 5:.5 7:.5 5:.5 3:1 5:1 4:.5 3:.5 1:.5 2:.5 1:2"; A2 = "0:.5 2:.5 4:.5 2:.5 5:1 4:1 5:.5 4:.5 2:.5 0:.5 2:2 1:.5 3:.5 5:.5 3:.5 4:.5 3:.5 1:1 4:.5 2:.5 1:.5 6,:.5 1:1 -:1"; C_ = "7:1 5:1 3:1 5:1 6:1 4:1 1:2 4:.5 2:.5 4:.5 6:.5 4:2 5:.5 4:.5 2:.5 0:.5 2:2 1:1 3:1 5:1 3:1 4:1 6:1 8:1 6:1 7:1 4:1 2:1 4:1 0:2 -:2"
    for a, s, nc in ((0, A, mocc), (16, A2, mocc), (32, A, huyt), (48, A2, huyt), (64, C_, mocc)): b.giai(nc, cau(s, TRUONG), a, 77 if nc is mocc else 77, .6 if nc is mocc else .5, 0)
    return b.xong()


@bai("Hội thao rộn ràng", (10, TRUONG))
def _():
    b = Bai(132, 28); v_ = ["Bb", "Bb", "Eb", "F", "Bb", "Gm", "Cm", "F"] * 2 + ["Eb", "F", "Dm", "Gm", "Cm", "F7", "Bb", "F"] + ["Bb", "Eb", "F", "Bb"]
    b.v = v_
    for i, h in enumerate(v_):
        g, c = hopam(h); a = i * 4
        for k in (0, 2): b.dat(kendong(46 + (g - 10) % 12 - 12, .32), a + k, .5); b.dat(kendong(46 + (g + 7 - 10) % 12 - 12, .28), a + k + 1, .38)
        for k in range(4): b.dat(tda(.5 if k % 2 == 0 else .3, 58), a + k); [b.dat(kendong(58 + (g + q - 10) % 12, .14), a + k + .5, .16, .3 * (-1) ** j) for j, q in enumerate(c[:3])]
        for k, w in enumerate((.4, .12, .18, .24, .4, .12, .3, .2)): b.dat(snare(w), a + k * .5, .8, .15)
        if i % 4 == 3: [b.dat(snare(.14 + .03 * k), a + 3 + k * .125, .8) for k in range(8)]
        if i % 8 == 0: b.dat(cym(.7), a, 1, -.3)
        if i % 8 in (3, 7): b.dat(vtay(.5), a + 1); b.dat(vtay(.5), a + 2); b.dat(vtay(.5), a + 2.5)
    A = "4,:.5 4,:.25 4,:.25 0:1 0:.5 2:.5 4:1 4:1 2:.5 4:.5 7:2 5:1 7:.5 5:.5 3:1 5:1 4:1 3:.5 2:.5 1:2"; A2 = "4,:.5 4,:.25 4,:.25 0:1 0:.5 2:.5 4:1 5:.5 4:.5 2:.5 0:.5 2:2 1:1 3:.5 5:.5 3:1 1:1 4:.5 3:.5 2:.5 1:.5 4:2"; C_ = "7:1.5 5:.5 3:1 5:1 6:1.5 4:.5 1:2 6:1 4:.5 6:.5 8:1 6:1 5:1 2:1 0:2 3:1 1:.5 3:.5 5:1 3:1 4:1 3:.5 1:.5 6,:1 4,:1 0:1 2:1 4:1 7:1 4:2 -:2"; K = "0:.5 0:.25 0:.25 2:.5 4:.5 7:1 4:1 5:1 7:.5 9:.5 7:2 8:1 6:1 4:.5 5:.5 6:1 7:1 7:.5 7:.5 7:2"
    for a, s in ((0, A), (16, A2), (32, A), (48, A2), (64, C_), (96, K)): b.giai(kendong, cau(s, TRUONG), a, 70, .75, 0); b.giai(sao, cau(s, TRUONG), a, 82, .2, .3)
    return b.xong()


@bai("Vũ trụ lơ lửng", (2, DOR))
def _():
    b = Bai(66, 14); v_ = ["Dm7", "G", "Dm7", "CM7", "FM7", "C", "Am7", "G", "Dm7", "G", "FM7", "CM7", "G", "Dm7"]
    b.v = v_
    for i, h in enumerate(v_):
        g, c = hopam(h); a = i * 4; [b.dat(nen_(50 + (g + q - 2) % 12 + 12 * (j % 2), 5.2 * b.b), a, .62, (-.7, .7, -.3, .3)[j]) for j, q in enumerate(c)]; b.dat(tramtu(38 + (g - 2) % 12 - (12 if (g - 2) % 12 > 6 else 0), 4 * b.b), a, .5)
        for k, q in enumerate((0, 2, 1, 3, 2, 1)): b.dat(chthuy(74 + (g + c[q % len(c)] - 2) % 12 + 12 * (k in (3,)), 2), a + (0, .75, 1.5, 2.25, 3, 3.5)[k], .2, (-.8, -.4, 0, .4, .8, .2)[k])
        if i % 2: b.dat(.12 * quet(3.5, (400, 1600, 500), .3) * vom(3.5, 1.2, 1.6), a)
    A = "4:3 2:1 3:2 1:2 0:3 -1:1 2:4 4:3 6:1 7:2 4:2 5:3 4:1 3:4"
    for a, s in ((0, A), (32, "7:3 5:1 6:2 4:2 5:3 4:1 2:4 3:3 1:1 0:4")): b.giai(sao, cau(s, DOR), a, 74, .32, .1)
    return b.xong(ngan_vang=1.8, w=.42)


@bai("Thời cổ trống sáo", (9, (0, 3, 5, 7, 10)))
def _():
    b = Bai(100, 20); V5 = (0, 3, 5, 7, 10); v_ = ["Am", "Am", "Dm", "Am", "Am", "G", "Em", "Am"] * 2 + ["Dm", "Am", "Em", "Am"]
    b.v = v_
    for i, h in enumerate(v_):
        g, c = hopam(h); a = i * 4; b.dat(dandon(45 + (g - 9) % 12 - (12 if (g - 9) % 12 > 7 else 0), 1.6 * b.b), a, .55); b.dat(dandon(52 + (g - 9) % 12 - (12 if (g - 9) % 12 > 4 else 0), .8 * b.b), a + 2.5, .32, .3)
        for k, w in ((0, .8), (1.5, .45), (2, .7), (3, .35), (3.5, .45)): b.dat(tda(w, 66 if w > .5 else 92), a + k, .7, -.1)
        for k in range(8): b.dat(goc(.2 if k % 2 else .1, 1500), a + k * .5, .7, .5)
        if i % 8 == 7: [b.dat(tda(.3 + .06 * k, 92), a + 2 + k * .25, .7) for k in range(8)]
    A = "0:1 2:.5 3:.5 4:1.5 3:.5 2:1 3:.5 2:.5 1:1 0:1 2:1.5 3:.5 2:1 1:1 0:3 -:1"; A2 = "5:1 4:.5 3:.5 5:1.5 4:.5 3:1 4:.5 3:.5 2:1 1:1 3:1.5 2:.5 1:.5 0:.5 -1:1 0:3 -:1"
    for a, s, nc in ((0, A, sao), (16, A2, sao), (32, A, dandon), (48, A2, sao), (64, "2:1.5 3:.5 2:1 1:1 0:2 1:1 0:1 -1:1.5 1:.5 3:1 2:1 0:3 -:1", sao)): b.giai(nc, cau(s, V5), a, 69 if nc is sao else 57, .5 if nc is sao else .7, .05)
    return b.xong(ngan_vang=.7, w=.18)


@bai("Cung điện nến", (7, HOA))
def _():
    b = Bai(116, 32, 3); v_ = ["Gm", "D", "Gm", "Cm", "Gm", "D7", "Gm", "D"] * 2 + ["Bb", "F", "Bb", "Eb", "Cm", "Gm", "D7", "D7"] + ["Gm", "D", "Gm", "Cm", "Gm", "D7", "Gm", "Gm"]
    b.v = v_
    for i, h in enumerate(v_):
        g, c = hopam(h); a = i * 3; b.dat(clav(43 + (g - 7) % 12 - (12 if (g - 7) % 12 > 6 else 0), .5), a, .5, -.2)
        for k in (1, 2): [b.dat(clav(55 + (g + q - 7) % 12, .28), a + k, .15, -.2 + .1 * j) for j, q in enumerate(c[:3])]
        b.dat(tramtu(31 + (g - 7) % 12, .8 * b.b), a, .22)
    A = "4:1 7:.5 6:.5 7:1 6:.5 5:.5 4:.5 3:.5 4:1 2:1 0:1 3:.5 4:.5 5:.5 4:.5 3:1 4:1 2:.5 1:.5 0:1 1:1 6,:1 4,:1 0:3 1:2 -:1"; A2 = "4:1 7:.5 6:.5 7:1 6:.5 5:.5 4:.5 3:.5 4:1 2:1 0:1 3:.5 4:.5 5:.5 4:.5 3:1 4:1 2:.5 1:.5 0:1 1:.5 2:.5 1:1 6,:1 0:3 1:3"
    for a, s in ((0, A), (24, A2), (72, A[: A.rindex("0:3")] + "0:3 0:2 -:1")): b.giai(clav, cau(s, HOA), a, 67, .6, .2)
    b.giai(clav, cau("2':1 1':.5 0':.5 2':1 1':1 -:1 4:1 2':.5 1':.5 0':1 4:1 5:1 4:.5 3:.5 2:1 3:1 2:.5 3:.5 5:1 4:1 2:1 0:1 1:.5 2:.5 1:.5 6,:.5 4,:1 1:2 -:1", HOA), 48, 67, .6, .2)
    return b.xong(ngan_vang=1.0, w=.22)


@bai("Máy móc lách cách", (0, DOR))
def _():
    b = Bai(120, 24); v_ = ["Cm7", "Cm7", "F", "Cm7", "Bb", "F", "Cm7", "Cm7"] * 2 + ["Eb", "F", "Gm", "Cm", "Eb", "F", "Cm7", "Cm7"]
    b.v = v_
    for i, h in enumerate(v_):
        g, c = hopam(h); a = i * 4
        for k in range(16):
            if (k * 5 + 3) % 8 < 5: b.dat(dientu(48 + g + (c[(k * 3) % len(c)] if k % 4 else 0) - (12 if g > 7 else 0), .18), a + k * .25, .32 if k % 4 else .45, .3 * np.sin(k))
        for k in range(8): b.dat(banh(.8 if k % 2 == 0 else .45, 1500 if k % 4 else 1150), a + k * .5, .7, -.5 if k % 2 else .5)
        for k in (0, 1.5, 2, 3.25): b.dat(goc(.5, 420), a + k, .8, -.3)
        b.dat(kick(.55), a); b.dat(kick(.5), a + 2); b.dat(vtay(.25), a + 1); b.dat(vtay(.25), a + 3); b.dat(ken_(), a + 3.5, .12, .4)
        if i % 4 == 3: b.dat(sin((500, 1500, 400), .25) * vom(.25, .02, .08), a + 3.5, .14, -.4)
    A = "0:.5 -:.25 0:.25 2:.5 4:.5 -:.5 6:.5 4:1 0:.5 -:.25 0:.25 2:.5 1:.5 0:2 3:.5 -:.25 3:.25 5:.5 7:.5 -:.5 5:.5 3:1 4:.5 2:.5 1:.5 2:.5 0:2"; A2 = "6:.5 -:.25 6:.25 8:.5 6:.5 -:.5 3:.5 1:1 3:.5 -:.25 3:.25 5:.5 3:.5 5:2 4:.5 2:.5 0:.5 2:.5 6:.5 4:.5 2:1 1:.5 2:.5 1:.5 -1:.5 0:2"; C_ = "7:1 6:.5 4:.5 2:1 4:1 5:1 3:.5 5:.5 7:2 8:.5 6:.5 4:.5 6:.5 8:1 6:1 7:2 4:2 7:1 6:.5 4:.5 2:1 4:1 5:1 7:.5 8:.5 9:1 7:1 7:1 4:1 2:1 1:1 0:3 -:1"
    for a, s, nc in ((0, A, dientu), (16, A2, dientu), (32, A, mocc), (48, A2, mocc), (64, C_, mocc)): b.giai(nc, cau(s, DOR), a, 72, .75 if nc is dientu else .55, 0)
    return b.xong()


ken_ = lambda: rang((700, 1100, 800), .12, 8) * vom(.12, .02, .04)


@bai("Nguy cấp đếm ngược", (9, tuple(range(12))))
def _():
    b = Bai(128, 24)
    for i in range(24):
        a = i * 4; bac = i // 4; g = 45 + bac; m = [0, 0, 3, -1][i % 4]                      # cứ bốn ô nhịp lên nửa cung
        for k in range(8): b.dat(tichh(1, 2200 if k % 2 else 1650), a + k * .5, .5, .5 if k % 2 else -.5); b.dat(tramm(g - 12 + m, .16), a + k * .5, .5 if k % 4 == 0 else .28)
        for k in range(4): b.dat(tda(.5 if k % 2 == 0 else .26, 56), a + k, .8)
        [b.dat(dayrung(g + 12 + m + q, 1.9 * b.b), a + p, .62, w) for p in (0, 2) for q, w in ((0, -.5), (3, 0), (6 if i % 4 == 3 else 7, .5))]
        s = [(0, .5), (None, .5), (3, .5), (None, .5), (2, .5), (0, .5), (-1, 1)] if i % 2 == 0 else [(7, .5), (None, .5), (6, .5), (None, .5), (3, .5), (2, .5), (0, 1)]
        b.giai(kentram if i < 8 else kendong, s, a, g + 12, .5, 0, .7)
        if i % 4 == 3: [b.dat(snare(.1 + .035 * k), a + 2 + k * .25, .9) for k in range(8)]
        if i >= 16: [b.dat(goc(.3, 1000), a + k * .25, .5, .4 * (-1) ** k) for k in range(16)]
    return b.xong()


@bai("Cú lật cuối tập", (0, TRUONG))
def _():
    b = Bai(120, 2, 3); b.dat(cao(nhieu(.12), 900)[::-1] * np.linspace(0, 1, len(T(.12))) ** 2, 0, .5); b.dat(tda(1.2, 44), .25, .9); b.dat(tramtu(31, 1.1), .25, .7); b.dat(thap(kendong(43, .9), 700), .25, .8)
    for a, m in ((2.75, (60, 64, 67)), (3.25, (60, 64, 67)), (3.75, (65, 69, 72)), (4.25, (67, 71, 74)), (4.75, (72, 76, 79))): [b.dat(kendong(q, .2 if a < 4.7 else .5), a, .4) for q in m]; b.dat(snare(.4), a); b.dat(mocc(m[2] + 12, .3), a, .5)
    b.dat(kick(.8), 4.75); b.dat(cym(.8), 4.75); b.dai = 3.0
    L_ = np.stack([vang(b.L[:, k], .4, .14)[: int(3.2 * SR)] for k in (0, 1)], 1); L_ *= np.minimum(1, (3.2 - np.arange(len(L_)) / SR) / .35)[:, None]
    y = L_ - L_.mean(0); y *= 10 ** ((-16 - N.lufs(y)) / 20); y = np.tanh(y * 1.05) * .9; return y * 10 ** (min(0, -1.2 - N.dinh4(y)) / 20)


def lam(ten):
    N.dat_hat(zlib.crc32(ten.encode())); return B_[ten][0]()


def mau_cao(y):
    """12 bậc cao độ (chroma) theo thời gian: để so hai bài và kiểm lệch giọng."""
    from scipy.signal import stft
    F, _, Z = stft(y.mean(1), SR, nperseg=8192, noverlap=4096); P = np.abs(Z) ** 2; k = (F > 110) & (F < 2000); b = np.round(12 * np.log2(F[k] / 440) + 69).astype(int) % 12; C = np.array([P[k][b == i].sum(0) for i in range(12)]); return C / (C.sum() + 1e-12)


def do(ten, y):
    C = mau_cao(y).sum(1); g, th = B_[ten][1]; trong_ = sum(C[(g + q) % 12] for q in th); e = np.sqrt(np.convolve((y ** 2).mean(1), np.ones(4800) / 4800, "same")[::2400]); noi = float(np.abs(y[-1] - y[0]).max())
    return dict(ten=ten, giay=round(len(y) / SR, 2), lufs=round(N.lufs(y), 1), dinh=round(N.dinh4(y), 1), trong_giong=round(float(trong_ / C.sum()), 3), lang_nhat=round(float(20 * np.log10(e[4:-4].min() + 1e-6)), 1), moi_noi=round(noi, 3), cat=int((np.abs(y) > .999).sum()))


def kiem(ds):
    loi = []
    for d, y in ds:
        lat = d["ten"] == "Cú lật cuối tập"; q = [t for t, x in (("dài sai", not (2.5 <= d["giay"] <= 3.5 if lat else 28 <= d["giay"] <= 62)), ("độ lớn", abs(d["lufs"] + (16 if lat else 18)) > 1.2), ("đỉnh quá −1", d["dinh"] > -1), ("lệch giọng", d["trong_giong"] < .8), ("chỗ nối lặp", d["moi_noi"] > .12 and not lat), ("cắt đỉnh", d["cat"] > 0), ("câm", d["lang_nhat"] < -62 and not lat)) if x]
        if q: loi.append((d["ten"], q))
    return loi


if __name__ == "__main__":
    ra = Path(next((a for a in sys.argv[1:] if not a.startswith("--") and sys.argv[sys.argv.index(a) - 1] != "--ten"), "work/pho-sau-tu/nhac")); ten = sys.argv[sys.argv.index("--ten") + 1].split(";") if "--ten" in sys.argv else list(B_); ds = []
    for t in ten: y = lam(t); N.ghi(ra / f"{t}.wav", y); ds.append((do(t, y), y)); print(ds[-1][0])
    with open(ra / "nhac.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, ds[0][0]); w.writeheader(); w.writerows(d for d, _ in ds)
    loi = kiem(ds); print(len(ds), "bài, lỗi", len(loi)); [print(" ", *q) for q in loi]
