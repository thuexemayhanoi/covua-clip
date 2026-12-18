"""Post-game review with Stockfish MultiPV. Produces per-ply evidence used by the
commentary, the selection engine and the video (key moments, arrows, eval bar).

Labels are derived only from measured numbers (win% from engine scores) and board facts
(tactics.detect). Thresholds are documented in docs/ENGINE_REPORT.md.

    python -m chess_analysis.analyze --game GAME_ID [--nodes 1500000] [--multipv 3]
    python -m chess_analysis.analyze --pgn file.pgn --index 1 --id HIST_OPERA
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import time
from pathlib import Path

import chess
import chess.engine
import chess.pgn

from chess_engine import install, modes
from chess_engine.uci_engine import Engine
from chess_engine.match import syzygy_path
from chess_analysis import tactics

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence" / "analysis"

THRESH = {"inaccuracy": 5.0, "mistake": 10.0, "blunder": 15.0, "only_move_gap": 15.0, "brilliant_max_loss": 2.0}


def win_pct(cp: int | None, mate: int | None) -> float:
    """Win% for the side the score is relative to (logistic model used by Lichess)."""
    if mate is not None:
        return 100.0 if mate > 0 else 0.0
    if cp is None:
        return 50.0
    return 50 + 50 * (2 / (1 + math.exp(-0.00368208 * cp)) - 1)


def mate_after(white_mate: int | None, mover_white: bool) -> tuple[int | None, str | None]:
    """Mate count for the position AFTER a move, from a score searched BEFORE it.

    Engine scores (analysis `white_mate_after`, game-record `mate_white`) come from the position before the move, so
    "mate N" for the side that just moved still counts that move. Returns (white-POV moves left for the mating side,
    None) or (None, "w"/"b") when the move itself delivered mate."""
    if white_mate is None:
        return None, None
    if mover_white and white_mate > 0:
        left = white_mate - 1
    elif not mover_white and white_mate < 0:
        left = white_mate + 1
    else:
        return white_mate, None          # the mover is the one being mated: the count is already the opponent's
    if left == 0:
        return None, "w" if mover_white else "b"
    return left, None


def _score(info: dict, pov: chess.Color) -> tuple[int | None, int | None]:
    sc = info.get("score")
    if sc is None:
        return None, None
    p = sc.pov(pov)
    return p.score(mate_score=100000), p.mate()


def classify(loss: float, best: bool, only_move: bool, motifs: list[dict], wp_before: float, wp_after: float) -> tuple[str, dict]:
    ev = {"wp_loss": round(loss, 2), "wp_before": round(wp_before, 1), "wp_after": round(wp_after, 1)}
    types = {m["type"] for m in motifs}
    if "checkmate" in types:
        return "mate", ev
    if loss >= THRESH["blunder"]:
        return "blunder", ev
    if loss >= THRESH["mistake"]:
        return "mistake", ev
    if loss >= THRESH["inaccuracy"]:
        return "inaccuracy", ev
    if "sacrifice" in types and loss <= THRESH["brilliant_max_loss"] and wp_after >= 50 and wp_before < 97:
        ev["rule"] = "sacrifice that is (near-)best and keeps >=50% win chance"
        return "brilliant", ev
    if only_move and best:
        ev["rule"] = f"second-best line loses >= {THRESH['only_move_gap']} win% points"
        return "great", ev
    return ("best" if best else "good"), ev


def analyze_moves(start_fen: str, ucis: list[str], *, nodes: int, multipv: int, critical_nodes: int, book_plies: int = 0,
                  game_id: str = "", verbose: bool = True, decisive_nodes: int = 0) -> dict:
    """decisive_nodes > critical_nodes: a critical position whose shallow search already shows a blunder-sized loss,
    an only move or a forced mate is searched again at this budget (Season 01: 40 M nodes)."""
    mode = modes.get("deep_analysis")
    from chess_engine.match import syzygy_path
    opts = mode.uci_options(syzygy_path())
    opts.pop("MultiPV", None)  # set per search
    opts["Threads"] = max(1, opts.get("Threads", 1))
    log = ROOT / "evidence" / "uci_logs" / f"analysis_{game_id}.log"
    eng = Engine("analysis", opts, log)
    board = chess.Board(start_fen)
    plies = []
    t_start = time.time()
    try:
        for i, u in enumerate(ucis):
            mv = chess.Move.from_uci(u)
            assert mv in board.legal_moves, f"illegal {u} at ply {i + 1}"
            me = board.turn
            san = board.san(mv)
            entry = {"ply": i + 1, "san": san, "uci": u, "side": "white" if me else "black", "fen_before": board.fen()}
            motifs = tactics.detect(board, mv)
            if board.is_game_over():
                break
            lines = eng.search(board, chess.engine.Limit(nodes=nodes), multipv=multipv)
            best = lines[0]
            best_cp, best_mate = best.get("score_mover_cp"), best.get("mate_mover")
            wp_best = win_pct(best_cp, best_mate)
            played_line = next((ln for ln in lines if ln["pv_uci"] and ln["pv_uci"][0] == u), None)
            if played_line is None:
                info = eng.engine.analyse(board, chess.engine.Limit(nodes=nodes), root_moves=[mv], info=chess.engine.INFO_ALL)
                pcp, pmate = _score(info, me)
                ppv = [m.uci() for m in info.get("pv", [])]
            else:
                pcp, pmate, ppv = played_line.get("score_mover_cp"), played_line.get("mate_mover"), played_line["pv_uci"]
            motifs += tactics.line_motifs(board, mv, ppv)
            wp_played = win_pct(pcp, pmate)
            loss = max(0.0, wp_best - wp_played)
            second = lines[1] if len(lines) > 1 else None
            gap = wp_best - win_pct(second.get("score_mover_cp"), second.get("mate_mover")) if second else 0.0
            critical = loss >= THRESH["mistake"] or gap >= THRESH["only_move_gap"] or any(m["type"] in ("sacrifice", "fork", "skewer", "double_check", "deflection") for m in motifs)
            deep = None
            if critical and critical_nodes > nodes:
                decisive = decisive_nodes > critical_nodes and (loss >= THRESH["blunder"] or gap >= THRESH["only_move_gap"]
                                                                or best_mate is not None)
                budget = decisive_nodes if decisive else critical_nodes
                deep_lines = eng.search(board, chess.engine.Limit(nodes=budget), multipv=2)
                deep = {"nodes": budget, "tier": "decisive" if decisive else "critical", "best_san": deep_lines[0]["pv_san"][:1], "cp": deep_lines[0].get("score_mover_cp"),
                        "mate": deep_lines[0].get("mate_mover"), "depth": deep_lines[0].get("depth"), "pv_san": deep_lines[0]["pv_san"][:10]}
                # trust the deeper search for the reference value when it disagrees
                wp_best_deep = win_pct(deep["cp"], deep["mate"])
                if deep_lines[0]["pv_uci"] and deep_lines[0]["pv_uci"][0] == u:
                    loss = 0.0
                else:
                    loss = max(0.0, min(loss, wp_best_deep - wp_played) if wp_best_deep >= wp_played else 0.0)
            board_after = board.copy(stack=False)
            board_after.push(mv)
            hanging = tactics.hanging_after(board_after, me) if loss >= THRESH["mistake"] else []
            is_best = best["pv_uci"][:1] == [u]
            label, lev = classify(loss, is_best, gap >= THRESH["only_move_gap"], motifs, wp_best, wp_played)
            if i < book_plies:
                label = "book"
            entry.update({
                "best_san": best["pv_san"][0] if best["pv_san"] else None, "best_uci": best["pv_uci"][0] if best["pv_uci"] else None,
                "best_pv_san": best["pv_san"][:10], "played_pv": ppv[:10],
                "lines": [{"rank": ln["rank"], "san": ln["pv_san"][0] if ln["pv_san"] else None, "pv_san": ln["pv_san"][:8],
                           "cp": ln.get("score_mover_cp"), "mate": ln.get("mate_mover"), "wdl_white": ln.get("wdl_white")} for ln in lines],
                "depth": best.get("depth"), "seldepth": best.get("seldepth"), "nodes": best.get("nodes"),
                "cp_best_mover": best_cp, "mate_best_mover": best_mate, "cp_played_mover": pcp, "mate_played_mover": pmate,
                "wp_best": round(wp_best, 2), "wp_played": round(wp_played, 2), "wp_loss": round(loss, 2), "second_gap": round(gap, 2),
                "label": label, "label_evidence": lev, "motifs": motifs, "hanging_after": hanging, "deep": deep,
                "white_cp_after": (pcp if me else (-pcp if pcp is not None else None)), "white_mate_after": (pmate if me else (-pmate if pmate is not None else None)),
            })
            plies.append(entry)
            if verbose:
                mtag = ",".join(m["type"] for m in motifs)
                print(f"  ply {i + 1:3d} {san:8s} best={entry['best_san']:8s} loss={loss:5.1f} {label:10s} {mtag}", flush=True)
            board.push(mv)
    finally:
        eng.close()
    final = {"result_board": board.result(claim_draw=True), "is_checkmate": board.is_checkmate(), "final_fen": board.fen()}
    return {"plies": plies, "final": final, "seconds": round(time.time() - t_start, 1),
            "engine": install.verify()["engine"], "settings": {"nodes": nodes, "multipv": multipv, "critical_nodes": critical_nodes, "decisive_nodes": decisive_nodes,
                                                                 "syzygy": syzygy_path() is not None, "thresholds": THRESH}}


def summary(an: dict) -> dict:
    by_side = {"white": {}, "black": {}}
    for p in an["plies"]:
        d = by_side[p["side"]]
        d[p["label"]] = d.get(p["label"], 0) + 1
    acc = {}
    for side in ("white", "black"):
        losses = [p["wp_loss"] for p in an["plies"] if p["side"] == side and p["label"] != "book"]
        # accuracy proxy (Lichess-style curve) - reported as a measurement, not a rating
        acc[side] = round(sum(max(0.0, min(100.0, 103.1668 * math.exp(-0.04354 * l) - 3.1669)) for l in losses) / len(losses), 1) if losses else None
    swings = sorted(an["plies"], key=lambda p: -p["wp_loss"])[:5]
    motifs = {}
    for p in an["plies"]:
        for m in p["motifs"]:
            motifs[m["type"]] = motifs.get(m["type"], 0) + 1
    return {"labels": by_side, "accuracy_proxy": acc, "top_swings": [{"ply": p["ply"], "san": p["san"], "loss": p["wp_loss"], "best": p["best_san"]} for p in swings],
            "motif_counts": motifs}


def players_meta(rec: dict) -> dict:
    """Facts about an engine game's players for the commentary fact sheet (no strength claims)."""
    w, b = rec.get("white") or {}, rec.get("black") or {}
    out = {"event": rec.get("event", ""), "round": rec.get("round", "")}
    if rec.get("opening"):
        out["opening"] = f'{rec["opening"].get("name", "")} ({rec["opening"].get("eco", "")})'
    def spoken(n: int) -> str:            # TTS-safe: no digit grouping separators
        return f"{n // 1_000_000} triệu" if n % 1_000_000 == 0 else f"{n // 1000} nghìn" if n % 1000 == 0 else str(n)
    if w.get("nodes") and b.get("nodes"):
        out["players_note"] = (f"Hai đấu sĩ hư cấu, cùng engine Stockfish 19. Trắng ({w.get('name')}) được {spoken(w['nodes'])} nút mỗi nước, "
                               f"Đen ({b.get('name')}) được {spoken(b['nodes'])} nút mỗi nước. Khác biệt duy nhất là ngân sách tính "
                               "và bộ khai cuộc; không có Elo nào được đo.")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game")
    ap.add_argument("--pgn")
    ap.add_argument("--index", type=int, default=0)
    ap.add_argument("--id")
    ap.add_argument("--nodes", type=int, default=1_500_000)
    ap.add_argument("--critical-nodes", type=int, default=8_000_000)
    ap.add_argument("--decisive-nodes", type=int, default=0)
    ap.add_argument("--multipv", type=int, default=3)
    a = ap.parse_args()
    if a.game:
        rec = json.loads((ROOT / "evidence" / "games" / f"{a.game}.json").read_text())
        played = [m for m in rec["moves"] if not m.get("not_played_flag_fell")]
        start, ucis, gid = rec["start_fen"], [m["uci"] for m in played], a.game
        book = sum(1 for m in played if m.get("book"))
        meta = {"white": rec["white"]["name"], "black": rec["black"]["name"], "result": rec.get("result"), "termination": rec.get("termination"),
                "record_sha256": rec.get("record_sha256")}
        meta.update(players_meta(rec))
    else:
        with open(a.pgn) as f:
            for _ in range(a.index + 1):
                g = chess.pgn.read_game(f)
        start, ucis, gid, book = g.board().fen(), [m.uci() for m in g.mainline_moves()], a.id or f"PGN{a.index}", 0
        site = g.headers.get("Site", "").replace("?", "").strip()
        year = g.headers.get("Date", "")[:4].replace("?", "")
        meta = {"white": g.headers.get("White"), "black": g.headers.get("Black"), "result": g.headers.get("Result"), "event": g.headers.get("Event"),
                "site": site, "year": year, "white_sub": g.headers.get("Event", ""), "black_sub": ", ".join(x for x in (site, year) if x),
                "source": "PGN lịch sử (biên bản nước đi, phạm vi công cộng)"}
    an = analyze_moves(start, ucis, nodes=a.nodes, multipv=a.multipv, critical_nodes=a.critical_nodes, book_plies=book, game_id=gid,
                       decisive_nodes=a.decisive_nodes)
    an.update({"game_id": gid, "meta": meta, "start_fen": start, "moves": ucis, "date": dt.datetime.now().isoformat(timespec="seconds")})
    an["summary"] = summary(an)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{gid}.json").write_text(json.dumps(an, ensure_ascii=False, indent=1))
    print(json.dumps(an["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()
