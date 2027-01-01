"""Trộn lời, nhạc, tiếng động của một tập và ghi phụ đề: python tron_tieng.py PST069 ...

Cần work/pst/<mã>/loi.wav (thu_giong.py), work/pho-sau-tu/{nhac,tieng-dong}. Ra work/pst/<mã>/tieng.wav, <mã>.srt và tap/<mã>/tieng.json."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from functools import lru_cache

import numpy as np
import soundfile as sf
from scipy.signal import fftconvolve

import dich
from thu_giong import GOC, SR, W

KHO = GOC / "work" / "pho-sau-tu"
LAT = "Cú lật cuối tập"


@lru_cache(maxsize=200)
def doc(loai, ten):
    x, r = sf.read(KHO / loai / f"{ten}.wav", always_2d=True)
    assert r == SR, ten
    return x if x.shape[1] == 2 else np.repeat(x, 2, 1)


def dat(M, y, t, g=1.0, p=0.0):
    i = int(t * SR)
    if i >= len(M) or i < 0: return
    y = y[:len(M) - i]; M[i:i + len(y)] += y * g * np.array([np.sqrt((1 - p) / 2), np.sqrt((1 + p) / 2)]) * 1.41


def bien(N, a, b, vao=.35, ra=.5):
    e = np.zeros(N); i, j = int(a * SR), min(N, int(b * SR)); e[i:j] = 1
    n = int(vao * SR); e[i:i + n] *= np.linspace(0, 1, len(e[i:i + n])) ** .6; n = int(ra * SR); k = max(i, j - n); e[k:j] *= np.linspace(1, 0, j - k) ** .8
    return e


def lufs(f):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1])


def gio(t):
    m = int(round(t * 1000)); return f"{m // 3600000:02d}:{m // 60000 % 60:02d}:{m // 1000 % 60:02d},{m % 1000:03d}"


def phu_de(tl, f):
    R = []
    for i, c in enumerate(tl["cau"]):
        q = c["text"].replace("*", "").strip(); ws = q.split()
        if len(q) > 40:  # hai dòng cân nhau, ưu tiên ngắt sau dấu phẩy, không tách tên riêng
            def xau(j): a, b = len(" ".join(ws[:j])), len(" ".join(ws[j:])); return abs(a - b) - 12 * ws[j - 1].endswith((",", ".", "!", "?", ":")) + 14 * (ws[j - 1][0].isupper() and ws[j][0].isupper())
            j = min(range(1, len(ws)), key=xau); q = " ".join(ws[:j]) + "\n" + " ".join(ws[j:])
        R.append((c["a"], min(c["b"] + .12, tl["cau"][i + 1]["a"] - .02) if i + 1 < len(tl["cau"]) else c["b"] + .2, q))
    f.write_text("\n".join(f"{i}\n{gio(a)} --> {gio(b)}\n{s}\n" for i, (a, b, s) in enumerate(R, 1)), encoding="utf-8"); return len(R)


def lam(ma):
    k, loi = dich.doc(ma); assert not loi, loi
    tl = json.loads((dich.TAP / ma / "tl.json").read_text(encoding="utf-8")); v, _ = sf.read(W / ma / "loi.wav"); N = int(round(tl["dai"] * SR)); v = np.pad(v, (0, max(0, N - len(v))))[:N]; S = tl["canh"] + [tl["dai"]]
    nh, sx = np.zeros((N, 2)), np.zeros((N, 2)); chinh = k["nhac"][0][1]; D = []
    for i, (c, t) in enumerate(k["nhac"]):
        a = S[c] if c else 0; b = S[k["nhac"][i + 1][0]] if i + 1 < len(k["nhac"]) else tl["dai"]
        if t == LAT: dat(sx, doc("nhac", LAT), a, .55); t = k.get("sau") or (chinh if chinh != LAT else "Ấm lòng quán trà"); a += 1.6
        y = doc("nhac", t); n = int((b - a) * SR) + 1; y = np.tile(y, (n // len(y) + 1, 1))[:n]; e = bien(N, a, b); i0 = int(a * SR); z = np.zeros((N, 2)); z[i0:i0 + n] = y[:N - i0]; nh += z * e[:, None]; D.append([round(a, 2), t])
    A = []
    for i, c in enumerate(k["cau"]):
        for j, (t, l) in enumerate(c.get("am", [])):
            y = doc("tieng-dong", t); g = .5 if c.get("to") else .42; dat(sx, y, S[i] + .04 + l, g, [0, -.25, .25][(i + j) % 3]); A.append(dict(ten=t, luc=round(S[i] + .04 + l, 2)))
        if c.get("to") and not c.get("am"): dat(sx, doc("tieng-dong", "Bật ra pốp"), S[i] + .05, .2); A.append(dict(ten="Bật ra pốp", luc=round(S[i] + .05, 2)))
        if i and c.get("san") != k["cau"][i - 1].get("san") and not c.get("am"): dat(sx, doc("tieng-dong", "Vút"), max(0, S[i] - .12), .2); A.append(dict(ten="Vút", luc=round(S[i] - .12, 2)))
    e = np.abs(v); w = int(.06 * SR); e = fftconvolve(e, np.ones(w) / w, "same"); h = 1 - .55 * np.clip(e / .05, 0, 1); q = int(.16 * SR); h = fftconvolve(h, np.ones(q) / q, "same")[:, None]
    fo = np.ones(N); z = int(.5 * SR); fo[-z:] = np.linspace(1, 0, z) ** .7
    mix = (v[:, None] * 1.35 + nh * .62 * h + sx * (.6 + .4 * h)) * fo[:, None]; mix = np.tanh(mix * .9) / .9
    o = W / ma; sf.write(o / "tho.wav", mix * .5, SR, subtype="FLOAT"); l, _ = lufs(o / "tho.wav"); g = -14.1 - l
    for _ in range(3):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(o / "tho.wav"), "-af", f"volume={g:.2f}dB,aresample=192000,alimiter=limit=0.84:level=0:attack=3:release=60,aresample={SR}", "-c:a", "pcm_s16le", str(o / "tieng.wav")], check=True)
        l, p = lufs(o / "tieng.wav")
        if abs(l + 14.1) < .35: break
        g += -14.1 - l
    (dich.TAP / ma / "tieng.json").write_text(json.dumps(dict(nhac=D, tieng=A, lufs=l, dinh=p), ensure_ascii=False), encoding="utf-8")
    n = phu_de(tl, o / f"{ma}.srt"); (o / "tho.wav").unlink(); print(f"{ma}: {l} LUFS, đỉnh {p} dBTP, {len(A)} tiếng động, {n} phụ đề", flush=True)


if __name__ == "__main__":
    for m in sys.argv[1:]: lam(m)
