"""149 tiếng động của Phố Sáu Tư, tự tổng hợp bằng mã, tên trùng danh mục matrix/tai.py.

    python tieng_dong.py [thư mục ra] [--ten "Phịch;Vút"]

Ghi WAV 48 kHz và tieng-dong.csv (số đo từng tiếng). WAV không đưa vào repo: chạy lại là có, giống hệt."""
from __future__ import annotations

import csv
import sys
import zlib
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nhac_cu as N  # noqa: E402
from nhac_cu import *  # noqa: E402,F403

r = lambda a, b: float(N.R.uniform(a, b))
lap = lambda k, f: tron(*[f(i, i / max(1, k - 1)) for i in range(k)])
ken = lambda d, f, m=.5, cong=(500, 1500, 2600): (lambda y: sum(sos(y, c * .85, c * 1.15, 1) * g for c, g in zip(cong, (1, .8, .5))))(rang(cv(f, d) * (1 + .02 * np.interp(T(d), np.arange(0, d + .02, .012), N.R.standard_normal(len(np.arange(0, d + .02, .012))))), d, 40)) * vom(d, .03, .06)  # bản lề, gỗ siết
coi = lambda d=.4, f=2350, v=1: v * sin(f * (1 + .035 * np.sin(PI2 * 29 * T(d))), d) * vom(d, .012, .03) + .12 * v * sos(nhieu(d), 1800, 4000) * vom(d, .01, .03)
vut = lambda d=.45, f=(350, 2600, 700), v=1, w=.45: v * quet(d, f, w) * np.sin(np.linspace(0, np.pi, len(T(d)))) ** 1.3
nay = lambda f0, f1, d=.22, v=1: v * sin([f0, (f0 + 2 * f1) / 3, f1], d) * tat(d, 7, .004)
buoc = lambda f=300, v=1: tron((go(f, .8 * v), 0), (bich(110, .7 * v, .14, 30), 0))
hoi = lambda d, f=(900, 1500), v=1, w=.7: v * quet(d, f, w)
dam = lambda k, d, f=(150, 330), am=("a",), tre=.3, hoi_=.05: tron(*[(giong([r(*f) * q for q in (1, 1.12, .95)], N.R.choice(am), d * r(.7, 1), hoi_, r(.9, 1.2)), r(0, tre), 1 / k ** .5) for _ in range(k)])
vo_tay = lambda k, d: tron(*[(sos(nhieu(.05), r(900, 1500), r(2200, 3800)) * tat(.05, 85), r(0, d), r(.4, 1)) for _ in range(k)])
manh = lambda k, d, f=(1500, 5200), fn=su: tron(*[(fn(r(*f), r(.2, 1)), d * r(0, 1) ** 1.8, 1) for _ in range(k)])
trong = lambda f=52, v=1, d=.5: v * (np.sin(PI2 * (f * T(d) + 6 * (1 - np.exp(-T(d) * 26)))) * tat(d, 8) + .22 * sos(nhieu(d), 200, 1800) * tat(d, 60))
tangg = lambda f=190, v=1: v * (np.sin(PI2 * (f * T(.2) + 3 * (1 - np.exp(-T(.2) * 40)))) * tat(.2, 20) + .5 * cao(nhieu(.2), 1500) * tat(.2, 38))
keng = lambda f, v=1, d=.6: v * (rang(f, d, 14) * .5 + vuong(f * 1.003, d, 10) * .3) * vom(d, .02, .1) * np.exp(-T(d) * 1.6)
S = {}
def tieng(ten):
    def g(f): S[ten] = f; return f
    return g
