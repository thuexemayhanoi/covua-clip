"""Review sample of the "3D in the middle" layout: steel pieces on the walnut board, the green 2D board small on the left,
sounds from the 3D board only (audio/steel.py). No narration, no CVW1 mark: a draft for the channel owner, not a release.

    python -m cinematic_engine.steel_sample --out <draft.mp4> [--plan-only]
The game is Morphy's Opera game (1858) with the evaluations already stored in evidence/analysis/HIST_OPERA.json.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import chess
import soundfile as sf

from audio import mixer, steel
from audio import synth as S
from cinematic_engine import broadcast as B
from cinematic_engine.v3_render import composite, render_layer

ROOT = Path(__file__).resolve().parents[1]
QUIET, CAPTURE, CASTLE, GAP, GAP_CAPTURE = 1.05, 2.5, 1.5, 0.15, 0.3
INTRO, END = 1.2, 4.0
MUSIC = 0.09                                    # a faint bed: the piece sounds are what the owner judges here


def episode(an: dict) -> dict:
    b, pieces, at = chess.Board(an["start_fen"]), [], {}
    for sq, p in sorted(b.piece_map().items()):
        s = chess.square_name(sq)
        c = "w" if p.color else "b"
        at[s] = f"{c}{p.symbol().upper()}{s}"
        pieces.append({"id": at[s], "type": p.symbol().lower(), "color": c, "square": s})
    types, plies, t = {p["id"]: p["type"] for p in pieces}, [], INTRO
    for i, uci in enumerate(an["moves"]):
        m = chess.Move.from_uci(uci)
        a, z = uci[:2], uci[2:4]
        castle, cap = b.is_castling(m), b.is_capture(m)
        if b.is_en_passant(m) or m.promotion:
            raise ValueError("the sample game has no en passant or promotion")
        p = {"ply": i + 1, "san": b.san(m), "uci": uci, "color": "w" if b.turn else "b", "piece": types[at[a]], "fen_before": b.fen(),
             "kind": "castle" if castle else "move", "moves": [{"id": at[a], "from": a, "to": z}], "capture": None}
        if cap:
            p["capture"] = {"id": at[z], "type": types[at[z]], "square": z}
        at[z] = at.pop(a)
        if castle:
            r0, r1 = ("h", "f") if z[0] == "g" else ("a", "d")
            p["moves"].append({"id": at[r0 + z[1]], "from": r0 + z[1], "to": r1 + z[1]})
            at[r1 + z[1]] = at.pop(r0 + z[1])
        b.push(m)
        D = CAPTURE if cap else CASTLE if castle else QUIET
        king = chess.square_name(b.king(b.turn))
        p.update(t0=round(t, 3), t1=round(t + D, 3), fen_after=b.fen(), check=b.is_check(), mate=b.is_checkmate(),
                 kingSq=king, kingId=at[king], decisive=b.is_checkmate())
        t += D + (GAP_CAPTURE if cap else GAP)
        plies.append(p)
    return {"width": 1920, "height": 1080, "fps": 30, "duration": round(t + END, 2), "start_fen": an["start_fen"],
            "pieces": pieces, "plies": plies, "hud": {"captions": [], "titles": []}}


def plans(an: dict) -> tuple[dict, dict]:
    ep = episode(an)
    events = B.move_events(ep, an, "HIST_OPERA")
    meta = {"kicker": "VÁN ĐẤU LỊCH SỬ", "event": "Nhà hát Opera Paris", "line2": "Paris · 1858", "engine_label": "STOCKFISH",
            "white": {"name": "Paul Morphy"}, "black": {"name": "Karl & Isouard"}, "waiting": "Trắng đi trước"}
    ui = dict(B.ui_plan(ep, events, an, meta, "v31_jade"), ui_version="3.1", layout=B.LAYOUT32)
    _, _, w, h = B.LAYOUT32["hole"]
    battle = dict(ep, width=w, height=h, noHud=True, shots=[], overlays=[], boardView={"set": "steel", "elev": 50, "fov": 2.5, "day": 0.93},
                  hud={"plates": False, "brand": False})
    return battle, ui


def soundtrack(ep: dict, wav: Path) -> dict:
    x = steel.sfx(ep)
    bed = S.music_bed(ep["duration"] + 1, [(0, 0.35), (ep["duration"], 0.35)], seed=42)
    raw = wav.with_suffix(".raw.wav")
    x[:min(len(x), len(bed))] += MUSIC * (bed.mean(axis=1) if bed.ndim > 1 else bed)[:len(x)]
    sf.write(raw, x[:int(ep["duration"] * S.SR)] * 0.5, S.SR, subtype="FLOAT")
    return mixer.master_for_aac(raw, wav)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--work", type=Path, default=ROOT / "work" / "steel_sample")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--plan-only", action="store_true")
    a = ap.parse_args()
    an = json.loads((ROOT / "evidence/analysis/HIST_OPERA.json").read_text())
    battle, ui = plans(an)
    a.work.mkdir(parents=True, exist_ok=True)
    for name, plan in (("battle", battle), ("ui", ui)):
        (a.work / f"{name}.json").write_text(json.dumps(plan, ensure_ascii=False))
    info = {"duration": battle["duration"], "audio": soundtrack(battle, a.work / "mix.wav")}
    if not a.plan_only:
        info["battle"] = render_layer(a.work / "battle.json", "arena", a.work / "battle", a.workers, 120, 14)
        info["ui"] = render_layer(a.work / "ui.json", "broadcast", a.work / "ui", a.workers, 240, 14)
        info["out"] = composite(Path(info["ui"]["video"]), Path(info["battle"]["video"]), ui["layout"]["hole"], a.work / "mix.wav",
                                None, a.out, battle["duration"], draft=True)
    print(json.dumps(info, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
