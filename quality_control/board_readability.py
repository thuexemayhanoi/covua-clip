"""V3.1 board readability test: the same positions drawn by the current V3 board and by the three V3.1 palettes,
compared at 1080p, 720p, 480p and on a 390 px wide phone. Size and contrast are measured apart:

- size: each piece's height and covered area as a share of its square (outline included), at 1080p;
- palette contrast: WCAG ratio of each piece's fill and outline against both square colours (the drawn colours);
- pixel contrast after downscaling: only the pixels a piece covers (its footprint, from the lineup frame minus the
  same board without the pieces) are compared with the square, so a smaller piece is not scored lower for leaving
  more empty square. p90 = its strongest part (outline or rim), ge3 = the share of the piece at >= 3:1
  (WCAG 1.4.11 asks 3:1 for the parts of a graphic needed to recognise it). A 3 px outline at 1080p is under 1 px
  at 390 px, which is why the pixels are measured and not only the palette.

    python -m quality_control.board_readability --ep V3EP003 --out docs/v3_1

Writes PNG sheets to --out and the numbers to evidence/qa/V31_board_readability.json. Nothing here judges by AI.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from cinematic_engine import broadcast as B
from cinematic_engine.v3_compose import _node_env

ROOT = Path(__file__).resolve().parents[1]
THEMES31 = json.loads((ROOT / "web" / "broadcast" / "themes31.json").read_text())
V3_EMERALD = {"light": "#efe9d8", "dark": "#1f6b55"}          # web/broadcast/js/broadcast.js THEMES.emerald
V3_PIECES = {"white": {"fill": "#f1ecdf", "outline": "#1d2a22"}, "black": {"fill": "#232a28", "outline": "#e6cf86"}}

VARIANTS = [  # key, ui version, theme, label on the sheets
    ("V3", "3", "emerald", "V3 hiện tại"),
    ("A", "3.1", "v31_jade", "A · Xanh ngọc đậm + trắng kem"),
    ("B", "3.1", "v31_sage", "B · Xanh lá dịu + trắng ngà"),
    ("C", "3.1", "v31_walnut", "C · Nâu gỗ trung tính + vàng kem"),
]
# V3EP003 (S1R03G03, Evans Gambit): times on its master timeline
SCENES = [
    ("dong_quan", 70.0, "Đông quân, mũi tên phân tích"),
    ("an_quan", 134.5, "Sắp ăn quân: 21.Nxg7"),
    ("chieu", 187.2, "Chiếu Vua: 25.Bd5+"),
    ("chieu_het", 362.2, "Chiếu hết: 52.Qg7#"),
]
# Every piece type of each colour twice, on two ranks, so each one stands once on a light and once on a dark square.
# Square colours alternate along a rank, so the light/dark squares are listed one by one (K, Q, R, B, N, P order).
LINEUP_FEN = "8/8/KQRBNP2/KQRBNP2/kqrbnp2/kqrbnp2/8/8 w - - 0 1"
EMPTY_FEN = "7k/8/8/8/8/8/8/7K w - - 0 1"   # same board without the measured pieces: the difference is their footprint
LINEUP_SQUARES = {("white", "light"): ["a6", "b5", "c6", "d5", "e6", "f5"],
                  ("white", "dark"): ["a5", "b6", "c5", "d6", "e5", "f6"],
                  ("black", "light"): ["a4", "b3", "c4", "d3", "e4", "f3"],
                  ("black", "dark"): ["a3", "b4", "c3", "d4", "e3", "f4"]}


def is_light(square: str) -> bool:
    """a1 is dark."""
    return ("abcdefgh".index(square[0]) + int(square[1])) % 2 == 0
SIZES = {"1080p": 1920, "720p": 1280, "480p": 854, "390px": 390}
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


# ------------------------------------------------------------------ colour maths
def _hex(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


def rel_lum(rgb) -> np.ndarray:
    c = np.asarray(rgb, dtype=float) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return lin @ np.array([0.2126, 0.7152, 0.0722])


def cr(a, b) -> float:
    la, lb = float(rel_lum(a)), float(rel_lum(b))
    hi, lo = max(la, lb), min(la, lb)
    return round((hi + 0.05) / (lo + 0.05), 2)


def palette_contrast(light: str, dark: str, pieces: dict) -> dict:
    """WCAG ratios of each piece colour's fill and outline against both squares; a piece reads when either is high."""
    out = {}
    for side, p in pieces.items():
        for sqname, sq in (("light", light), ("dark", dark)):
            f, o = cr(_hex(p["fill"]), _hex(sq)), cr(_hex(p["outline"]), _hex(sq))
            out[f"{side}_on_{sqname}"] = {"fill": f, "outline": o, "best": max(f, o)}
    out["worst"] = min(v["best"] for v in out.values())
    out["squares"] = cr(_hex(light), _hex(dark))
    return out


