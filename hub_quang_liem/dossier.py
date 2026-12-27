"""Hồ sơ dữ kiện 30 ván: chess_database/hub_quang_liem/legends.json từ games.json và facts.py.

    python -m hub_quang_liem.dossier

Câu gốc phải có nguyên văn trong bản lưu (historical_archive/sources, không đưa lên Git). Dữ kiện không khớp được ghi verified=false
và không tới người viết lời.
"""
from __future__ import annotations

import json
import re

import chess.pgn

from chess_database.world_championship import legends as L
from hub_quang_liem.facts import GAMES

BASE = L.ROOT / "chess_database" / "hub_quang_liem"
HUB = L.ROOT / "hub_quang_liem"


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub("[\u2012-\u2015]", "-", s)).lower()


def page_text(src: str) -> str:
    kind, name = src.split(":", 1)
    if kind == "W":
        return norm(L.wiki_normalize(L.wiki_text(name.replace(" ", "_"))))
    return norm((L.SRC / "web" / f"{name}.txt").read_text())


def check(src: str, quote: str, results: dict[str, str], pages: dict[str, str]) -> bool:
    if src == "G":      # "QL22 1-0; QL14 1/2-1/2": the results recorded in games.json
        return all(results.get(p.split()[0]) == p.split()[1] for p in quote.split("; "))
    if src not in pages:
        pages[src] = page_text(src)
    return norm(quote) in pages[src]


def source_name(src: str) -> str:
    if src == "G":
        return "hub_quang_liem/games.json"
    kind, name = src.split(":", 1)
    if kind == "W":
        return f"wikipedia:{name.replace(' ', '_')}"
    return (L.SRC / "web" / f"{name}.txt").read_text().split("\n", 1)[0]


def level(checks: list[dict]) -> str:
    """Two independent records with the same moves (measured by hub_quang_liem.cross_check), or the single record it rests on."""
    same = sum(c["status"] in ("identical", "original_record") for c in checks)
    archives = sum(c["status"] == "identical" for c in checks)
    if any(c["status"] == "different" for c in checks):
        return "sources_differ"
    return "two_sources_identical" if archives and same >= 2 else "single_record"


def build() -> dict:
    eps = {e["code"]: e for e in json.loads((HUB / "games.json").read_text())["episodes"]}
    sel = {e["ep"]: e["game"] for e in json.loads((HUB / "selection.json").read_text())["episodes"]}
    results = {k: e["result"] for k, e in eps.items()}
    compared = json.loads((HUB / "cross_checks.json").read_text())
    pages: dict[str, str] = {}
    out, verif = [], L.ROOT / "historical_archive" / "verification"
    for code, (event, nature, facts) in GAMES.items():
        g, gid = eps[code], sel[code]
        p = BASE / "pgn" / f"{gid}.pgn"
        game = chess.pgn.read_game(open(p))
        if L.sha256_bytes(" ".join(L.uci_list(game)).encode()) != g["moves_sha256"]:
            raise RuntimeError(f"{code}: moves differ from games.json")
        rows = [{"vi": vi, "evidence": q, "source": source_name(s), "verified": check(s, q, results, pages)} for s, vi, q in facts]
        checks = compared.get(gid, [])
        rec = {"id": gid, "category": "head_to_head", "event": event, "event_vi": event, "year": int(g["date"][:4]), "site": g["site"],
               "phase": "classical", "format_vi": g["format_vi"], "game_no": None, "nature_vi": nature, "round": game.headers.get("Round"),
               "date": g["date"], "white": g["white"], "black": g["black"], "result": g["result"], "eco": g["eco"], "plies": g["plies"],
               "moves_sha256": g["moves_sha256"], "pgn_path": str(p.relative_to(L.ROOT)), "pgn_sha256": L.sha256_file(p),
               "primary_source": g["sources"][0], "cross_checks": checks, "verification_level": level(checks),
               "legality": L.legality(game), "match_score_from_source": {}, "facts": rows, "record_note": None, "license": L.LICENSE_NOTE}
        out.append(rec)
        (verif / f"{gid}.json").write_text(json.dumps({k: rec[k] for k in (
            "id", "primary_source", "cross_checks", "verification_level", "legality", "facts", "moves_sha256", "pgn_sha256", "record_note")},
            ensure_ascii=False, indent=1) + "\n")
    res = {"summary": {"games": len(out), "facts": sum(len(r["facts"]) for r in out),
                       "unverified": sum(not f["verified"] for r in out for f in r["facts"])}, "games": out}
    (BASE / "legends.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    return res


if __name__ == "__main__":
    r = build()
    print(json.dumps(r["summary"], ensure_ascii=False))
    seen = set()
    for g in r["games"]:
        for f in g["facts"]:
            if not f["verified"] and f["evidence"] not in seen:
                seen.add(f["evidence"])
                print("CHƯA KHỚP", g["id"], "|", f["evidence"], "|", f["source"])
