"""Tách games.pgn thành từng ván và ghi selection.json cho dây chuyền dựng phim (COVUA_SEASON=QL).

    python -m hub_quang_liem.setup
"""
from __future__ import annotations

import json

import chess.pgn

from hub_quang_liem.matrix import HERE, ROOT, check, load

PGN = ROOT / "chess_database" / "hub_quang_liem" / "pgn"


def main() -> None:
    d = load()
    if err := check(d):
        raise SystemExit("\n".join(err))
    ids = {e["id"] for e in d["episodes"]}
    PGN.mkdir(parents=True, exist_ok=True)
    with (HERE / "games.pgn").open(encoding="utf-8") as f:
        while (g := chess.pgn.read_game(f)) is not None:
            if g.headers["GameId"] in ids:
                (PGN / f"{g.headers['GameId']}.pgn").write_text(str(g) + "\n", encoding="utf-8")
    sel = {"series": "HUYỀN THOẠI KỲ ĐÀI THẾ GIỚI", "season": "QL", "status": "PLANNED", "selected_from": "hub_quang_liem/games.json",
           "criteria": "30 ván Lê Quang Liêm gặp Magnus Carlsen, mỗi ván một video dài, không ghép ván.",
           "episodes": [{"ep": e["code"], "game": e["id"], "env3d": ("colosseum", "night_hall")[i % 2], "status": "PLANNED"} for i, e in enumerate(d["episodes"])]}
    (HERE / "selection.json").write_text(json.dumps(sel, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