def v31_pieces(theme: str) -> dict:
    over = THEMES31["palettes"][theme].get("pieces", {})
    P = {s: {**THEMES31["pieces"][s], **over.get(s, {})} for s in ("white", "black")}
    mid = lambda a, b: "#" + "".join(f"{int(x):02x}" for x in (_hex(a) + _hex(b)) / 2)
    return {s: {"fill": mid(P[s]["top"], P[s]["bottom"]), "outline": P[s]["outline"]} for s in ("white", "black")}


def cell_box(board: list[float], scale: float, square: str) -> tuple[int, int, int, int]:
    bx, by, bs = (v * scale for v in board)
    sq = bs / 8
    f, r = "abcdefgh".index(square[0]), int(square[1])
    x0, y0 = bx + f * sq, by + (8 - r) * sq
    return int(round(x0)), int(round(y0)), int(round(x0 + sq)), int(round(y0 + sq))


def footprint_mask(full: Image.Image, empty: Image.Image) -> np.ndarray:
    """1080p pixels the measured pieces changed: the lineup frame against the same board without them."""
    d = np.abs(np.asarray(full, dtype=float) - np.asarray(empty, dtype=float)).max(axis=2)
    return (d > 3).astype(np.float32)   # PNG frames, deterministic page: any change is the piece


def footprint_contrast(img: Image.Image, mask: np.ndarray, board: list[float], scale: float, square: str,
                       colour: str) -> dict:
    """Contrast of the piece itself against its square, at the size the frame is shown: only the pixels the piece
    covers (its 1080p footprint, box-scaled with the frame) count, so a smaller piece is not scored lower for leaving
    more empty square. p90 is the strength of its strongest part (the outline or rim), ge3 the share of the piece
    at >= 3:1 (WCAG 1.4.11 asks 3:1 for the parts of a graphic needed to recognise it)."""
    x0, y0, x1, y1 = cell_box(board, scale, square)
    a = np.asarray(img.convert("RGB"), dtype=float)[y0:y1, x0:x1]
    m = mask[y0:y1, x0:x1] >= 0.5
    if not m.any():
        return {"p90": 0.0, "ge3": 0.0, "px": 0}
    Y = rel_lum(a[m])
    Ys = float(rel_lum(_hex(colour)))
    ratio = (np.maximum(Y, Ys) + 0.05) / (np.minimum(Y, Ys) + 0.05)
    return {"p90": round(float(np.percentile(ratio, 90)), 2), "ge3": round(100 * float((ratio >= 3).mean()), 1),
            "px": int(m.sum())}


def scaled_mask(mask: np.ndarray, width: int) -> np.ndarray:
    if width == mask.shape[1]:
        return mask
    h = round(mask.shape[0] * width / mask.shape[1])
    return np.asarray(Image.fromarray(mask, mode="F").resize((width, h), Image.BOX))


def piece_height(img: Image.Image, board: list[float], square: str, colour: str) -> float:
    """Height of the piece on `square` as a share of the square, at native 1080p: the rows of the middle 60 % of
    the square's columns (clear of the corner coordinates) that hold a pixel at >= 1.5:1 against the square."""
    bx, by, bs = board
    sq = bs / 8
    f, r = "abcdefgh".index(square[0]), int(square[1])
    x0, y0 = bx + f * sq, by + (8 - r) * sq
    a = np.asarray(img.convert("RGB"), dtype=float)
    cell = a[int(round(y0)):int(round(y0 + sq)), int(round(x0 + 0.2 * sq)):int(round(x0 + 0.8 * sq))]
    Y = rel_lum(cell.reshape(-1, 3)).reshape(cell.shape[:2])
    Ys = float(rel_lum(_hex(colour)))
    hit = ((np.maximum(Y, Ys) + 0.05) / (np.minimum(Y, Ys) + 0.05) >= 1.5).any(axis=1)
    rows = np.flatnonzero(hit)
    return round(float((rows[-1] - rows[0] + 1) / sq), 3) if len(rows) else 0.0


# ------------------------------------------------------------------ rendering
def plan_for(ui: dict, version: str, theme: str) -> dict:
    return dict(ui, theme=theme, layout=B.LAYOUT) if version == "3" else B.with_ui_version(ui, version, theme)


