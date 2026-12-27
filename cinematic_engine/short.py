"""Short dọc 9:16 cắt từ một ván Mùa 3 đã dựng: câu đố ngay giây đầu, intro rút còn khoảng một giây (hai Vua chạm kiếm), lời giải, mời xem
video dài. Bàn thép vẽ lại từ kế hoạch battle.json của tập nên thế cờ và nước đi đúng như phim dài.

    COVUA_SEASON=S03 python -m cinematic_engine.short --spec season03/shorts/WCL099.json --out work/shorts/WCL099.mp4
"""
from __future__ import annotations

import argparse
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

from audio import mixer, steel
from audio import synth as S
from cinematic_engine import intro
from cinematic_engine.v3_render import impact_times, layer_slices

ROOT = Path(__file__).resolve().parents[1]
W, H, FPS = 1080, 1920, 30
BOARD = (50, 420, 980, 1060)                    # x, y, w, h: chừa trên cho tên kênh, dưới và phải cho nút của YouTube
CLASH = (7.8, 16, 16)                           # intro từ giây 7,8: 16 khung nhịp thường tới lúc chạm kiếm, 16 khung chậm một nửa
NEN, VANG = (6, 24, 20), (255, 214, 74)


def font(size: int, weight: str) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{weight}.otf", size)


def text_png(path: Path, lines: list[str], size: int, y: int, color, weight: str = "ExtraBold", stroke: int = 0) -> Path:
    im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im)
    for s in lines:
        f, k = font(size, weight), size
        while d.textlength(s, font=f) > W - 120:
            k -= 2; f = font(k, weight)
        d.text((W / 2, y), s, font=f, fill=color, anchor="mm", stroke_width=stroke, stroke_fill="black"); y += int(size * 1.32)
    im.save(path)
    return path


def picture(sp: dict, work: Path, workers: int) -> dict:
    """Hai đoạn bàn thép và đoạn chạm kiếm."""
    b = json.loads((ROOT / "work" / "episodes" / sp["ep"] / "v3" / "battle.json").read_text())
    b.pop("canCanh", None)
    b |= {"width": BOARD[2], "height": BOARD[3], "calmStride": 1}
    plan = work / "battle.json"; plan.write_text(json.dumps(b))
    ip = work / "intro.json"; ip.write_text(json.dumps({"width": W, "height": H, "fps": 60, "duration": intro.SECONDS}))
    n1, n2 = round(sp["puzzle"]["seconds"] * FPS), CLASH[1] + CLASH[2]
    f1, f2 = round(sp["puzzle"]["from"] * FPS), round(sp["answer"]["from"] * FPS)
    n3 = round(sp["answer"]["until"] * FPS) - n1 - n2
    k = round(CLASH[0] * 60)
    out = {"a": layer_slices(plan, "arena", work / "a", f1, f1 + n1, workers), "b": layer_slices(ip, "intro", work / "b", k, k + 2 * CLASH[1] + CLASH[2], workers),
           "c": layer_slices(plan, "arena", work / "c", f2, f2 + n3, workers), "n": (n1, n2, n3)}
    return out


def voices(sp: dict, work: Path) -> list[dict]:
    from season03 import sua_loi as L
    ds = [{"id": v["id"], "new": v["text"]} for v in sp["voice"]]
    thu = L.takes(ds, work / "thu", "Thiện Minh"); khop = L.hear(ds, thu, work / "thu")
    return [dict(v, seconds=c[0], wav=str(c[2]), heard=khop[c[2]]) for v in sp["voice"] for c in [L.choose(thu[v["id"]], v["slot"], v["slot"] * 0.85, khop)]]


def sound(sp: dict, vo: list[dict], work: Path) -> Path:
    d = ROOT / "work" / "episodes" / sp["ep"]
    ep, T = json.loads((d / "episode.json").read_text()), sp["answer"]["until"]
    n = int(T * S.SR)
    st = mixer.stems(ep, [], impact_at=impact_times(d / "v3" / "timeline.json"))
    cut = lambda x, t, s: np.asarray(x[int(t * S.SR):int((t + s) * S.SR)], float)
    voice, bed, fx = np.zeros(n), np.zeros(n), np.zeros(n)
    t1 = sp["puzzle"]["seconds"]; t2 = t1 + (CLASH[1] + CLASH[2]) / FPS
    x = cut(st["bed_dry"], sp["answer"]["from"] - t2, T); bed[:len(x)] = x
    intro._put(fx, cut(st["sfx"], sp["answer"]["from"], T - t2), t2, 1.0)
    k = 1.7; e = cut(intro.effects(), CLASH[0], k); e *= np.minimum(1, np.linspace(k, 0, len(e)) / 1.1)
    c = cut(intro.score(), CLASH[0], 0.78); c[-2400:] *= np.linspace(1, 0, 2400)
    intro._put(fx, e, t1, 0.55); intro._put(fx, c, t1, 0.4)
    for v in vo:
        y, sr = sf.read(v["wav"])
        if sr != S.SR:
            y = np.interp(np.arange(int(len(y) * S.SR / sr)) * sr / S.SR, np.arange(len(y)), y)
        y = y / (np.sqrt((y[np.abs(y) > 0.02] ** 2).mean()) + 1e-9) * 0.13
        intro._put(voice, y, v["t"], 1.0)
    mix = voice + mixer.duck(bed.astype(np.float32), voice.astype(np.float32), depth_db=9.0) + mixer.duck(fx.astype(np.float32), voice.astype(np.float32), depth_db=5.0)
    m = int(0.35 * S.SR); mix[-m:] *= np.linspace(1, 0, m)
    sf.write(work / "raw.wav", mix / max(1.0, np.abs(mix).max() / 0.98), S.SR, subtype="FLOAT")
    print(json.dumps(mixer.master_for_aac(work / "raw.wav", work / "short.wav")))
    return work / "short.wav"