def nhieu_ten(**k): pass
A = S.update
# ---------------- va chạm, rơi, vỡ
A({
"Phịch": lambda: tron((bich(92, 1, .3), 0), (thap(nhieu(.12), 700) * tat(.12, 45), 0, .5)),
"Hự nặng": lambda: tron((giong([150, 118, 86], "ươ", .34, .12, .92, a=.01), 0, .8), (bich(70, .9, .35), .02)),
"Bộp trúng đầu": lambda: tron((go(620, 1), 0), (bich(170, .8, .2, 24), 0), (nay(900, 420, .3), .05, .35)),
"Đụng cốp": lambda: tron((go(360, 1), 0), (go(540, .8), .012), (bich(120, .7, .18), 0)),
"Cộc đầu": lambda: tron((go(820, 1), 0), (go(780, .5), .11), (chuong(1900, .12, .6), .06)),
"Tường đổ": lambda: vang(tron((bich(48, 1.2, .9, 6), .1), *[(tron((bich(r(80, 190), .8, .2, 22), 0), (sos(nhieu(.12), 500, 3500) * tat(.12, 40), 0, .6)), .02 + 1.1 * r(0, 1) ** 1.5, r(.3, .9)) for _ in range(26)], (thap(nhieu(1.5), 500) * vom(1.5, .1, 1), 0, .35)), .5, .25),
"Rào đổ": lambda: tron(*[(go(r(260, 560), 1), i * .055 + r(0, .02), 1 - i * .05) for i in range(9)], (bich(100, .8), .46)),
"Xoong nồi đổ": lambda: vang(tron(*[(kim(r(380, 1500), 1, r(.4, 1.1)), .9 * r(0, 1) ** 1.3, r(.3, 1)) for _ in range(13)], *[(kim(640, .5, .5), 1.0 + .09 * i * (1 - i * .035), .6 - .06 * i) for i in range(9)]), .3, .18),
"Đổ vỡ loảng xoảng": lambda: vang(tron((bich(80, .8), 0), (manh(34, 1.1), .03), *[(kim(r(500, 1700), .5, .6), r(.05, .8), .6) for _ in range(7)]), .4, .2),
"Sành vỡ": lambda: tron((su(1300, 1.1, .3), 0), (cao(nhieu(.2), 2500) * tat(.2, 30), 0, .7), (manh(18, .5, (2200, 6000)), .03)),
"Ngói vỡ": lambda: tron((su(720, 1, .22), 0), (sos(nhieu(.18), 700, 3000) * tat(.18, 32), 0, .8), (manh(10, .45, (650, 1500)), .04)),
"Cạch rơi": lambda: tron((go(900, 1, .12), 0), (go(980, .6, .1), .12), (go(1010, .35, .08), .19), (go(1030, .2, .07), .235)),
"Dính bẹp": lambda: tron((bich(150, .7, .14, 30), 0), (quet(.32, (500, 1400, 260), .5) * tat(.32, 11, .004), 0, .9), (sin([260, 120, 90], .3) * tat(.3, 12), .02, .5)),
"Ôm bẹp": lambda: tron((quet(.5, (300, 700, 420), .5) * vom(.5, .12, .3), 0, .7), (sin([420, 640, 380], .45) * vom(.45, .1, .2), .02, .35), (giong([300, 360, 250], "ưm", .4, .06, 1.2), .08, .6)),
"Nĩa cắm phập": lambda: tron((vut(.18, (2500, 900), 1), 0, .5), (bich(120, 1, .2, 26), .15), (kim(1180, .7, 1.2) * (1 + .5 * np.sin(PI2 * 23 * T(1.2))), .16)),
"Cắn rộp": lambda: tron(*[(sos(nhieu(.035), r(900, 1600), r(3500, 6000)) * tat(.035, 100), .02 + i * .014 + r(0, .01), r(.4, 1)) for i in range(11)], (bich(210, .4, .1, 45), 0)),
"Lộp bộp chốt": lambda: lap(8, lambda i, u: (go(r(420, 900), 1, .12), i * .085 + r(0, .03), .5 + .5 * r(0, 1))),
"Đất rung": lambda: thap(nhieu(1.8), 95, 3) * vom(1.8, .25, .8) * (1 + .6 * np.sin(PI2 * 7 * T(1.8))) * 6 + .4 * sin([42, 36, 40], 1.8) * vom(1.8, .3, .7),
})
# ---------------- bay, vút, trượt
A({
"Vút": lambda: vut(.42, (380, 3000, 900)),
"Bay vèo": lambda: tron((vut(.8, (300, 1900, 2600, 380), 1, .4), 0), (sin([420, 980, 300], .8) * vom(.8, .2, .4), 0, .12)),
"Né vèo": lambda: tron((vut(.2, (900, 3400, 1500)), 0), (vut(.18, (700, 2400)), .17, .6)),
"Rơi vù": lambda: tron((sin([1500, 900, 300], 1.1) * vom(1.1, .06, .1) * (1 + .1 * np.sin(PI2 * 8 * T(1.1))), 0, .35), (vut(1.1, (2600, 1500, 500), 1, .5), 0, .7)),
"Trượt két": lambda: ken(.55, (780, 1050, 700), cong=(1100, 2100, 3200)) + .3 * quet(.55, (1800, 2600), .4) * vom(.55, .03, .1),
"Phanh rít": lambda: (rang(cv((1650, 1720, 1300), .9) * (1 + .012 * N.R.standard_normal(len(T(.9)))), .9, 9) * .5 + .6 * quet(.9, (3300, 2500), .3)) * vom(.9, .03, .25),
"Hụt chân á": lambda: tron((nay(300, 1100, .16), 0, .5), (giong([420, 640, 520, 330], "aa", .55, .05, 1.2, .04), .1)),
"Cánh quạt vù": lambda: thap(nhieu(1.6), 900) * (.35 + .65 * np.maximum(0, np.sin(PI2 * 13 * T(1.6))) ** 2) * vom(1.6, .2, .4) + .25 * vuong(26, 1.6, 20) * vom(1.6, .2, .4),
"Lườm xoẹt": lambda: tron((vut(.16, (2500, 6500)), 0), (kim(2600, .35, .5), .09)),
"Gió thổi mũ": lambda: quet(1.2, (420, 900, 1300, 600), .45) * vom(1.2, .3, .5) + tron((nay(500, 900, .2), .55, .15), dai=1.2),
"Gió thổi rơm": lambda: tron((quet(1.6, (1800, 3200, 2200), .5) * (.55 + .45 * np.sin(PI2 * 1.7 * T(1.6))) * vom(1.6, .3, .6), 0), *[(cao(nhieu(.02), 3500) * tat(.02, 200), r(.1, 1.5), r(.2, .6)) for _ in range(40)]),
"Gió hú nhẹ": lambda: (quet(2.4, (420, 560, 470, 620, 430), .1) + .4 * quet(2.4, (840, 1100, 930), .12)) * vom(2.4, .6, .9),
"Quạt gầm": lambda: (thap(nhieu(1.8), 420) * 2 + .5 * rang((40, 88, 92), 1.8, 26)) * vom(1.8, .5, .4) * (1 + .25 * np.sin(PI2 * 21 * T(1.8))),
})
# ---------------- máy, chuông, còi
bip = lambda f, d=.1, v=1: v * (np.sin(PI2 * f * T(d)) + .25 * np.sin(PI2 * 2 * f * T(d))) * vom(d, .004, .012)
A({
"Còi bắt quả tang": lambda: tron((coi(.16), 0), (coi(.42, 2450), .2)),
"Còi cứu hỏa": lambda: (lambda y: sos(y, 500, 3200) + .3 * y)(rang(cv((500, 950, 500, 950, 500), 2.4), 2.4, 14)) * vom(2.4, .1, .3),
"Còi trọng tài": lambda: coi(.62, 2700),
"Còi trận đấu": lambda: tron((coi(.2, 2500), 0), (coi(.2, 2500), .28), (coi(.85, 2520), .56)),
"Còi báo động": lambda: tron(*[((vuong(620 if i % 2 else 830, .3, 14)) * vom(.3, .01, .02), i * .3, .7) for i in range(6)]),
"Còi tàu": lambda: vang(sum(rang(f, 1.3, 12) for f in (311, 370, 466)) * vom(1.3, .12, .25) + .25 * quet(1.3, (1500, 1800), .5) * vom(1.3, .1, .3), .5, .3, 3500),
"Còi xe dồn": lambda: tron(*[((vuong(392 * q, d, 16) + rang(494 * q, d, 12)) * vom(d, .01, .03), a, .5) for a, d, q in ((0, .13, 1), (.18, .13, 1), (.4, .5, 1.02), (.62, .3, .78), (1.0, .14, .78), (1.17, .3, 1))]),
"Súng hiệu": lambda: vang(tron((nhieu(.25) * tat(.25, 30, .0005), 0), (bich(110, 1, .3), 0)), .9, .35),
"Chuông cưới": lambda: tron(*[(chuong(f, .8, 2), i * .36, 1) for i, f in enumerate((784, 988, 1175, 784, 1175, 1568))]),
"Chuông hẹn giờ": lambda: tron(*[(chuong(2100 if i % 2 else 2350, 1, .2), i * .05, .7) for i in range(26)]),
"Chuông chợ đóng": lambda: tron(*[(kim(880, 1, 1.1), i * .42, 1 - .12 * i) for i in range(4)]),
"Điện thoại reo": lambda: tron(*[(tron(*[(chuong(1480 if i % 2 else 1860, .8, .12), i * .042, 1) for i in range(14)]), a, 1) for a in (0, .95)]),
"Thông báo dồn": lambda: tron(*[(tron((chuong(1568 * 2 ** (i / 12), .9, .4), 0), (chuong(2093 * 2 ** (i / 12), .7, .4), .06)), sum(.34 * .82 ** k for k in range(i)), .9) for i in range(8)]),
"Bíp": lambda: bip(1000, .14),
"Bíp cảnh báo": lambda: tron(*[(bip(1480, .09), i * .15, 1) for i in range(5)]),
"Ting hòa": lambda: tron((chuong(1047, .8, 1.6), 0), (chuong(1047, .8, 1.6), .14)),
"Ting nhận lệnh": lambda: tron((chuong(1319, .8, .6), 0), (chuong(1976, .9, 1.1), .08)),
"Ting dấu tốt": lambda: tron(*[(chuong(f, .8, 1), i * .075, 1) for i, f in enumerate((1047, 1319, 1568, 2093))]),
"Tè dấu dở": lambda: tron((keng(233, 1, .26), 0), (keng(220, 1, .26), .28), (keng(cv((208, 185), .75), 1, .75), .56)),
"Đếm ting ting": lambda: tron(*[(chuong(1175 + 60 * i, .8, .5), i * .3, 1) for i in range(5)]),
"Bộ đếm tích": lambda: tron(*[(tach(1800 + 25 * i, 1), i * .11, 1) for i in range(12)]),
"Tích tắc dồn": lambda: tron(*[(tach(2400 if i % 2 else 1750, 1), sum(.3 * .9 ** k for k in range(i)), .6 + .02 * i) for i in range(20)]),
"Đếm ngược": lambda: tron(*[(bip(740, .13), i * .5, 1) for i in range(3)], (bip(1480, .5), 1.5, 1)),
"Máy tính tít": lambda: tron(*[(bip(N.R.choice([880, 1175, 1397, 1760, 2093]), .045, .8), i * .068, 1) for i in range(15)]),
"Máy in người": lambda: tron((vuong(cv((95, 140, 95, 150, 100), 1.6), 1.6, 12) * vom(1.6, .05, .1), 0, .35), *[(quet(.16, (1800, 3600), .3) * vom(.16, .02, .04), i * .2, .6) for i in range(7)], (chuong(1760, .7, .7), 1.5)),
"Máy chập": lambda: tron(*[(cao(nhieu(d), 1500) * vom(d, .002, .01) + .5 * vuong(100, d, 40), a, r(.4, 1)) for a, d in ((0, .06), (.1, .03), (.17, .12), (.36, .04), (.44, .22), (.75, .05), (.86, .16))], (sin((900, 120), .5) * vom(.5, .01, .2), 1.0, .4)),
"Robot nói": lambda: (lambda y: y * (.55 + .45 * np.sign(np.sin(PI2 * 62 * T(1.3)))[: len(y)]))(tron(*[(giong(f, a, .17, .01, 1.05, a=.01, r=.02), i * .2, 1) for i, (f, a) in enumerate(((180, "a"), (180, "ê"), (240, "o"), (180, "i"), (150, "a"), (210, "u")))], dai=1.3)),
"Bộ đàm rè": lambda: tron((sos(nhieu(.12), 900, 3000) * vom(.12, .003, .02), 0), (np.tanh(3 * sos(tron(*[(giong([r(140, 210), r(140, 210)], N.R.choice(list("aeôi")) + "ơ", .15, .02), i * .17, 1) for i in range(5)], dai=.95), 600, 2600)) + .16 * sos(nhieu(.95), 600, 3000), .14, .8), (sos(nhieu(.18), 900, 3000) * vom(.18, .003, .05), 1.12)),
"Bánh răng quay": lambda: tron(*[(tron((go(520, .7, .1), 0), (kim(900, .3, .15), 0)), i * .115, .8 + .2 * (i % 2)) for i in range(13)], (thap(nhieu(1.6), 300) * vom(1.6, .1, .2), 0, .8)),
"Tua băng": lambda: tron((rang(cv((300, 900, 1500, 1900), .9), .9, 10) * (.6 + .4 * np.sin(PI2 * 31 * T(.9))) * vom(.9, .03, .05), 0, .4), (quet(.9, (1000, 4500), .4) * vom(.9, .05, .05), 0, .6), (go(700, .8, .08), .9)),
"Đĩa bay ù ù": lambda: (sin(cv((210, 260, 210, 260, 210, 260), 2.2), 2.2) + .5 * sin(cv((317, 389, 317, 389, 317, 389), 2.2), 2.2) + .3 * sin(105, 2.2)) * vom(2.2, .3, .5) * (.8 + .2 * np.sin(PI2 * 9 * T(2.2))),
"Cổng hút": lambda: tron((quet(1.2, (300, 900, 3800), .5) * np.linspace(.3, 1, len(T(1.2))), 0), (sin((90, 260, 900), 1.2) * np.linspace(0, 1, len(T(1.2))) ** 2, 0, .4), (nay(1200, 200, .16), 1.18, .8)),
"Bật ra pốp": lambda: tron((sin((180, 900), .06) * vom(.06, .004, .02), 0), (bich(240, .6, .12, 40), 0), (nay(500, 900, .14), .05, .3)),
"Xoáy thời gian": lambda: sum(sin(cv([f * (1 + .5 * np.sin(i * 1.1 + j)) for i in range(12)], 2.2), 2.2) * g for j, (f, g) in enumerate(((330, .5), (520, .4), (880, .3)))) * vom(2.2, .3, .7) + .5 * quet(2.2, (500, 2500, 700, 3000, 600), .35) * vom(2.2, .3, .6) + tron(*[(tach(2200, .8), 2.2 * (1 - (1 - i / 14) ** 1.6), .6) for i in range(13)], dai=2.2),
"Gương ngân": lambda: tron(*[(chuong(f, .5, 2.2), a, 1) for f, a in ((2093, 0), (2637, .05), (3136, .1), (4186, .16), (3951, .3))]),
"Cối xay kẽo kẹt": lambda: tron(*[(ken(.42, (240 + 40 * i % 80, 330, 260), cong=(420, 980, 1900)), i * .6, .9) for i in range(4)], (thap(nhieu(2.4), 350) * (.5 + .5 * np.sin(PI2 * 1.66 * T(2.4))) * vom(2.4, .2, .3), 0, .6)),
})
# ---------------- cửa, gỗ, đồ vật
A({
"Cửa sập": lambda: vang(tron((bich(75, 1.2, .35), 0), (go(240, .9, .25), 0), (sos(nhieu(.1), 300, 2500) * tat(.1, 50), 0, .7), (kim(1300, .15, .3), .03)), .4, .2),
"Cửa két": lambda: ken(.95, (320, 520, 410, 640), cong=(620, 1350, 2500)),
"Cửa mở két": lambda: tron((go(1300, .6, .08), 0), (ken(.7, (260, 380, 560), cong=(560, 1250, 2300)), .1), (bich(95, .4), .82)),
"Cửa thành nghiến": lambda: tron((ken(1.8, (82, 118, 95, 130), cong=(240, 620, 1400)), 0), (thap(nhieu(1.8), 260) * vom(1.8, .2, .4), 0, 1.2), (bich(52, 1.2, .6, 9), 1.75)),
"Cổng két": lambda: tron((ken(1.1, (430, 700, 520), cong=(900, 1800, 3100)), 0), (kim(520, .5, .8), 1.05)),
"Mở cửa hàng": lambda: tron(*[(kim(r(2300, 3600), .4, .5), i * .07 + r(0, .02), 1) for i in range(7)], (go(400, .5), .02), (chuong(2637, .4, .8), .16)),
"Khóa cạch": lambda: tron((tach(1500, .8), 0), (go(1100, .8, .08), .05), (kim(1900, .35, .2), .055)),
"Gõ cửa cộc": lambda: tron(*[(go(330, 1, .16), a, 1) for a in (0, .2, .4)]),
"Gậy gõ": lambda: tron((go(700, .8, .14), 0), (bich(130, .5, .14, 34), 0), (chuong(1760, .1, .9), .02)),
"Búa gõ": lambda: vang(tron((go(290, 1.1, .2), 0), (go(290, 1, .2), .28), (go(280, 1.2, .24), .56)), .4, .2),
"Gỗ nghiến": lambda: ken(1.1, (115, 170, 128, 190, 120), cong=(330, 820, 1700)),
"Ghế kéo": lambda: ken(.5, (190, 270, 215), cong=(480, 1050, 2100)) * (.6 + .4 * np.sign(np.sin(PI2 * 26 * T(.5)))) + .25 * sos(nhieu(.5), 300, 1600) * vom(.5, .03, .06),
"Kẹt cọt kẹt": lambda: tron(*[(ken(d, f, cong=(700, 1500, 2700)), a, 1) for a, d, f in ((0, .14, (420, 520)), (.24, .1, (300, 340)), (.42, .2, (460, 640)))]),
"Dây kéo": lambda: tron(*[(sos(nhieu(.012), 1500 + 90 * i, 4500 + 90 * i) * tat(.012, 300), i * .017, .8) for i in range(30)]),
"Cạch xoay": lambda: tron((go(980, 1, .08), 0), (tach(1300, .5), .035), (bich(190, .3, .08, 60), .035)),
"Cạch cạch đi quân": lambda: tron((buoc(520), 0), (buoc(480), .26), (buoc(540), .52)),
"Cạch chiếu hết": lambda: vang(tron((go(470, 1.2, .2), 0), (bich(66, 1, .5, 10), 0), (chuong(392, .5, 1.6), .03), (chuong(466, .4, 1.6), .03)), .6, .25),
"Hộp lắc lộc cộc": lambda: tron(*[(go(r(260, 620), r(.4, 1), .14), i * .062 + r(0, .025), .75 + .25 * np.sin(i)) for i in range(20)]),
"Bước chân đế gỗ": lambda: tron(*[(buoc(270 if i % 2 else 310, .9), i * .27, 1) for i in range(5)]),
"Bước chân lạ": lambda: tron(*[(tron((kim(330 if i % 2 else 290, .35, .3), 0), (bich(75, .8, .22), 0), (thap(nhieu(.1), 1200) * tat(.1, 50), 0, .4)), i * .46, 1) for i in range(4)]),
"Bật lò xo": lambda: tron((tach(900, .6), 0), (sin(cv((180, 420), .6) * (1 + .28 * np.sin(PI2 * 24 * T(.6)) * np.exp(-T(.6) * 5)), .6) * tat(.6, 6), .01)),
"Lò xo boing": lambda: (sin(cv((130, 260, 210), 1.0) * (1 + .4 * np.sin(PI2 * 11 * T(1.0)) * np.exp(-T(1.0) * 2.4)), 1.0) + .35 * sin(cv((390, 780, 630), 1.0) * (1 + .4 * np.sin(PI2 * 11 * T(1.0)) * np.exp(-T(1.0) * 2.4)), 1.0)) * tat(1.0, 3.6),
"Tắt đèn phụp": lambda: tron((tach(1100, .8), 0), (sin((620, 60), .3) * tat(.3, 11), .02, .8), (thap(nhieu(.2), 500) * tat(.2, 22), .02, .6)),
"Quét sơn": lambda: tron(*[(sos(nhieu(.3), 900, 4200) * vom(.3, .08, .16) * (1 + .3 * np.sin(PI2 * 40 * T(.3))), i * .36, 1 - .15 * (i % 2)) for i in range(4)]),
"Phong bì sột soạt": lambda: tron(*[(cao(nhieu(d), 2200) * vom(d, .01, d * .6), a, g) for a, d, g in ((0, .12, .9), (.1, .2, .5), (.34, .08, 1), (.44, .26, .6), (.72, .1, .9))]),
"Bút sột soạt": lambda: tron(*[(sos(nhieu(.09), 2600, 7200) * vom(.09, .012, .05), i * .105 + r(0, .02), r(.4, 1)) for i in range(10)]),
"Phấn viết": lambda: tron(*[(tron((go(1500, .5, .05), 0), (sos(nhieu(.15), 1700, 5200) * vom(.15, .004, .06), .004, .7)), a, 1) for a in (0, .23, .4, .66, .82, 1.02)]),
"Lật sách": lambda: tron(*[(quet(.2, (1300, 3800, 1900), .6) * vom(.2, .05, .1), i * .24, .9) for i in range(3)], (thap(nhieu(.08), 900) * tat(.08, 60), .7, .7)),
})
# ---------------- nước, lửa, hơi, biến hình
bong = lambda k, d, f=(400, 1200), v=1: tron(*[(giot(r(*f), r(.3, 1), r(.05, .12)), d * r(0, 1), v) for _ in range(k)], dai=d + .15)
A({
"Rót trà": lambda: tron((sos(nhieu(1.6), 700, 3200) * vom(1.6, .15, .25), 0, .35), *[(giot(420 + 520 * i / 60 + r(-60, 60), r(.3, .9), .07), 1.5 * i / 60, .6) for i in range(60)]),
"Ấm reo": lambda: (sin(cv((900, 1900, 2350, 2380), 1.6) * (1 + .01 * np.sin(PI2 * 7 * T(1.6))), 1.6) + .35 * quet(1.6, (1600, 4600, 4800), .25)) * cv((.1, .7, 1, 1, 0), 1.6),
"Tõm nước": lambda: tron((giot(520, 1.1, .2), .02), (sos(nhieu(.35), 500, 4000) * tat(.35, 14, .006), 0, .8), (bong(9, .4), .12, .5)),
"Tõm nồi lẩu": lambda: tron((bich(120, .8, .2), 0), (giot(330, 1, .24), .02), (sos(nhieu(.3), 350, 2500) * tat(.3, 14, .006), 0, .8), (bong(26, .8, (220, 620)), .15, .7)),
"Nước phun": lambda: (sos(nhieu(1.5), 1100, 7500) + .5 * thap(nhieu(1.5), 700)) * vom(1.5, .06, .3) * (1 + .15 * np.sin(PI2 * 15 * T(1.5))),
"Nước nhỏ giọt": lambda: vang(tron(*[(giot(f, 1, .16), a, 1) for f, a in ((880, 0), (1080, .52), (820, .98), (1180, 1.6))]), .5, .2),
"Mưa rơi": lambda: tron((cao(nhieu(2.4), 1400) * vom(2.4, .4, .6), 0, .35), *[(sos(nhieu(.012), 1800, 7500) * tat(.012, 260), r(0, 2.35), r(.2, .9)) for _ in range(230)]),
"Sấm xa": lambda: thap(nhieu(2.6), 190, 3) * cv((0, 1, .5, .85, .35, .5, .15, 0), 2.6) * 5 + .12 * sos(nhieu(2.6), 300, 1200) * cv((0, 1, .1, .4, 0, 0), 2.6),
"Lửa tí tách": lambda: tron((thap(nhieu(2), 420) * vom(2, .2, .4), 0, .5), *[(sos(nhieu(.015), 1200, 6500) * tat(.015, r(120, 320)), r(0, 1.95), r(.2, 1)) for _ in range(46)]),
"Thổi nến": lambda: tron((quet(.42, (900, 1700, 700), .7) * vom(.42, .05, .2), 0), (thap(nhieu(.18), 400) * tat(.18, 24), .3, .6)),
"Xì khí": lambda: cao(nhieu(.9), 3200) * tat(.9, 3.2, .01) + .2 * quet(.9, (6000, 4500), .3) * tat(.9, 3, .01),
"Xì hơi": lambda: (ken(1.0, (330, 420, 260, 190, 120), cong=(420, 900, 1700)) * (.7 + .3 * np.sin(PI2 * cv((34, 18), 1.0) * T(1.0))) + .15 * quet(1.0, (1400, 700), .5)) * cv((1, 1, .8, .5, 0), 1.0),
"Phồng to": lambda: tron(*[(sin((160 + 90 * i, 300 + 130 * i), .26) * vom(.26, .05, .06), i * .3, 1) for i in range(4)], *[(quet(.2, (600, 1500), .5) * vom(.2, .05, .05), i * .3, .3) for i in range(4)]),
"Bùm khói": lambda: vang(tron((bich(62, 1.2, .5, 9), 0), (thap(nhieu(.6), 1600) * tat(.6, 9, .004), 0, .9), (quet(.7, (900, 400), .6) * vom(.7, .05, .5), .05, .4)), .4, .2),
"Bùm pháo giấy": lambda: tron((bich(190, 1, .15, 26), 0), (nhieu(.12) * tat(.12, 48, .0006), 0, .8), (vut(.3, (900, 3500, 1500)), .02, .5), *[(cao(nhieu(.03), 4000) * tat(.03, 130), .15 + 1.0 * r(0, 1), r(.1, .35)) for _ in range(36)]),
"Biến hình": lambda: tron((sin((260, 700, 1500), .8) * vom(.8, .1, .2), 0, .3), *[(chuong(1047 * 2 ** (q / 12), .5, .8), i * .055, 1) for i, q in enumerate((0, 4, 7, 12, 16, 19, 24, 28, 31))], (bich(90, .8, .4), .56), (quet(.6, (700, 4200), .5) * vom(.6, .3, .1), 0, .4)),
})
# ---------------- con vật, đêm
chim = lambda f, d=.12, v=1: v * sin((f, f * 1.35, f * .95), d) * vom(d, .012, .03)
A({
"Voi rống": lambda: (lambda y: np.tanh(2.2 * y))(giong([330, 560, 720, 640, 420], "ưaae", 1.4, .12, .78, .05, .06, .3)) + .25 * rang(cv((165, 280, 360, 320, 210), 1.4) * (1 + .03 * N.R.standard_normal(len(T(1.4)))), 1.4, 20) * vom(1.4, .05, .3),
"Ngựa hí": lambda: giong([900, 1250, 1050, 760, 480], "iêea", 1.3, .1, 1.05, .0, .04, .3) * (.6 + .4 * np.sin(PI2 * cv((9, 15), 1.3) * T(1.3))),
"Vẹt nhại": lambda: tron(*[(np.tanh(2 * giong([f, f * 1.3, f * .9], a, d, .1, 1.45, a=.01, r=.03)), t, 1) for t, d, f, a in ((0, .13, 620, "aă"), (.17, .13, 640, "aă"), (.4, .1, 560, "ê"), (.52, .26, 760, "oa"))]),
"Vịt kêu quéc": lambda: sos(rang(cv((430, 470, 360), .28) * (1 + .05 * np.sin(PI2 * 60 * T(.28))), .28, 26), 900, 2600) * vom(.28, .012, .07) + .3 * sos(rang(cv((215, 235, 180), .28), .28, 26), 1000, 2400) * vom(.28, .012, .07),
"Chim chíp": lambda: tron(*[(chim(f, .09), a, 1) for a, f in ((0, 3300), (.13, 3600), (.26, 3300), (.55, 3900), (.66, 3500), (.95, 3400), (1.06, 3800))]),
"Gà gáy": lambda: tron((giong([520, 600], "o", .16, .06, 1.2), 0), (giong([640, 700], "oơ", .16, .06, 1.2), .2), (giong([720, 950, 900], "oa", .3, .07, 1.2), .4), (giong([1000, 1050, 760, 500], "aoo", .8, .08, 1.2, .015, .03, .3), .72)),
"Dế đêm": lambda: tron(*[(np.sin(PI2 * 4350 * T(.2)) * np.maximum(0, np.sin(PI2 * 34 * T(.2))) ** 2 * vom(.2, .03, .04), i * .42 + (.13 if j else 0), .8 if j else 1) for i in range(5) for j in (0, 1)], (cao(nhieu(2.2), 5500) * vom(2.2, .3, .4), 0, .012)),
"Cú đêm": lambda: vang(tron(*[(sin((f, f * 1.08, f * .97), d) * vom(d, .06, .14) + .06 * quet(d, (f * 2, f * 2), .3) * vom(d, .06, .1), a, 1) for a, d, f in ((0, .26, 390), (.4, .2, 385), (.62, .6, 370))]), .7, .35),
})
# ---------------- miệng, đám đông
A({
"Gọi Ê vang": lambda: vang(giong([300, 420, 390, 330], "êê", .7, .05, 1.1, .01, .03, .12), 1.1, .5),
"Gọi dồn": lambda: tron(*[(giong([f, f * 1.25, f], a, .2, .05, 1.15), i * .24, .8 + .05 * i) for i, (f, a) in enumerate(((290, "ơi"), (310, "ơi"), (335, "ơi"), (365, "ơi"), (410, "ơi")))]),
"Ngáp dây chuyền": lambda: tron(*[(giong([q * 210, q * 330, q * 250, q * 140], "ơaaơ", 1.1, .1, k, .01, .18, .4), a, 1) for a, q, k in ((0, 1, 1), (.75, 1.35, 1.2), (1.5, .8, .88))]),
"Ngáy": lambda: tron((ken(.9, (62, 74, 66), cong=(280, 780, 1600)) + .35 * sos(nhieu(.9), 300, 1500) * vom(.9, .2, .2), 0), (quet(.8, (1300, 700), .5) * vom(.8, .2, .4), 1.05, .5)),
"Hắt xì": lambda: tron((giong([260, 380, 460], "aa", .5, .12, 1.15, .02, .2, .02), 0, .6), (cao(nhieu(.3), 1800) * tat(.3, 13, .003), .58), (giong([520, 330], "iu", .26, .2, 1.15, a=.004), .6)),
"Ho khụ": lambda: tron(*[(tron((sos(nhieu(.14), 350, 2300) * tat(.14, 26, .003), 0), (giong([170, 120], "ưu", .13, .2, a=.004), 0, .7)), a, g) for a, g in ((0, 1), (.26, .8), (.46, .9))]),
"Ho giả": lambda: tron(*[(tron((giong([190, 160], "ơm", .2, .12, a=.006), 0), (sos(nhieu(.09), 500, 2000) * tat(.09, 40), 0, .5)), a, 1) for a in (0, .38)]),
"Hít hà cay": lambda: tron(*[(quet(.24, (2600, 5200), .45) * vom(.24, .06, .05), i * .5, .9) for i in range(4)], *[(quet(.2, (1700, 900), .5) * vom(.2, .02, .12), .27 + i * .5, .6) for i in range(4)]),
"Răng đánh cầm cập": lambda: tron(*[(tach(r(1500, 2300), 1, .03) + .5 * go(1700, .5, .03), i * .052 + r(0, .008), r(.6, 1)) for i in range(24)]),
"Giật mình á": lambda: tron((quet(.1, (1500, 3500), .5) * vom(.1, .03, .02), 0, .5), (giong([460, 720, 600], "aa", .34, .05, 1.2, a=.008), .1)),
"Thở phào": lambda: quet(1.0, (1700, 900, 500), .6) * vom(1.0, .06, .7) + .35 * giong([210, 170, 130], "aơ", 1.0, .2, 1, 0, .1, .6),
"Huýt sáo đi dạo": lambda: tron(*[(sin(f * (1 + .012 * np.sin(PI2 * 6 * T(d))), d) * vom(d, .03, .05) + .05 * quet(d, (f, f), .2) * vom(d, .03, .05), a, 1) for a, d, f in ((0, .2, 1175), (.22, .2, 1319), (.44, .36, 1568), (.86, .16, 1319), (1.04, .16, 1175), (1.22, .5, 1047))]),
"Chạy lạch bạch": lambda: tron(*[(tron((bich(180 if i % 2 else 210, .7, .1, 45), 0), (sos(nhieu(.05), 700, 2600) * tat(.05, 80), 0, .7)), i * .112, 1) for i in range(12)]),
"Nhấp nhổm": lambda: tron(*[(tron((go(500 + 60 * (i % 2), .6, .1), 0), (nay(260, 420, .1), .02, .35)), i * .19, 1) for i in range(7)]),
"Chen lấn": lambda: tron((dam(7, .3, (150, 340), ("ơ", "ê", "a", "ư"), 1.1), 0, .8), *[(bich(r(110, 190), .5, .12, 34), r(0, 1.3), .7) for _ in range(9)], (sos(nhieu(1.5), 400, 2400) * vom(1.5, .2, .4), 0, .14)),
"Hàng người càu nhàu": lambda: tron(*[(giong([r(110, 230) * q for q in (1, 1.1, .92, .85)], [N.R.choice(["ưmơ", "ơưm", "mơa", "ôưm"])][0], r(.35, .6), .05, r(.85, 1.1)), i * .17 + r(0, .1), .8) for i in range(12)]),
"Khán giả reo": lambda: tron((dam(16, 1.6, (220, 520), ("a", "ê", "ă"), .3), 0, 1.1), (sos(nhieu(2.0), 700, 3500) * vom(2.0, .2, .8), 0, .35), (vo_tay(130, 1.9), .1, .5)),
"Cả phố ồ": lambda: vang(tron(*[(giong([q, q * 1.18, q * .8], "ôô", 1.0, .05, r(.85, 1.15), .01, .12, .4), r(0, .09), .35) for q in (130, 148, 165, 196, 220, 247, 262, 294, 330, 350)]), .5, .2),
"Im phăng phắc": lambda: tron((thap(nhieu(2.4), 240) * vom(2.4, .5, .6), 0, .10), (np.sin(PI2 * 4350 * T(.18)) * np.maximum(0, np.sin(PI2 * 34 * T(.18))) ** 2 * vom(.18, .03, .04), .7, .5), (np.sin(PI2 * 4350 * T(.18)) * np.maximum(0, np.sin(PI2 * 34 * T(.18))) ** 2 * vom(.18, .03, .04), 1.7, .5)),
"Bình luận viên": lambda: np.tanh(2.2 * sos(tron(*[(giong([190 + 9 * i + r(-20, 40), 215 + 9 * i + r(-30, 40)], N.R.choice(list("aeôơi")) + N.R.choice(list("aơêu")), r(.08, .15), .03, 1.02, a=.012, r=.02), i * .125 + r(0, .015), r(.7, 1)) for i in range(15)], (giong([330, 420, 380], "aa", .5, .05, 1.02), 1.9, 1)), 450, 3400)),
"Điểm danh": lambda: tron(*[(giong([f, f * .82], "ăa", .2, .05, k, a=.012), i * .3, 1) for i, (f, k) in enumerate(((300, 1.15), (350, 1.25), (250, 1.0), (420, 1.35), (280, 1.1)))]),
"Vọng lại": lambda: tron(*[(thap(giong([300, 380, 300], "aô", .32, .04, 1.05), 7000 * .55 ** i + 500), i * .42, .62 ** i) for i in range(5)]),
"Cổng cười": lambda: vang(tron(*[(giong([95 * q, 78 * q], "ôơ", .17, .09, .72, a=.01), i * .22, 1 - .05 * i) for i, q in enumerate((1.15, 1.1, 1.05, 1.0, .95, .9))], (ken(.5, (70, 90), cong=(240, 600, 1300)), .1, .3)), .6, .3),
"Tiếng khách Dẹt": lambda: tron(*[(np.sin(PI2 * np.cumsum(cv((f, f * 1.5, f * .8), .13)) / SR + 2.4 * np.sin(PI2 * 88 * T(.13))) * vom(.13, .012, .03), i * .15, 1) for i, f in enumerate((420, 610, 380, 720, 540, 300))]),
})
# ---------------- trống, hiệu nhạc ngắn
A({
"Trống nghỉ": lambda: vang(tron(*[(trong(58, 1.1), a, g) for a, g in ((0, 1), (.42, .9), (.84, 1), (1.05, .7), (1.26, 1.1))]), .5, .22),
"Trống giục": lambda: tron(*[(tangg(200 + 2 * i, 1), sum(.17 * .93 ** k for k in range(i)), .35 + .035 * i) for i in range(18)]),
"Trống làng": lambda: vang(tron(*[(tron((trong(74, 1.1), 0), (go(480, .3, .1), 0)), a, 1) for a in (0, .5, .75, 1.0, 1.5)]), .5, .2),
"Trống trường": lambda: vang(tron(*[(trong(64, 1.2, .7), a, g) for a, g in [(0, 1), (.62, 1)] + [(1.24 + .62 * (1 - .8 ** i) / .2 * .42, .75 - .03 * i) for i in range(8)]]), .6, .25),
"Nhạc hội": lambda: tron(*[(keng(440 * 2 ** (q / 12), .8, d), a, 1) for a, d, q in ((0, .14, 3), (.16, .14, 3), (.32, .14, 3), (.48, .3, 7), (.8, .14, 5), (.96, .6, 10))], *[(tangg(190, .7), a, 1) for a in (0, .16, .32, .48, .8, .96)], (cao(nhieu(.7), 5000) * tat(.7, 5), .96, .4)),
"Nhạc siêu nhân": lambda: tron(*[(keng(220 * 2 ** (q / 12), 1, d) + .6 * keng(220 * 2 ** ((q + 7) / 12), .7, d), a, 1) for a, d, q in ((0, .22, 3), (.24, .12, 3), (.38, .5, 10), (.92, .12, 8), (1.06, .12, 7), (1.2, .12, 5), (1.34, .9, 15))], (trong(55, 1), 0), (trong(55, 1), .38), (trong(55, 1.2), 1.34), (cao(nhieu(.9), 5000) * tat(.9, 4), 1.34, .4)),
})


