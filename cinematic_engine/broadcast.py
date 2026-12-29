"""V3 broadcast: one master timeline drives the 2D board, the 3D battle panel, the info panel and the captions.

Input: an episode planned by cinematic_engine.produce (timing, narration, captions) + the engine analysis.
Output (work/episodes/<EP>/v3/):
  timeline.json  MoveEvents (single source of truth: every layer reads its times from here)
  ui.json        plan for web/broadcast (2D board, match info, subtitles)
  battle.json    plan for web/arena in portrait battle-camera mode (the left panel only)

Impact times mirror web/arena/js/choreo.js (capture window and clip impact fractions); `capture.mjs probe`
reads the times the 3D choreographer actually uses, and QA fails the video if any differs by more than a frame.
"""
from __future__ import annotations

import copy
import json
import math
import os
from pathlib import Path

import chess

from cinematic_engine import episode as E
from commentary import writer

ROOT = Path(__file__).resolve().parents[1]

# mirrors web/arena/js/clips.js (attack clip impact) and choreo.js (ATTACK_WIN)
ATTACK_IMPACT = {"p": 0.5, "r": 0.52, "b": 0.5, "q": 0.5, "k": 0.52, "n": 0.55}
ATTACK_WIN = (0.35, 0.66)
PIECE_HEIGHT = {"p": 0.86, "n": 1.18, "b": 1.12, "r": 1.08, "q": 1.22, "k": 1.32}   # characters.js
NAME_VI = {"k": "Vua", "q": "Hậu", "r": "Xe", "b": "Tượng", "n": "Mã", "p": "Tốt"}

LAYOUT = {   # 1920x1080: left 30 %, centre 45 %, right 25 %, subtitle bar 12 % of the height
    "left_w": 576, "center_w": 864, "right_w": 480, "sub_h": 130, "board_px": 784,
    "hole": [24, 24, 528, 902],   # 3D panel inside the left frame (even sizes for yuv420)
}
# V3.1 (mobile readability): same three columns and 3D panel; the board grows from 784 to 840 px (area +14.8 %),
# coordinates move inside the squares and the frame around the board shrinks to a 4 px edge
LAYOUT31 = dict(LAYOUT, board_px=840)
# Layout "3D in the middle" (channel owner, 25/12/2026): the steel 3D board takes the place of the green board, straight,
# White at the bottom; the green 2D board follows every move, small, on the left.
# In the left column only that board, centred, with the two players above and below it (names); the graph sits under the
# engine figures on the right. The steel board has a thin frame (boardView.vien 0.28), so all three parts are larger.
LAYOUT32 = {"left_w": 574, "center_w": 868, "right_w": 478, "sub_h": 130, "board_px": 524, "board_xy": [44, 213],
            "hole": [582, 14, 852, 922], "graph": [1472, 766, 418, 170], "names": True}
STEEL_VIEW = {"set": "steel", "elev": 60, "fov": 2.5, "day": 0.965, "vien": 0.28}   # boardView of the 3D panel in V3.2
UI_VERSIONS = {"3": LAYOUT, "3.1": LAYOUT31, "3.2": LAYOUT32}   # 3.2: Season 03 on; Seasons 01-02 stay on 3.1
V31_THEMES = ("v31_jade", "v31_sage", "v31_walnut")



def shown_pin(m: dict) -> bool:
    """Nhãn "Đòn ghim" chỉ hiện khi nước đi TẠO đòn ghim có nghĩa: không phải tự để quân mình bị ghim, không phải Tốt đứng
    trước Hậu/Xe (QA WCL058: 7. Qxd4 "ghim" Tốt d7, 14. Nf3 tự để Mã c3 bị ghim)."""
    e = m.get("evidence") or {}
    return m["type"] != "pin" or not (e.get("self") or (e.get("relative") and e.get("pinned_piece") == "Tốt"))


def with_ui_version(ui: dict, version: str, theme: str) -> dict:
    """The same UI plan drawn by another UI version (V3 stays available for rollback). Only the layout, the
    version and the theme differ: events, captions and arrows carry no pixel geometry."""
    if version in ("3.1", "3.2") and theme not in V31_THEMES:
        raise ValueError(f"V{version} needs one of {V31_THEMES}, got {theme}")
    return dict(ui, ui_version=version, theme=theme, layout=UI_VERSIONS[version])


def impact_time(p: dict) -> float:
    t0, t1 = p["t0"], p["t1"]
    D = t1 - t0
    if p.get("capture"):
        cw = 0.72 if p.get("promotion") else 1.0
        a1 = t0 + D * cw
        return round(t0 + (a1 - t0) * (ATTACK_WIN[0] + (ATTACK_WIN[1] - ATTACK_WIN[0]) * ATTACK_IMPACT[p["piece"]]), 3)
    if p.get("promotion"):
        return round(t0 + D * 0.6, 3)
    return round(t1, 3)


def anim_2d(p: dict) -> float:
    """Length of the 2D move animation (0.3-0.7 s), ending exactly at the impact/landing time."""
    if p.get("capture"):
        return 0.55
    if p["kind"] == "castle":
        return 0.6
    m = p["moves"][0]
    return round(min(0.7, max(0.3, 0.25 + 0.06 * E.sq_dist(m["from"], m["to"]))), 3)


def vi_move(p: dict) -> str:
    m = p["moves"][0]
    pc = NAME_VI[p["piece"]]
    if p["kind"] == "castle":
        s = "Nhập thành cánh Hậu" if p["san"].startswith("O-O-O") else "Nhập thành cánh Vua"
    elif p.get("capture"):
        ep = " (bắt tốt qua đường)" if p["capture"]["square"] != m["to"] else ""
        s = f"{pc} {m['from']} ăn {NAME_VI[p['capture']['type']]} {p['capture']['square']}{ep}"
    else:
        up = (int(m["to"][1]) - int(m["from"][1])) * (1 if p["color"] in ("w", "white") else -1)
        s = f"{pc} {m['from']} {'lên' if up > 0 else 'về' if up < 0 else 'sang'} {m['to']}"
    if p.get("promotion"):
        pr = p["promotion"]
        s += f", phong cấp thành {NAME_VI[pr['type'] if isinstance(pr, dict) else pr]}"
    if p.get("mate"):
        s += " — chiếu hết!"
    elif p.get("check"):
        s += ", chiếu Vua"
    return s


def _eval(pa: dict | None) -> dict | None:
    if not pa:
        return None
    return E.eval_after(pa.get("white_cp_after"), pa.get("white_mate_after"), pa["side"] == "white")