def build(sp: dict, out: Path, workers: int) -> None:
    from cinematic_engine.produce import caption_chunks
    if out.exists():
        raise FileExistsError(out)
    work = out.with_suffix(""); work.mkdir(parents=True, exist_ok=True)
    vo = voices(sp, work)
    print([(v["id"], round(v["seconds"], 2), round(v["heard"], 2)) for v in vo])
    with ThreadPoolExecutor(1) as ex:
        tieng = ex.submit(sound, sp, vo, work)
        pic = picture(sp, work, workers)
        wav = tieng.result()
    n1, n2, n3 = pic["n"]; t1, t2, T = n1 / FPS, (n1 + n2) / FPS, sp["answer"]["until"]
    x, y, w, h = BOARD
    nen = Image.new("RGB", (W, H), NEN); d = ImageDraw.Draw(nen); d.rectangle((x - 5, y - 5, x + w + 4, y + h + 4), outline=(150, 122, 52), width=4)
    d.text((W / 2, y + h + 62), sp["foot"], font=font(40, "SemiBold"), fill=(214, 196, 140), anchor="mm"); nen.save(work / "nen.png")
    lop = [(text_png(work / "de.png", sp["puzzle"]["title"], 100, 120, VANG), 0, t1)]
    lop += [(text_png(work / f"td{i}.png", q["text"], 100, 120, VANG), q["t0"], q["t1"]) for i, q in enumerate(sp["titles"])]
    lop.append((text_png(work / "ten.png", ["CỜ VUA 3D"], 160, 1420, VANG, "Black", 9), t1 + CLASH[1] / FPS, t2))
    caps = [c for v in vo for c in caption_chunks(v["text"], v["t"], v["seconds"], max_words=8)]
    for i, c in enumerate(caps):
        lop.append((text_png(work / f"pd{i}.png", [c["text"]], 54, 362, "white", "Bold"), c["t0"], c["t1"] + 0.12))
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(work / "nen.png")]
    for k in "abc":
        cmd += ["-i", str(pic[k])]
    for p, *_ in lop:
        cmd += ["-loop", "1", "-framerate", str(FPS), "-i", str(p)]
    cmd += ["-i", str(wav)]
    # đoạn chạm kiếm dựng ở 60 khung: nửa đầu lấy cách khung (nhịp thường), nửa sau lấy đủ (chậm một nửa)
    g = [f"[1:v]setpts=PTS-STARTPTS[a]", f"[2:v]select='lt(n,{2 * CLASH[1]})*not(mod(n,2))+gte(n,{2 * CLASH[1]})',setpts=N/({FPS}*TB)+{t1}/TB[b]",
         f"[3:v]setpts=PTS-STARTPTS+{t2}/TB[c]",
         f"[0:v][a]overlay={x}:{y}:eof_action=pass:enable='lt(t,{t1 - 0.001})'[v0]", f"[v0][c]overlay={x}:{y}:eof_action=repeat:enable='gte(t,{t2 - 0.001})'[v1]",
         f"[v1][b]overlay=0:0:eof_action=pass:enable='between(t,{t1 - 0.001},{t2 - 0.018})'[v2]"]
    v = "v2"
    for i, (_, a, z) in enumerate(lop):
        g.append(f"[{v}][{4 + i}:v]overlay=0:0:enable='gte(t,{a - 0.001})*lt(t,{z - 0.001})'[w{i}]"); v = f"w{i}"
    # thanh thời gian của câu đố
    g.append(f"color=c=0xFFD64A:s={w}x12:r={FPS}[tg];[{v}][tg]overlay=x='{x}-{w}*t/{t1}':y={y + h + 8}:shortest=0:enable='lt(t,{t1 - 0.001})'[q];[q]setsar=1,format=yuv420p[out]")
    subprocess.run([*cmd, "-filter_complex", ";".join(g), "-map", "[out]", "-map", f"{4 + len(lop)}:a", *intro.VIDEO, *intro.AUDIO, "-t", str(T), "-movflags", "+faststart", str(out)], check=True)
    print(json.dumps({"out": str(out), "captions": caps}, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    build(json.loads(Path(a.spec).read_text()), Path(a.out).resolve(), a.workers)


if __name__ == "__main__":
    main()
