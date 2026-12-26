"""Review sample of the "3D in the middle" layout: steel pieces on the walnut board, the green 2D board small on the left,
sounds from the 3D board only (audio/steel.py). No CVW1 mark: a draft for the channel owner, not a release.

    python -m cinematic_engine.steel_sample --out <draft.mp4> [--plan-only]
    python -m cinematic_engine.steel_sample --short <dir of voiced lines> --out <draft.mp4>     15 s, narrated (NARRATION)
    python -m cinematic_engine.steel_sample --short <dir> --intro --out <draft.mp4>             20 s: the opening, then 10 s of play
The game is Morphy's Opera game (1858) with the evaluations already stored in evidence/analysis/HIST_OPERA.json.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import chess
import numpy as np
import soundfile as sf

from audio import mixer, steel
from audio import synth as S
from cinematic_engine import broadcast as B
from cinematic_engine import intro as I
from cinematic_engine.v3_render import composite, layer_slices, render_layer

ROOT = Path(__file__).resolve().parents[1]
QUIET, CAPTURE, CASTLE, GAP, GAP_CAPTURE = 1.05, 2.5, 1.5, 0.15, 0.3
INTRO, END = 1.2, 4.0
# 15 s cut: 10.Nxb5 to 13.Rxd7 (neigh, elephant trumpet, ram). Lines voiced with tts/vieneu_tts.py ("Thiện Minh"), placed
# between the animal cries and the blows; (id, seconds into the cut, subtitle)
SHORT = (872 / 30, 1328 / 30)
NARRATION = [("L1", 1.75, "Mã trắng thí thân, xé toang cánh Hậu!"), ("L2", 4.5, "Đen tham Mã, Vua vẫn kẹt giữa bàn!"), ("L3", 7.35, "Tượng chiếu! Đen phải đưa Mã ra đỡ."),
             ("L4", 9.6, "Morphy nhập thành, Xe nhắm Mã bị ghim."), ("L5", 12.12, "Rồi thí luôn Xe, phá lá chắn của Vua!")]
# 20 s cut: the 10 s opening, then 11.Bxb5+ to 13.Rxd7
PLAY = (1028 / 30, 1328 / 30)
NARRATION_PLAY = [("L0", 0.12, "Morphy tấn công!"), ("L3", 2.15, NARRATION[2][2]), ("L4", 4.4, NARRATION[3][2]), ("L5", 6.92, NARRATION[4][2])]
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
    ui = B.with_ui_version(B.ui_plan(ep, events, an, meta, "v31_jade"), "3.2", "v31_jade")
    _, _, w, h = B.LAYOUT32["hole"]
    battle = dict(ep, width=w, height=h, noHud=True, shots=[], overlays=[], boardView=dict(B.STEEL_VIEW),
                  hud={"plates": False, "brand": False})
    return battle, ui


def soundtrack(ep: dict, wav: Path) -> dict:
    x = steel.sfx(ep)
    bed = S.music_bed(ep["duration"] + 1, [(0, 0.35), (ep["duration"], 0.35)], seed=42)
    raw = wav.with_suffix(".raw.wav")
    x[:min(len(x), len(bed))] += MUSIC * (bed.mean(axis=1) if bed.ndim > 1 else bed)[:len(x)]
    sf.write(raw, x[:int(ep["duration"] * S.SR)] * 0.5, S.SR, subtype="FLOAT")
    return mixer.master_for_aac(raw, wav)


def short_soundtrack(ep: dict, voices: Path, wav: Path, cut: tuple = SHORT, lines: list = NARRATION, intro: np.ndarray | None = None) -> dict:
    a, b = (int(t * S.SR) for t in cut)
    x, bed = steel.sfx(ep)[a:b] * 0.5, S.music_bed(ep["duration"] + 1, [(0, 0.4), (ep["duration"], 0.4)], seed=42)
    bed = (bed.mean(axis=1) if bed.ndim > 1 else bed)[a:b] * 0.12
    voice = mixer.narration_stem({"duration": cut[1] - cut[0]}, [{"wav": voices / f"{i}.wav", "t": t} for i, t, _ in lines])[:b - a]
    mix = voice * 0.9 + mixer.duck(x, voice, depth_db=7.0) + mixer.duck(bed, voice, depth_db=11.0)
    fade = min(len(mix), int(0.35 * S.SR))
    mix[-fade:] *= np.linspace(1, 0, fade)
    if intro is not None:                       # the opening's last chord rings on over the first second of play
        n, head = I.SECONDS * S.SR, np.zeros(I.SECONDS * S.SR + len(mix))
        head[:len(intro)] += intro * 1.25 * np.sqrt((mix ** 2).mean() / (intro[:n] ** 2).mean())
        head[n:n + len(intro) - n] *= 0.5
        head[n:] += mix
        mix = head
    raw = wav.with_suffix(".raw.wav")
    sf.write(raw, mix, S.SR, subtype="FLOAT")
    return mixer.master_for_aac(raw, wav)


def join(opening: Path, play: Path, wav: Path, out: Path) -> None:
    if out.exists():
        raise FileExistsError(f"{out} exists: a draft is never overwritten, pass a new --out")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(opening), "-i", str(play), "-i", str(wav), "-filter_complex",
                    "[0:v]setsar=1,format=yuv420p[a];[1:v]setsar=1,format=yuv420p,fade=t=in:st=0:d=0.2[b];[a][b]concat=n=2:v=1[v]", "-map", "[v]", "-map", "2:a",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "30", "-color_primaries", "bt709",
                    "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", str(out)], check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--work", type=Path, default=ROOT / "work" / "steel_sample")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--short", type=Path, help="folder with L1.wav ... L5.wav (L0.wav too with --intro)")
    ap.add_argument("--intro", action="store_true", help="put the 10 s opening in front of the last 10 s of play")
    ap.add_argument("--music", type=Path, help="with --intro: the owner's 10 s track")
    ap.add_argument("--plan-only", action="store_true")
    a = ap.parse_args()
    an = json.loads((ROOT / "evidence/analysis/HIST_OPERA.json").read_text())
    battle, ui = plans(an)
    a.work.mkdir(parents=True, exist_ok=True)
    cut, lines = (PLAY, NARRATION_PLAY) if a.intro else (SHORT, NARRATION)
    if a.short:
        secs = {i: sf.info(a.short / f"{i}.wav").duration for i, _, _ in lines}
        blows = [e["impact_time"] - cut[0] for e in ui["events"] if e.get("captured_piece_id")]
        nxt = [n[1] for n in lines[1:]] + [cut[1]]        # a subtitle stays until the next line or the next capture
        ui["captions"] = [{"t0": round(cut[0] + t - 0.05, 3), "t1": round(cut[0] + min([t + secs[i] + 1.2, e - 0.06] + [b for b in blows if b > t + secs[i]]), 3), "text": x} for (i, t, x), e in zip(lines, nxt)]
    for name, plan in (("battle", battle), ("ui", ui)):
        (a.work / f"{name}.json").write_text(json.dumps(plan, ensure_ascii=False))
    if a.short:
        audio = short_soundtrack(battle, a.short, a.work / "short.wav", cut, lines, I.soundtrack(a.music) if a.intro else None)
        if not a.plan_only:
            video = {n: layer_slices(a.work / f"{n}.json", page, a.work / f"short_{n}", round(cut[0] * 30), round(cut[1] * 30), a.workers) for n, page in (("ui", "broadcast"), ("battle", "arena"))}
            hole, wav, sec = ui["layout"]["hole"], a.work / "short.wav", cut[1] - cut[0]
            if a.intro:
                opening, play = I.picture(a.work / "intro", a.workers), a.work / "play.mp4"
                play.unlink(missing_ok=True)
                composite(video["ui"], video["battle"], hole, None, None, play, sec, draft=True)
                join(opening, play, wav, a.out)
            else:
                print(composite(video["ui"], video["battle"], hole, wav, None, a.out, sec, draft=True))
        print(json.dumps(audio))
        return
    info = {"duration": battle["duration"], "audio": soundtrack(battle, a.work / "mix.wav")}
    if not a.plan_only:
        info["battle"] = render_layer(a.work / "battle.json", "arena", a.work / "battle", a.workers, 120, 14)
        info["ui"] = render_layer(a.work / "ui.json", "broadcast", a.work / "ui", a.workers, 240, 14)
        info["out"] = composite(Path(info["ui"]["video"]), Path(info["battle"]["video"]), ui["layout"]["hole"], a.work / "mix.wav",
                                None, a.out, battle["duration"], draft=True)
    print(json.dumps(info, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