def move_events(ep: dict, an: dict, game_id: str, commentary_by_ply: dict | None = None) -> list[dict]:
    an_by = {p["ply"]: p for p in an["plies"]}
    live = [p for p in ep["plies"] if p["t0"] >= 0]
    out = []
    prev_eval = None
    first = live[0]["ply"] if live else 1
    if first - 1 in an_by:
        prev_eval = _eval(an_by[first - 1])
    for i, p in enumerate(live):
        m = p["moves"][0]
        pa = an_by.get(p["ply"])
        nxt = an_by.get(p["ply"] + 1)
        imp = impact_time(p)
        board = chess.Board(p["fen_after"])
        check_sq = chess.square_name(board.king(board.turn)) if board.is_check() else None
        checkers = [chess.square_name(x) for x in board.checkers()] if board.is_check() else []
        anims = []
        for mv in p["moves"]:
            ch = next(x for x in ep["pieces"] if x["id"] == mv["id"])
            anims.append({"from": mv["from"], "to": mv["to"], "piece": ch["type"], "color": ch["color"]})
        ev_after = _eval(pa)
        motifs = list(dict.fromkeys(writer.MOTIF_VI.get(x["type"], x["type"]).split(" (")[0] for x in (pa or {}).get("motifs", [])
                                    if x["type"] not in ("castling", "checkmate") and shown_pin(x)))   # two pins showed "đòn ghim, đòn ghim" (WCL041)
        end = live[i + 1]["t0"] if i + 1 < len(live) else ep["duration"]
        out.append({
            "game_id": game_id, "move_id": f"{game_id}:{p['ply']}", "ply": p["ply"], "san": p["san"], "uci": p["uci"],
            "color": p["color"], "fen_before": p["fen_before"], "fen_after": p["fen_after"],
            "from_square": m["from"], "to_square": m["to"],
            "captured_square": p["capture"]["square"] if p.get("capture") else None,
            "piece_id": m["id"], "captured_piece_id": p["capture"]["id"] if p.get("capture") else None,
            "piece": p["piece"], "move_type": ("castle" if p["kind"] == "castle" else "promotion" if p.get("promotion")
                                               else "en_passant" if p.get("capture") and p["capture"]["square"] != m["to"]
                                               else "capture" if p.get("capture") else "move"),
            "check": bool(p.get("check")), "mate": bool(p.get("mate")), "check_square": check_sq, "checkers": checkers,
            "evaluation_before": prev_eval, "evaluation_after": ev_after,
            "eval_before": prev_eval, "eval_after": ev_after,
            "depth_after": (pa or {}).get("depth"), "best_san": (pa or {}).get("best_san"),
            "win_white": (None if not pa or pa.get("wp_played") is None else
                          round(pa["wp_played"] if pa["side"] == "white" else 100 - pa["wp_played"])),
            "label": (pa or {}).get("label"), "motifs_vi": motifs,
            # an "only move" label shows its evidence: how many win-% points the engine's second line loses
            "second_gap": (round(pa["second_gap"]) if pa and pa.get("second_gap") is not None else None),
            "commentary": (commentary_by_ply or {}).get(p["ply"], []),
            "animation_id": ("attack_" + p["piece"] if p.get("capture") else "castle" if p["kind"] == "castle"
                             else "leap" if p["piece"] == "n" else "walk"),
            "start_time": p["t0"], "impact_time": imp, "end_time": round(end, 3),
            # 2D sync: a quiet move starts on the 2D board when the 3D warrior starts walking (0.3-0.7 s glide);
            # a capture lands on the 2D board exactly at the 3D impact (the victim vanishes in both at once) and its
            # squares are marked from the moment the 3D attacker sets off (highlight_t0)
            # a mating move lands on the 2D board when the 3D warrior arrives, so "chiếu hết" appears in both at
            # once (QA V3 lần 7: the board showed mate 2.3 s before the 3D rook reached d8)
            "anim_t0": round(imp - anim_2d(p), 3) if (p.get("capture") or p.get("mate")) else round(p["t0"], 3),
            "anim_t1": round(imp, 3) if (p.get("capture") or p.get("mate")) else round(min(imp, p["t0"] + anim_2d(p)), 3),
            "highlight_t0": round(p["t0"], 3), "anims": anims, "vi": vi_move(p),
        })
        prev_eval = ev_after
    return out



# ---- occlusion-aware angle choice (mirrors camera.js `around`; deterministic, computed from the board state)
# strike distance, mirrors choreo.js REACH + BODY (attacker reach plus the victim's body radius)
_REACH = {"p": 0.92, "n": 1.45, "b": 1.3, "r": 0.96, "q": 1.1, "k": 0.96}
_BODY = {"p": 0.0, "n": 0.2, "b": 0.03, "r": 0.06, "q": 0.03, "k": 0.05}


def _xz(sq: str) -> tuple[float, float]:
    return ("abcdefgh".index(sq[0]) - 3.5, 3.5 - (int(sq[1]) - 1))


def _around(c, fw, a, r):
    px, pz = -fw[1], fw[0]
    return (c[0] + (fw[0] * math.cos(a) + px * math.sin(a)) * r, c[1] + (fw[1] * math.cos(a) + pz * math.sin(a)) * r)


def _unit(dx, dz, fallback):
    n = math.hypot(dx, dz)
    return (dx / n, dz / n) if n > 1e-6 else fallback


def _blockers(cam, tgt, others) -> float:
    """Penalty for other pieces inside the portrait frame and nearer than the subject (they would cover it or crowd
    the foreground). Horizontal half-angle of the 528x902 panel at fov 44-46 is about 14 degrees."""
    tx, tz = tgt[0] - cam[0], tgt[1] - cam[1]
    dt = math.hypot(tx, tz) or 1e-9
    half = math.radians(14.5)
    pen = 0.0
    for ox, oz in others:
        dx, dz = ox - cam[0], oz - cam[1]
        d = math.hypot(dx, dz)
        if d < 0.45:
            pen += 4.0                                   # camera inside a warrior
            continue
        if d > dt + 0.95:
            continue                                     # well behind the subjects: background, fine
        ang = math.acos(max(-1.0, min(1.0, (dx * tx + dz * tz) / (d * dt))))
        lim = half + math.atan(0.34 / d)
        if ang < lim:                                    # in front covers the subject; just behind merges with it
            pen += (1.0 + max(0.0, dt - d)) * (1.0 - ang / lim) * (1.0 if d < dt else 0.6)
    if abs(cam[0]) > 9 or abs(cam[1]) > 9:
        pen += 5
    return pen


