"""Kiểm một tập trước khi giao: python kiem_tap.py phim.mp4 [--tl am/tl.json] [--chu chu.json] [--dai 150 170] [--ra kiem.json]

Đo thật bằng FFmpeg: kích thước, số khung, thời lượng, khung đen, đứng hình, độ lớn tiếng, đỉnh, khoảng lặng.
chu.json = [{"s": chữ, "co": cỡ, "x": tâm, "rong": bề rộng cho phép, "a": giây hiện, "b": giây tắt}, ...] trên khung 1080×1920.
Thoát mã 1 nếu có mục hỏng. Không đo được thì ghi "chưa đo", không ghi đạt."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

D = Path(__file__).resolve().parent
FONT = D / "node_modules/@fontsource/baloo-2/files"
chay = lambda *a: subprocess.run(a, capture_output=True, text=True, errors="replace")


def rong_chu(s, co):
    """Bề rộng chữ Baloo 2 đậm, ghép hai tệp con chữ như trình duyệt."""
    from PIL import ImageFont

    vn, la = (ImageFont.truetype(str(FONT / f"baloo-2-{k}-800-normal.woff2"), 100) for k in ("vietnamese", "latin"))
    rieng = set("ĂăĐđĨĩŨũƠơƯư₫") | {chr(c) for c in range(0x1EA0, 0x1EFA)}
    return sum((vn if c in rieng else la).getlength(c) for c in s) * co / 100


def thong_tin(f):
    r = chay("ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,avg_frame_rate,sample_rate:format=duration", "-of", "json", str(f))
    if r.returncode: raise SystemExit(f"Không đọc được {f}: {r.stderr[:300]}")
    j = json.loads(r.stdout); v = next((s for s in j["streams"] if s["codec_type"] == "video"), None); a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    t, m = map(int, v["avg_frame_rate"].split("/")) if v else (0, 1)
    return dict(dai=float(j["format"]["duration"]), w=v and v["width"], h=v and v["height"], fps=round(t / max(1, m), 3), ma=v and v["codec_name"], tieng=bool(a), hz=a and int(a["sample_rate"]))


def kiem(f, dai=(150, 170), chu=None, lang_toi_da=1.6, dung_toi_da=1.2):
    i = thong_tin(f); K = []; them = lambda ten, dat, so: K.append(dict(muc=ten, ket="đạt" if dat else "hỏng" if dat is not None else "chưa đo", so=so))
    them("Khung dọc 1080×1920", (i["w"], i["h"]) == (1080, 1920), f"{i['w']}×{i['h']}")
    them("Thời lượng", dai[0] <= i["dai"] <= dai[1], round(i["dai"], 2)); them("Tốc độ khung", 23.9 <= i["fps"] <= 60, i["fps"])
    e = chay("ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-vf", f"blackdetect=d=0.08:pix_th=0.08,freezedetect=n=0.0008:d={dung_toi_da}", "-an", "-f", "null", "-").stderr
    den = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", e)]; dg = [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", e)]
    bd, kt = re.findall(r"freeze_start: ([\d.]+)", e), re.findall(r"freeze_end: ([\d.]+)", e)
    if len(bd) > len(kt): dg.append(round(i["dai"] - float(bd[-1]), 2))  # đứng hình tới hết phim
    them("Không có khung đen", not den, den[:6]); them(f"Không đứng hình quá {dung_toi_da} giây", not dg, dg[:6])
    if i["tieng"]:
        e = chay("ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-af", f"ebur128=peak=true,silencedetect=n=-45dB:d={lang_toi_da}", "-vn", "-f", "null", "-").stderr
        L = re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", e); P = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", e); S = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", e)]
        l, p = float(L[-1]) if L else None, float(P[-1]) if P else None
        them("Độ lớn −14 ± 1 LUFS", l is not None and abs(l + 14) <= 1 if L else None, l); them("Đỉnh không quá −1 dBTP", p is not None and p <= -.9 if P else None, p); them(f"Không lặng quá {lang_toi_da} giây", not S, S[:6])
    else: them("Có tiếng", False, "không có luồng tiếng")
    if chu:
        q = [c for c in chu if rong_chu(c["s"], c["co"]) > c.get("rong", 960)]; them("Chữ không tràn mép", not q, [c["s"] for c in q][:8])
        q = [c for c in chu if "a" in c and len(c["s"]) / max(.05, c["b"] - c["a"]) > 26]; them("Chữ đủ giờ đọc", not q, [c["s"] for c in q][:8])
    else: them("Chữ không tràn mép", None, "không có tệp chữ")
    return dict(tep=str(f), thong_tin=i, muc=K, dat=all(k["ket"] != "hỏng" for k in K), chua_do=[k["muc"] for k in K if k["ket"] == "chưa đo"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("phim"); p.add_argument("--chu"); p.add_argument("--dai", nargs=2, type=float, default=(150, 170)); p.add_argument("--ra"); o = p.parse_args()
    r = kiem(o.phim, tuple(o.dai), json.loads(Path(o.chu).read_text(encoding="utf-8")) if o.chu else None)
    for k in r["muc"]: print(f"{k['ket']:9}{k['muc']}: {k['so']}")
    print("ĐẠT" if r["dat"] and not r["chua_do"] else "ĐẠT, còn mục chưa đo" if r["dat"] else "HỎNG")
    if o.ra: Path(o.ra).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.exit(not r["dat"])
