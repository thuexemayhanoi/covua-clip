"""Short dọc 9:16 cắt từ một ván Mùa 3 đã dựng: câu đố ngay giây đầu, intro rút còn khoảng một giây (hai Vua chạm kiếm), nước giải trên bàn lớn,
cận cảnh Vua ngã, mời xem video dài. Bàn thép vẽ lại từ kế hoạch battle.json của tập nên thế cờ và nước đi đúng như phim dài.

    COVUA_SEASON=S03 python -m cinematic_engine.short --spec season03/shorts/WCL099.json --out work/shorts/WCL099.mp4
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chess
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from audio import mixer, steel
from audio import synth as S
from cinematic_engine import intro
from cinematic_engine.v3_render import impact_times, layer_slices

ROOT = Path(__file__).resolve().parents[1]
W, H, FPS = 1080, 1920, 30
BOARD = (1080, 1168)                            # bàn rộng hết chiều ngang màn hình
BOARD_Y, FADE = 435, 60                         # mép trên của lớp bàn; dải tối phía trên bàn tan dần vào nền
CLASH = (7.8, 16, 11)                           # intro từ giây 7,8: 16 khung nhịp thường tới lúc chạm kiếm, 11 khung chậm một nửa (cảnh kế bắt đầu ở 8,52)
VANG, TOI = (255, 214, 74), (12, 6, 3)
# Giao diện YouTube đè lên Short: thanh trên, tên kênh và tiêu đề ở dưới, cột nút bên phải từ khoảng y = 1060 (đo trên app, 10–12/2026).
# Chữ quan trọng phải nằm trong vùng này; bàn cờ và nền được phép tràn ra.
FALL = 1.25                                     # Vua chạm đất sau nước chiếu hết chừng này giây (choreo.js, audio/steel.py)
MATCH_MIN = 0.6                                 # máy nghe khớp thấp hơn thì không dùng; tên riêng và "mười ba" viết thành 13 vẫn bị tính lệch
SAFE = {"top": 190, "bottom": 1530, "right": 890, "right_from": 1060}


def font(size: int, weight: str) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(f"/usr/share/fonts/opentype/inter/Inter-{weight}.otf", size)


def text(im: Image.Image, s: str, y: int, size: int, color=VANG, weight: str = "Black", stroke: int = 8) -> list[int]:
    d = ImageDraw.Draw(im)
    while d.textlength(s, font=font(size, weight)) > W - 70:
        size -= 2
    d.text((W / 2, y), s, font=font(size, weight), fill=color, anchor="mm", stroke_width=stroke, stroke_fill=(10, 5, 2))
    return [round(v) for v in d.textbbox((W / 2, y), s, font=font(size, weight), anchor="mm", stroke_width=stroke)]


def pill(im: Image.Image, s: str, y: int, size: int = 58) -> list[int]:
    """Phụ đề trong khung; ở nửa dưới màn hình thì hẹp lại để không chui xuống cột nút."""
    d = ImageDraw.Draw(im)
    rong = 2 * (SAFE["right"] - W // 2) if y + 50 > SAFE["right_from"] else W - 60
    while d.textlength(s, font=font(size, "Bold")) > rong - 70:
        size -= 2
    w = d.textlength(s, font=font(size, "Bold")) / 2 + 34
    d.rounded_rectangle((W / 2 - w, y - 50, W / 2 + w, y + 50), 22, fill=TOI + (238,), outline=VANG, width=4)
    d.text((W / 2, y), s, font=font(size, "Bold"), fill="white", anchor="mm")
    return [round(W / 2 - w), y - 50, round(W / 2 + w), y + 50]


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


PIECES = {"K": "vua", "Q": "hậu", "R": "xe", "B": "tượng", "N": "mã", "": "tốt"}
FACT = re.compile(r"\b(?:[a-h][1-8]|trắng|đen|vua|hậu|xe|tượng|mã|tốt)\b")


def facts(text: str) -> set[str]:
    """Ô cờ, quân và phe được nhắc tới: những chữ không được phép sai hay nghe nhầm."""
    return set(FACT.findall(text.lower()))


def text_errors(sp: dict) -> list[str]:
    """Chữ và lời đọc của Short chỉ được nói về nước chiếu hết của câu đố: đúng ô, đúng quân, đúng phe."""
    b = chess.Board(sp["fen"]); m = b.parse_san(sp["answer"]); quan = PIECES[chess.piece_symbol(b.piece_type_at(m.from_square)).upper().replace("P", "")]
    di, bi = ("trắng", "đen") if b.turn else ("đen", "trắng")
    duoc = {chess.square_name(m.from_square), chess.square_name(m.to_square), quan, "vua", di, bi}
    bad = []
    for s in [*(x for k in ("puzzle", "move", "close", "end") for x in sp[k]["title"]), sp["end"]["hook"], *(v["text"] for v in sp["voice"])]:
        t = s.lower()
        bad += [f"{q}: {s}" for q in facts(s) - duoc]
        bad += [f"sai phe: {s}" for sai in (f"{bi} đi", f"{quan} {bi}" if quan != "vua" else f"vua {di} bị", f"vua {di} bị") if re.search(rf"\b{sai}\b", t)]
    return bad


def mating_ply(sp: dict, battle: dict) -> dict:
    """Nước chiếu hết của Short trong ván; báo lỗi nếu kịch bản lệch ván hoặc một đoạn câu đố chiếu cảnh quân đang đi."""
    P = battle["plies"]
    i = next((i for i, q in enumerate(P) if sp["move"]["from"] <= q["t0"] <= sp["move"]["from"] + 1), None)
    if i is None:
        raise ValueError(f"không có nước nào bắt đầu trong một giây sau {sp['move']['from']}")
    p, yen = P[i], P[i - 1]["t1"] if i else 0.0
    if (p["fen_before"], p["san"]) != (sp["fen"], sp["answer"]):
        raise ValueError(f"kịch bản Short lệch ván: {p['fen_before']} {p['san']}")
    c = cuts(sp)
    for k in ("puzzle", "end"):
        a = sp[k]["from"]; z = a + (c[k][1] - c[k][0]) / FPS
        if a < yen or z > p["t0"]:
            raise ValueError(f"đoạn {k} ({a:.2f}-{z:.2f}) phải nằm trong lúc bàn cờ đứng yên trước nước giải ({yen:.2f}-{p['t0']:.2f})")
    if sp["move"]["from"] < yen or p["t1"] > sp["move"]["from"] + (c["move"][1] - c["move"][0]) / FPS:
        raise ValueError("đoạn move phải chứa trọn nước giải")
    return p


def picture(sp: dict, work: Path, workers: int) -> dict[str, Path]:
    b = json.loads((ROOT / "work" / "episodes" / sp["ep"] / "v3" / "battle.json").read_text())
    b.pop("canCanh", None); b["calmStride"] = 1
    mating_ply(sp, b)
    b["boardView"] |= {"elev": sp.get("elev", b["boardView"]["elev"])}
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
        plan.write_text(json.dumps(b | {"width": w, "height": h} | ({"mayRieng": [m | {"t": m["t"] + t0[k]} for m in may]} if may else {})))
        f = round(t0[k] * FPS); out[k] = layer_slices(plan, "arena", work / k, f, f + y - x, workers)
    return out


def compose(sp: dict, pic: dict[str, Path], caps: list[dict], wav: Path, work: Path, out: Path) -> None:
    cut = cuts(sp); la = lambda: Image.new("RGBA", (W, H))
    dau = frames(pic["end"], (W, H)); nen = next(dau).filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * 0.55)).convert("RGBA")
    shade(nen, 0, 520, 0.8, 0.1); shade(nen, 1560, H, 0.0, 0.5); nen = nen.convert("RGB")
    list(dau)                                   # đọc hết để ffmpeg kết thúc sạch
    mask = np.full((BOARD[1], BOARD[0]), 255, np.uint8); mask[:FADE] = (np.clip((np.arange(FADE) - 14) / (FADE - 14), 0, 1) * 255).astype(np.uint8)[:, None]; mask = Image.fromarray(mask)
    chu, vi_tri = {}, []                        # vi_tri: khung của từng dòng chữ quan trọng, để QA đo vùng an toàn
    for k, ys in (("puzzle", (274,)), ("move", (274,)), ("close", (285, 475)), ("end", (285, 440))):
        a = la()
        if k == "close":
            shade(a, 0, 640, 0.6, 0.0); shade(a, 1350, H, 0.0, 0.75)
        if k == "end":
            shade(a, 0, 640, 0.8, 0.1); shade(a, 1250, H, 0.0, 0.8)
        for s, y in zip(sp[k]["title"], ys):
            vi_tri.append({"where": k, "text": s, "box": text(a, s, y, {"close": 138, "end": 136}.get(k, 122))})
        if k in ("puzzle", "move"):
            vi_tri.append({"where": k, "text": sp["foot"], "decor": True, "box": text(a, sp["foot"], 1672, 46, (226, 205, 150), "Bold", 3)})
        vi_tri.append({"where": k, "text": "CỜ VUA 3D", "decor": True, "box": text(a, "—  CỜ VUA 3D  —", 118, 54, (226, 205, 150), "ExtraBold", 3)})   # lấp dải trên, nơi YouTube đặt thanh nút
        chu[k] = a
    ten = la(); vi_tri.append({"where": "clash", "text": "CỜ VUA 3D", "box": text(ten, "CỜ VUA 3D", 1380, 116, stroke=9)})
    bia = Image.open(ROOT / sp["end"]["image"]).convert("RGB"); bia = bia.resize((1000, round(bia.height * 1000 / bia.width)), Image.LANCZOS)
    the, moc = la(), SAFE["bottom"] - 56        # câu mời nằm sát đáy vùng an toàn, ảnh bìa ngay trên nó
    y = moc - 50 - 18 - bia.height; ImageDraw.Draw(the).rounded_rectangle((32, y - 8, 1048, y + bia.height + 8), 18, fill=VANG); the.paste(bia, (40, y))
    vi_tri += [{"where": "end", "text": "ảnh bìa video dài", "decor": True, "box": [32, y - 8, 1048, y + bia.height + 8]}, {"where": "end", "text": sp["end"]["hook"], "box": pill(the, sp["end"]["hook"], moc)}]
    for c in caps:
        c["im"] = la(); vi_tri.append({"where": "caption", "text": c["text"], "box": pill(c["im"], c["text"], 1400 if c["in"] == "close" else 398)})
    (work / "layout.json").write_text(json.dumps(vi_tri, ensure_ascii=False, indent=1))
    tam = out.with_suffix(".part.mp4")          # xong mới đổi tên, để lần dựng hỏng không chặn lần sau
    wr = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(wav),
                           "-map", "0:v", "-map", "1:a", "-vf", "setsar=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", *intro.VIDEO, *intro.AUDIO, "-t", str(sp["seconds"]), "-movflags", "+faststart", str(tam)], stdin=subprocess.PIPE)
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
                if c["t0"] <= n / FPS < c["t1"]:
                    im.alpha_composite(c["im"])
            wr.stdin.write(im.convert("RGB").tobytes()); n += 1
        if n != y:
            raise RuntimeError(f"{k}: {n} khung, cần {y}")
    wr.stdin.close()
    if wr.wait():
        raise RuntimeError("ffmpeg")
    tam.replace(out)


def voices(sp: dict, work: Path) -> list[dict]:
    from season03 import sua_loi as L
    ds = [{"id": v["id"], "new": v["text"]} for v in sp["voice"]]
    thu = L.takes(ds, work / "thu", "Thiện Minh"); khop = L.hear(ds, thu, work / "thu")
    out = [dict(v, seconds=c[0], wav=str(c[2]), heard=khop[c[2]]) for v in sp["voice"] for c in [L.choose(thu[v["id"]], v["slot"], v["slot"] * 0.85, khop)]]
    if kem := [v["id"] for v in out if v["heard"] < MATCH_MIN]:
        raise SystemExit(f"máy nghe không rõ {kem}: đổi câu dài hơn hoặc dễ đọc hơn")
    return out


def captions(vo: list[dict], cut: dict[str, tuple[int, int]]) -> list[dict]:
    """Phụ đề đúng như lúc hiện trên hình: nán lại 0,12 giây nhưng không đè lên câu kế và không sang cảnh sau."""
    from cinematic_engine.produce import caption_chunks
    cs = [{k: c[k] for k in ("t0", "t1", "text")} for v in vo if v.get("caption", True) for c in caption_chunks(v["text"], v["t"], v["seconds"], max_words=v.get("words", 8))]
    for c, sau in zip(cs, [*cs[1:], None]):
        c["in"] = next(k for k, (a, z) in cut.items() if a <= c["t0"] * FPS < z)
        het = cut[c["in"]][1] / FPS
        if c["in"] in ("clash", "end") or c["t1"] > het:
            raise ValueError(f"câu đọc vắt qua chỗ cắt cảnh: {c}")
        c["t1"] = round(min(c["t1"] + 0.12, sau["t0"] if sau else het, het), 3)
    return cs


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
    # tiếng Vua đổ của phim dài gần như chỉ có phần trầm, loa điện thoại không phát được: thêm tiếng thép va và một lần nảy
    p = mating_ply(sp, json.loads((d / "v3" / "battle.json").read_text())); do = t2 + p["t1"] - sp["move"]["from"] + FALL
    intro._put(fx, steel.sword(21, 1.5), do, 0.75); intro._put(fx, steel.sword(22, 1.25), do + 0.14, 0.28)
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
    if out.exists():
        raise FileExistsError(out)
    if loi := text_errors(sp):
        raise ValueError(f"chữ của Short sai với thế cờ: {loi}")
    work = out.with_suffix(""); work.mkdir(parents=True, exist_ok=True)
    (work / "spec.json").write_text(json.dumps(sp, ensure_ascii=False, indent=1))
    vo = voices(sp, work)
    print([(v["id"], round(v["seconds"], 2), round(v["heard"], 2)) for v in vo])
    caps = captions(vo, cuts(sp))               # sai nhịp thì dừng ngay, trước khi dựng hình
    with ThreadPoolExecutor(1) as ex:
        tieng = ex.submit(sound, sp, vo, work)
        pic = picture(sp, work, workers)
        wav = tieng.result()
    compose(sp, pic, caps, wav, work, out)
    caps = [{k: c[k] for k in ("t0", "t1", "text")} for c in caps]
    (work / "captions.json").write_text(json.dumps(caps, ensure_ascii=False, indent=1))
    print(json.dumps({"out": str(out), "captions": caps}, ensure_ascii=False))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True); ap.add_argument("--out", required=True); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    build(json.loads(Path(a.spec).read_text()), Path(a.out).resolve(), a.workers)


if __name__ == "__main__":
    main()