def _pick_angle(center_pts, fw, r, cands, others, pref):
    best = None
    for a in cands:
        pen = sum(_blockers(_around(c, fw, a, r), c, others) for c in center_pts)
        key = (round(pen, 3), abs(abs(a) - abs(pref)), 0 if (a >= 0) == (pref >= 0) else 1)
        if best is None or key < best[0]:
            best = (key, a)
    return best[1]


# ------------------------------------------------------------------ 3D battle panel director
def battle_shots(ep: dict, events: list[dict]) -> list[dict]:
    """Portrait cinematic camera for the left panel. The 2D board carries the chess information, so this camera
    stays on the warriors: track the mover, over-the-shoulder / reverse angle on captures, low hero after impact,
    king close-up on check and mate, slow arcs on quiet holds (cut every <= 4 s)."""
    shots = []
    pieces = {p["id"]: p for p in ep["pieces"]}
    intro = ep["plies"][0]["t0"] if False else (events[0]["start_time"] if events else ep["duration"])
    shots.append({"t0": 0, "t1": min(2.4, intro), "shot": "establishing", "params": {"side": "w"}})
    if intro > 2.4:
        k = [x for x in ep["pieces"] if x["type"] == "k" and x["color"] == "w"][0]
        # the intro names both sides: White's king (Morphy) then Black's king (the two nobles), not one long hold
        kb = [x for x in ep["pieces"] if x["type"] == "k" and x["color"] == "b"][0]
        midi = 2.4 + (intro - 0.2 - 2.4) / 2
        if ep.get("pacing") and midi - 2.4 > 8.0:
            # V3.1: a 30 s+ intro walks each side's army (king, queen, knight, bishop, rook) at <= 4 s an arc instead
            # of five arcs on one king (QA V31EP001)
            for side, ta, tb, sg in (("w", 2.4, midi, 1), ("b", midi, intro - 0.2, -1)):
                army = sorted((x for x in ep["pieces"] if x["color"] == side and x["type"] != "p" and x["square"]),
                              key=lambda x: ("kqnbr".index(x["type"]), x["square"]))
                n_seg = max(1, math.ceil((tb - ta) / 4.0))
                for j in range(n_seg):
                    x = army[j % len(army)]
                    shots.append({"t0": ta + (tb - ta) * j / n_seg, "t1": ta + (tb - ta) * (j + 1) / n_seg, "shot": "bt_idle",
                                  "params": {"piece": x["id"], "focus": x["square"], "h": PIECE_HEIGHT[x["type"]],
                                             "a0": (0.6 if j % 2 == 0 else -0.6) * sg, "side": side}})
        else:
            shots.append({"t0": 2.4, "t1": midi, "shot": "bt_idle", "params": {"piece": k["id"], "focus": k["square"], "h": PIECE_HEIGHT["k"], "a0": 0.6, "side": "w"}})
            shots.append({"t0": midi, "t1": intro - 0.2, "shot": "bt_idle", "params": {"piece": kb["id"], "focus": kb["square"], "h": PIECE_HEIGHT["k"], "a0": -0.5, "side": "b"}})
    alt = 0
    for i, e in enumerate(events):
        t0, imp, end = e["start_time"], e["impact_time"], e["end_time"]
        if i + 1 < len(events):
            # the next move's lead-in starts here: holds never run into it (a think move has none)
            end = events[i + 1]["start_time"] - (0.0 if events[i + 1].get("think_t0") is not None else 0.25)
        ply = next(p for p in ep["plies"] if p["ply"] == e["ply"])
        t1 = ply["t1"]
        h = PIECE_HEIGHT[e["piece"]]
        fr, to = e["from_square"], e["to_square"]
        sgn = 1 if e["color"] == "w" else -1
        before, after = _squares_after(ep, e["ply"] - 1), _squares_after(ep, e["ply"])
        mover, victim = e["piece_id"], e["captured_piece_id"]
        others_b = [_xz(q) for pid, q in before.items() if pid not in (mover, victim)]
        others_a = [_xz(q) for pid, q in after.items() if pid != mover]
        A, B = _xz(fr), _xz(to)
        fw = _unit(B[0] - A[0], B[1] - A[1], (0.0, -sgn))
        front = (0.0, -float(sgn))
        base = {"piece": mover, "from": fr, "to": to, "h": h, "side": e["color"]}
        # a think move (V3.1 pacing) gets no lead-in: the camera stays off the warrior about to move until it moves
        pre = t0 if e.get("think_t0") is not None else max(0.0, t0 - 0.25)
        pref = 0.62 if (alt if victim else i) % 2 == 0 else -0.62
        if victim:
            V = _xz(e["captured_square"])
            path = [A, (A[0] + (V[0] - A[0]) * 0.4, A[1] + (V[1] - A[1]) * 0.4)]
        else:
            path = [A, ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2), B]
        # sideways / backward moves: the warrior faces its path while walking and its side's front once it stops, so
        # the lens is set from the path on the side the final facing points to, at an angle that sees both from the
        # front quarter (same rule as camera.js bt_track)
        fw_t = fw
        dp = fw[0] * front[0] + fw[1] * front[1]

        def _face_side(a: float) -> bool:
            off = lambda b: (fw_t[0] * math.cos(b) - fw_t[1] * math.sin(b), fw_t[1] * math.cos(b) + fw_t[0] * math.sin(b))
            o1, o2 = off(a), off(-a)
            return o1[0] * front[0] + o1[1] * front[1] >= o2[0] * front[0] + o2[1] * front[1] - 1e-9
        mags = [0.62, 0.35, 0.9] if dp >= 0.5 else ([1.35, 1.2, 1.5] if dp < -0.5 else [0.75, 0.85, 0.95])
        cands = [c for m in mags for c in (m, -m) if _face_side(c)]
        pref_t = pref if _face_side(pref) else -pref
        a_trk = _pick_angle(path, fw_t, 1.45 + 0.7 * h, cands, others_b, pref_t)
        if victim:
            vic = pieces[victim]["type"]
            hd = max(h, PIECE_HEIGHT[vic])
            fwv = _unit(V[0] - A[0], V[1] - A[1], fw)
            reach = _REACH[e["piece"]] + _BODY[vic]
            dv = math.hypot(V[0] - A[0], V[1] - A[1])
            Apos = (V[0] - fwv[0] * reach, V[1] - fwv[1] * reach) if dv > reach else A
            M = (Apos[0] + (V[0] - Apos[0]) * 0.42, Apos[1] + (V[1] - Apos[1]) * 0.42)
            # portrait two-shot: keep the line of action near the lens axis (0 = over the victim's shoulder onto the
            # attacker's face, pi = over the attacker's shoulder); a side-on angle pushes both warriors to the edges
            # pass 6: 0.8 rad separates attacker and victim on screen (0.55 stacked them behind each other)
            # pass 6: over the attacker's shoulder (pi - 0.75): the victim faces the lens, takes the blow and is
            # thrown back away from it; from the victim's side it filled the foreground and was cut by the frame
            # pass 7: only over-the-attacker's-shoulder angles; the angle from the victim's side put the victim in the
            # foreground, cut by the narrow frame (QA: "nạn nhân bị cắt ở mép trái"). Pieces left in the way are
            # hidden for those frames by the renderer (ghostOccluders), so the blocker score only breaks ties.
            # pass 7b: a high lens almost on the line of action, behind the attacker (camera.js bt_duel)
            # behind and above the attacker, a little to one side: the victim takes the blow facing the lens
            # a knight's horse would fill the foreground from behind: its charge is filmed from the victim's side instead
            # pass 7c: the bishop too (its staff and beam come at the lens, its face is on screen; from behind, its
            # robe filled a third of the frame). Others: three-quarter rear (2.2 rad), so the attacker's profile and
            # the victim's front are both on screen; 2.65-2.95 showed the attacker's back only (QA: "quay lưng")
            if e["piece"] in ("n", "b"):
                # pass 8: wider offset and the frame centred nearer the victim, so the victim is beside the attacker,
                # not cut at the frame edge (QA lần 8)
                a_duel = _pick_angle([M], fwv, 2.1 + 0.42 * hd, [0.62, -0.62, 0.75, -0.75, 0.5, -0.5], others_b, 0.62 if alt % 2 == 0 else -0.62)
            else:
                a_duel = _pick_angle([M], fwv, 1.75 + 0.42 * hd, [2.2, -2.2, 2.05, -2.05, 2.35, -2.35, 2.5, -2.5], others_b, 2.2 if alt % 2 == 0 else -2.2)
            mid = t0 + (imp - t0) * 0.45
            shots.append({"t0": pre, "t1": mid, "shot": "bt_track", "params": dict(base, a0=a_trk)})
            # the duel holds 1.1 s past the impact so the victim's reaction (knock-back, dissolve) is on screen
            shots.append({"t0": mid, "t1": imp + 1.1, "shot": "bt_duel",
                          "params": dict(base, victim=victim, vsq=e["captured_square"], hv=PIECE_HEIGHT[vic], a0=a_duel, shake=1)})
            alt += 1
            hero_end = min(end, max(t1, imp + 1.1) + 1.6)
            if e["check"] or e["mate"]:
                # a checking capture: the king's close-up carries the move; the hero shot only gets what is left
                kneed = 3.2 if e["mate"] else 1.3
                hero_end = max(imp + 1.1, min(hero_end, end - kneed))
                if hero_end - (imp + 1.1) < 0.9:
                    hero_end = imp + 1.1
            ph = 0.5 if alt % 2 else -0.5
            a_hero = _pick_angle([Apos, B], front, 1.35 + 0.6 * h, [ph, -ph, 0.2, -0.2, 0.85, -0.85, 1.15, -1.15], others_a, ph)
            if hero_end > imp + 1.1 + 0.05:
                shots.append({"t0": imp + 1.1, "t1": hero_end, "shot": "bt_hero", "params": dict(base, focus=to, a0=a_hero)})
            tcur = hero_end
        else:
            hold = 0.0 if e["mate"] else 0.25    # cut to the mated king on the arrival frame (2D shows mate on it too)
            shots.append({"t0": pre, "t1": max(pre + 0.3, min(t1 + hold, end)), "shot": "bt_track", "params": dict(base, a0=a_trk)})
            tcur = min(t1 + hold, end)
        if e["check"] or e["mate"]:
            ks = e["check_square"]
            kid = next((pid for pid, sq in after.items() if sq == ks), None)
            dur = 3.2 if e["mate"] else 1.8
            kc = "b" if e["color"] == "w" else "w"
            K = _xz(ks)
            others_k = [_xz(q) for pid, q in after.items() if pid != kid]
            a_k = _pick_angle([K], (0.0, 1.0 if kc == "b" else -1.0), 1.55 + 0.6 * PIECE_HEIGHT["k"],
                              [0.45, -0.45, 0.2, -0.2, 0.8, -0.8, 1.1, -1.1], others_k, 0.45 if i % 2 else -0.45)
            shots.append({"t0": tcur, "t1": min(end, tcur + dur), "shot": "bt_king",
                          "params": {"piece": kid, "focus": ks, "side": kc, "h": PIECE_HEIGHT["k"], "a0": a_k}})
            tcur = min(end, tcur + dur)
            if e["mate"] and end > tcur + 0.5:
                # the portrait panel has no room for a crowd pan (it shows sky): hold on the mating warrior instead
                shots.append({"t0": tcur, "t1": min(end, tcur + 4.0), "shot": "bt_hero",
                              "params": dict(base, focus=to, a0=_pick_angle([B], front, 1.35 + 0.6 * h, [0.5, -0.5, 0.2, -0.2, 0.85, -0.85], others_a, 0.5))})
                tcur = min(end, tcur + 4.0)
        # quiet hold: slow arcs in front of the piece that just moved, a new angle every <= 4 s. V3.1 paced holds run
        # 10-40 s: after the mover the arcs go round what the move is about (the piece it now attacks, the kings), never
        # the warrior that moves next (QA V31EP001: "hàng chục đoạn bt_idle 4s liên tiếp" on one warrior)
        nxt_piece = events[i + 1]["piece_id"] if i + 1 < len(events) else None
        subj = _hold_subjects(e, after, pieces, nxt_piece) if ep.get("pacing") else [(mover, to, e["color"], h)]
        k = 0
        while tcur < end - 0.05:
            seg_end = min(end, tcur + 4.0)
            spid, ssq, sside, sh = subj[k % len(subj)]
            lap = k // len(subj)
            sfront = (0.0, -1.0) if sside == "w" else (0.0, 1.0)
            if ep.get("pacing"):
                # front-quarter arcs only: a lap past the first swung to 1.3 rad and showed backs (still check)
                pi = (0.55, 0.85, 0.3)[lap % 3] * (1 if (i + k) % 2 else -1)
            else:               # V3: one warrior, the arc widens each cut (unchanged)
                pi = 0.7 * (k + 1) * (1 if i % 2 else -1)
            pi = max(-1.3, min(1.3, pi))
            others_s = [_xz(q) for pid, q in after.items() if pid != spid]
            a_idle = _pick_angle([_xz(ssq)], sfront, 1.9 + 0.65 * sh, [pi, -pi, 0.3, -0.3, 0.75, -0.75, 1.1, -1.1], others_s, pi)
            prm = {"piece": spid, "focus": ssq, "h": sh, "side": sside, "a0": a_idle}
            if ep.get("hold_sizes"):
                # Season 01 (QA WCL001: "góc idle gần như lặp lại"): medium, low close-up, high three-quarter in turn
                prm.update(({}, {"dist": 0.72, "lift": 0.72, "ty": 0.62, "fov": 38}, {"dist": 1.12, "lift": 1.65, "fov": 40})[(i + k) % 3])
            shots.append({"t0": tcur, "t1": seg_end, "shot": "bt_idle", "params": prm})
            tcur = seg_end
            k += 1
    shots = [s for s in shots if s["t1"] - s["t0"] >= 0.05]
    shots.sort(key=lambda s: s["t0"])
    out = []
    for s in shots:
        # overlap: the earlier shot ends where the later one begins
        if out and s["t0"] < out[-1]["t1"]:
            out[-1]["t1"] = s["t0"]
        if out and out[-1]["t1"] - out[-1]["t0"] < 0.05:
            out.pop()
        out.append(dict(s))
    for x, y in zip(out, out[1:]):
        if y["t0"] > x["t1"]:          # no gaps: hold the shot until the next cut
            x["t1"] = y["t0"]
    out = _merge_short(out)
    # two holds on the same warrior back to back are one shot (a cut between them is a jump for nothing)
    merged: list[dict] = []
    for s in out:
        if (merged and s["shot"] == merged[-1]["shot"] == "bt_idle" and s["params"].get("piece") == merged[-1]["params"].get("piece")
                and s["t1"] - merged[-1]["t0"] <= 4.0):
            merged[-1]["t1"] = s["t1"]
            continue
        merged.append(s)
    if merged and merged[-1]["t1"] < ep["duration"]:
        merged[-1]["t1"] = ep["duration"]
    # no static hold longer than 4 s: a long idle/hero shot is split, the second half from the mirrored angle
    split: list[dict] = []
    for s in merged:
        d = s["t1"] - s["t0"]
        if s["shot"] in ("bt_idle", "bt_hero") and d > 4.0:
            n = math.ceil(d / 4.0)
            for k in range(n):
                a0 = s["params"].get("a0", 0.5)
                split.append(dict(s, t0=s["t0"] + d * k / n, t1=s["t0"] + d * (k + 1) / n,
                                  params=dict(s["params"], a0=a0 if k % 2 == 0 else -a0 * 0.8)))
        else:
            split.append(s)
    out = [dict(s, t0=round(s["t0"], 3), t1=round(s["t1"], 3)) for s in split]
    if out and out[-1]["t1"] < ep["duration"]:
        out[-1]["t1"] = ep["duration"] + 1
    return out


