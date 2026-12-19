"""Second-source check of the Season 01 game scores against the Lichess masters database (OTB master games).

    python -m season01.cross_check                 # all 20 games
    python -m season01.cross_check WCH1927_G34     # one game

For each game the masters explorer is followed along the real moves until a game with the same players and year shows
up among its top games; that game's PGN is downloaded and its moves compared with ours ply by ply. The result goes to
evidence/season01/cross_checks/<GAME>.json. Nothing in the archive or the PGN is changed: a mismatch is reported, never
"fixed" from this source.
"""
from __future__ import annotations

import io
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import chess
import chess.pgn

ROOT = Path(__file__).resolve().parents[1]
import os
SEASON_DIR = "season02" if os.environ.get("COVUA_SEASON") == "S02" else "season01"
LEGENDS_JSON = ("chess_database/season02/legends.json" if SEASON_DIR == "season02"
                else "chess_database/world_championship/legends.json")
OUT = ROOT / "evidence" / SEASON_DIR / "cross_checks"
API = "https://explorer.lichess.ovh/masters"
UA = {"User-Agent": "covua-clip-season01-crosscheck"}


def get(url: str) -> bytes:
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(65)
                continue
            raise
        except Exception:
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"failed: {url}")


def surname(n: str) -> str:
    n = n.replace(",", " ").split()
    return (n[0] if n else "").lower()


def legend(gid: str) -> dict:
    L = json.loads((ROOT / LEGENDS_JSON).read_text())
    L = L.get("games", L) if isinstance(L, dict) else L
    games = L if isinstance(L, list) else list(L.values())
    return next(g for g in games if g["id"] == gid)


def check(gid: str) -> dict:
    g = legend(gid)
    game = chess.pgn.read_game(open(ROOT / g["pgn_path"]))
    ucis = [m.uci() for m in game.mainline_moves()]
    want = {surname(g["white"]), surname(g["black"])}
    # the same two players met many times in one match: collect every candidate game of that year met along the real
    # moves, then keep the one that follows our score longest
    cands: dict[str, dict] = {}
    best = None
    for k in range(1, min(len(ucis), 80) + 1):
        q = urllib.parse.urlencode({"play": ",".join(ucis[:k]), "topGames": 15, "moves": 0})
        d = json.loads(get(f"{API}?{q}"))
        time.sleep(1.1)
        for tg in d.get("topGames", []):
            names = {surname(tg["white"]["name"]), surname(tg["black"]["name"])}
            if names == want and str(tg.get("year")) == str(g["year"]) and tg["id"] not in cands:
                cands[tg["id"]] = tg
        if (d["white"] + d["draws"] + d["black"]) <= 1:
            break
    res = {"game": gid, "source": "lichess_masters", "ours_plies": len(ucis), "candidates": len(cands)}
    for gid2, tg in cands.items():
        pgn = get(f"{API}/pgn/{gid2}").decode()
        time.sleep(1.1)
        other = chess.pgn.read_game(io.StringIO(pgn))
        ou = [m.uci() for m in other.mainline_moves()]
        div = next((i + 1 for i, (a, b) in enumerate(zip(ucis, ou)) if a != b), None)
        common = (div - 1) if div else min(len(ucis), len(ou))
        if best is None or common > best[0]:
            best = (common, tg, other, ou, div)
    if not best:
        res["status"] = "not_found"
        return res
    common, found, other, ou, div = best
    res.update({"lichess_id": found["id"], "white": found["white"]["name"], "black": found["black"]["name"],
                "year": found.get("year"), "other_plies": len(ou), "common_plies": common,
                "other_result": other.headers.get("Result"), "ours_result": g["result"], "first_divergence_ply": div,
                "status": ("identical" if div is None and len(ou) == len(ucis) else
                           "divergent" if div else "prefix_match")})
    return res


def main() -> None:
    sel = json.loads((ROOT / SEASON_DIR / "selection.json").read_text())["episodes"]
    ids = sys.argv[1:] or [e["game"] for e in sel]
    OUT.mkdir(parents=True, exist_ok=True)
    for gid in ids:
        try:
            r = check(gid)
        except Exception as ex:
            r = {"game": gid, "status": "error", "error": str(ex)}
        (OUT / f"{gid}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1))
        print(json.dumps(r, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
