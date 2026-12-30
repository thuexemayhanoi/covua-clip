"""Thu mẫu giọng: lời kể bằng giọng kênh (nhanh 1,3 lần theo yêu cầu riêng của loạt này) và tám giọng nhân vật chờ chủ kênh duyệt.

    bash tts/setup_voice.sh && python pho-sau-tu/xuong/am/giong_mau.py work/pho-sau-tu/giong

Chỉ là mẫu nghe thử. Giọng nhân vật chưa được duyệt thì chưa dùng trong phim (AGENTS.md)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

D = Path(__file__).resolve().parent; G = D.parents[2]
sys.path[:0] = [str(D), str(G / "tts")]
import nhac_cu as N  # noqa: E402
from giong import GIONG_KENH  # noqa: E402

am_tiet = lambda s: len(re.findall(r"[^\W\d_]+", s))
thu = lambda ds, ra, *k: (ra.mkdir(parents=True, exist_ok=True), (ra / "lines.json").write_text(json.dumps([{"id": x["id"], "text": x["text"]} for x in ds], ensure_ascii=False), encoding="utf-8"), subprocess.run([str(G / ".cache/tts/venv/bin/python"), str(G / "tts/vieneu_tts.py"), "--lines", str(ra / "lines.json"), "--out", str(ra), *k], check=True, stdout=subprocess.DEVNULL))


def nhanh(f, k):
    """Đọc nhanh k lần, giữ nguyên cao độ."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-af", f"atempo={k}", "-f", "f32le", "-ar", str(N.SR), "-ac", "1", "-"], capture_output=True, check=True); return np.frombuffer(r.stdout, "<f4").astype(float)


def got(y, nguong=.012):
    """Bỏ lặng hai đầu."""
    e = np.sqrt(np.convolve(y ** 2, np.ones(480) / 480, "same")); k = np.where(e > nguong)[0]; return y[max(0, k[0] - 960) : k[-1] + 2400]


def main(ra):
    J = json.loads((D / "giong_mau.json").read_text(encoding="utf-8")); ra = Path(ra); so = []
    thu(J["ke"], ra / "tho/ke"); st = sum(am_tiet(x["text"]) for x in J["ke"]); nghi = .22
    goc = [got(nhanh(ra / f"tho/ke/{x['id']}.wav", 1.0)) for x in J["ke"]]; can = (sum(map(len, goc)) / N.SR) / (st / 4.7 - nghi * (len(goc) - 1))       # hệ số để ra 4,7 âm tiết mỗi giây tính cả nghỉ
    for ten, k in (("Giọng kể chuyện", can), ("Giọng kể chuyện, bản nhanh gấp 1,3", 1.3)):
        q, t = [], 0.0
        for x in J["ke"]: y = got(nhanh(ra / f"tho/ke/{x['id']}.wav", round(k, 3))); q.append((y, t, 1)); t += len(y) / N.SR + nghi / (1.3 if k == 1.3 else 1)
        viet(ten, N.tron(*q), st, ra, so); so[-1]["he_so"] = round(k, 2)
    for x in J["vai"]:
        if x["voice"]: thu([x], ra / "tho" / x["id"], "--voice", x["voice"]); viet("Giọng riêng cho " + x["vai"], got(nhanh(ra / f"tho/{x['id']}/{x['id']}.wav", 1.15)), am_tiet(x["text"]), ra, so); continue
        # bầy Tốt: nhiều lượt thu cùng giọng kể, lệch nhịp và lệch cỡ một chút
        ds = [{"id": f"tot-{i}", "text": s} for i, s in enumerate(("Dạ có!", "Dạ có ạ!", "Dạ, có!", "Có ạ!", "Dạ có!!", "Dạ, có ạ!"))]; thu(ds, ra / "tho/bay-tot"); N.dat_hat(7); R = N.R; q = []
        for i in range(9): z = got(nhanh(ra / f"tho/bay-tot/{ds[i % 6]['id']}.wav", 1.1)); k = 1.12 + .3 * i / 8; q.append((np.interp(np.arange(0, len(z) - 1, k), np.arange(len(z)), z), float(R.uniform(0, .16)), .5))
        viet(x["vai"], N.vang(N.tron(*q), .3, .12), 2, ra, so)
    (ra / "giong.json").write_text(json.dumps(so, ensure_ascii=False, indent=1), encoding="utf-8")


def viet(ten, y, st, ra, so):
    y = N.chuan(y, N.do_lon(y) - N.lufs(y) - 16, -1.5); N.ghi(ra / f"{ten}.wav", y); d = len(y) / N.SR
    so.append(dict(ten=ten, giay=round(d, 2), am_tiet=st, nhip=round(st / d, 2), lufs=round(N.lufs(y), 1), dinh=round(N.dinh4(y), 1))); print(so[-1])


if __name__ == "__main__": main(sys.argv[1] if len(sys.argv) > 1 else G / "work/pho-sau-tu/giong")
