"""Chess Knowledge Library (SQLite).

Tables: sources (license register), games, game_tags, openings, book_versions.
Only legally usable material is ingested: game scores (move facts) of historical games,
our own engine games, and curated opening theory lines. No commentary, images or
commercial databases are copied.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import sqlite3
from pathlib import Path

import chess
import chess.pgn

from . import openings

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "chess_database" / "library.sqlite"
DATA = ROOT / "chess_database" / "data"

CATEGORIES = ["opening", "middlegame", "endgame", "tactics", "sacrifice", "opening_trap", "checkmate",
              "defense", "counterattack", "historical", "world_championship", "grandmaster_style", "study",
              "comeback", "ai_vs_ai", "rare_opening"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS sources(
  id TEXT PRIMARY KEY, name TEXT, url TEXT, author TEXT, license TEXT, terms TEXT,
  accessed TEXT, verification TEXT, n_valid INTEGER DEFAULT 0, n_duplicate INTEGER DEFAULT 0,
  integration TEXT);
CREATE TABLE IF NOT EXISTS games(
  id TEXT PRIMARY KEY, source_id TEXT REFERENCES sources(id), white TEXT, black TEXT, event TEXT,
  site TEXT, date TEXT, result TEXT, eco TEXT, opening TEXT, nickname TEXT, plies INTEGER,
  termination TEXT, final_fen TEXT, moves_uci TEXT, pgn TEXT, sha256 TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS game_tags(game_id TEXT REFERENCES games(id), category TEXT,
  PRIMARY KEY(game_id, category));
CREATE TABLE IF NOT EXISTS openings(key TEXT PRIMARY KEY, eco TEXT, name TEXT, family TEXT,
  san TEXT, uci TEXT, plies INTEGER, fen_after TEXT, book_version INTEGER);
CREATE TABLE IF NOT EXISTS book_versions(version INTEGER PRIMARY KEY, sha256 TEXT, note TEXT,
  active INTEGER DEFAULT 0, created TEXT);
"""

SOURCES = [
    {"id": "historical_public", "name": "Historical game scores (pre-1960, curated)",
     "url": "n/a (move sequences are historical facts; cross-checked for legality)",
     "author": "players of record", "license": "Public domain / facts (no copyrightable expression)",
     "terms": "Only moves + basic headers stored; no annotations or third-party commentary copied",
     "verification": "every move validated with python-chess; final position checked against result",
     "integration": "integrated"},
    {"id": "engine_games", "name": "covua-clip engine games (Stockfish 19 vs Stockfish 19)",
     "url": "evidence/games/", "author": "this project", "license": "Own work (CC0 for game scores)",
     "terms": "Produced locally; full UCI logs kept", "verification": "SHA-256 per record; legality re-checked",
     "integration": "integrated"},
    {"id": "opening_theory", "name": "Curated opening book (standard theory lines)",
     "url": "chess_database/books/", "author": "this project (theory moves are facts)",
     "license": "Own compilation (CC0)", "terms": "Versioned; rollback by version pointer",
     "verification": "each SAN token parsed by python-chess", "integration": "integrated"},
    {"id": "lichess_open_db", "name": "Lichess Open Database", "url": "https://database.lichess.org/",
     "author": "lichess.org", "license": "CC0 1.0", "terms": "Free to use, no attribution required",
     "verification": "license page reviewed", "integration": "researched — not bulk-imported (monthly dumps "
     "are tens of GB; importer stub ready for filtered imports)"},
    {"id": "lichess_puzzles", "name": "Lichess Puzzle Database", "url": "https://database.lichess.org/#puzzles",
     "author": "lichess.org", "license": "CC0 1.0", "terms": "Free to use",
     "verification": "license page reviewed", "integration": "researched — planned for tactics shorts"},
    {"id": "syzygy_345", "name": "Syzygy tablebases 3-4-5 men (WDL+DTZ)",
     "url": "https://tablebase.lichess.ovh/tables/standard/", "author": "Ronald de Man (generator); lichess mirror",
     "license": "Generated data, freely distributed", "terms": "Mirror usage policy: reasonable downloads",
     "verification": "290 files, SHA-256 verified against mirror list", "integration": "integrated (engine + analysis)"},
]


def connect() -> sqlite3.Connection:
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    return con


def _sha_moves(moves_uci: list[str], start_fen: str = chess.STARTING_FEN) -> str:
    return hashlib.sha256(json.dumps({"start_fen": start_fen, "moves": moves_uci}, sort_keys=True).encode()).hexdigest()


