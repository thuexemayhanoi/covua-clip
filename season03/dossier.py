"""Season 03 fact dossiers: chess_database/season03/legends.json from the hand-picked facts in facts.json.

    python -m season03.dossier

The moves and their sources stay in chess_database/season03/games.json (built and checked earlier). Here every fact the
commentary may use must quote a sentence of a stored Wikipedia revision (historical_archive/sources/wikipedia, not in Git;
revision ids are in the output). A fact whose quote is not found is written as unverified and never reaches the writer.
"""
from __future__ import annotations

import json
import re

import chess.pgn

from chess_database.world_championship import legends as L

BASE = L.ROOT / "chess_database" / "season03"
LEVEL = {"khop_nhieu_kho": "two_sources_identical", "mot_kho": "single_source"}


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\u2013", "-")).lower()


def build() -> dict:
    games = {g["id"]: g for g in json.loads((BASE / "games.json").read_text())["games"]}
    facts = json.loads((BASE / "facts.json").read_text())["games"]
    revs = json.loads((L.SRC / "wikipedia" / "revids.json").read_text())
    pages: dict[str, str] = {}
    out, verif = [], L.ROOT / "historical_archive" / "verification"
    for f in facts:
        g = games[f["id"]]
        p = L.ROOT / g["pgn_path"]
        game = chess.pgn.read_game(open(p))
        moves = L.uci_list(game)
        if L.sha256_bytes(" ".join(moves).encode()) != g["moves_sha256"]:
            raise RuntimeError(f"{g['id']}: moves differ from games.json")
        rows = []
        for page, vi, quote in f["facts"]:
            if page not in pages:
                pages[page] = L.wiki_normalize(L.wiki_text(page.replace(" ", "_"))).lower()
            rows.append({"vi": vi, "evidence": quote, "source": f"wikipedia:{page.replace(' ', '_')}",
                         "revid": (revs.get(page) or {}).get("revid"), "verified": norm(quote) in pages[page]})
        if g["record_note"] and f.get("say_record_note"):
            rows.append({"vi": f["say_record_note"], "evidence": g["record_note"], "verified": True,
                         "source": "chess_database/season03/games.json"})
        checks = [{"source": u, "status": "identical" if i and g["source_level"] == "khop_nhieu_kho" else "primary" if not i else "listed",
                   "common_plies": g["plies"] if i == 0 or g["source_level"] == "khop_nhieu_kho" else None} for i, u in enumerate(g["sources"])]
        rec = {"id": g["id"], "category": f.get("category", "tournament"), "event": f["event"], "event_vi": f["event"], "year": g["year"],
               "site": f.get("site") or g["site"], "phase": "classical", "format_vi": g["format_vi"], "game_no": None, "nature_vi": f["nature"],
               "round": game.headers.get("Round"), "date": g["date"], "white": f.get("white") or g["white"], "black": f.get("black") or g["black"],
               "result": g["result"], "eco": g["eco"], "plies": g["plies"], "moves_sha256": g["moves_sha256"], "pgn_path": g["pgn_path"],
               "pgn_sha256": L.sha256_file(p), "primary_source": g["sources"][0], "cross_checks": checks[1:],
               "verification_level": LEVEL[g["source_level"]], "legality": L.legality(game), "match_score_from_source": {},
               "facts": rows, "record_note": g["record_note"], "license": L.LICENSE_NOTE}
        out.append(rec)
        (verif / f"{g['id']}.json").write_text(json.dumps({k: rec[k] for k in ("id", "primary_source", "cross_checks", "verification_level", "legality",
                                                                             "facts", "moves_sha256", "pgn_sha256", "record_note")},
                                                         ensure_ascii=False, indent=1) + "\n")
    res = {"summary": L.summarize(out), "games": out}
    (BASE / "legends.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    return res


if __name__ == "__main__":
    r = build()
    print(json.dumps(r["summary"], ensure_ascii=False))
    for g in r["games"]:
        for f in g["facts"]:
            if not f["verified"]:
                print("CHƯA KHỚP", g["id"], "|", f["evidence"], "|", f["source"])
