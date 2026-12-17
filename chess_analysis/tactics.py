"""Evidence-based tactical motif detection on real board states.

Every label returns the concrete squares/pieces that justify it, so commentary can only
mention a fork, pin, skewer or sacrifice that the position actually contains.
"""
from __future__ import annotations

import chess

VALUE = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 100}
NAME_VI = {chess.PAWN: "Tốt", chess.KNIGHT: "Mã", chess.BISHOP: "Tượng", chess.ROOK: "Xe", chess.QUEEN: "Hậu", chess.KING: "Vua"}


def sq(s: int) -> str:
    return chess.square_name(s)


def see(board: chess.Board, square: int, side: chess.Color) -> int:
    """Static exchange on `square` with `side` capturing first, played with real legal captures
    (handles pins and x-rays). Returns net material gain for `side` in pawn units (>= 0 if it can stand pat)."""
    b = board.copy(stack=False)
    if b.turn != side:
        b.push(chess.Move.null()) if not b.is_check() else None
        if b.turn != side:
            return 0
    gains = []
    target = b.piece_at(square)
    if target is None:
        return 0
    captured_val = VALUE[target.piece_type]
    while True:
        caps = [m for m in b.legal_moves if m.to_square == square and b.piece_at(m.from_square)]
        if not caps:
            break
        m = min(caps, key=lambda m: VALUE[b.piece_at(m.from_square).piece_type])
        attacker_val = VALUE[b.piece_at(m.from_square).piece_type]
        gains.append(captured_val)
        captured_val = attacker_val
        b.push(m)
        if len(gains) > 12:
            break
    # negamax back-propagation: each side may stop capturing
    score = 0
    for g in reversed(gains):
        score = max(0, g - score)
    return score


def _ray_pieces(board: chess.Board, frm: int, step_file: int, step_rank: int) -> list[int]:
    out = []
    f, r = chess.square_file(frm), chess.square_rank(frm)
    while True:
        f += step_file; r += step_rank
        if not (0 <= f < 8 and 0 <= r < 8):
            break
        s = chess.square(f, r)
        if board.piece_at(s):
            out.append(s)
            if len(out) == 2:
                break
    return out