def _merge_short(shots: list[dict], min_s: float = 1.3) -> list[dict]:
    """Cut rhythm on a contiguous shot list: no shot shorter than min_s. A short lead-in track before a duel is
    absorbed by the duel (it starts earlier); a short duel or king close-up borrows time from the shot after it when
    that one can spare it; any other short shot extends the shot before it."""
    shots = [dict(s) for s in shots]
    out: list[dict] = []
    for i, s in enumerate(shots):
        dur = s["t1"] - s["t0"]
        nxt = shots[i + 1] if i + 1 < len(shots) else None
        if dur < min_s and s["shot"] == "bt_track" and nxt and nxt["shot"] == "bt_duel" and abs(nxt["t0"] - s["t1"]) < 1e-3:
            nxt["t0"] = s["t0"]
            continue
        if dur < min_s and s["shot"] in ("bt_duel", "bt_king") and nxt and nxt["shot"] not in ("bt_duel", "bt_king"):
            need = min_s - dur
            if nxt["t1"] - nxt["t0"] - need >= min_s:
                s["t1"] += need
                nxt["t0"] += need
            elif s["shot"] == "bt_king" and out:
                # no time for a readable close-up: stay on the duel (the 2D board marks the check)
                out[-1]["t1"] = s["t1"]
                continue
            out.append(s)
            continue
        if dur < min_s and out and s["shot"] not in ("bt_duel", "bt_king"):
            out[-1]["t1"] = max(out[-1]["t1"], s["t1"])
            continue
        out.append(s)
    return out


