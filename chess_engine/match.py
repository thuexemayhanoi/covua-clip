"""Engine-vs-engine match runner.

- Two independent Stockfish processes (own hash, own threads, no shared search state, ponder off).
- Real clocks: thinking wall-time is subtracted, increment added; flag fall = time forfeit.
- Opening phase can be a fixed book line (player repertoire); those plies are marked book=True.
- Every ply is checkpointed to work/games/<id>.state.json -> `resume` continues after a crash.
- Final record (JSON + PGN) carries a SHA-256 over the canonical move list.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path

import chess
import chess.engine
import chess.pgn

from . import install, modes
from .uci_engine import Engine, score_fields

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work" / "games"
RECORDS = ROOT / "evidence" / "games"
SYZYGY = ROOT / ".cache" / "syzygy" / "tb"


def syzygy_path() -> str | None:
    if SYZYGY.exists() and any(SYZYGY.glob("*.rtbw")):
        return str(SYZYGY)
    return None


def canonical_sha(moves: list[dict], start_fen: str) -> str:
    core = {"start_fen": start_fen, "moves": [m["uci"] for m in moves]}
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()


def _atomic_write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    os.replace(tmp, path)


def termination(board: chess.Board) -> tuple[str, str] | None:
    """Automatic endings (no claim needed) and claimable draws, which an engine match arbiter
    applies on the engines' behalf (as in TCEC/CCC). Distinguished in the reason text."""
    oc = board.outcome(claim_draw=False)
    if oc is not None:
        reason = {
            chess.Termination.CHECKMATE: "checkmate",
            chess.Termination.STALEMATE: "stalemate",
            chess.Termination.INSUFFICIENT_MATERIAL: "dead position (insufficient material)",
            chess.Termination.FIVEFOLD_REPETITION: "fivefold repetition (automatic)",
            chess.Termination.SEVENTYFIVE_MOVES: "75-move rule (automatic)",
        }.get(oc.termination, oc.termination.name.lower())
        return oc.result(), reason
    if board.can_claim_threefold_repetition():
        return "1/2-1/2", "threefold repetition (claimed by arbiter)"
    if board.can_claim_fifty_moves():
        return "1/2-1/2", "50-move rule (claimed by arbiter)"
    return None


def time_control(rec: dict) -> str:
    """The budget each side really searched with, by the same rule play() uses for 'go' (player nodes, else mode
    nodes). A player override used to be hidden behind the mode default (an 800k-node White shown as 100k)."""
    mode = rec["mode"]
    budgets = [(rec.get(s) or {}).get("nodes") or mode.get("nodes") for s in ("white", "black")]
    if mode.get("base_s") is None and all(budgets) and budgets[0] != budgets[1]:
        return f"White {budgets[0]:,} / Black {budgets[1]:,} nodes/move"
    return mode["time_control"]


def to_pgn(rec: dict) -> str:
    g = chess.pgn.Game()
    g.headers["Event"] = rec.get("event", "Chess Arena 3D")
    g.headers["Site"] = "covua-clip (engine match)"
    g.headers["Date"] = rec["date"].replace("-", ".")
    g.headers["Round"] = str(rec.get("round", "1"))
    g.headers["White"] = rec["white"]["name"]
    g.headers["Black"] = rec["black"]["name"]
    g.headers["Result"] = rec.get("result", "*")
    g.headers["TimeControl"] = time_control(rec)
    g.headers["Termination"] = rec.get("termination", "")
    if rec["start_fen"] != chess.STARTING_FEN:
        g.headers["FEN"] = rec["start_fen"]
        g.headers["SetUp"] = "1"
    node = g
    board = chess.Board(rec["start_fen"])
    for m in rec["moves"]:
        mv = chess.Move.from_uci(m["uci"])
        node = node.add_variation(mv)
        if not m.get("book"):
            sc = m.get("score_white_cp")
            parts = []
            if m.get("mate_white") is not None:
                parts.append(f"M{m['mate_white']}")
            elif sc is not None:
                parts.append(f"{sc/100:+.2f}")
            parts.append(f"d{m.get('depth')}")
            parts.append(f"{m.get('think_s', 0):.1f}s")
            node.comment = "/".join(parts)
        else:
            node.comment = "book"
        board.push(mv)
    out = io.StringIO()
    g.accept(chess.pgn.FileExporter(out))
    return out.getvalue()


