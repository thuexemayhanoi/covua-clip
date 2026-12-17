"""Hybrid endgame oracle.

Order of authority for an endgame position:

1. ``syzygy_local``   3-5 pieces, the Syzygy files in ``.cache/syzygy/tb`` (exact).
2. ``lichess_tablebase`` 6-7 pieces, https://tablebase.lichess.ovh when the proxy
   allows it (exact). Answers are cached on disk by FEN, so a position is asked once.
3. ``stockfish_search`` anything else, or when no tablebase answers: a deep search
   with a fixed node budget (default 150M, range 100-300M). This is a *computed*
   evaluation, never presented as a proven result.

Every answer carries ``exact`` (True only for tablebase answers) and the 50-move
rule state: a tablebase win whose distance-to-zeroing does not fit in the moves
left before the 50-move rule is reported as ``cursed_win`` (a draw in practice).
The full 6-piece Syzygy set (about 150 GB) is deliberately not downloaded.
"""
from __future__ import annotations

import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import chess
import chess.syzygy

ROOT = Path(__file__).resolve().parents[1]
SYZYGY_DIR = ROOT / ".cache" / "syzygy" / "tb"
CACHE_DIR = ROOT / ".cache" / "tablebase"
LICHESS_URL = "https://tablebase.lichess.ovh/standard"
LOCAL_MAX = 5
ONLINE_MAX = 7
DEFAULT_NODES = 150_000_000
NODE_RANGE = (100_000_000, 300_000_000)

_tb: chess.syzygy.Tablebase | None = None


def _local_tb() -> chess.syzygy.Tablebase | None:
    global _tb
    if _tb is None and SYZYGY_DIR.exists() and any(SYZYGY_DIR.glob("*.rtbw")):
        _tb = chess.syzygy.open_tablebase(str(SYZYGY_DIR))
    return _tb


def piece_count(board: chess.Board) -> int:
    return chess.popcount(board.occupied)


def _category(wdl: int, dtz: int | None, halfmove: int) -> tuple[str, bool]:
    """Side-to-move category, honouring the 50-move rule from the current halfmove clock."""
    if wdl == 0:
        return "draw", True
    if wdl in (1, -1):
        return ("cursed_win" if wdl > 0 else "blessed_loss"), True
    if dtz is not None and halfmove + abs(dtz) > 100:  # tablebase win that the 50-move rule turns into a draw
        return ("cursed_win" if wdl > 0 else "blessed_loss"), False
    return ("win" if wdl > 0 else "loss"), True


def _from_local(board: chess.Board) -> dict | None:
    tb = _local_tb()
    if tb is None:
        return None
    try:
        wdl = tb.probe_wdl(board)
        dtz = tb.probe_dtz(board)
    except (KeyError, chess.syzygy.MissingTableError):
        return None
    cat, fits = _category(wdl, dtz, board.halfmove_clock)
    best = None
    best_key = None
    for mv in board.legal_moves:  # best move = minimise the opponent's outcome, then fastest zeroing
        b = board.copy(stack=False)
        b.push(mv)
        try:
            w2 = -tb.probe_wdl(b)
            d2 = tb.probe_dtz(b)
        except (KeyError, chess.syzygy.MissingTableError):
            continue
        key = (w2, -abs(d2) if w2 > 0 else abs(d2))
        if best_key is None or key > best_key:
            best_key, best = key, mv
    return {"source": "syzygy_local", "exact": True, "pieces": piece_count(board), "wdl": wdl, "dtz": dtz,
            "category": cat, "rule50_fits": fits, "best_uci": best.uci() if best else None}


def _cache_path(fen: str) -> Path:
    return CACHE_DIR / (hashlib.sha1(fen.encode()).hexdigest() + ".json")