def detect(board_before: chess.Board, move: chess.Move) -> list[dict]:
    """Motifs created by `move` (played from board_before). Each has type + evidence."""
    motifs: list[dict] = []
    me = board_before.turn
    them = not me
    piece = board_before.piece_at(move.from_square)
    after = board_before.copy(stack=False)
    is_capture = after.is_capture(move)
    captured = after.piece_at(move.to_square)
    if after.is_en_passant(move):
        captured = chess.Piece(chess.PAWN, them)
    after.push(move)
    to = move.to_square
    moved = after.piece_at(to)

    if after.is_checkmate():
        ksq = after.king(them)
        ev = {"king": sq(ksq), "by": sq(to), "piece": NAME_VI[moved.piece_type]}
        motifs.append({"type": "checkmate", "evidence": ev})
        back = chess.square_rank(ksq) in (0, 7)
        if back:
            esc = [s for s in chess.SquareSet(chess.BB_KING_ATTACKS[ksq])
                   if chess.square_rank(s) != chess.square_rank(ksq)]
            blocked = [s for s in esc if after.piece_at(s) and after.piece_at(s).color == them]
            if esc and len(blocked) == len(esc) and moved.piece_type in (chess.ROOK, chess.QUEEN) and chess.square_rank(to) == chess.square_rank(ksq):
                motifs.append({"type": "back_rank_mate", "evidence": {"king": sq(ksq), "blockers": [sq(s) for s in blocked], "by": sq(to)}})
        if moved.piece_type == chess.KNIGHT:
            neigh = chess.SquareSet(chess.BB_KING_ATTACKS[ksq])
            if all(after.piece_at(s) and after.piece_at(s).color == them for s in neigh):
                motifs.append({"type": "smothered_mate", "evidence": {"king": sq(ksq), "knight": sq(to)}})
    if after.is_check():
        checkers = list(after.checkers())
        if len(checkers) >= 2:
            motifs.append({"type": "double_check", "evidence": {"checkers": [sq(s) for s in checkers], "king": sq(after.king(them))}})
        disc = [s for s in checkers if s != to]
        if disc:
            motifs.append({"type": "discovered_check", "evidence": {"revealed": [sq(s) for s in disc], "moved_from": sq(move.from_square), "king": sq(after.king(them))}})
    else:
        # discovered attack on a valuable piece (queen/rook) by a line piece behind the mover
        for s in chess.SquareSet(after.occupied_co[me]):
            if s == to:
                continue
            p = after.piece_at(s)
            if p.piece_type not in (chess.BISHOP, chess.ROOK, chess.QUEEN):
                continue
            new = chess.SquareSet(after.attacks(s)) - chess.SquareSet(board_before.attacks(s))
            for t in new:
                tp = after.piece_at(t)
                if tp and tp.color == them and tp.piece_type in (chess.QUEEN, chess.ROOK) and VALUE[tp.piece_type] > VALUE[p.piece_type] - 1:
                    motifs.append({"type": "discovered_attack", "evidence": {"revealed": sq(s), "target": sq(t), "target_piece": NAME_VI[tp.piece_type], "moved_from": sq(move.from_square)}})
                    break

    # fork: the moved piece attacks >= 2 valuable or undefended enemy pieces
    targets = []
    for t in chess.SquareSet(after.attacks(to)):
        tp = after.piece_at(t)
        if not tp or tp.color != them:
            continue
        undefended = not after.attackers(them, t)
        if tp.piece_type == chess.KING or VALUE[tp.piece_type] > VALUE[moved.piece_type] or (undefended and tp.piece_type != chess.PAWN):
            targets.append((t, tp))
    if len(targets) >= 2 and see(after, to, them) == 0:
        motifs.append({"type": "fork", "evidence": {"by": sq(to), "piece": NAME_VI[moved.piece_type],
                                                    "targets": [{"square": sq(t), "piece": NAME_VI[p.piece_type]} for t, p in targets]}})

    # absolute pin created by the moved piece
    for s in chess.SquareSet(after.occupied_co[them]):
        if after.is_pinned(them, s) and not board_before.is_pinned(them, s):
            mask = chess.SquareSet(after.pin(them, s))
            if to in mask:
                p = after.piece_at(s)
                motifs.append({"type": "pin", "evidence": {"pinned": sq(s), "pinned_piece": NAME_VI[p.piece_type], "by": sq(to), "to_king": sq(after.king(them))}})
    # relative pin created by the moved slider: lesser enemy piece in front of an enemy queen/rook on the same line
    if moved.piece_type in (chess.BISHOP, chess.ROOK, chess.QUEEN):
        steps = []
        if moved.piece_type in (chess.ROOK, chess.QUEEN):
            steps += [(1, 0), (-1, 0), (0, 1), (0, -1)]
        if moved.piece_type in (chess.BISHOP, chess.QUEEN):
            steps += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
        for df, dr in steps:
            f, r = chess.square_file(to) + df, chess.square_rank(to) + dr
            seen = []
            while 0 <= f < 8 and 0 <= r < 8 and len(seen) < 2:
                t = chess.square(f, r)
                if after.piece_at(t):
                    seen.append(t)
                f, r = f + df, r + dr
            if len(seen) == 2:
                a_, b_ = after.piece_at(seen[0]), after.piece_at(seen[1])
                if (a_.color == them and b_.color == them and a_.piece_type != chess.KING and b_.piece_type in (chess.QUEEN, chess.ROOK)
                        and VALUE[b_.piece_type] > VALUE[a_.piece_type] and not any(m["type"] == "pin" and m["evidence"]["pinned"] == sq(seen[0]) for m in motifs)):
                    motifs.append({"type": "pin", "evidence": {"pinned": sq(seen[0]), "pinned_piece": NAME_VI[a_.piece_type], "by": sq(to),
                                                               "behind": sq(seen[1]), "behind_piece": NAME_VI[b_.piece_type], "relative": True}})
    # the mover walked into a pin (e.g. a knight interposing against a check): own piece now absolutely pinned
    for s in chess.SquareSet(after.occupied_co[me]):
        if after.piece_at(s).piece_type != chess.KING and after.is_pinned(me, s) and (s == to or not board_before.is_pinned(me, s)):  # python-chess reports empty squares on a pin ray as pinned
            pinner = next((t for t in chess.SquareSet(after.pin(me, s)) if after.piece_at(t) and after.piece_at(t).color == them), None)
            motifs.append({"type": "pin", "evidence": {"pinned": sq(s), "pinned_piece": NAME_VI[after.piece_at(s).piece_type],
                                                       "by": sq(pinner) if pinner is not None else None, "to_king": sq(after.king(me)), "self": True}})

    # skewer: slider hits a valuable piece with a lesser enemy piece behind it on the same ray
    if moved.piece_type in (chess.BISHOP, chess.ROOK, chess.QUEEN):
        dirs = []
        if moved.piece_type in (chess.ROOK, chess.QUEEN):
            dirs += [(1, 0), (-1, 0), (0, 1), (0, -1)]
        if moved.piece_type in (chess.BISHOP, chess.QUEEN):
            dirs += [(1, 1), (1, -1), (-1, 1), (-1, -1)]
        for df, dr in dirs:
            ray = _ray_pieces(after, to, df, dr)
            if len(ray) == 2:
                a, b = after.piece_at(ray[0]), after.piece_at(ray[1])
                # a skewer only works if the skewering piece survives: one that is simply won (e.g. 16.Qb8+ Nxb8 in
                # the Opera game) is a sacrifice/deflection, not a skewer
                if (a.color == them and b.color == them and a.piece_type in (chess.KING, chess.QUEEN, chess.ROOK)
                        and VALUE[a.piece_type] > VALUE[b.piece_type] and b.piece_type != chess.PAWN and see(after, to, them) == 0):
                    motifs.append({"type": "skewer", "evidence": {"by": sq(to), "front": sq(ray[0]), "front_piece": NAME_VI[a.piece_type], "behind": sq(ray[1]), "behind_piece": NAME_VI[b.piece_type]}})

    # sacrifice: the moved piece can be won by exchange on its square, and it gave up more than it took
    gain_now = VALUE[captured.piece_type] if (is_capture and captured) else 0
    if not after.is_checkmate():
        loss = see(after, to, them) if after.turn == them else 0
        if loss >= 2 and loss > gain_now:
            motifs.append({"type": "sacrifice", "evidence": {"square": sq(to), "piece": NAME_VI[moved.piece_type],
                                                             "material_offered": loss - gain_now, "captured_now": gain_now}})
    if move.promotion:
        motifs.append({"type": "underpromotion" if move.promotion != chess.QUEEN else "promotion",
                       "evidence": {"square": sq(to), "to": NAME_VI[move.promotion]}})
    if board_before.is_en_passant(move):
        motifs.append({"type": "en_passant", "evidence": {"square": sq(to)}})
    if board_before.is_castling(move):
        motifs.append({"type": "castling", "evidence": {"side": "king" if board_before.is_kingside_castling(move) else "queen"}})
    if any(m["type"] == "checkmate" for m in motifs):
        # on a mating move, geometric forks/pins/skewers are irrelevant: the game is over
        motifs = [m for m in motifs if m["type"] not in ("fork", "pin", "skewer", "discovered_attack")]
    return motifs


