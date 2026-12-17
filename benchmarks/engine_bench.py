"""Engine benchmark: node budgets x game phases, plus time-control allocation probe.

Run on an otherwise idle machine (results are invalid if the CPU is shared).
Output: evidence/benchmarks/engine_bench.json  (+ summary table in BENCHMARK.md via docs tool)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import chess
import chess.engine

from chess_engine import hardware, install
from chess_engine.match import syzygy_path
from chess_engine.uci_engine import Engine

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "evidence" / "benchmarks" / "engine_bench.json"

POSITIONS = {
    "opening": [
        ("Sicilian Najdorf 6.Bg5", "rnbqkb1r/1p2pppp/p2p1n2/6B1/3NP3/2N5/PPP2PPP/R2QKB1R b KQkq - 1 6"),
        ("Ruy Lopez Closed 9.h3", "r1bq1rk1/2p1bppp/p1np1n2/1p2p3/4P3/1BP2N1P/PP1P1PP1/RNBQR1K1 b - - 0 9"),
        ("QGD Orthodox", "rnbq1rk1/ppp1bppp/4pn2/3p2B1/2PP4/2N1PN2/PP3PPP/R2QKB1R b KQ - 1 6"),
    ],
    "middlegame": [
        ("Kiwipete-like tactical", "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"),
        ("Opposite castling attack", "r1b2rk1/pp1nqppp/2p1p3/3p4/2PP4/2NBPN2/PPQ2PPP/R3K2R w KQ - 0 10"),
        ("Isolated queen pawn", "r1bq1rk1/pp2bppp/2n1pn2/3p4/3P4/2NB1N2/PP3PPP/R1BQ1RK1 w - - 0 10"),
    ],
    "endgame": [
        ("Rook endgame (Lucena-type)", "1K1k4/1P6/8/8/8/8/r7/2R5 w - - 0 1"),
        ("Bishop vs knight", "8/5k2/3p2p1/2pPn2p/2P4P/4B1P1/5K2/8 w - - 0 40"),
        ("Pawn race", "8/8/1p6/8/8/6P1/k6K/8 w - - 0 1"),
    ],
}

BUDGETS = [100_000, 1_000_000, 5_000_000, 10_000_000, 30_000_000, 50_000_000, 100_000_000, 300_000_000]
TIME_CONTROLS = [("10+5", 600, 5), ("15+10", 900, 10), ("30+15", 1800, 15), ("60+30", 3600, 30), ("90+30", 5400, 30)]


def run(budgets=BUDGETS, tcs=TIME_CONTROLS, threads=None, hash_mb=1024) -> dict:
    res = hardware.recommend_resources()
    threads = threads or res["threads"]
    opts = {"Threads": threads, "Hash": hash_mb, "UCI_ShowWDL": True, "Skill Level": 20, "UCI_LimitStrength": False}
    tb = syzygy_path()
    if tb:
        opts["SyzygyPath"] = tb
    out = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "hardware": hardware.snapshot(),
           "engine": install.verify(), "options": opts, "node_budgets": [], "time_controls": []}
    eng = Engine("bench", opts, ROOT / "work" / "bench.uci.log")
    try:
        for phase, plist in POSITIONS.items():
            for name, fen in plist:
                board = chess.Board(fen)
                prev_best = None
                for n in budgets:
                    eng.engine.configure({"Clear Hash": None}) if "Clear Hash" in eng.engine.options else None
                    eng.new_game()
                    line = eng.search(board, chess.engine.Limit(nodes=n))[0]
                    best = line["pv_san"][0] if line["pv_san"] else None
                    row = {"phase": phase, "position": name, "fen": fen, "budget_nodes": n, "best": best,
                           "changed_vs_prev_budget": (prev_best is not None and best != prev_best), **line}
                    prev_best = best
                    out["node_budgets"].append(row)
                    print(f"{phase:10s} {name[:28]:28s} {n:>11,} d{row['depth']:>3} sd{row['seldepth']:>3} "
                          f"{row['wall_s']:7.2f}s {row['nps'] or 0:>10,}nps best={best} "
                          f"cp={row.get('score_mover_cp')}", flush=True)
                    OUT.parent.mkdir(parents=True, exist_ok=True)
                    OUT.write_text(json.dumps(out, indent=1))
        # Time-control probe: how long / how deep the engine's own time manager thinks
        # on move 15 of a fresh game with a full clock (one middlegame position).
        name, fen = POSITIONS["middlegame"][1]
        board = chess.Board(fen)
        for label, base, inc in tcs:
            eng.new_game()
            mv, info, wall = eng.play(board, chess.engine.Limit(white_clock=base, black_clock=base,
                                                              white_inc=inc, black_inc=inc))
            row = {"time_control": label, "position": name, "think_s": round(wall, 2), "depth": info.get("depth"),
                   "seldepth": info.get("seldepth"), "nodes": info.get("nodes"), "nps": info.get("nps"),
                   "move": board.san(mv), "estimated_game_wall_h_per_side": None}
            # A 60-move game spends roughly this per move on average for the side (engine TM is
            # front-loaded); report the measured single-move value, not an extrapolated promise.
            out["time_controls"].append(row)
            print(f"TC {label:6s} think {wall:7.1f}s depth {row['depth']} nodes {row['nodes']:,} move {row['move']}",
                  flush=True)
            OUT.write_text(json.dumps(out, indent=1))
    finally:
        eng.close()
    out["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    OUT.write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    quick = "--quick" in sys.argv
    run(budgets=BUDGETS[:3] if quick else BUDGETS, tcs=TIME_CONTROLS[:1] if quick else TIME_CONTROLS)
