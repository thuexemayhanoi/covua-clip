"""Thu giọng và đặt giờ cho một hay nhiều tập: python thu_giong.py PST069 ...   (cần tts/setup_voice.sh)

loi.json -> work/tts/<mã>/*.wav -> cắt lặng, nhanh 1,25 lần, cân độ lớn từng câu -> loi.wav (48 kHz) + tl.json (giờ đo từ giọng thật)."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dich  # noqa: E402

GOC = Path(__file__).resolve().parents[2]
W = GOC / "work" / "pst"
SR = 48000
NHANH = 1.25  # khoảng 1,3 lần, nhường chỗ cho nhịp nghỉ buồn cười


def gon(f: Path) -> np.ndarray:
    """Cắt lặng hai đầu, rút quãng lặng dài trong câu xuống 0,2 giây, tăng tốc giữ cao độ, cân độ lớn."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-af", f"atempo={NHANH},aresample={SR}", "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True)
    x = np.frombuffer(p.stdout, np.float32).astype(float); n = SR // 100
    e = np.array([np.sqrt((x[i:i + n] ** 2).mean()) for i in range(0, len(x) - n, n)]); ng = max(.006, np.percentile(e, 90) * .05); k = np.where(e > ng)[0]
    if not len(k): raise SystemExit(f"{f} không có tiếng")
    giu, o = [], max(0, k[0] - 2)
    for a, c in zip(k[:-1], k[1:]):
        if c - a > 32: giu.append((o, a + 13)); o = c - 12
    giu.append((o, min(len(e), k[-1] + 8))); y = []
    for a, c in giu:
        s = x[a * n:c * n].copy(); q = min(240, len(s) // 4); s[:q] *= np.linspace(0, 1, q); s[-q:] *= np.linspace(1, 0, q); y.append(s)
    y = np.concatenate(y); r = np.sqrt((y[np.abs(y) > .01] ** 2).mean()) if (np.abs(y) > .01).any() else .1
    return np.clip(y * min(4, .115 / r), -.97, .97)


def lam(ma):
    d = dich.TAP / ma; k, loi = dich.doc(ma)
    if loi: raise SystemExit("\n".join(loi))
    (W / ma).mkdir(parents=True, exist_ok=True); lo = W / ma / "loi.json"
    moi = json.dumps([dict(id=c["id"], text=c["doc"]) for c in k["cau"]], ensure_ascii=False); cu = {c["id"]: c["text"] for c in json.loads(lo.read_text(encoding="utf-8"))} if lo.exists() else {}
    can = [c for c in json.loads(moi) if cu.get(c["id"]) != c["text"] or not (W / ma / "tho" / f"{c['id']}.wav").exists()]
    for nhom, them in (([c for c in can if len(c["text"].split()) > 2], []), ([c for c in can if len(c["text"].split()) <= 2], ["--min-rate", "0.8"])):  # chỉ thu câu mới hoặc câu đã sửa lời
        if not nhom: continue
        lt = W / ma / "loi-thu.json"; lt.write_text(json.dumps(nhom, ensure_ascii=False), encoding="utf-8")
        subprocess.run([str(GOC / ".cache/tts/venv/bin/python"), str(GOC / "tts/vieneu_tts.py"), "--lines", str(lt), "--out", str(W / ma / "tho"), *them], check=True, cwd=GOC, stdout=subprocess.DEVNULL)
    lo.write_text(moi, encoding="utf-8")
    G = [gon(W / ma / "tho" / f"{c['id']}.wav") for c in k["cau"]]; tl = dich.xep(k, [len(g) / SR for g in G], dan=True)
    N = int(round(tl["dai"] * SR)); v = np.zeros(N)
    for c, g in zip(tl["cau"], G): i = int(c["a"] * SR); v[i:i + len(g)] += g[:N - i]
    b = SR // 24; env = np.array([np.sqrt((v[i * b:(i + 1) * b] ** 2).mean()) for i in range(int(tl["dai"] * 24))]); tl["env"] = [round(float(min(1, q)), 3) for q in env / np.percentile(env, 96)]
    sf.write(W / ma / "loi.wav", v, SR, subtype="PCM_16"); (d / "tl.json").write_text(json.dumps(tl, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (d / "kich-ban.json").write_text(json.dumps(dict(ma=ma, cau=[dict(id=c["id"], text=c["text"].replace("*", "")) for c in k["cau"]]), ensure_ascii=False, indent=1), encoding="utf-8")
    for f in ("loi.json", "canh.json"): (d / f).unlink(missing_ok=True)
    print(f"{ma}: {len(G)} câu, {k['chu']} chữ, {tl['dai']:.1f} giây, {k['chu'] / tl['dai']:.2f} chữ mỗi giây", flush=True); return tl["dai"]


if __name__ == "__main__":
    for m in sys.argv[1:]: lam(m)