def _hold_subjects(e: dict, after: dict, pieces: dict, skip: str | None) -> list[tuple]:
    """Warriors a long hold after move e cycles through: the mover, the most valuable enemy piece it now attacks, the
    king of the side to move, then the mover's own king. The warrior that moves next is left out (no spoiler)."""
    import chess
    b = chess.Board(e["fen_after"])
    at = {q: pid for pid, q in after.items()}
    to = chess.parse_square(e["to_square"])
    me = chess.WHITE if e["color"] == "w" else chess.BLACK
    val = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 10}
    targets = sorted((q for q in b.attacks(to) if b.color_at(q) == (not me)), key=lambda q: (-val[b.piece_type_at(q)], q))
    squares = [to] + targets[:1] + [b.king(not me), b.king(me)]
    out, seen = [], set()
    for q in squares:
        if q is None:
            continue
        name = chess.square_name(q)
        pid = at.get(name)
        if not pid or pid in seen or pid == skip:
            continue
        seen.add(pid)
        typ = chess.piece_symbol(b.piece_type_at(q))
        out.append((pid, name, "w" if b.color_at(q) == chess.WHITE else "b", PIECE_HEIGHT[typ]))
    return out or [(e["piece_id"], e["to_square"], e["color"], PIECE_HEIGHT[e["piece"]])]


def _squares_after(ep: dict, ply: int) -> dict:
    sq = {p["id"]: p["square"] for p in ep["pieces"] if p["square"]}   # promoted pieces start off the board
    for p in ep["plies"]:
        if p["ply"] > ply:
            break
        if p.get("capture"):
            sq.pop(p["capture"]["id"], None)
        for m in p["moves"]:
            sq[m["id"]] = m["to"]
        pr = p.get("promotion")
        if isinstance(pr, dict):   # the pawn leaves, the new piece stands on the promotion square
            sq.pop(pr["fromId"], None)
            sq[pr["toId"]] = pr["square"]
    return sq


