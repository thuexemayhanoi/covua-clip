"""Opening book (versioned). Lines are standard theory moves (facts), written as SAN and
validated move-by-move with python-chess. Book version is bumped on any change; older
versions stay in chess_database/books/ so a rollback is a pointer switch."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import chess

BOOK_DIR = Path(__file__).resolve().parent / "books"
ACTIVE = BOOK_DIR / "ACTIVE"

OPENINGS = [
    # key, ECO, name, family, SAN line
    ("sicilian_najdorf", "B90", "Sicilian Defense: Najdorf Variation", "Sicilian Defense",
     "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 a6"),
    ("sicilian_dragon_yugoslav", "B76", "Sicilian Defense: Dragon, Yugoslav Attack", "Sicilian Defense",
     "e4 c5 Nf3 d6 d4 cxd4 Nxd4 Nf6 Nc3 g6 Be3 Bg7 f3 O-O Qd2 Nc6 O-O-O d5"),
    ("ruy_lopez_closed", "C84", "Ruy Lopez: Closed Variation", "Ruy Lopez",
     "e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7 Re1 b5 Bb3 d6 c3 O-O"),
    ("italian_giuoco_pianissimo", "C54", "Italian Game: Giuoco Pianissimo", "Italian Game",
     "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d3 d6"),
    ("evans_gambit", "C52", "Italian Game: Evans Gambit", "Italian Game",
     "e4 e5 Nf3 Nc6 Bc4 Bc5 b4 Bxb4 c3 Ba5 d4"),
    ("qgd_orthodox", "D37", "Queen's Gambit Declined: 5.Bf4", "Queen's Gambit",
     "d4 d5 c4 e6 Nc3 Nf6 Nf3 Be7 Bf4 O-O"),
    ("kings_gambit_kieseritzky", "C39", "King's Gambit Accepted: Kieseritzky Gambit", "King's Gambit",
     "e4 e5 f4 exf4 Nf3 g5 h4 g4 Ne5 Nf6"),
    ("kings_indian_classical", "E97", "King's Indian Defense: Classical, Mar del Plata", "King's Indian Defense",
     "d4 Nf6 c4 g6 Nc3 Bg7 e4 d6 Nf3 O-O Be2 e5 O-O Nc6 d5 Ne7"),
    ("french_winawer", "C18", "French Defense: Winawer Variation", "French Defense",
     "e4 e6 d4 d5 Nc3 Bb4 e5 c5 a3 Bxc3+ bxc3 Ne7"),
    ("caro_kann_advance", "B12", "Caro-Kann Defense: Advance Variation", "Caro-Kann Defense",
     "e4 c6 d4 d5 e5 Bf5 Nf3 e6 Be2 c5"),
    ("english_four_knights", "A29", "English Opening: Four Knights, Fianchetto", "English Opening",
     "c4 e5 Nc3 Nf6 Nf3 Nc6 g3 d5 cxd5 Nxd5 Bg2 Nb6"),
    ("scandinavian_main", "B01", "Scandinavian Defense: Main Line", "Scandinavian Defense",
     "e4 d5 exd5 Qxd5 Nc3 Qa5 d4 Nf6 Nf3 c6"),
    ("london_system", "D02", "London System", "London System",
     "d4 d5 Nf3 Nf6 Bf4 e6 e3 c5 c3 Nc6 Nbd2 Bd6"),
    ("catalan_open", "E06", "Catalan Opening: Open Defense", "Catalan Opening",
     "d4 Nf6 c4 e6 g3 d5 Bg2 Be7 Nf3 O-O O-O dxc4"),
    ("grunfeld_exchange", "D85", "Grunfeld Defense: Exchange Variation", "Grunfeld Defense",
     "d4 Nf6 c4 g6 Nc3 d5 cxd5 Nxd5 e4 Nxc3 bxc3 Bg7"),
    ("nimzo_rubinstein", "E46", "Nimzo-Indian Defense: Rubinstein System", "Nimzo-Indian Defense",
     "d4 Nf6 c4 e6 Nc3 Bb4 e3 O-O Bd3 d5 Nf3 c5"),
    ("albin_countergambit", "D08", "Queen's Gambit: Albin Countergambit (rare)", "Queen's Gambit",
     "d4 d5 c4 e5 dxe5 d4 Nf3 Nc6"),
    ("budapest_gambit", "A52", "Budapest Gambit (rare)", "Indian Defenses",
     "d4 Nf6 c4 e5 dxe5 Ng4 Bf4 Nc6 Nf3 Bb4+"),
]


def build_entries() -> list[dict]:
    entries = []
    for key, eco, name, family, san in OPENINGS:
        b = chess.Board()
        uci = []
        for tok in san.split():
            mv = b.parse_san(tok)  # raises on any illegal / ambiguous move
            uci.append(mv.uci())
            b.push(mv)
        entries.append({"key": key, "eco": eco, "name": name, "family": family, "san": san.split(),
                        "uci": uci, "plies": len(uci), "fen_after": b.fen()})
    return entries


def save_version(note: str) -> dict:
    BOOK_DIR.mkdir(parents=True, exist_ok=True)
    entries = build_entries()
    blob = json.dumps(entries, sort_keys=True, ensure_ascii=False).encode()
    digest = hashlib.sha256(blob).hexdigest()
    existing = sorted(BOOK_DIR.glob("book_v*.json"))
    for p in existing:
        if json.loads(p.read_text())["sha256"] == digest:
            ACTIVE.write_text(p.name)
            return json.loads(p.read_text())
    version = len(existing) + 1
    doc = {"version": version, "note": note, "sha256": digest, "entries": entries}
    path = BOOK_DIR / f"book_v{version:03d}.json"
    path.write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    ACTIVE.write_text(path.name)
    return doc


def active() -> dict:
    if not ACTIVE.exists():
        return save_version("initial curated book")
    return json.loads((BOOK_DIR / ACTIVE.read_text().strip()).read_text())


def rollback(version: int) -> dict:
    path = BOOK_DIR / f"book_v{version:03d}.json"
    if not path.exists():
        raise FileNotFoundError(path)
    ACTIVE.write_text(path.name)
    return json.loads(path.read_text())


def by_key(key: str) -> dict:
    for e in active()["entries"]:
        if e["key"] == key:
            return e
    raise KeyError(key)