def line_motifs(board_before: chess.Board, move: chess.Move, pv_uci: list[str]) -> list[dict]:
    """Motifs that need the engine's continuation (the played line, starting with `move`).

    deflection: the move offers a piece (with check, or en prise), the reply captures it with a defender X, and our
    next move in the engine line either runs through the square X just left (line cleared) or lands on a square X used
    to guard, with mate, check or a capture of a minor piece or more."""
    out: list[dict] = []
    if len(pv_uci) < 3 or pv_uci[0] != move.uci():
        return out
    me, them = board_before.turn, not board_before.turn
    b1 = board_before.copy(stack=False)
    b1.push(move)
    to = move.to_square
    took = board_before.piece_at(to)
    gain_now = VALUE[took.piece_type] if took else (1 if board_before.is_en_passant(move) else 0)
    lost = see(b1, to, them)
    offered = lost >= 2 and lost - gain_now >= 2          # a real offer, not an even trade
    reply = chess.Move.from_uci(pv_uci[1])
    if not offered or reply not in b1.legal_moves or reply.to_square != to:
        return out
    xs = reply.from_square
    xp = b1.piece_at(xs)
    if xp is None or xp.piece_type == chess.KING:
        return out
    b2 = b1.copy(stack=False)
    b2.push(reply)
    f = chess.Move.from_uci(pv_uci[2])
    if f not in b2.legal_moves or f.to_square == to:   # recapturing on the same square is an exchange
        return out
    fsan = b2.san(f)
    cap = b2.piece_at(f.to_square)
    b3 = b2.copy(stack=False)
    b3.push(f)
    strong = b3.is_checkmate() or b3.is_check() or (cap is not None and VALUE[cap.piece_type] >= 3)
    if not strong:
        return out
    between = chess.SquareSet(chess.between(f.from_square, f.to_square))
    fp = b2.piece_at(f.from_square)
    reason = None
    if fp and fp.piece_type in (chess.BISHOP, chess.ROOK, chess.QUEEN) and xs in between:
        reason = "line_cleared"
    elif xs in b1.attackers(them, f.to_square):
        reason = "guard_removed"
    if reason:
        out.append({"type": "deflection", "evidence": {"defender": sq(xs), "defender_piece": NAME_VI[xp.piece_type],
                                                       "lured_to": sq(to), "follow_up": fsan, "reason": reason,
                                                       "mate": b3.is_checkmate()}})
    return out


def hanging_after(board_after: chess.Board, color: chess.Color) -> list[dict]:
    """Pieces of `color` that the opponent (to move) can win by exchange right now."""
    out = []
    for s in chess.SquareSet(board_after.occupied_co[color]):
        p = board_after.piece_at(s)
        if p.piece_type == chess.KING:
            continue
        g = see(board_after, s, not color) if board_after.turn != color else 0
        if g >= 2:
            out.append({"square": sq(s), "piece": NAME_VI[p.piece_type], "loss": g})
    return out


def refresh(analysis_path: str) -> dict:
    """Recompute motifs of an existing analysis file (no engine search needed)."""
    import json
    from pathlib import Path
    pth = Path(analysis_path)
    an = json.loads(pth.read_text())
    counts: dict[str, int] = {}
    for p in an["plies"]:
        b = chess.Board(p["fen_before"])
        mv = chess.Move.from_uci(p["uci"])
        p["motifs"] = detect(b, mv) + line_motifs(b, mv, p.get("played_pv") or [])
        for m in p["motifs"]:
            counts[m["type"]] = counts.get(m["type"], 0) + 1
    an.setdefault("summary", {})["motif_counts"] = counts
    pth.write_text(json.dumps(an, ensure_ascii=False, indent=1))
    return counts


if __name__ == "__main__":
    import sys
    for f in sys.argv[1:]:
        print(f, refresh(f))