# 3D arena of the broadcast panel: the opera house (lamp-lit boxes, velvet curtain, chandelier) is the studio set;
# meta["env3d"] can name another arena for an episode.
BATTLE_ENV = "opera_house"
BATTLE_TUNE = {"envIntensity": 0.9, "keyScale": 1.0, "rimScale": 1.0, "hemiScale": 0.5}
# envIntensity 0.9 was set for the lamp-lit opera env map. A daylight sky env map is several times brighter and
# washed the colosseum out (white sand, flat armour); these were chosen from stills of V3EP003 (intro, duel, mate).
BATTLE_ENV_TUNE = {"colosseum": {"tune": {"envIntensity": 0.25}, "exposure": 0.72}}


# The left panel of a long video shows the whole board from one steady high camera (web/arena/js/boardView.js), the
# view the channel owner approved for cotuong-clip as well: close shots cut every few seconds and hid the position.
# COVUA_LEFT3D=can brings the V3 close shots back (needed only to rebuild a video delivered before this change).
# The night hall is lit warm for close-ups; from above that turned the whole board red. The opera house gets more even
# light and less orange rim, so the pieces keep their colour and the curtain behind the board stays dark.
# Open-air arenas: the blue sky light turned the yellow board greenish or washed it out: less sky, more sun.
BOARD_ENV_TUNE = {"opera_house": {"hemiScale": 1.1, "rimScale": 0.25},
                  "night_hall": {"keyScale": 2.2, "rimScale": 0.35, "brazier": 60, "hemiScale": 1.2},
                  "colosseum": {"envIntensity": 0.07, "hemiScale": 0.4, "keyScale": 1.9},
                  "mountain_fortress": {"envIntensity": 0.3, "hemiScale": 0.4, "keyScale": 1.3},
                  "desert_ruins": {"envIntensity": 0.07, "hemiScale": 0.3, "keyScale": 0.65}}


CLOSE_UP = [1464, 672, 434, 264]      # V3.2: where the capture close-up sits (over the graph, while a capture plays)


def add_close_ups(ui: dict, battle: dict) -> None:
    """V3.2: a second camera shows each capture up close in the right column; the main camera never moves."""
    fps = battle.get("fps", 30)
    busy = [(c["t0"], c["t1"]) for c in ui.get("cards") or []]
    cua = []
    for p in battle["plies"]:
        if not p.get("capture"):
            continue
        a, b = math.floor(p["t0"] * fps) / fps, math.ceil((p["t1"] + 0.25) * fps) / fps
        if not any(x < b and y > a for x, y in busy):
            cua.append([round(a, 4), round(b, 4), p["t0"]])
    battle["canCanh"] = {"w": CLOSE_UP[2], "h": CLOSE_UP[3], "cua": cua}
    ui["can_canh"] = {"rect": CLOSE_UP, "cua": [c[:2] for c in cua]}


PORTRAIT_S = 3.4       # a portrait stays this long after the piece has arrived


def add_portraits(ui: dict, battle: dict) -> None:
    """The close-up window also shows the piece that has just moved: from above a piece is mostly a round base (QL03 failed
    twice on this). Not while a card, an analysis line or a "your move" panel is up. Entries carry the piece id; safe to repeat."""
    fps, plies = battle.get("fps", 30), battle["plies"]
    shown = [c for c in battle["canCanh"]["cua"] if len(c) == 3]
    busy = [(c["t0"] - 0.2, c["t1"] + 0.2) for k in ("cards", "pv_blocks", "think") for c in ui.get(k) or []] + [(c[0], c[1]) for c in shown]
    for p, nxt in zip(plies, plies[1:] + [None]):
        if p.get("capture") or p.get("promotion"):
            continue
        a, b = p["t0"], min([p["t1"] + PORTRAIT_S, *([nxt["t0"] - 0.3] if nxt else []), *(x for x, _ in busy if x > p["t0"])])
        if b - p["t1"] < 1.2 or any(x < b and y > a for x, y in busy):
            continue
        shown.append([round(math.floor(a * fps) / fps, 4), round(math.floor(b * fps) / fps, 4), p["t0"], p["moves"][0]["id"]])
    shown.sort()
    battle["canCanh"]["cua"] = shown
    ui["can_canh"]["cua"] = [[c[0], c[1], *([1] if len(c) == 4 else [])] for c in shown]


def left3d_view() -> str:
    v = os.environ.get("COVUA_LEFT3D", "ban")
    if v not in ("ban", "can"):
        raise ValueError(f"COVUA_LEFT3D must be 'ban' (whole board) or 'can' (close shots), got {v!r}")
    return v


def board_calm(ep: dict) -> list[list[float]]:
    """Quiet stretches of the board view (nothing moves; the camera never does): from the end of a move, or from the
    end of the mated king's fall (boardView.js: 1.3 s after the mate), to the next move."""
    out, a = [], 0.3
    for p in ep["plies"]:
        if p["t0"] >= 0:
            if p["t0"] - 0.3 - a > 0.4:
                out.append([round(a, 3), round(p["t0"] - 0.3, 3)])
            a = p["t1"] + (1.5 if p.get("mate") else 0.6)
    if ep["duration"] - a > 0.4:
        out.append([round(a, 3), round(ep["duration"], 3)])
    return out


def battle_tune(env: str, base: dict | None = None) -> dict:
    return {**(base or {}), **BATTLE_TUNE, **BATTLE_ENV_TUNE.get(env, {}).get("tune", {})}