def lineup_plan(ui: dict, fen: str = LINEUP_FEN) -> dict:
    meta = dict(ui["meta"], kicker="KIỂM TRA QUÂN CỜ", event="Mỗi quân trên ô sáng và ô tối",
                line2="Trắng: hàng 6 và 5 · Đen: hàng 4 và 3", line3="", waiting="Bàn kiểm tra (không phải ván đấu)")
    return dict(ui, start_fen=fen, events=[], captions=[], arrows=[], pv_blocks=[], cards=[], zones=[],
                prior=[], prior_evals=[], eval_start=None, start_info={}, meta=meta, duration=1.0)


def render(plan: dict, times: list[float], out: Path) -> list[dict]:
    out.parent.mkdir(parents=True, exist_ok=True)
    pj = out.with_suffix(".json")
    pj.write_text(json.dumps(plan, ensure_ascii=False))
    r = subprocess.run(["node", str(ROOT / "renderer" / "capture.mjs"), "still", "--page", "broadcast", "--episode", str(pj),
                        "--t", ",".join(str(t) for t in times), "--out", str(out), "--png", "1"],
                       capture_output=True, text=True, env=_node_env(), cwd=ROOT, check=True)
    stats = [json.loads(l) for l in r.stdout.splitlines() if l.startswith("{\"still\"")]
    pj.unlink()
    return stats