def ingest_pgn_file(con, path: Path, source_id: str, id_prefix: str) -> tuple[int, int]:
    valid = dup = 0
    with path.open() as f:
        i = 0
        while True:
            g = chess.pgn.read_game(f)
            if g is None:
                break
            i += 1
            if g.errors:
                continue
            moves = [m.uci() for m in g.mainline_moves()]
            end = g.end().board()
            res = g.headers.get("Result", "*")
            if end.is_checkmate():
                if res != ("1-0" if end.turn == chess.BLACK else "0-1"):
                    continue  # inconsistent record -> reject
            sha = _sha_moves(moves, g.headers.get("FEN", chess.STARTING_FEN))
            gid = f"{id_prefix}{i:03d}"
            out = io.StringIO()
            g.accept(chess.pgn.FileExporter(out))
            try:
                con.execute("INSERT INTO games VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (gid, source_id, g.headers.get("White"), g.headers.get("Black"), g.headers.get("Event"),
                             g.headers.get("Site"), g.headers.get("Date"), res, g.headers.get("ECO"),
                             g.headers.get("Opening"), g.headers.get("Nickname"), len(moves),
                             "checkmate" if end.is_checkmate() else "", end.fen(), " ".join(moves), out.getvalue(), sha))
                valid += 1
            except sqlite3.IntegrityError:
                dup += 1
                continue
            for c in (g.headers.get("Category") or "").split(";"):
                if c:
                    con.execute("INSERT OR IGNORE INTO game_tags VALUES(?,?)", (gid, c))
    return valid, dup


def ingest_engine_games(con) -> tuple[int, int]:
    valid = dup = 0
    for p in sorted((ROOT / "evidence" / "games").glob("*.json")):
        rec = json.loads(p.read_text())
        if not rec.get("finished"):
            continue
        moves = [m["uci"] for m in rec["moves"] if not m.get("not_played_flag_fell")]
        b = chess.Board(rec["start_fen"])
        for u in moves:
            mv = chess.Move.from_uci(u)
            assert mv in b.legal_moves, f"illegal move in {p.name}"
            b.push(mv)
        sha = _sha_moves(moves, rec["start_fen"])
        if sha != rec["record_sha256"]:
            raise ValueError(f"checksum mismatch {p.name}")
        try:
            con.execute("INSERT INTO games VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (rec["game_id"], "engine_games", rec["white"]["name"], rec["black"]["name"], rec.get("event"),
                         "covua-clip", rec["date"], rec["result"], rec.get("opening", {}).get("eco"),
                         rec.get("opening", {}).get("name"), None, len(moves), rec.get("termination"), b.fen(),
                         " ".join(moves), rec["pgn"], sha))
            valid += 1
        except sqlite3.IntegrityError:
            dup += 1
            continue
        con.execute("INSERT OR IGNORE INTO game_tags VALUES(?,?)", (rec["game_id"], "ai_vs_ai"))
    return valid, dup


def rebuild() -> dict:
    if DB.exists():
        DB.unlink()
    con = connect()
    today = dt.date.today().isoformat()
    counts = {}
    for s in SOURCES:
        con.execute("INSERT INTO sources VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                    (s["id"], s["name"], s["url"], s["author"], s["license"], s["terms"], today,
                     s["verification"], 0, 0, s["integration"]))
    v, d = ingest_pgn_file(con, DATA / "historical_games.pgn", "historical_public", "HIST")
    counts["historical_public"] = (v, d)
    v, d = ingest_engine_games(con)
    counts["engine_games"] = (v, d)
    book = openings.active()
    con.execute("INSERT INTO book_versions VALUES(?,?,?,?,?)", (book["version"], book["sha256"], book["note"], 1, today))
    for e in book["entries"]:
        con.execute("INSERT INTO openings VALUES(?,?,?,?,?,?,?,?,?)",
                    (e["key"], e["eco"], e["name"], e["family"], " ".join(e["san"]), " ".join(e["uci"]), e["plies"],
                     e["fen_after"], book["version"]))
    counts["opening_theory"] = (len(book["entries"]), 0)
    for sid, (v, d) in counts.items():
        con.execute("UPDATE sources SET n_valid=?, n_duplicate=? WHERE id=?", (v, d, sid))
    con.commit()
    summary = {"db": str(DB.relative_to(ROOT)), "sources": counts,
               "games": con.execute("SELECT COUNT(*) FROM games").fetchone()[0],
               "openings": con.execute("SELECT COUNT(*) FROM openings").fetchone()[0],
               "book_version": book["version"]}
    con.close()
    return summary


def query(sql: str, args=()) -> list[tuple]:
    con = connect()
    try:
        return con.execute(sql, args).fetchall()
    finally:
        con.close()


if __name__ == "__main__":
    print(json.dumps(rebuild(), indent=1))
