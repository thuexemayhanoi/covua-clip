"""Bảng phổ âm: vẽ mọi WAV trong một thư mục thành ảnh lưới để kiểm bằng mắt. python pho_am.py <thư mục WAV> <ảnh ra> [cột]"""
import sys
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import stft

B = Path(__file__).resolve().parents[1] / "node_modules/@fontsource/baloo-2/files"
MAU = np.array([[16, 12, 40], [70, 30, 120], [190, 50, 110], [250, 140, 60], [255, 245, 190]], float)


def doc(f):
    with wave.open(str(f)) as w: y = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).mean(1) / 32768; return y, w.getframerate()


def o(y, sr, w, h, dai):
    F, t, Z = stft(y, sr, nperseg=1024, noverlap=768); f = np.geomspace(50, 16000, h)[::-1]; q = 20 * np.log10(np.abs(Z) + 1e-6); fi = np.searchsorted(F, f).clip(0, len(F) - 1); ti = np.searchsorted(t, np.linspace(0, dai, w)); M = np.where(ti[None, :] < len(t), q[fi][:, ti.clip(0, len(t) - 1)], -120); v = ((M - M.max() + 62) / 62).clip(0, 1) * 4; i = v.astype(int).clip(0, 3)
    return (MAU[i] + (MAU[i + 1] - MAU[i]) * (v - i)[..., None]).astype("uint8")


def ve(fs, ra, cot=10, w=150, h=84):
    chu = ImageFont.truetype(str(B / "baloo-2-vietnamese-700-normal.woff2"), 14), ImageFont.truetype(str(B / "baloo-2-latin-700-normal.woff2"), 14); vn = set("ĂăĐđĨĩŨũƠơƯư") | {chr(c) for c in range(0x1EA0, 0x1EFA)}
    A = Image.new("RGB", (cot * (w + 6) + 6, -(-len(fs) // cot) * (h + 30) + 6), "#1f3d36"); d = ImageDraw.Draw(A)
    for i, f in enumerate(fs):
        y, sr = doc(f); x0, y0 = 6 + i % cot * (w + 6), 6 + i // cot * (h + 30); A.paste(Image.fromarray(o(y, sr, w, h, max(.6, len(y) / sr))), (x0, y0)); d.rectangle([x0, y0 + h, x0 + w - 1, y0 + h + 23], fill="#fffdf5"); X = x0 + 4
        for c in f"{f.stem} {len(y) / sr:.1f}s": k = chu[c not in vn]; d.text((X, y0 + h + 20), c, font=k, fill="#1f3d36", anchor="ls"); X += k.getlength(c)
    A.save(ra, quality=88)


if __name__ == "__main__": ve(sorted(Path(sys.argv[1]).glob("*.wav")), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 10)