def _from_lichess(board: chess.Board, timeout: float = 15.0) -> dict | None:
    fen = board.fen()
    cp = _cache_path(fen)
    if cp.exists():
        data = json.loads(cp.read_text())
    else:
        url = LICHESS_URL + "?" + urllib.parse.urlencode({"fen": fen})
        req = urllib.request.Request(url, headers={"User-Agent": "covua-clip endgame oracle"})
        data = None
        for attempt in range(3):
            try:
                data = json.loads(urllib.request.urlopen(req, timeout=timeout).read())
                break
            except urllib.error.HTTPError as e:
                if e.code == 429:  # rate limited: wait as the API asks
                    time.sleep(60)
                    continue
                return None
            except Exception:
                time.sleep(2 * (attempt + 1))
        if data is None:
            return None
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cp.write_text(json.dumps({"fen": fen, "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **data}))
    cat = data.get("category")
    if cat in (None, "unknown"):
        return None
    dtz = data.get("dtz")
    wdl = {"win": 2, "cursed-win": 1, "draw": 0, "blessed-loss": -1, "loss": -2,
           "maybe-win": 1, "maybe-loss": -1}.get(cat)
    if wdl is None:
        return None
    norm, fits = _category(wdl, dtz, board.halfmove_clock)
    moves = data.get("moves") or []
    return {"source": "lichess_tablebase", "exact": cat not in ("maybe-win", "maybe-loss"), "pieces": piece_count(board),
            "wdl": wdl, "dtz": dtz, "dtm": data.get("dtm"), "category": norm, "rule50_fits": fits,
            "best_uci": moves[0]["uci"] if moves else None, "api_category": cat}


def _from_search(board: chess.Board, nodes: int, engine=None) -> dict:
    from chess_engine import match, modes, uci_engine
    lo, hi = NODE_RANGE
    nodes = max(lo, min(hi, nodes))
    own = engine is None
    if own:
        mode = modes.all_modes()["deep_analysis"]
        engine = uci_engine.Engine("endgame", mode.uci_options(match.syzygy_path()))
    try:
        line = engine.search(board, chess.engine.Limit(nodes=nodes), multipv=1)[0]
    finally:
        if own:
            engine.close()
    return {"source": "stockfish_search", "exact": False, "pieces": piece_count(board), "nodes_budget": nodes,
            "nodes": line.get("nodes"), "depth": line.get("depth"), "seldepth": line.get("seldepth"),
            "cp": line.get("cp"), "mate": line.get("mate"), "wdl_white": line.get("wdl_white"),
            "best_uci": line["pv_uci"][0] if line.get("pv_uci") else None, "pv_san": line.get("pv_san", [])[:8],
            "category": "computed"}


def probe(board: chess.Board, *, online: bool = True, search_nodes: int | None = DEFAULT_NODES, engine=None) -> dict:
    """Best available verdict for ``board``. ``search_nodes=None`` disables the search fallback."""
    n = piece_count(board)
    tried = []
    if board.castling_rights:  # tablebases do not cover castling rights
        tried.append("tablebase_skipped_castling_rights")
    elif n <= LOCAL_MAX:
        r = _from_local(board)
        if r:
            return {**r, "tried": tried}
        tried.append("syzygy_local_unavailable")
    if not board.castling_rights and n <= ONLINE_MAX and online:
        r = _from_lichess(board)
        if r:
            return {**r, "tried": tried}
        tried.append("lichess_tablebase_unavailable")
    if search_nodes is None:
        return {"source": None, "exact": False, "pieces": n, "category": "unknown", "tried": tried}
    return {**_from_search(board, search_nodes, engine), "tried": tried}


def label_vi(r: dict) -> str:
    """Short on-screen label. Exact tablebase verdicts and engine estimates are worded differently."""
    side = {"win": "thắng", "loss": "thua", "draw": "hòa", "cursed_win": "hòa theo luật 50 nước",
            "blessed_loss": "hòa theo luật 50 nước"}
    if r.get("exact"):
        src = "Syzygy 3-5 quân" if r["source"] == "syzygy_local" else "Tablebase 6-7 quân (lichess)"
        return f"{src}: bên đi {side.get(r['category'], r['category'])} (chính xác tuyệt đối)"
    if r.get("source") == "stockfish_search":
        return "Stockfish ước tính (không phải tablebase)"
    return "Chưa có kết luận tablebase"


def annotate(analysis_path: str, *, deep_nodes: int = DEFAULT_NODES, max_deep: int = 4, online: bool = True) -> dict:
    """Add an ``endgame`` verdict to every analysed ply whose position after the move has at most 7 pieces.

    Positions with 8-10 pieces flagged as critical (label blunder/mistake/brilliant or a deep re-search)
    get a Stockfish search of ``deep_nodes`` (100-300M), at most ``max_deep`` of them, marked not exact.
    """
    p = Path(analysis_path)
    an = json.loads(p.read_text())
    stats = {"exact": 0, "search": 0, "skipped": 0}
    deep_left = max_deep
    engine = None
    try:
        for ply in an["plies"]:
            b = chess.Board(ply["fen_before"])
            b.push_uci(ply["uci"])
            n = piece_count(b)
            critical = ply.get("label") in ("blunder", "mistake", "brilliant", "great") or bool(ply.get("deep"))
            if n <= ONLINE_MAX:
                r = probe(b, online=online, search_nodes=None)
                if r["source"]:
                    ply["endgame"] = r
                    stats["exact"] += r["exact"]
                    continue
            if n <= 10 and critical and deep_left > 0 and not b.is_game_over():
                if engine is None:
                    from chess_engine import match, modes, uci_engine
                    engine = uci_engine.Engine("endgame", modes.all_modes()["deep_analysis"].uci_options(match.syzygy_path()))
                ply["endgame"] = probe(b, online=False, search_nodes=deep_nodes, engine=engine)
                deep_left -= 1
                stats["search"] += 1
            else:
                stats["skipped"] += 1
    finally:
        if engine is not None:
            engine.close()
    an.setdefault("endgame_oracle", {}).update({"stats": stats, "local_max": LOCAL_MAX, "online_max": ONLINE_MAX,
                                                 "deep_nodes": deep_nodes})
    p.write_text(json.dumps(an, ensure_ascii=False, indent=1))
    return stats