def play_game(game_id: str, white: dict, black: dict, mode_name: str = "fast", book_uci: list[str] | None = None,
              start_fen: str = chess.STARTING_FEN, event: str = "Chess Arena 3D", round_: str = "1",
              max_plies: int = 600, resume: bool = True, verbose: bool = True) -> dict:
    """white/black: player profile dicts (name, id, optional 'nodes' budget override)."""
    mode = modes.get(mode_name)
    state_path = WORK / f"{game_id}.state.json"
    uci_log = WORK / f"{game_id}.uci.log"
    book_uci = book_uci or []

    if resume and state_path.exists():
        rec = json.loads(state_path.read_text())
        if rec.get("finished"):
            return rec
        rec.setdefault("resumed_at_ply", []).append(len(rec["moves"]))
    else:
        rec = {
            "game_id": game_id, "event": event, "round": round_, "date": dt.date.today().isoformat(),
            "white": white, "black": black, "mode": mode.describe(), "start_fen": start_fen,
            "book_uci": book_uci, "moves": [], "clock": {"white": mode.base_s, "black": mode.base_s},
            "engine_manifest": install.verify(), "syzygy": syzygy_path() is not None, "finished": False,
        }
    board = chess.Board(rec["start_fen"])
    for m in rec["moves"]:
        board.push(chess.Move.from_uci(m["uci"]))

    opts = mode.uci_options(syzygy_path())
    engines = {
        chess.WHITE: Engine(f"{game_id}-white", opts, uci_log),
        chess.BLACK: Engine(f"{game_id}-black", opts, uci_log),
    }
    rec["processes"] = {"white_pid": engines[chess.WHITE].pid, "black_pid": engines[chess.BLACK].pid,
                        "independent": engines[chess.WHITE].pid != engines[chess.BLACK].pid,
                        "options_applied": engines[chess.WHITE].options}
    for e in engines.values():
        e.new_game()
    try:
        while True:
            end = termination(board)
            if end:
                rec["result"], rec["termination"] = end
                break
            ply = len(rec["moves"])
            if ply >= max_plies:
                rec["result"], rec["termination"] = "1/2-1/2", f"adjudicated: ply limit {max_plies}"
                break
            side = "white" if board.turn == chess.WHITE else "black"
            prof = white if board.turn == chess.WHITE else black
            fen_before = board.fen()
            entry = {"ply": ply + 1, "move_number": board.fullmove_number, "side": side, "fen_before": fen_before}
            if ply < len(book_uci):
                mv = chess.Move.from_uci(book_uci[ply])
                if mv not in board.legal_moves:
                    raise ValueError(f"illegal book move {book_uci[ply]} at ply {ply + 1}")
                entry.update(book=True, think_s=0.0)
            else:
                nodes = prof.get("nodes") or mode.nodes
                if nodes:
                    limit = chess.engine.Limit(nodes=nodes)
                else:
                    c = rec["clock"]
                    limit = chess.engine.Limit(white_clock=max(c["white"], 0.05), black_clock=max(c["black"], 0.05),
                                               white_inc=mode.inc_s, black_inc=mode.inc_s)
                mv, info, wall = engines[board.turn].play(board, limit)
                pv = info.get("pv", [])
                b2 = board.copy()
                pv_san = []
                for p in pv:
                    if p not in b2.legal_moves:
                        break
                    pv_san.append(b2.san(p))
                    b2.push(p)
                entry.update(book=False, bestmove=mv.uci(), pv_uci=[p.uci() for p in pv], pv_san=pv_san,
                             depth=info.get("depth"), seldepth=info.get("seldepth"), nodes=info.get("nodes"),
                             nps=info.get("nps"), hashfull=info.get("hashfull"), tbhits=info.get("tbhits"),
                             think_s=round(wall, 3), engine_pid=engines[board.turn].pid,
                             nodes_budget=nodes)
                entry.update(score_fields(info, board.turn))
                if not nodes and mode.base_s is not None:
                    entry["clock_before_s"] = round(rec["clock"][side], 3)
                    rec["clock"][side] -= wall
                    if rec["clock"][side] < 0:
                        opp_mat = board.has_insufficient_material(not board.turn)
                        rec["result"] = "1/2-1/2" if opp_mat else ("0-1" if side == "white" else "1-0")
                        rec["termination"] = f"time forfeit ({side} flag fell)"
                        rec["moves"].append(entry)  # record the late move's search, not played
                        entry["not_played_flag_fell"] = True
                        break
                    rec["clock"][side] += mode.inc_s
                    entry["clock_after_s"] = round(rec["clock"][side], 3)
            if mv not in board.legal_moves:  # defensive: never accept an illegal move
                raise RuntimeError(f"engine produced illegal move {mv.uci()} at {fen_before}")
            entry["san"] = board.san(mv)
            entry["uci"] = mv.uci()
            entry["is_capture"] = board.is_capture(mv)
            entry["is_castling"] = board.is_castling(mv)
            entry["is_en_passant"] = board.is_en_passant(mv)
            entry["promotion"] = chess.piece_symbol(mv.promotion) if mv.promotion else None
            captured = board.piece_at(mv.to_square)
            if board.is_en_passant(mv):
                captured = chess.Piece(chess.PAWN, not board.turn)
            entry["captured"] = captured.symbol() if captured else None
            entry["moved_piece"] = board.piece_at(mv.from_square).symbol()
            board.push(mv)
            entry["fen_after"] = board.fen()
            entry["gives_check"] = board.is_check()
            rec["moves"].append(entry)
            _atomic_write(state_path, rec)
            if verbose:
                tag = "book" if entry.get("book") else f"d{entry.get('depth')} {entry.get('score_white_cp')}"
                print(f"  {game_id} ply {entry['ply']:3d} {side:5s} {entry['san']:8s} {tag}", flush=True)
    finally:
        for e in engines.values():
            e.close()

    played = [m for m in rec["moves"] if not m.get("not_played_flag_fell")]
    rec["plies"] = len(played)
    rec["record_sha256"] = canonical_sha(played, rec["start_fen"])
    rec["uci_log"] = str(uci_log.relative_to(ROOT))
    rec["uci_log_sha256"] = install.sha256(uci_log) if uci_log.exists() else None
    rec["finished"] = True
    rec["pgn"] = to_pgn({**rec, "moves": played})
    _atomic_write(state_path, rec)
    RECORDS.mkdir(parents=True, exist_ok=True)
    _atomic_write(RECORDS / f"{game_id}.json", rec)
    (RECORDS / f"{game_id}.pgn").write_text(rec["pgn"])
    return rec


def pending_games() -> list[str]:
    if not WORK.exists():
        return []
    out = []
    for p in sorted(WORK.glob("*.state.json")):
        d = json.loads(p.read_text())
        if not d.get("finished"):
            out.append(d["game_id"])
    return out


def resume_game(game_id: str) -> dict:
    d = json.loads((WORK / f"{game_id}.state.json").read_text())
    return play_game(game_id, d["white"], d["black"], mode_name=d["mode"]["name"], book_uci=d.get("book_uci"),
                     start_fen=d["start_fen"], event=d.get("event", ""), round_=d.get("round", "1"), resume=True)