def lam(ten):
    """Một tiếng đã chuẩn hóa; hạt ngẫu nhiên theo tên nên chạy lẻ hay chạy cả bộ đều giống nhau."""
    N.dat_hat(zlib.crc32(ten.encode())); return N.chuan(S[ten](), -31.0 if ten == "Im phăng phắc" else -19.0)


def phổ(y):
    """Dấu vân tay: 24 dải tần × 12 lát thời gian, để tìm hai tiếng quá giống nhau."""
    from scipy.signal import stft
    F, _, Z = stft(y, SR, nperseg=1024, noverlap=512); P = np.abs(Z) ** 2; b = np.geomspace(60, 16000, 25); M = np.array([P[(F >= a) & (F < c)].sum(0) if ((F >= a) & (F < c)).any() else np.zeros(P.shape[1]) for a, c in zip(b, b[1:])]); L = np.array_split(np.arange(M.shape[1]), 12)
    v = np.log10(np.array([M[:, i].mean(1) if len(i) else np.zeros(24) for i in L]) + P.max() * 1e-6).ravel(); return (v - v.mean()) / (np.linalg.norm(v - v.mean()) + 1e-9)


def do(ten, y):
    a = np.abs(y); k = np.where(a > .01)[0]
    return dict(ten=ten, giay=round(len(y) / SR, 2), lon=round(N.do_lon(y), 1), dinh=round(N.dinh4(y), 1), lang_dau=round(k[0] / SR, 3) if len(k) else 9, cat=int((a > .999).sum()), nen=round(float(abs(y.mean())), 5))


