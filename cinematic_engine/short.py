"""Short dọc 9:16 cắt từ một ván Mùa 3 đã dựng: câu đố ngay giây đầu, intro rút còn khoảng một giây (hai Vua chạm kiếm), nước giải trên bàn lớn,
cận cảnh Vua ngã, mời xem video dài. Bàn thép vẽ lại từ kế hoạch battle.json của tập nên thế cờ và nước đi đúng như phim dài.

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
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from audio import mixer
from audio import synth as S
from cinematic_engine import intro
from cinematic_engine.v3_render import impact_times, layer_slices

ROOT = Path(__file__).resolve().parents[1]
W, H, FPS = 1080, 1920, 30
BOARD = (1080, 1168)                            # bàn rộng hết chiều ngang màn hình
BOARD_Y, FADE = 335, 60                         # mép trên của lớp bàn; dải tối phía trên bàn tan dần vào nền
CLASH = (7.8, 16, 11)                           # intro từ giây 7,8: 16 khung nhịp thường tới lúc chạm kiếm, 11 khung chậm một nửa (cảnh kế bắt đầu ở 8,52)
VANG, TOI = (255, 214, 74), (12, 6, 3)


def font(size: int, weight: str) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{weight}.otf", size)


def text(im: Image.Image, s: str, y: int, size: int, color=VANG, weight: str = "Black", stroke: int = 8) -> None:
    d = ImageDraw.Draw(im)
    while d.textlength(s, font=font(size, weight)) > W - 70:
        size -= 2
    d.text((W / 2, y), s, font=font(size, weight), fill=color, anchor="mm", stroke_width=stroke, stroke_fill=(10, 5, 2))


def pill(im: Image.Image, s: str, y: int, size: int = 58) -> None:
    d = ImageDraw.Draw(im)
    while d.textlength(s, font=font(size, "Bold")) > W - 130:
        size -= 2
    w = d.textlength(s, font=font(size, "Bold")) / 2 + 34
    d.rounded_rectangle((W / 2 - w, y - 50, W / 2 + w, y + 50), 22, fill=TOI + (238,), outline=VANG, width=4)
    d.text((W / 2, y), s, font=font(size, "Bold"), fill="white", anchor="mm")


def shade(im: Image.Image, y0: int, y1: int, k0: float, k1: float) -> None:
    """Dải tối chuyển dần để chữ nổi trên cảnh 3D."""
    k = np.clip((np.arange(H) - y0) / (y1 - y0), 0, 1) * (k1 - k0) + k0
    k[:y0] = k[y1:] = 0
    a = np.zeros((H, W, 4), np.uint8); a[..., :3] = TOI; a[..., 3] = (k[:, None] * 255).astype(np.uint8)
    im.alpha_composite(Image.fromarray(a, "RGBA"))


def frames(video: Path, size: tuple[int, int]):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(video), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    n = size[0] * size[1] * 3
    while len(raw := p.stdout.read(n)) == n:
        yield Image.frombuffer("RGB", size, raw)
    if p.wait():
        raise RuntimeError(video)


def cuts(sp: dict) -> dict[str, tuple[int, int]]:
    """Khung đầu và khung sau cùng của từng đoạn trên phim."""
    a = round(sp["puzzle"]["until"] * FPS); b = a + CLASH[1] + CLASH[2]
    c, e, z = round(sp["move"]["until"] * FPS), round(sp["close"]["until"] * FPS), round(sp["seconds"] * FPS)
    return {"puzzle": (0, a), "clash": (a, b), "move": (b, c), "close": (c, e), "end": (e, z)}


def picture(sp: dict, work: Path, workers: int) -> dict[str, Path]:
    b = json.loads((ROOT / "work" / "episodes" / sp["ep"] / "v3" / "battle.json").read_text())
    b.pop("canCanh", None); b["calmStride"] = 1
    cut = cuts(sp); t0 = {"puzzle": sp["puzzle"]["from"], "move": sp["move"]["from"], "end": sp["end"]["from"]}
    t0["close"] = t0["move"] + (cut["close"][0] - cut["move"][0]) / FPS                       # cảnh gần nối đúng nhịp với cảnh bàn
    out = {}
    for k, (x, y) in cut.items():
        plan = work / f"{k}.json"
        if k == "clash":
            plan.write_text(json.dumps({"width": W, "height": H, "fps": 60, "duration": intro.SECONDS}))
            f = round(CLASH[0] * 60); out[k] = layer_slices(plan, "intro", work / k, f, f + 2 * CLASH[1] + CLASH[2], workers); continue
        may = sp[k].get("camera")
        w, h = (W, H) if may else BOARD
        plan.write_text(json.dumps(b | {"width": w, "height": h} | ({"mayRieng": may} if may else {})))
        f = round(t0[k] * FPS); out[k] = layer_slices(plan, "arena", work / k, f, f + y - x, workers)
    return out


def compose(sp: dict, pic: dict[str, Path], caps: list[dict], wav: Path, work: Path, out: Path) -> None:
    cut = cuts(sp); la = lambda: Image.new("RGBA", (W, H))
    nen = next(frames(pic["end"], (W, H))).filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * 0.55)).convert("RGBA")
    shade(nen, 0, 420, 0.75, 0.05); shade(nen, 1500, H, 0.0, 0.5); nen = nen.convert("RGB")
    mask = np.full((BOARD[1], BOARD[0]), 255, np.uint8); mask[:FADE] = (np.clip((np.arange(FADE) - 14) / (FADE - 14), 0, 1) * 255).astype(np.uint8)[:, None]; mask = Image.fromarray(mask)
    chu = {}
    for k, ys in (("puzzle", (125, 290)), ("move", (125, 290)), ("close", (170, 392)), ("end", (180, 345))):
        a = la()
        if k == "close":
            shade(a, 0, 560, 0.5, 0.0); shade(a, 1350, H, 0.0, 0.75)
        if k == "end":
            shade(a, 0, 620, 0.8, 0.2); shade(a, 1250, H, 0.0, 0.8)
        for s, y in zip(sp[k]["title"], ys):
            text(a, s, y, 165 if k == "close" else 150 if k == "end" else 128)
        if k in ("puzzle", "move"):
            text(a, sp["foot"], 1700, 46, (226, 205, 150), "Bold", 3)
        chu[k] = a
    ten = la(); text(ten, "CỜ VUA 3D", 1420, 160, stroke=9)
    bia = Image.open(ROOT / sp["end"]["image"]).convert("RGB"); bia = bia.resize((1000, round(bia.height * 1000 / bia.width)), Image.LANCZOS)
    the = la(); ImageDraw.Draw(the).rounded_rectangle((32, 1022, 1048, 1038 + bia.height), 18, fill=VANG); the.paste(bia, (40, 1030)); pill(the, sp["end"]["hook"], 1105 + bia.height, 54)
    for c in caps:
        c["im"] = la(); pill(c["im"], c["text"], 1480 if c["t0"] * FPS >= cut["close"][0] else 1580)
    wr = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(wav),
                           "-map", "0:v", "-map", "1:a", "-vf", "setsar=1,format=yuv420p", *intro.VIDEO, *intro.AUDIO, "-t", str(sp["seconds"]), "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    n = 0
    for k, (x, y) in cut.items():
        src = frames(pic[k], (W, H) if k == "clash" or sp[k].get("camera") else BOARD)
        if k == "clash":                        # dựng ở 60 khung: nửa đầu lấy cách khung (nhịp thường), nửa sau lấy đủ (chậm một nửa)
            src = (f for i, f in enumerate(src) if i >= 2 * CLASH[1] or i % 2 == 0)
        for i, f in enumerate(src):
            if k in ("puzzle", "move"):
                im = nen.copy(); im.paste(f, (0, BOARD_Y), mask); im = im.convert("RGBA")
            else:
                im = f.convert("RGBA")
            if k == "clash":
                if i >= CLASH[1]:
                    im.alpha_composite(ten)
            else:
                im.alpha_composite(chu[k])
            if k == "puzzle":                   # thanh thời gian chạy lùi
                ImageDraw.Draw(im).rectangle((0, BOARD_Y + BOARD[1], W * (1 - i / (y - x)), BOARD_Y + BOARD[1] + 12), fill=VANG)
            if k == "end":                      # ảnh bìa trượt lên trong 0,3 giây
                u = min(1, (i + 1) / 9); im.alpha_composite(the, (0, round(900 * (1 - u) ** 3)))
            for c in caps:
                if c["t0"] <= n / FPS < c["t1"] + 0.12:
                    im.alpha_composite(c["im"])
            wr.stdin.write(im.convert("RGB").tobytes()); n += 1
        if n != y:
            raise RuntimeError(f"{k}: {n} khung, cần {y}")
    wr.stdin.close()
    if wr.wait():
        raise RuntimeError("ffmpeg")


def voices(sp: dict, work: Path) -> list[dict]:
    from season03 import sua_loi as L
    ds = [{"id": v["id"], "new": v["text"]} for v in sp["voice"]]
    thu = L.takes(ds, work / "thu", "Thiện Minh"); khop = L.hear(ds, thu, work / "thu")
    return [dict(v, seconds=c[0], wav=str(c[2]), heard=khop[c[2]]) for v in sp["voice"] for c in [L.choose(thu[v["id"]], v["slot"], v["slot"] * 0.85, khop)]]


def sound(sp: dict, vo: list[dict], work: Path) -> Path:
    d = ROOT / "work" / "episodes" / sp["ep"]
    ep, T = json.loads((d / "episode.json").read_text()), sp["seconds"]
    n = int(T * S.SR)
    st = mixer.stems(ep, [], impact_at=impact_times(d / "v3" / "timeline.json"))
    cut = lambda x, t, s: np.asarray(x[int(t * S.SR):int((t + s) * S.SR)], float)
    voice, bed, fx = np.zeros(n), np.zeros(n), np.zeros(n)
    t1 = sp["puzzle"]["until"]; t2 = t1 + (CLASH[1] + CLASH[2]) / FPS
    x = cut(st["bed_dry"], sp["move"]["from"] - t2, T); bed[:len(x)] = x
    intro._put(fx, cut(st["sfx"], sp["move"]["from"], T - t2), t2, 1.0)
    k = 1.7; e = cut(intro.effects(), CLASH[0], k); e *= np.minimum(1, np.linspace(k, 0, len(e)) / 1.1)
    c = cut(intro.score(), CLASH[0], 0.78); c[-2400:] *= np.linspace(1, 0, 2400)
    intro._put(fx, e, t1, 0.55); intro._put(fx, c, t1, 0.4)
    for v in vo:
        y, sr = sf.read(v["wav"])
        if sr != S.SR:
            y = np.interp(np.arange(int(len(y) * S.SR / sr)) * sr / S.SR, np.arange(len(y)), y)
        y = y / (np.sqrt((y[np.abs(y) > 0.02] ** 2).mean()) + 1e-9) * 0.13
        intro._put(voice, y, v["t"], 1.0)
    mix = voice + mixer.duck(0.55 * bed.astype(np.float32), voice.astype(np.float32), depth_db=9.0) + mixer.duck(0.8 * fx.astype(np.float32), voice.astype(np.float32), depth_db=10.0)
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
    caps = [c for v in vo if v.get("caption", True) for c in caption_chunks(v["text"], v["t"], v["seconds"], max_words=8)]
    compose(sp, pic, caps, wav, work, out)
    print(json.dumps({"out": str(out), "captions": [{k: c[k] for k in ("t0", "t1", "text")} for c in caps]}, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    build(json.loads(Path(a.spec).read_text()), Path(a.out).resolve(), a.workers)


if __name__ == "__main__":
    main()
