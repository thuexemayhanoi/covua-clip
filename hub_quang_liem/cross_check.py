"""So từng nước của 30 ván với các kho PGN độc lập đã nêu trong games.json, ghi hub_quang_liem/cross_checks.json.

    python3 -m hub_quang_liem.cross_check [--cache <thư mục tải về>]

Chỉ ghi "identical" khi tìm thấy đúng ván trong tệp tải về và mọi nước trùng nhau; không thấy hoặc khác thì ghi đúng như vậy."""
import argparse
import io
import json
import re
import urllib.request
import zipfile
from pathlib import Path

import chess.pgn

HERE = Path(__file__).resolve().parent
OUT = HERE / "cross_checks.json"


def moves(game) -> list[str]:
    return [m.uci() for m in game.mainline_moves()]


def archive(url: str, cache: Path) -> str:
    f = cache / re.sub(r"\W+", "_", url)
    if not f.exists():
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "curl/8"}), timeout=120) as r:
            f.write_bytes(r.read())
    z = zipfile.ZipFile(f)
    return "\n\n".join(z.read(n).decode("latin-1") for n in z.namelist() if n.lower().endswith(".pgn"))


def candidates(text: str):
    """Games between the two players only, so a weekly file of 10,000 games stays quick."""
    for block in re.split(r"(?=^\[Event )", text, flags=re.M):
        head = block[:1500]
        if re.search(r'\[(White|Black) "Carlsen', head) and re.search(r'\[(White|Black) "Le[, ]', head):
            g = chess.pgn.read_game(io.StringIO(block))
            if g:
                yield g


def compare(want: list[str], found: list) -> dict:
    best = {"status": "not_found"}
    for g in found:
        got = moves(g)
        n = next((i for i, (a, b) in enumerate(zip(want, got)) if a != b), min(len(want), len(got)))
        if got == want:
            return {"status": "identical", "common_plies": n, "date": g.headers.get("Date"), "result": g.headers.get("Result")}
        if n > best.get("common_plies", 20):
            best = {"status": "different", "common_plies": n, "archive_plies": len(got), "date": g.headers.get("Date")}
    return best


def main() -> None:
    a = argparse.ArgumentParser(); a.add_argument("--cache", default=str(HERE.parent / ".cache" / "pgn_archives"))
    cache = Path(a.parse_args().cache); cache.mkdir(parents=True, exist_ok=True)
    eps = json.loads((HERE / "games.json").read_text())["episodes"]
    pool, out = {}, {}
    for e in eps:
        want = moves(chess.pgn.read_game(io.StringIO((HERE.parent / "chess_database" / "hub_quang_liem" / "pgn" / f"{e['id']}.pgn").read_text())))
        assert len(want) == e["plies"], e["code"]
        rows = []
        for url in e["sources"]:
            if not url.endswith(".zip"):
                rows.append({"source": url, "status": "original_record"})
                continue
            if url not in pool:
                pool[url] = list(candidates(archive(url, cache)))
            rows.append({"source": url, **compare(want, pool[url])})
        out[e["id"]] = rows
        print(e["code"], len(want), [(r["source"].split("/")[-1], r["status"], r.get("common_plies"), r.get("date")) for r in rows])
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