def kiem(ds):
    """[(số đo, tiếng)] → danh sách lỗi."""
    loi = []
    for d, y in ds:
        q = [t for t, x in (("ngắn quá", d["giay"] < .04), ("dài quá", d["giay"] > 4.5), ("đỉnh quá −1", d["dinh"] > -1.0), ("nhỏ quá", d["lon"] < (-34 if d["ten"] == "Im phăng phắc" else -26)), ("lặng đầu", d["lang_dau"] > .12 and d["ten"] != "Im phăng phắc"), ("cắt đỉnh", d["cat"] > 0), ("lệch nền", d["nen"] > .002), ("số hỏng", not np.isfinite(y).all())) if x]
        if q: loi.append((d["ten"], q))
    V = np.array([phổ(y) for _, y in ds]); C = V @ V.T; np.fill_diagonal(C, 0)
    for i, j in zip(*np.where(np.triu(C) > .985)): loi.append((ds[i][0]["ten"], ["gần trùng " + ds[j][0]["ten"]]))
    return loi, C


if __name__ == "__main__":
    ra = Path(next((a for a in sys.argv[1:] if not a.startswith("--") and sys.argv[sys.argv.index(a) - 1] != "--ten"), "work/pho-sau-tu/tieng-dong")); ten = sys.argv[sys.argv.index("--ten") + 1].split(";") if "--ten" in sys.argv else list(S)
    ds = []
    for t in ten: y = lam(t); N.ghi(ra / f"{t}.wav", y); ds.append((do(t, y), y))
    loi, C = kiem(ds)
    for (d, _), c in zip(ds, C): d["giong_nhat"] = f"{ds[int(c.argmax())][0]['ten']} {c.max():.2f}"
    with open(ra / "tieng-dong.csv", "w", newline="", encoding="utf-8") as f: w = csv.DictWriter(f, ds[0][0]); w.writeheader(); w.writerows(d for d, _ in ds)
    print(len(ds), "tiếng,", round(sum(d["giay"] for d, _ in ds), 1), "giây, lỗi", len(loi)); [print(" ", *q) for q in loi]
