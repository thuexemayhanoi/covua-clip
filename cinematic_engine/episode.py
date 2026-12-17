"""Episode builder: turns a verified game record into the timeline the 3D page renders.

The move list is replayed with python-chess; every piece gets a stable ID so the renderer
can animate *the same* character from square to square. Nothing here changes a move:
the board after the last ply is checked against the record's final FEN.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import chess
import chess.pgn

from chess_analysis.analyze import mate_after

ROOT = Path(__file__).resolve().parents[1]

PIECE_VI = {"p": "Tốt", "n": "Mã", "b": "Tượng", "r": "Xe", "q": "Hậu", "k": "Vua"}
GLYPH_W = {"p": "♙", "n": "♘", "b": "♗", "r": "♖", "q": "♕"}
GLYPH_B = {"p": "♟", "n": "♞", "b": "♝", "r": "♜", "q": "♛"}
GOLD, PURPLE, RED = "#ffd24a", "#c08cff", "#ff4a3a"


def assign_ids(board: chess.Board) -> dict[int, str]:
    """square -> stable piece id (e.g. wNg for the g1 knight, bPe for the e7 pawn)."""
    ids: dict[int, str] = {}
    used: set[str] = set()
    for sq, pc in board.piece_map().items():
        c = "w" if pc.color else "b"
        t = pc.symbol().upper()
        base = f"{c}{t}" if t in "KQ" else f"{c}{t}{chess.square_name(sq)[0]}"
        pid, k = base, 2
        while pid in used:
            pid, k = f"{base}{k}", k + 1
        used.add(pid)
        ids[sq] = pid
    return ids


def replay(start_fen: str, ucis: list[str]) -> tuple[list[dict], list[dict], str]:
    """Replay moves; return (initial pieces, ply events, final fen). Raises on any illegal move."""
    board = chess.Board(start_fen)
    ids = assign_ids(board)
    pieces = [{"id": pid, "type": board.piece_at(sq).symbol().lower(), "color": "w" if board.piece_at(sq).color else "b",
               "square": chess.square_name(sq)} for sq, pid in ids.items()]
    promo_count = 0
    events = []
    for i, u in enumerate(ucis):
        mv = chess.Move.from_uci(u)
        if mv not in board.legal_moves:
            raise ValueError(f"illegal move {u} at ply {i + 1} ({board.fen()})")
        side = "w" if board.turn else "b"
        san = board.san(mv)
        mover = board.piece_at(mv.from_square)
        ev = {"i": i, "ply": i + 1, "san": san, "uci": u, "color": side, "moves": [], "capture": None, "promotion": None,
              "piece": mover.symbol().lower(), "fen_before": board.fen()}
        mid = ids[mv.from_square]
        ev["moves"].append({"id": mid, "from": chess.square_name(mv.from_square), "to": chess.square_name(mv.to_square)})
        kind = "knight" if mover.piece_type == chess.KNIGHT else "move"
        if board.is_castling(mv):
            kind = "castle"
            rank = chess.square_rank(mv.from_square)
            if board.is_kingside_castling(mv):
                rf, rt = chess.square(7, rank), chess.square(5, rank)
                kt = chess.square(6, rank)
            else:
                rf, rt = chess.square(0, rank), chess.square(3, rank)
                kt = chess.square(2, rank)
            # python-chess encodes castling as king->g1/c1 (standard) ; normalise the king target
            ev["moves"][0]["to"] = chess.square_name(kt)
            ev["moves"].append({"id": ids[rf], "from": chess.square_name(rf), "to": chess.square_name(rt)})
        if board.is_capture(mv):
            cap_sq = mv.to_square
            if board.is_en_passant(mv):
                cap_sq = chess.square(chess.square_file(mv.to_square), chess.square_rank(mv.from_square))
            ev["capture"] = {"id": ids[cap_sq], "square": chess.square_name(cap_sq), "type": board.piece_at(cap_sq).symbol().lower()}
            kind = "capture"
        if mv.promotion:
            promo_count += 1
            t = chess.piece_symbol(mv.promotion)
            nid = f"{side}{t.upper()}x{promo_count}"
            pieces.append({"id": nid, "type": t, "color": side, "square": None})
            ev["promotion"] = {"fromId": mid, "toId": nid, "type": t, "square": chess.square_name(mv.to_square)}
        ev["kind"] = kind
        # update id map
        if board.is_castling(mv):
            k_id = ids.pop(mv.from_square)
            r_id = ids.pop(rf)
            ids[kt] = k_id
            ids[rt] = r_id
        else:
            if ev["capture"]:
                ids.pop(chess.parse_square(ev["capture"]["square"]), None)
            pid = ids.pop(mv.from_square)
            ids[mv.to_square] = ev["promotion"]["toId"] if mv.promotion else pid
        board.push(mv)
        ev["fen_after"] = board.fen()
        ev["check"] = board.is_check()
        ev["mate"] = board.is_checkmate()
        if ev["check"]:
            ksq = board.king(board.turn)
            ev["kingId"] = ids[ksq]
            ev["kingSq"] = chess.square_name(ksq)
        events.append(ev)
    # integrity: our id map must match the board exactly
    for sq, pc in board.piece_map().items():
        assert sq in ids, f"id map lost piece on {chess.square_name(sq)}"
    assert len(ids) == len(board.piece_map())
    return pieces, events, board.fen()


def move_label(ev: dict) -> str:
    p = PIECE_VI[ev["piece"]]
    m = ev["moves"][0]
    if ev["kind"] == "castle":
        s = "Nhập thành cánh Vua" if m["to"][0] == "g" else "Nhập thành cánh Hậu"
    elif ev["capture"]:
        s = f"{p} {m['from']} ăn {PIECE_VI[ev['capture']['type']]} {ev['capture']['square']}"
    else:
        s = f"{p} {m['from']} → {m['to']}"
    if ev["promotion"]:
        s += f" · phong {PIECE_VI[ev['promotion']['type']]}"
    if ev.get("mate"):
        s += " · CHIẾU HẾT!"
    elif ev.get("check"):
        s += " · Chiếu!"
    return s


# environment key -> short kind (must match web/arena/js/environment.js)
MIN_SHOT_S = 0.8   # shortest cut the director may produce
STATIC_SHOTS = {"broadcast_white", "broadcast_black"}
SHORT_PUSH = 0.38   # dolly_in depth for short-form landscape: board stays whole (checked on stills)   # framing does not depend on params

ENV_KEYS = {"colosseum": "colosseum", "sunset_temple": "temple", "mountain_fortress": "fortress",
            "desert_ruins": "ruins", "night_hall": "night", "opera_house": "opera"}
# what the commentary writer is told about each arena (must match web/arena/js/environment.js)
ENV_SETTING_VI = {
    "colosseum": "Đấu Trường La Mã (Colosseum), ban ngày, nắng chiều, khán đài kín người",
    "sunset_temple": "Đền Hoàng Hôn: sân đá giữa các cột đền, lúc mặt trời lặn",
    "mountain_fortress": "Pháo Đài Núi Tuyết: sân thành trên núi, có tuyết, ban ngày",
    "desert_ruins": "Tàn Tích Sa Mạc: phế tích đá giữa cát, nắng gắt giữa trưa",
    "night_hall": "Đại Sảnh Đêm Đuốc: đại sảnh đá ban đêm, chỉ có ánh đuốc, không có nắng",
    "opera_house": "Nhà Hát Opera: sàn gỗ trong khán phòng, các tầng lô có khán giả, rèm đỏ, đèn chùm, trong nhà",
}


def sq_dist(a: str, b: str) -> float:
    return ((ord(a[0]) - ord(b[0])) ** 2 + (int(a[1]) - int(b[1])) ** 2) ** 0.5


def action_duration(ev: dict, decisive: bool) -> float:
    m = ev["moves"][0]
    if ev["capture"]:
        d = 4.2 if decisive else 1.9
    elif ev["kind"] == "castle":
        d = 2.0
    elif ev["kind"] == "knight":
        d = 1.35
    else:
        d = min(2.0, max(1.0, 0.85 + 0.17 * sq_dist(m["from"], m["to"])))
    if ev["promotion"]:
        d += 1.3
    if ev.get("mate"):
        d = max(d, 3.0)
    return round(d, 3)


def build(record: dict, plan: dict | None = None) -> dict:
    """record: {start_fen, moves:[uci...], white:{name,sub}, black:{name,sub}, result, evals?:[{cp,mate}] per ply}
    plan: {aspect, env, fps, intro_s, outro_s, holds:{ply:sec}, decisive:[ply], captions:[...], title, sub, plies:[a,b]}"""
    plan = plan or {}
    portrait = plan.get("aspect") == "9:16"
    env = plan.get("env", "colosseum")
    if env not in ENV_KEYS and env not in ENV_KEYS.values():
        raise ValueError(f"unknown environment {env!r}; use one of {sorted(ENV_KEYS)}")
    W, H = (1080, 1920) if portrait else (1920, 1080)
    fps = plan.get("fps", 30)
    pieces, events, final_fen = replay(record["start_fen"], record["moves"])
    if record.get("final_fen") and record["final_fen"].split(" ")[:4] != final_fen.split(" ")[:4]:
        raise ValueError("final position mismatch with record")
    lo, hi = plan.get("plies", [1, len(events)])
    decisive = set(plan.get("decisive", []))
    for ev in events:
        if ev.get("mate"):
            decisive.add(ev["ply"])
    holds = {int(k): v for k, v in (plan.get("holds") or {}).items()}
    default_hold = plan.get("default_hold", 0.7)

    # plies before `lo` are pre-applied instantly at t=-1 (segment renders may start mid-game)
    t = float(plan.get("intro_s", 5.0))
    plies, overlays, moves_hud, evals, material = [], [], [], [], []
    taken = {"w": [], "b": []}
    for ev in events:
        n = ev["ply"]
        if n < lo or n > hi:
            if n < lo:
                p = dict(ev, t0=-2.0 + n * 1e-4, t1=-1.5 + n * 1e-4, decisive=False)
                plies.append(p)
                if ev["capture"]:
                    taken[ev["color"]].append(ev["capture"]["type"])
            continue
        dec = n in decisive
        D = action_duration(ev, dec)
        p = dict(ev, t0=round(t, 3), t1=round(t + D, 3), decisive=dec)
        plies.append(p)
        hold = holds.get(n, default_hold)
        tend = t + D + hold
        col = GOLD if ev["color"] == "w" else PURPLE
        m = ev["moves"][0]
        overlays.append({"t0": round(t - 0.15, 3), "t1": round(tend, 3), "type": "hl", "sq": m["from"], "color": col, "opacity": 0.32})
        overlays.append({"t0": round(t - 0.15, 3), "t1": round(tend, 3), "type": "hl", "sq": m["to"], "color": col, "opacity": 0.5})
        if plan.get("move_arrows", True):
            overlays.append({"t0": round(t - 0.6, 3), "t1": round(t + 0.35, 3), "type": "arrow", "from": m["from"], "to": m["to"], "color": col})
        if ev.get("check"):
            overlays.append({"t0": round(t + D - 0.2, 3), "t1": round(tend, 3), "type": "hl", "sq": ev["kingSq"], "color": RED, "opacity": 0.6})
        moves_hud.append({"t": round(t + 0.1, 3), "text": f"{(n + 1) // 2}{'.' if ev['color'] == 'w' else '...'} {ev['san']}",
                          "sub": move_label(ev), "color": ev["color"], "hold": round(D + hold, 2)})
        if ev["capture"]:
            taken[ev["color"]].append(ev["capture"]["type"])
        order = "qrbnp"
        material.append({"t": round(t + D * 0.7, 3),
                         "w": "".join(GLYPH_B[x] for x in sorted(taken["w"], key=order.index)),
                         "b": "".join(GLYPH_W[x] for x in sorted(taken["b"], key=order.index))})
        if record.get("evals") and n - 1 < len(record["evals"]) and record["evals"][n - 1]:
            e = record["evals"][n - 1]
            evals.append({"t": round(t + D, 3), "cp": e.get("cp", 0) or 0, "mate": e.get("mate"), "mated": e.get("mated")})
        t = tend
    duration = round(t + float(plan.get("outro_s", 4.0)), 3)
    ep = {
        "id": plan.get("id", "EP_TEST"), "fps": fps, "width": W, "height": H, "aspect": "9:16" if portrait else "16:9",
        # coordinates on the edges nearest the camera only (renderer: board.nearCoords; CAMERA_BIBLE "Tọa độ")
        "coords": "near",
        "env": plan.get("env", "colosseum"), "duration": duration, "start_fen": record["start_fen"], "final_fen": final_fen,
        "pieces": pieces, "plies": plies, "overlays": overlays + plan.get("overlays", []),
        "hud": {"white": record.get("white", {}), "black": record.get("black", {}), "event": plan.get("event", ""),
                "evalbar": plan.get("evalbar", bool(evals)), "evals": evals, "moves": moves_hud, "material": material,
                "captions": plan.get("captions", []), "titles": plan.get("titles", []), "panels": plan.get("panels", []),
                "fade": [{"t0": 0, "t1": 0.8, "dir": "in"}, {"t0": duration - 1.0, "t1": duration, "dir": "out"}]},
        "crowd": plan.get("crowd", []),
    }
    ep["shots"] = plan.get("shots") or auto_shots(ep, plan)
    if not plan.get("crowd"):
        ep["crowd"] = auto_crowd(ep)
    ep["record_sha256"] = hashlib.sha256(json.dumps({"start_fen": record["start_fen"], "moves": record["moves"]}, sort_keys=True).encode()).hexdigest()
    return ep


def auto_crowd(ep: dict) -> list:
    tr = [[0, 0.12]]
    for p in ep["plies"]:
        if p["t0"] < 0:
            continue
        if p["capture"] or p.get("check"):
            amp = 0.9 if p.get("mate") else (0.55 if p["decisive"] else 0.35)
            tr += [[p["t0"] + (p["t1"] - p["t0"]) * 0.45, 0.12], [p["t0"] + (p["t1"] - p["t0"]) * 0.6, amp], [p["t1"] + 2.0, 0.12 if not p.get("mate") else amp]]
    return sorted(tr)



PIECE_H = {"p": 0.86, "n": 1.18, "b": 1.12, "r": 1.08, "q": 1.22, "k": 1.32}


def sq_xz(sq: str) -> tuple[float, float]:
    return "abcdefgh".index(sq[0]) - 3.5, 3.5 - (int(sq[1]) - 1)


def clear_angle(board, king_sq: str, side: int, prefer: float = -0.5, sweep: float = 0.3, r: float = 2.6, h: float = 1.35) -> float:
    """Camera azimuth for a close shot on `king_sq` whose line of sight (over the whole sweep) misses every other
    piece standing on `board` (python-chess). Returns the clear angle nearest to `prefer`, or the least occluded."""
    import math
    kx, kz = sq_xz(king_sq)
    others = [(sq_xz(chess_sq), PIECE_H[pc.symbol().lower()]) for chess_sq, pc in
              ((__import__("chess").square_name(s), p) for s, p in board.piece_map().items()) if chess_sq != king_sq]

    def hits(a: float) -> int:
        cx, cz = kx + math.sin(a) * r, kz + math.cos(a) * r * side
        n = 0
        for (px, pz), ph in others:
            for i in range(1, 24):
                t = i / 24 * 0.9
                x, y, z = cx + (kx - cx) * t, h + (0.55 - h) * t, cz + (kz - cz) * t
                if y <= ph + 0.05 and (x - px) ** 2 + (z - pz) ** 2 < 0.36 ** 2:
                    n += 1
                    break
        return n

    best = None
    for i in range(-16, 17):
        a = prefer + i * 0.1
        cost = hits(a) + hits(a + sweep)
        key = (cost, abs(a - prefer))
        if best is None or key < best[0]:
            best = (key, a)
    return round(best[1], 2)

def auto_shots(ep: dict, plan: dict) -> list:
    """Rule-based director. Keeps the board readable most of the time (QA measures it)."""
    shots = []
    intro = float(plan.get("intro_s", 5.0))
    # short-form rules (Shorts and the trailer): the board must stay readable >= 85% of a short video,
    # so close-ups are brief and there is no crowd shot
    portrait = ep["aspect"] == "9:16" or ep["duration"] < 75
    # true vertical video: one fixed camera with White at the bottom. QA vision on the first Shorts flagged side views
    # (board turned 90 degrees, rank/file labels swapped) and dolly-ins (board pushed under the move card) as unreadable.
    vertical = ep["aspect"] == "9:16"
    if intro > 0:
        # the crane-down establishing shot hides the board; cap it and show the board for the rest of the intro
        est = min(intro, 2.5 if portrait else 6.0)   # Shorts must show the board almost at once
        shots.append({"t0": 0, "t1": est, "shot": "establishing", "params": {"side": "w"}})
        if intro > est:
            shots.append({"t0": est, "t1": intro, "shot": "broadcast_white", "params": {}})
    calm = ["broadcast_white", "broadcast_white", "side_h", "broadcast_white", "orbit", "side_a", "broadcast_white", "top_down"]
    if vertical:
        calm = ["broadcast_white"]
    k = 0
    live = [p for p in ep["plies"] if p["t0"] >= 0]
    import chess as _chess
    _b = _chess.Board(ep["start_fen"])
    boards = {}
    for q in ep["plies"]:
        _b.push_uci(q["uci"])
        boards[q["ply"]] = _b.copy(stack=False)

    def kc(p, dur_side):
        side_i = -1 if dur_side == "b" else 1
        return {"piece": p["kingId"], "focus": p["kingSq"], "side": dur_side,
                "angle": clear_angle(boards[p["ply"]], p["kingSq"], side_i)}
    def push(sq, side):
        # short-form landscape (trailer): a gentle push that keeps the whole board in frame (QA vision marked the
        # full dolly down for losing the coordinates); long episodes keep the full push
        return {"focus": sq, "side": side, **({"depth": SHORT_PUSH} if portrait else {})}
    for idx, p in enumerate(live):
        nxt = live[idx + 1]["t0"] if idx + 1 < len(live) else ep["duration"]
        m = p["moves"][0]
        side = "w"
        if p.get("mate"):
            shots.append({"t0": p["t0"], "t1": p["t1"], "shot": "broadcast_white" if vertical else "dolly_in",
                          "params": {} if vertical else push(m["to"], side)})
            if portrait:   # Shorts: short king close-up, then straight back to the whole board (no crowd shot)
                shots.append({"t0": p["t1"], "t1": p["t1"] + 1.8, "shot": "king_close", "params": kc(p, p["color"])})
                # stable full-board view for the result card (an orbit tilts the board out of a 9:16 frame)
                shots.append({"t0": p["t1"] + 1.8, "t1": nxt, "shot": "broadcast_white", "params": {}})
                continue
            shots.append({"t0": p["t1"], "t1": p["t1"] + 3.2, "shot": "king_close", "params": kc(p, p["color"])})
            shots.append({"t0": p["t1"] + 3.2, "t1": min(nxt, p["t1"] + 5.0), "shot": "crowd_sweep", "params": {}})
            if nxt > p["t1"] + 5.0:
                shots.append({"t0": p["t1"] + 5.0, "t1": nxt, "shot": "orbit", "params": {"a0": 0.3, "speed": 0.06}})
            continue
        if p["capture"] and p["decisive"] and portrait:
            # short form: push in on the capture but keep the board in frame; 9:16 keeps the fixed camera
            shots.append({"t0": p["t0"], "t1": p["t1"] + 0.3, "shot": "broadcast_white" if vertical else "dolly_in",
                          "params": {} if vertical else push(p["capture"]["square"], side)})
            shots.append({"t0": p["t1"] + 0.3, "t1": nxt, "shot": "broadcast_white", "params": {}})
            continue
        if p["capture"] and p["decisive"]:
            shots.append({"t0": p["t0"] - 0.0, "t1": p["t0"] + (p["t1"] - p["t0"]) * 0.3, "shot": "dolly_in", "params": {"focus": p["capture"]["square"], "side": side}})
            shots.append({"t0": p["t0"] + (p["t1"] - p["t0"]) * 0.3, "t1": p["t1"] + 0.3, "shot": "capture_close", "params": {"focus": p["capture"]["square"], "side": side, "angle": 0.5 if p["color"] == "w" else -0.6, "shake": 1}})
            shots.append({"t0": p["t1"] + 0.3, "t1": nxt, "shot": "broadcast_white", "params": {}})
            continue
        if p["capture"] and (p["t1"] - p["t0"]) >= 1.5 and idx % 2 == 0 and not portrait:
            shots.append({"t0": p["t0"], "t1": p["t1"] + 0.2, "shot": "capture_close", "params": {"focus": p["capture"]["square"], "side": side, "angle": 0.6 if idx % 4 == 0 else -0.6}})
            shots.append({"t0": p["t1"] + 0.2, "t1": nxt, "shot": calm[k % len(calm)], "params": {"a0": 0.2 * k}})
            k += 1
            continue
        if p["kind"] == "knight" and idx % 3 == 1 and not portrait:
            shots.append({"t0": p["t0"] - 0.2, "t1": p["t1"] + 0.4, "shot": "follow", "params": {"piece": m["id"], "side": side}})
            shots.append({"t0": p["t1"] + 0.4, "t1": nxt, "shot": calm[k % len(calm)], "params": {"a0": 0.2 * k}})
            k += 1
            continue
        if p.get("check") and portrait:
            shots.append({"t0": p["t0"] - 0.2 if idx else p["t0"], "t1": nxt, "shot": "broadcast_white", "params": {}})
            continue
        if p.get("check"):
            shots.append({"t0": p["t0"], "t1": p["t1"] + 0.6, "shot": "broadcast_white", "params": {}})
            shots.append({"t0": p["t1"] + 0.6, "t1": min(nxt, p["t1"] + 2.6), "shot": "king_close", "params": kc(p, p["color"])})
            if nxt > p["t1"] + 2.6:
                shots.append({"t0": p["t1"] + 2.6, "t1": nxt, "shot": "broadcast_white", "params": {}})
            continue
        # calm moves: change angle every ~3 plies to avoid monotony
        name = calm[(k // 3) % len(calm)]
        shots.append({"t0": p["t0"] - 0.2 if idx else p["t0"], "t1": nxt, "shot": name, "params": {"a0": 0.15 * k}})
        k += 1
    if live:
        end = max(s["t1"] for s in shots)
        if end < ep["duration"]:
            shots.append({"t0": end, "t1": ep["duration"] + 1, "shot": "broadcast_white" if portrait else "orbit",
                          "params": {} if portrait else {"a0": 0.5, "speed": 0.05}})
    # normalise: sorted, contiguous, no overlaps
    shots.sort(key=lambda s: s["t0"])
    out = []
    for s in shots:
        if out and s["t0"] < out[-1]["t1"]:
            out[-1]["t1"] = s["t0"]
        if out and out[-1]["t1"] - out[-1]["t0"] < 0.05:
            out.pop()
        out.append(dict(s, t0=round(s["t0"], 3), t1=round(s["t1"], 3)))
    for a, b in zip(out, out[1:]):
        a["t1"] = b["t0"]
    # no flash cuts: a shot shorter than MIN_SHOT_S is absorbed by the shot before it (or after it, at the start)
    merged = []
    for s in out:
        prev = merged[-1] if merged else None
        if prev and s["shot"] == prev["shot"] and (s["shot"] in STATIC_SHOTS or s.get("params") == prev.get("params")):
            prev["t1"] = s["t1"]            # same framing: one continuous shot, not a jump cut
            continue
        if merged and s["t1"] - s["t0"] < MIN_SHOT_S:
            merged[-1]["t1"] = s["t1"]
            continue
        if merged and merged[-1]["t1"] - merged[-1]["t0"] < MIN_SHOT_S and len(merged) == 1:
            s = dict(s, t0=merged.pop()["t0"])
        merged.append(s)
    return merged


def record_from_pgn(path: Path, index: int = 0) -> dict:
    with open(path) as f:
        for i in range(index + 1):
            g = chess.pgn.read_game(f)
    board = g.board()
    moves = [m.uci() for m in g.mainline_moves()]
    return {"start_fen": board.fen(), "moves": moves, "result": g.headers.get("Result"),
            "white": {"name": g.headers.get("White", "?"), "sub": g.headers.get("Event", "")},
            "black": {"name": g.headers.get("Black", "?"),
                      "sub": ", ".join(x for x in (g.headers.get("Site", "").replace("?", "").strip(),
                                                   g.headers.get("Date", "")[:4].replace("?", "")) if x)},
            "headers": dict(g.headers)}


def eval_after(cp, white_mate, mover_white: bool) -> dict:
    """HUD eval entry for the position after a move (see analyze.mate_after for the mate convention)."""
    m, mated = mate_after(white_mate, mover_white)
    if mated:
        return {"cp": 100000 if mated == "w" else -100000, "mate": None, "mated": mated}
    return {"cp": cp, "mate": m}


def record_from_game_json(path: Path) -> dict:
    rec = json.loads(Path(path).read_text())
    played = [m for m in rec["moves"] if not m.get("not_played_flag_fell")]
    evals = []
    for m in played:
        if m.get("book"):
            evals.append(None)
        else:
            evals.append(eval_after(m.get("score_white_cp"), m.get("mate_white"), m["side"] == "white"))
    return {"start_fen": rec["start_fen"], "moves": [m["uci"] for m in played], "result": rec.get("result"),
            "white": {"name": rec["white"]["name"], "sub": rec["white"].get("sub", "")},
            "black": {"name": rec["black"]["name"], "sub": rec["black"].get("sub", "")},
            "evals": evals, "game_id": rec["game_id"], "final_fen": played[-1]["fen_after"] if played else rec["start_fen"]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pgn")
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--game")
    ap.add_argument("--out", required=True)
    ap.add_argument("--aspect", default="16:9")
    ap.add_argument("--env", default="colosseum")
    ap.add_argument("--plies", default=None, help="a:b range of plies to animate")
    ap.add_argument("--hold", type=float, default=0.7)
    args = ap.parse_args()
    rec = record_from_pgn(Path(args.pgn), args.index) if args.pgn else record_from_game_json(Path(args.game))
    plan = {"aspect": args.aspect, "env": args.env, "default_hold": args.hold}
    if args.plies:
        a, b = args.plies.split(":")
        plan["plies"] = [int(a), int(b)]
    ep = build(rec, plan)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(ep, ensure_ascii=False))
    print(json.dumps({"out": args.out, "duration": ep["duration"], "plies": len(ep["plies"]), "pieces": len(ep["pieces"]), "shots": len(ep["shots"])}))


if __name__ == "__main__":
    main()
