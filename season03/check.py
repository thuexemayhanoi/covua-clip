"""Kiểm Season 03: biên bản hợp lệ, thời lượng 10-40 phút, không trùng ván WCL001-WCL050.

    python -m season03.check
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import chess.pgn

ROOT = Path(__file__).resolve().parents[1]
GAMES = ROOT / "chess_database" / "season03" / "games.json"
SELECTION = ROOT / "season03" / "selection.json"


def _j(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def _uci(pgn: Path) -> tuple[list[str], str]:
    with pgn.open(encoding="utf-8") as f:
        g = chess.pgn.read_game(f)
    if g.errors:
        raise ValueError(f"{pgn.name}: {g.errors}")
    return [m.uci() for m in g.mainline_moves()], g.headers["Result"]


def old_episodes() -> list[dict]:
    """50 ván đã làm (đọc trạng thái thật trong evidence) và ván Opera (video thử)."""
    out = []
    for s in ("season01", "season02"):
        for e in _j(ROOT / s / "selection.json")["episodes"]:
            out.append((e["ep"], _j(ROOT / "evidence" / s / f"{e['ep']}.json")["game"]))
    out.append(("V3EP001", "HIST_OPERA"))
    rows = []
    for ep, gid in out:
        a = _j(ROOT / "evidence" / "analysis" / f"{gid}.json")
        board, uci = chess.Board(a["start_fen"]), []
        for m in a["moves"]:
            try:
                mv = chess.Move.from_uci(m)
            except ValueError:
                mv = board.parse_san(m)
            uci.append(mv.uci())
            board.push(mv)
        rows.append({"ep": ep, "game": gid, "white": a["meta"].get("white"), "black": a["meta"].get("black"),
                     "event": a["meta"].get("event"), "result": a["meta"].get("result"), "uci": uci})
    return rows


def check() -> list[str]:
    """Trả về danh sách lỗi; rỗng là đạt."""
    err = []
    games = {g["id"]: g for g in _j(GAMES)["games"]}
    sel = _j(SELECTION)
    picked = [e["game"] for e in sel["episodes"]]
    if [e["ep"] for e in sel["episodes"]] != [f"WCL{n:03d}" for n in range(51, 101)]:
        err.append("mã tập phải liền từ WCL051 đến WCL100")
    kept = sel["reserve"] + [r["old_game"] for r in sel["replaced"]]
    if len(set(picked + kept)) != len(picked) + len(kept):
        err.append("một ván được chọn hai lần")
    if set(picked + kept) != set(games):
        err.append("selection.json và games.json không khớp")
    for g in picked:
        if games.get(g, {}).get("same_match_as"):
            err.append(f"{g}: cùng trận tranh ngôi với {games[g]['same_match_as']}")
    old = old_episodes()
    old_ids = {o["game"]: o["ep"] for o in old}
    # 24 ply đầu giống nhau có thể chỉ là cùng lý thuyết khai cuộc; 40 ply giống nhau là cùng một ván
    seen: dict[tuple, str] = {tuple(o["uci"][:40]): o["ep"] for o in old}
    for gid, g in games.items():
        uci, result = _uci(ROOT / g["pgn_path"])
        if hashlib.sha256(" ".join(uci).encode()).hexdigest() != g["moves_sha256"] or len(uci) != g["plies"]:
            err.append(f"{gid}: PGN không khớp games.json")
        if result != g["result"]:
            err.append(f"{gid}: sai kết quả")
        if not 10 <= g["target_minutes"] <= 40:
            err.append(f"{gid}: thời lượng ngoài 10-40 phút")
        if gid in old_ids:
            err.append(f"{gid}: đã làm ở {old_ids[gid]}")
        k = tuple(uci[:40])
        if k in seen:
            err.append(f"{gid}: trùng nước đi với {seen[k]}")
        seen[k] = gid
    return err


if __name__ == "__main__":
    e = check()
    print("\n".join(e) or "ĐẠT: 50 tập không trùng ván cũ, không cùng trận tranh ngôi với tập cũ")
    raise SystemExit(bool(e))
