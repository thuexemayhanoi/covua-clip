"""Thin, logged wrapper around python-chess UCI. One instance == one OS process.

Every UCI line sent/received is written to a per-engine transcript file, so each move in a
game record can be audited against the raw engine output.
"""
from __future__ import annotations

import logging
import time
from pathlib import Path

import chess
import chess.engine

from . import install

_UCI_LOGGER = logging.getLogger("chess.engine")


class _PidFilter(logging.Filter):
    def __init__(self, pid: int):
        super().__init__()
        self.tag = f"pid={pid}"

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        return self.tag in msg


def score_fields(info: dict, pov: chess.Color) -> dict:
    out: dict = {}
    sc = info.get("score")
    if sc is not None:
        w = sc.white()
        out["score_white_cp"] = w.score(mate_score=100000)
        out["mate_white"] = w.mate()
        p = sc.pov(pov)
        out["score_mover_cp"] = p.score(mate_score=100000)
        out["mate_mover"] = p.mate()
    wdl = info.get("wdl")
    if wdl is not None:
        ww = wdl.white()
        out["wdl_white"] = [ww.wins, ww.draws, ww.losses]
    return out


class Engine:
    def __init__(self, label: str, options: dict, log_path: Path | None = None):
        self.label = label
        self.path = install.binary_path()
        self.engine = chess.engine.SimpleEngine.popen_uci(str(self.path))
        self.pid = self.engine.transport.get_pid()
        self.name = self.engine.id.get("name", "?")
        self.handler = None
        if log_path is not None:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            self.handler = logging.FileHandler(log_path, mode="a", encoding="utf-8")
            self.handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
            self.handler.addFilter(_PidFilter(self.pid))
            _UCI_LOGGER.addHandler(self.handler)
            _UCI_LOGGER.setLevel(logging.DEBUG)
        applied = {}
        for k, v in options.items():
            if k in self.engine.options:
                if k == "MultiPV":  # python-chess manages MultiPV per call
                    continue
                self.engine.configure({k: v})
                applied[k] = v
        self.options = applied

    def new_game(self):
        # python-chess sends ucinewgame automatically when the game key changes.
        self.game_key = object()

    def search(self, board: chess.Board, limit: chess.engine.Limit, multipv: int = 1) -> list[dict]:
        t0 = time.perf_counter()
        infos = self.engine.analyse(board, limit, multipv=multipv, game=getattr(self, "game_key", None),
                                    info=chess.engine.INFO_ALL)
        elapsed = time.perf_counter() - t0
        if isinstance(infos, dict):
            infos = [infos]
        lines = []
        for rank, info in enumerate(infos, 1):
            pv = info.get("pv", [])
            b = board.copy()
            pv_san = []
            for mv in pv:
                if mv not in b.legal_moves:
                    break
                pv_san.append(b.san(mv))
                b.push(mv)
            rec = {
                "rank": rank,
                "pv_uci": [m.uci() for m in pv],
                "pv_san": pv_san,
                "depth": info.get("depth"),
                "seldepth": info.get("seldepth"),
                "nodes": info.get("nodes"),
                "nps": info.get("nps"),
                "hashfull": info.get("hashfull"),
                "tbhits": info.get("tbhits"),
                "time_s": info.get("time"),
                "wall_s": round(elapsed, 3),
            }
            rec.update(score_fields(info, board.turn))
            lines.append(rec)
        return lines

    def play(self, board: chess.Board, limit: chess.engine.Limit) -> tuple[chess.Move, dict, float]:
        """Competitive move: engine's own bestmove (MultiPV=1). Returns (move, info, wall seconds)."""
        t0 = time.perf_counter()
        res = self.engine.play(board, limit, info=chess.engine.INFO_ALL, game=getattr(self, "game_key", None))
        wall = time.perf_counter() - t0
        return res.move, res.info, wall

    def close(self):
        try:
            self.engine.quit()
        except Exception:
            pass
        if self.handler is not None:
            _UCI_LOGGER.removeHandler(self.handler)
            self.handler.close()