# ------------------------------------------------------------------ sheets
def label_strip(text: str, w: int, h: int = 44) -> Image.Image:
    im = Image.new("RGB", (w, h), (18, 22, 20))
    d = ImageDraw.Draw(im)
    size = 26
    font = ImageFont.truetype(FONT, size)
    while d.textlength(text, font=font) > w - 16 and size > 11:
        size -= 1
        font = ImageFont.truetype(FONT, size)
    d.text((8, (h - size) // 2 - 1), text, fill=(240, 232, 210), font=font)
    return im


def grid(cells: list[list[Image.Image]], col_labels: list[str], row_labels: list[str] | None, label_h: int = 44) -> Image.Image:
    cw, ch = cells[0][0].size
    rl = 0 if not row_labels else max(160, min(260, cw // 4))
    W, H = rl + cw * len(col_labels), label_h + (ch + label_h // 2) * len(cells)
    sheet = Image.new("RGB", (W, H), (10, 12, 11))
    for j, lab in enumerate(col_labels):
        sheet.paste(label_strip(lab, cw, label_h), (rl + j * cw, 0))
    for i, row in enumerate(cells):
        y = label_h + i * (ch + label_h // 2)
        if row_labels:
            d = ImageDraw.Draw(sheet)
            font = ImageFont.truetype(FONT, 18 if rl < 200 else 22)
            words, lines, cur = row_labels[i].split(), [], ""
            for wd in words:
                if d.textlength(cur + " " + wd, font=font) > rl - 14 and cur:
                    lines.append(cur); cur = wd
                else:
                    cur = (cur + " " + wd).strip()
            lines.append(cur)
            for k, ln in enumerate(lines):
                d.text((8, y + 8 + k * 26), ln, fill=(240, 232, 210), font=font)
        for j, im in enumerate(row):
            sheet.paste(im, (rl + j * cw, y))
    return sheet


def two_by_two(ims: list[Image.Image], labels: list[str]) -> Image.Image:
    w, h = ims[0].size
    sheet = Image.new("RGB", (2 * w, 2 * (h + 44)), (10, 12, 11))
    for i, (im, lab) in enumerate(zip(ims, labels)):
        x, y = (i % 2) * w, (i // 2) * (h + 44)
        sheet.paste(label_strip(lab, w), (x, y))
        sheet.paste(im, (x, y + 44))
    return sheet


def scaled(img: Image.Image, width: int) -> Image.Image:
    if width == img.width:
        return img
    return img.resize((width, round(img.height * width / img.width)), Image.LANCZOS)


def run(ep: str, out_dir: Path) -> dict:
    work = ROOT / "work" / "v31_readability"
    ui = json.loads((ROOT / "work" / "episodes" / ep / "v3" / "ui.json").read_text())
    frames, lineups, boards, masks = {}, {}, {}, {}
    for key, ver, theme, _ in VARIANTS:
        st = render(plan_for(ui, ver, theme), [t for _, t, _ in SCENES], work / f"{key}.png")
        boards[key] = st[0]["board"]
        frames[key] = [Image.open(work / f"{key}_{i:03d}.png").convert("RGB") for i in range(len(SCENES))]
        render(lineup_plan(plan_for(ui, ver, theme)), [0.5], work / f"{key}_lineup.png")
        lineups[key] = Image.open(work / f"{key}_lineup.png").convert("RGB")
        render(lineup_plan(plan_for(ui, ver, theme), EMPTY_FEN), [0.5], work / f"{key}_empty.png")
        masks[key] = footprint_mask(lineups[key], Image.open(work / f"{key}_empty.png").convert("RGB"))
    out_dir.mkdir(parents=True, exist_ok=True)
    cols = [lab for *_, lab in VARIANTS]
    rows = [lab for _, _, lab in SCENES]
    files = {}
    # 1080p: the centre column (board + strips) of the capture scene at native pixels; 720p: the check scene, full
    # frame. Both two-by-two: V3 and A on the first row, B and C on the second.
    crop = lambda im: im.crop((576, 0, 1440, 950))
    files["1080p_board"] = two_by_two([crop(frames[k][1]) for k, *_ in VARIANTS], cols)
    files["720p_full"] = two_by_two([scaled(frames[k][2], 1280) for k, *_ in VARIANTS], cols)
    files["480p_scenes"] = grid([[scaled(frames[k][i], 854) for k, *_ in VARIANTS] for i in range(len(SCENES))], cols, rows)
    files["390px_scenes"] = grid([[scaled(frames[k][i], 390) for k, *_ in VARIANTS] for i in range(len(SCENES))], cols, rows, 30)
    lc = lambda im: scaled(im, 854).crop((round(576 * 854 / 1920), 0, round(1440 * 854 / 1920), round(950 * 854 / 1920)))
    files["lineup_480p"] = grid([[lc(lineups[k]) for k, *_ in VARIANTS]], cols, None)
    lc390 = lambda im: scaled(im, 390).crop((117, 0, 293, 193))
    files["lineup_390px"] = grid([[lc390(lineups[k]) for k, *_ in VARIANTS]], [c.split(" · ")[0] for c in cols], None, 32)
    for name, im in files.items():
        im.save(out_dir / f"V31_{name}.png", optimize=True)
    # ---- numbers
    report = {"episode": ep, "scenes": [{"id": s, "t": t, "what": w} for s, t, w in SCENES], "lineup_fen": LINEUP_FEN,
              "method": {"pixels": "footprint_contrast: contrast of the pixels each piece covers against its square, after "
                                   "scaling the frame; p90 = strongest part (outline or rim), ge3 = share at >= 3:1",
                         "piece_height": "share of the square's height, outline included, on a light square",
                         "piece_area": "share of the square's area the piece covers, outline included, at 1080p"},
              "palette": {}, "pixels": {}, "piece_height": {}, "piece_area": {}}
    for key, ver, theme, lab in VARIANTS:
        if ver == "3":
            pal, pieces = V3_EMERALD, V3_PIECES
        else:
            pal, pieces = THEMES31["palettes"][theme], v31_pieces(theme)
        report["palette"][key] = {"label": lab, "light": pal["light"], "dark": pal["dark"], **palette_contrast(pal["light"], pal["dark"], pieces)}
        px = {}
        for size, w in SIZES.items():
            im, mk = scaled(lineups[key], w), scaled_mask(masks[key], w)
            sc = w / 1920
            cell = {}
            for (side, sqc), spec in LINEUP_SQUARES.items():
                assert all(is_light(q) == (sqc == "light") for q in spec), spec
                vals = [footprint_contrast(im, mk, boards[key], sc, q, pal[sqc]) for q in spec]
                cell[f"{side}_on_{sqc}"] = {"p90_min": min(v["p90"] for v in vals),
                                            "ge3_min": min(v["ge3"] for v in vals),
                                            "per_piece_p90": dict(zip("KQRBNP", [v["p90"] for v in vals])),
                                            "per_piece_ge3": dict(zip("KQRBNP", [v["ge3"] for v in vals]))}
            cell["square_px"] = round(boards[key][2] * sc / 8, 1)
            px[size] = cell
        report["pixels"][key] = px
        sq = boards[key][2] / 8
        report["piece_height"][key] = {
            side: dict(zip("KQRBNP", [piece_height(lineups[key], boards[key], q, pal["light"])
                                      for q in LINEUP_SQUARES[(side, "light")]]))
            for side in ("white", "black")}
        report["piece_area"][key] = {
            side: dict(zip("KQRBNP", [round(footprint_contrast(lineups[key], masks[key], boards[key], 1.0, q,
                                                               pal["light"])["px"] / sq ** 2, 3)
                                      for q in LINEUP_SQUARES[(side, "light")]]))
            for side in ("white", "black")}
    report["board_px"] = {k: boards[k][2] for k, *_ in VARIANTS}
    report["files"] = [f"V31_{n}.png" for n in files]
    ev = ROOT / "evidence" / "qa" / "V31_board_readability.json"
    ev.write_text(json.dumps(report, ensure_ascii=False, indent=1))
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", default="V3EP003")
    ap.add_argument("--out", default="docs/v3_1")
    a = ap.parse_args()
    rep = run(a.ep, ROOT / a.out)
    print(json.dumps({k: rep[k] for k in ("palette", "board_px", "files")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