def battle_plan(ep: dict, events: list[dict], env: str | None = None, view: str | None = None, ui_version: str = "3") -> dict:
    b = copy.deepcopy(ep)
    w, h = UI_VERSIONS[ui_version]["hole"][2:]
    if ui_version == "3.2":     # the steel board has its own stage and light (steelStage.js): no arena, no close shots
        view = "ban"
    env, board = env or BATTLE_ENV, (view or left3d_view()) == "ban"
    b.update(width=w, height=h, aspect="battle", noHud=True, coords="none", env=env, tune=battle_tune(env, ep.get("tune")))
    if board:
        b.update(boardView=dict(STEEL_VIEW) if ui_version == "3.2" else True, shots=[{"t0": 0, "t1": ep["duration"], "shot": "bt_board", "params": {}}],
                 tune={**b["tune"], **BOARD_ENV_TUNE.get(env, {})})
    else:
        b.update(ghostOccluders=True, shots=battle_shots(ep, events))
    if ui_version != "3.2" and BATTLE_ENV_TUNE.get(b["env"], {}).get("exposure"):
        b["exposure"] = BATTLE_ENV_TUNE[b["env"]]["exposure"]
    # Season 01 "simplified 3D" on quiet holds: only slow idle arcs (bt_idle), or the still stretches of the board
    # view, are listed; capture.mjs renders every calmStride-th frame there and repeats it. Moves, strikes, checks and
    # hero shots stay at the full 30 fps.
    stride = int(ep.get("calm_stride") or 1)
    if stride > 1:
        b["calmStride"] = stride
        b["calm"] = board_calm(ep) if board else [[round(s["t0"] + 0.3, 3), round(s["t1"] - 0.3, 3)] for s in b["shots"]
                                                  if s["shot"] == "bt_idle" and s["t1"] - s["t0"] > 1.0]
    b["overlays"] = []          # the board view draws its own move marks; the 2D board carries the analysis
    b["hud"] = {"plates": False, "brand": False, "evalbar": False, "captions": [], "titles": [], "panels": [], "moves": []}
    return b


# ------------------------------------------------------------------ UI plan
def hold_captions(caps: list[dict], duration: float, *, gap_s: float = 1.2, join_chars: int = 60,
                  max_cps: float | None = None, lead_s: float = 0.0) -> list[dict]:
    """Captions as the viewer reads them: two cues of one sentence pair with no pause between them are shown as one
    (at most two lines), a cue stays on screen through a short pause until the next one starts, and the last cue
    stays until the end, so no sampled frame catches a caption fading out mid-scene. Times come from the TTS.
    max_cps (V3.1 paced episodes): a spoken line whose cues go by faster than this stays up into the pause after it
    (never closer than 0.3 s to the next cue) and its cues share the longer time by length."""
    out: list[dict] = []
    for c in sorted(caps, key=lambda c: c["t0"]):
        c = dict(c)
        if out and c["t0"] - out[-1]["t1"] <= 0.1 and len(out[-1]["text"]) + 1 + len(c["text"]) <= join_chars:
            out[-1] = dict(out[-1], t1=c["t1"], text=out[-1]["text"] + " " + c["text"])
            continue
        out.append(c)
    i = 0
    while max_cps and i < len(out):
        j = i               # cues of one spoken line follow each other with no pause (caption_chunks: 0.04 s)
        while j + 1 < len(out) and out[j + 1]["t0"] - out[j]["t1"] <= 0.1:
            j += 1
        run = out[i:j + 1]
        chars = sum(len(c["text"]) for c in run)
        a, b = run[0]["t0"], run[-1]["t1"]
        need = chars / max_cps
        if any(len(c["text"]) / max(0.1, c["t1"] - c["t0"]) > max_cps for c in run):
            room = (out[j + 1]["t0"] - 0.3) if j + 1 < len(out) else duration - 0.2
            if lead_s and a + need > room:      # Season 01: the caption may appear up to lead_s before the voice
                a = max(a - lead_s, (out[i - 1]["t1"] + 0.1) if i > 0 else 0.0, 0.0)
            b2 = max(b, min(a + need, room))
            t = a
            for k, c in enumerate(run):
                d = (b2 - a) * len(c["text"]) / chars
                c["t0"], c["t1"] = round(t, 3), round(t + d - (0.04 if k < len(run) - 1 else 0.0), 3)
                t += d
        i = j + 1
    for a, b in zip(out, out[1:]):
        if b["t0"] - a["t1"] <= gap_s:
            a["t1"] = round(b["t0"] - 0.04, 3)
    if out:
        out[-1]["t1"] = round(max(out[-1]["t1"], duration - 0.2), 3)
    return ease_fast(out, max_cps) if max_cps else out


def ease_fast(caps: list[dict], max_cps: float, most_s: float = 0.25) -> list[dict]:
    """A cue still faster than max_cps with no pause around it takes a moment from the slower cue beside it: only their shared
    edge moves, by most_s at most, and the neighbour stays within max_cps too (QL10: 21.1 characters a second for one line)."""
    out = [dict(c) for c in caps]
    room = lambda c: c["t1"] - c["t0"] - len(c["text"]) / max_cps      # seconds to spare; negative: too fast
    for i, c in enumerate(out):
        for j, mine, theirs, way in ((i + 1, "t1", "t0", 1), (i - 1, "t0", "t1", -1)):
            if room(c) >= 0 or not 0 <= j < len(out) or abs(out[j][theirs] - c[mine]) > 0.1:
                continue
            d = min(-room(c) + 0.002, room(out[j]), most_s)
            if d > 0:
                c[mine], out[j][theirs] = round(c[mine] + way * d, 3), round(out[j][theirs] + way * d, 3)
    return out


def ui_plan(ep: dict, events: list[dict], an: dict, meta: dict, theme: str, *, prior: list[dict] | None = None,
            pv_blocks: list | None = None, arrows: list | None = None) -> dict:
    first = events[0] if events else None
    an_by = {p["ply"]: p for p in an["plies"]}
    lo = first["ply"] if first else 1
    pre = an_by.get(lo - 1)
    # the position the excerpt starts from: depth and win chance of the engine's last search before it
    start_info = ({"depth": pre.get("depth"),
                   "win_white": None if pre.get("wp_played") is None else
                   round(pre["wp_played"] if pre["side"] == "white" else 100 - pre["wp_played"])} if pre else {})
    # evaluations of the moves played before the excerpt (already played: no spoiler) feed the eval graph
    prior_evals = [{"ply": q["ply"], "eval": _eval(q)} for q in an["plies"] if q["ply"] < lo and _eval(q)]
    return {
        "width": 1920, "height": 1080, "fps": ep.get("fps", 30), "duration": ep["duration"], "theme": theme,
        "layout": LAYOUT, "meta": meta, "start_fen": first["fen_before"] if first else ep["start_fen"],
        "eval_start": first["eval_before"] if first else None, "start_info": start_info, "prior_evals": prior_evals,
        "events": events, "prior": prior or [],
        "captions": hold_captions(ep["hud"].get("captions", []), ep["duration"], max_cps=(ep.get("caption_max_cps") or 20.5) if ep.get("pacing") else None,
                                  lead_s=ep.get("caption_lead_s") or 0.0),
        "arrows": arrows or [], "pv_blocks": pv_blocks or [],
        "cards": [{"t0": t["t0"], "t1": t["t1"], "title": t["title"], "sub": t.get("sub", "")}
                  for t in ep["hud"].get("titles", []) if t["t0"] > (events[-1]["impact_time"] if events else 0)],
    }


