"""So kỳ phổ một nguồn với nguồn thứ hai, từng nước một; chỉ khi giống hệt mới ghi vào games.json.

    python -m season03.second_source [--write]

Bảng NGUON ghi rõ tệp, địa chỉ và cách đọc. Nước đi được đọc từ nguồn thứ hai trước (python-chess kiểm tính hợp lệ), rồi mới
so với PGN của repo. Sau khi ghi, chạy lại python -m season03.dossier để cập nhật hồ sơ kiểm chứng.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import sys
from pathlib import Path

import chess
import chess.pgn

ROOT = Path(__file__).resolve().parents[1]; BASE = ROOT / "chess_database" / "season03"; SRC = ROOT / "historical_archive" / "sources"
WP = "https://en.wikipedia.org/w/index.php?title={}&oldid={}"
WINTER = "https://www.chesshistory.com/winter/extra/{}.html"
DORT = "http://en.chessbase.com/portals/4/files/news/2010/events/games/dort10.pgn"
# id ván: (tệp, cách đọc, tên trang Wikipedia hoặc (Trắng, Đen) trong PGN)
NGUON = {"HIST_IMMORTAL": ("wikipedia/Immortal_Game.wiki", "wiki_bold", "Immortal_Game"),
         "LODZ1907_ROTRUB": ("wikipedia/Rotlewi_versus_Rubinstein.wiki", "wiki_bold", "Rotlewi_versus_Rubinstein"),
         "BRES1912_LEVMAR": ("wikipedia/Levitsky_versus_Marshall.wiki", "wiki_bold", "Levitsky_versus_Marshall"),
         "HAST1895_STEBAR": ("chesshistory/steinitzvonbardeleben.html", "winter", "1 e4 e5 2 Nf3 Nc6 3 Bc4"),
         "HIST_LASKER_THOMAS": ("chesshistory/laskerthomas.html", "winter", "1 d4 e6 2 Nf3 f5 3 Nc3 Nf6 4 Bg5 Be7 5 Bxf6 Bxf6 6 e4 fxe4 7 Nxe4 b6 8 Ne5 O-O 9 Bd3 Bb7 10 Qh5"),
         "DORT2010_LEPON": ("chessbase/dort10.pgn", "pgn", ("Le Quang", "Ponomariov")),
         "DORT2010_LEKLE": ("chessbase/dort10.pgn", "pgn", ("Leko", "Le Quang"))}


def san_moves(text: str) -> list[str]:
    """Các nước hợp lệ liên tiếp từ thế cờ đầu, đọc từ chữ của nguồn; dừng ở chữ đầu tiên không phải nước đi hợp lệ."""
    text = re.sub(r"\{\{chessAN\|([^}]*)\}\}", r"\1", text); text = re.sub(r"\{\{[^}]*\}\}", "", text)
    b, out = chess.Board(), []
    for w in re.sub(r"\d+\.(\.\.)?|…", " ", text).split():
        w = w.strip("!?'.,;").replace("0-0-0", "O-O-O").replace("0-0", "O-O")
        if not w: continue
        try: m = b.parse_san(w)
        except ValueError: break
        out.append(m.uci()); b.push(m)
    return out


def read(path: Path, how: str, key) -> list[str]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    if how == "pgn":
        f = io.StringIO(raw)
        while (g := chess.pgn.read_game(f)) is not None:
            if g.headers["White"].startswith(key[0]) and g.headers["Black"].startswith(key[1]): return [m.uci() for m in g.mainline_moves()]
        raise LookupError(key)
    if how == "wiki_bold":      # nước của ván in đậm, lời bình in thường
        return san_moves(" ".join(x for x in re.findall(r"'''(.+?)'''", raw) if re.match(r"\d+\.", x) or re.match(r"[RNBQK]?[a-h1-8]?x?[a-h][1-8]", x)))
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]*>", " ", path.read_text(encoding="latin-1")))      # Winter viết "1 e4 e5 2 Nf3", không có dấu chấm
    return san_moves(re.sub(r"\b\d{1,2} (?=[a-hRNBQKO])", " ", t[t.index(key):][:1500]))


def main(write: bool) -> None:
    p = BASE / "games.json"; doc = json.loads(p.read_text()); by = {g["id"]: g for g in doc["games"]}
    revs = json.loads((SRC / "wikipedia" / "revids.json").read_text())
    for gid, (ten, how, key) in NGUON.items():
        g = by[gid]; ta = [m.uci() for m in chess.pgn.read_game(open(ROOT / g["pgn_path"])).mainline_moves()]
        ho = read(SRC / ten, how, key)
        chung = next((i for i, (a, b) in enumerate(zip(ta, ho)) if a != b), min(len(ta), len(ho)))
        giong = ta == ho
        print(f"{gid}: repo {len(ta)} nửa nước, nguồn hai {len(ho)}, chung {chung} -> {'GIỐNG HỆT' if giong else 'KHÁC'}")
        if write and giong and g["source_level"] == "mot_kho":
            url = DORT if how == "pgn" else WINTER.format(Path(ten).stem) if how == "winter" else WP.format(key, revs[key.replace("_", " ")]["revid"])
            g["sources"].append(url); g["source_level"] = "khop_nhieu_kho"
            g["second_source_sha256"] = hashlib.sha256((SRC / ten).read_bytes()).hexdigest()
    if write: p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main("--write" in sys.argv)