def analysis_overlays(ep: dict, events: list[dict], an: dict, key_plies: list[int]) -> tuple[list, list]:
    """Arrows and PV blocks for key moments. Played moves never get an arrow (the board animates them);
    engine alternatives are green, variations blue dashed and labelled as not yet played."""
    an_by = {p["ply"]: p for p in an["plies"]}
    game = {p["ply"]: p["uci"] for p in an["plies"]}
    arrows, blocks = [], []
    for e in events:
        if e["ply"] not in key_plies:
            continue
        pa = an_by.get(e["ply"])
        if not pa:
            continue
        hs, he = e["impact_time"] + 0.6, e["end_time"] - 0.3
        if he - hs < 1.2:
            continue
        if pa.get("best_uci") and pa["best_uci"] != pa["uci"] and pa.get("label") in ("mistake", "blunder", "inaccuracy"):
            arrows.append({"t0": hs, "t1": he, "from": pa["best_uci"][:2], "to": pa["best_uci"][2:4], "kind": "best"})
            continue
        b = chess.Board(e["fen_after"])
        sans = []
        for u in (pa.get("played_pv") or [])[1:5]:
            mv = chess.Move.from_uci(u)
            if mv not in b.legal_moves:
                break
            sans.append(b.san(mv)); b.push(mv)
        # the engine's line is what was then played: a block headed "not the real game" would be false (QA WCL062)
        if sans and [game.get(e["ply"] + 1 + i) for i in range(len(sans))] == pa["played_pv"][1:1 + len(sans)]:
            continue
        if sans:
            pv = (pa.get("played_pv") or [])[1]
            arrows.append({"t0": hs, "t1": he, "from": pv[:2], "to": pv[2:4], "kind": "line"})
            n0 = (e["ply"] + 1 + 1) // 2
            blocks.append({"t0": hs, "t1": he, "text": " ".join(sans)})
    return arrows, blocks


def without_spoilers(arrows: list, blocks: list, events: list[dict], an: dict, think: list[dict]) -> tuple[list, list]:
    """V3.1 pacing: nothing on the board or in the panel may show a think move before it is played. An analysis
    line (arrow or PV block) of an earlier move goes when the think move is inside the line it shows; any overlay
    still reaching into a think window (question + silence) ends before it."""
    an_by = {p["ply"]: p for p in an["plies"]}
    win = [(t["ask_t0"], t["t0"], t["ply"]) for t in think]
    def owner(o):   # the move an overlay belongs to: the last move landed before it appears
        cands = [e for e in events if e["impact_time"] <= o["t0"] + 1e-6]
        return cands[-1]["ply"] if cands else None

    def shows(ply, m):
        pa = an_by.get(ply)
        um = (an_by.get(m) or {}).get("uci")
        return bool(pa and um and um in (pa.get("played_pv") or [])[1:5])

    def keep(o, kind):
        n = owner(o)
        if n is not None and kind == "line" and any(m > n and shows(n, m) for _, _, m in win):
            return None
        o = dict(o)
        for a, b, m in win:
            if o["t0"] < b and o["t1"] > a:
                o["t1"] = round(a - 0.2, 3)
        return o if o["t1"] - o["t0"] >= 1.2 else None

    arrows2 = [x for x in (keep(a, a.get("kind")) for a in arrows) if x]
    blocks2 = [x for x in (keep(b, "line") for b in blocks) if x]
    return arrows2, blocks2


def build(ep_dir: Path, game_id: str, meta: dict, theme: str = "imperial_gold", ui_version: str = "3") -> dict:
    ep = json.loads((ep_dir / "episode.json").read_text())
    an = json.loads((ROOT / "evidence" / "analysis" / f"{game_id}.json").read_text())
    script = json.loads((ep_dir / "script.json").read_text()) if (ep_dir / "script.json").exists() else {"lines": []}
    by_ply = {}
    for l in script.get("lines", []):
        if l.get("anchor") == "ply":
            by_ply.setdefault(l["ply"], []).append(l.get("id"))
    events = move_events(ep, an, game_id, by_ply)
    info = json.loads((ep_dir / "plan_info.json").read_text()) if (ep_dir / "plan_info.json").exists() else {}
    keys = [k["ply"] for k in info.get("key_moments", [])]
    think = (ep.get("pacing") or {}).get("think") or []
    if think:
        keys = sorted(set(keys) | {t["ply"] for t in think})
        tw = {t["ply"]: t["ask_t0"] for t in think}
        for e in events:
            if e["ply"] in tw:
                e["think_t0"] = tw[e["ply"]]
    arrows, blocks = analysis_overlays(ep, events, an, keys)
    if think:
        arrows, blocks = without_spoilers(arrows, blocks, events, an, think)
    lo = events[0]["ply"] if events else 1
    prior = [{"ply": p["ply"], "san": p["san"]} for p in an["plies"] if p["ply"] < lo][-6:]
    out = ep_dir / "v3"
    out.mkdir(exist_ok=True)
    (out / "timeline.json").write_text(json.dumps({"game_id": game_id, "fps": ep.get("fps", 30), "events": events},
                                                  ensure_ascii=False, indent=1))
    ui = ui_plan(ep, events, an, meta, theme, prior=prior, pv_blocks=blocks, arrows=arrows)
    if think:
        ui["think"] = [{"ply": t["ply"], "side": t["side"], "t0": t["ask_t0"], "silent_t0": t["silent_t0"],
                        "t1": t.get("silent_t1", t["t0"])}
                       for t in think]
    if ui_version != "3":
        ui = with_ui_version(ui, ui_version, theme)
    bp = battle_plan(ep, events, meta.get("env3d"), ui_version=ui_version)
    # the mixer reads the piece set from the episode: V3.2 has the sounds of the steel board (audio/steel.py)
    if (ui_version == "3.2") != (ep.get("piece_set") == "steel"):
        ep.pop("piece_set", None)
        if ui_version == "3.2":
            ep["piece_set"] = "steel"
        (ep_dir / "episode.json").write_text(json.dumps(ep, ensure_ascii=False))
    if ui_version == "3.2":
        add_close_ups(ui, bp)
    (out / "ui.json").write_text(json.dumps(ui, ensure_ascii=False))
    (out / "battle.json").write_text(json.dumps(bp, ensure_ascii=False))
    return {"events": len(events), "duration": ep["duration"], "battle_shots": len(bp["shots"]), "arrows": len(arrows)}
