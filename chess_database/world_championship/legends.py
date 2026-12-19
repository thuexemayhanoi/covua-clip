"""World Chess Legends: build and verify the 30-game historical set.

Every move list comes from a downloaded source file (PGN Mentor event files,
TWIC weekly zips). Nothing is typed by hand. For each game:

* the game is located by event/round/player surnames, never by position in a file;
* comments, variations and NAGs are dropped (the source's annotations are not ours);
* every move is replayed with python-chess, and the result is checked against
  the final position when it is mate;
* the move list is compared with every second source available: another PGN
  source, and any move text found in the stored Wikipedia revision of the
  match article;
* each historical fact we may speak must quote a sentence that is present in
  that Wikipedia revision. Facts whose quote is missing are kept but marked
  unverified, and commentary must not use them.

Run ``python -m chess_database.world_championship.legends`` (or
``python studio.py legends``). Raw sources live under
``historical_archive/sources`` (not committed); ``fetch_sources.py`` downloads
them again and checks their SHA-256 against ``sources_manifest.json``.
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import unicodedata
import zipfile
from pathlib import Path

import chess
import chess.pgn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT / "historical_archive" / "sources"
SELECTION = HERE / "legends_selection.json"
PGN_DIR = HERE / "pgn"
OUT_JSON = HERE / "legends.json"
ALL_PGN = HERE / "legends_all.pgn"
EVIDENCE = ROOT / "historical_archive" / "verification"
MANIFEST = ROOT / "historical_archive" / "sources_manifest.json"

LICENSE_NOTE = (
    "Game score (moves, players, result, event, round) is a factual record. "
    "Taken from a free PGN download; source annotations, comments and variations "
    "were removed. No commentary, images or audio from the source are used."
)


# --------------------------------------------------------------------------- utils

def fold(s: str) -> str:
    """ASCII-fold and lowercase, for surname matching."""
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def decode(b: bytes) -> str:
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("latin-1")


# ------------------------------------------------------------------ PGN sources

_HEADER_CACHE: dict[str, list] = {}


def _headers_in(text: str) -> list:
    """[(offset, headers)] for every game; headers only, so a 10k-game TWIC issue scans fast."""
    key = hashlib.sha1(text.encode("utf-8", "replace")).hexdigest()
    if key not in _HEADER_CACHE:
        fh, out = io.StringIO(text), []
        while True:
            off = fh.tell()
            h = chess.pgn.read_headers(fh)
            if h is None:
                break
            out.append((off, h))
        _HEADER_CACHE[key] = out
    return _HEADER_CACHE[key]


def _game_at(text: str, off: int):
    fh = io.StringIO(text)
    fh.seek(off)
    return chess.pgn.read_game(fh)


def _match(h, spec) -> bool:
    if spec.get("event") and fold(spec["event"]) not in fold(h.get("Event", "")):
        return False
    if (h.get("Round") or "").strip() != spec["round"]:
        return False
    return fold(spec["white"]) in fold(h.get("White", "")) and fold(spec["black"]) in fold(h.get("Black", ""))


def source_text(spec) -> tuple[str, Path, str]:
    """Return (pgn text, raw file path, human-readable reference)."""
    if spec["type"] == "pgnmentor":
        p = SRC / "pgnmentor" / spec["file"]
        return decode(p.read_bytes()), p, f"pgnmentor:{spec['file']}"
    if spec["type"] == "twic":
        p = SRC / "twic" / spec["zip"]
        with zipfile.ZipFile(p) as z:
            name = next(n for n in z.namelist() if n.lower().endswith(".pgn"))
            return decode(z.read(name)), p, f"twic:{spec['zip']}/{name}"
    raise ValueError(f"unknown source type {spec['type']}")


def find_game(spec):
    text, path, ref = source_text(spec)
    hits = [off for off, h in _headers_in(text) if _match(h, spec)]
    if len(hits) != 1:
        raise LookupError(f"{ref}: {len(hits)} games match {spec}")
    return _game_at(text, hits[0]), path, ref, text


def uci_list(game) -> list[str]:
    return [m.uci() for m in game.mainline_moves()]


def event_games(text: str, spec) -> list:
    """All games of the same event (for match-score context)."""
    out = []
    for _, h in _headers_in(text):
        if spec.get("event") and fold(spec["event"]) not in fold(h.get("Event", "")):
            continue
        out.append(h)
    return out


def match_score(headers_list, spec, category: str) -> dict:
    """Points of the two players over the games of their encounter, from the source file.

    Title matches: every game between the two players in the file.
    Third-place: only games of the same knockout round (prefix before the dot).
    """
    a, b = fold(spec["white"]), fold(spec["black"])
    rnd_prefix = spec["round"].split(".")[0] + "." if category == "third_place" else None

    def key(h):
        r = (h.get("Round") or "0").split(".")
        try:
            return tuple(int(x) for x in r)
        except ValueError:
            return (0,)

    games = []
    for h in headers_list:
        w, bl = fold(h.get("White", "")), fold(h.get("Black", ""))
        if not ({a, b} <= {x for x in (a, b) if x in w or x in bl}):
            continue
        if not ((a in w and b in bl) or (b in w and a in bl)):
            continue
        if rnd_prefix and not (h.get("Round") or "").startswith(rnd_prefix):
            continue
        games.append(h)
    # Tiebreak games restart their round numbers at 1 (2006, 2012, 2016): when every game has a full date, order by
    # date first so rapid games sort after the classical ones instead of before round 5.
    dated = all("?" not in (h.get("Date") or "?") for h in games)
    games.sort(key=(lambda h: (h.get("Date"), key(h))) if dated else key)
    pts = {spec["white"]: 0.0, spec["black"]: 0.0}
    after = None
    for h in games:
        res = h.get("Result")
        w = spec["white"] if spec["white"].lower() in fold(h.get("White", "")) else spec["black"]
        bl = spec["black"] if w == spec["white"] else spec["white"]
        if res == "1-0":
            pts[w] += 1
        elif res == "0-1":
            pts[bl] += 1
        elif res == "1/2-1/2":
            pts[w] += 0.5
            pts[bl] += 0.5
        if after is None and (h.get("Round") or "").strip() == spec["round"] and \
                (not spec.get("date") or "?" in spec["date"] or h.get("Date") in (None, spec["date"])):
            after = dict(pts)
    return {"games_in_source": len(games), "after_this_game": after, "final_in_source": pts}


# ------------------------------------------------------------- Wikipedia source

_TEMPLATE_KEEP = ("nowrap", "chessan", "chesspunc", "nobr", "small")


def wiki_normalize(t: str) -> str:
    """Wikitext -> plain-ish text for quote checks and move-text scanning."""
    t = re.sub(r"<ref[^>]*/>|<ref[^>]*>.*?</ref>", " ", t, flags=re.S)
    t = re.sub(r"<!--.*?-->", " ", t, flags=re.S)
    t = re.sub(r"\{\{\s*nbsp\s*\}\}", " ", t, flags=re.I)
    for _ in range(4):  # inner templates first
        t = re.sub(r"\{\{\s*(%s)\s*\|([^{}|]*)\}\}" % "|".join(_TEMPLATE_KEEP), r"\2", t, flags=re.I)
        t = re.sub(r"\{\{\s*(?:em|chessgloss)\s*\|([^{}|]*)(?:\|[^{}]*)?\}\}", r"\1", t, flags=re.I)
        t = re.sub(r"\{\{\s*flag(?:icon|athlete)\s*\|([^{}|]*)(?:\|[^{}]*)?\}\}", " ", t, flags=re.I)
    t = re.sub(r"\[\[[^\]|]*\|([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"\[\[([^\]]*)\]\]", r"\1", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = t.replace("'''", "").replace("''", "")
    t = t.replace("\u2013", "-").replace("\u2014", "-").replace("\u2212", "-").replace("\u00a0", " ")
    return re.sub(r"\s+", " ", t)


def wiki_text(page: str) -> str:
    return (SRC / "wikipedia" / f"{page}.wiki").read_text(encoding="utf-8")


_MOVENUM = re.compile(r"^\d+\.(?:\.\.)?")
_RESULTS = {"1-0", "0-1", "1/2-1/2", "½-½", "*"}


def _parse_lenient(board: chess.Board, tok: str):
    tok = tok.strip().rstrip("!?")
    tok = re.sub(r"[!?]+$", "", tok)
    if not tok:
        return None
    tok = tok.replace("0-0-0", "O-O-O").replace("0-0", "O-O")
    try:
        return board.parse_san(tok)
    except ValueError:
        pass
    bare = tok.replace("x", "").replace("+", "").replace("#", "").replace("=", "")
    m = re.fullmatch(r"([a-h])([a-h][1-8])([QRBN])?", bare)  # descriptive pawn capture: cd5, fe3
    cands = []
    for mv in board.legal_moves:
        san = board.san(mv).replace("x", "").replace("+", "").replace("#", "").replace("=", "")
        if san == bare:
            cands.append(mv)
        elif m and board.piece_type_at(mv.from_square) == chess.PAWN and board.is_capture(mv):
            if (chess.square_name(mv.from_square)[0] == m.group(1)
                    and chess.square_name(mv.to_square) == m.group(2)
                    and (mv.promotion is None) == (m.group(3) is None)):
                cands.append(mv)
    return cands[0] if len(cands) == 1 else None


def wiki_sequences(norm: str, min_plies: int = 10) -> list[list[str]]:
    """Every legal move sequence that starts at '1.' in the normalized text."""
    seqs = []
    for m in re.finditer(r"(?<![\d.])1\.\s?(?=[a-hNBRQKO0])", norm):
        tail = norm[m.start(): m.start() + 6000]
        tail = re.sub(r"\([^()]*\)", " ", tail)  # inline notes "(This bold move ...)"
        board, out = chess.Board(), []
        for raw in tail.split(" "):
            tok = _MOVENUM.sub("", raw)
            if not tok:
                continue
            if tok in _RESULTS or raw in _RESULTS:
                break
            mv = _parse_lenient(board, tok)
            if mv is None:
                break
            out.append(mv.uci())
            board.push(mv)
        if len(out) >= min_plies:
            seqs.append(out)
    return seqs


def compare(ref: list[str], other: list[str]) -> dict:
    n = 0
    for x, y in zip(ref, other):
        if x != y:
            break
        n += 1
    if n == len(ref) == len(other):
        status = "identical"
    elif n == len(other):
        status = "prefix_of_reference"  # other source stops early, never disagrees
    elif n == len(ref):
        status = "longer_than_reference"
    else:
        status = "diverges"
    return {"status": status, "common_plies": n, "reference_plies": len(ref), "other_plies": len(other),
            "first_divergence_ply": None if status != "diverges" else n + 1}


# ------------------------------------------------------------------- building

def clean_pgn(game, meta: dict, primary_ref: str) -> str:
    g = chess.pgn.Game()
    h = game.headers
    for k in ("Event", "Site", "Date", "Round", "White", "Black", "Result"):
        g.headers[k] = h.get(k, "?")
    if h.get("ECO"):
        g.headers["ECO"] = h["ECO"]
    for k in ("WhiteElo", "BlackElo", "EventDate"):
        if h.get(k):
            g.headers[k] = h[k]
    g.headers["LegendID"] = meta["id"]
    g.headers["Source"] = primary_ref
    node = g
    for mv in game.mainline_moves():
        node = node.add_variation(mv)
    g.headers["PlyCount"] = str(len(list(g.mainline_moves())))
    exporter = chess.pgn.StringExporter(headers=True, variations=False, comments=False)
    return g.accept(exporter) + "\n"


def legality(game) -> dict:
    board = game.board()
    errors = [str(e) for e in game.errors]
    for mv in game.mainline_moves():
        if mv not in board.legal_moves:
            errors.append(f"illegal {mv.uci()} at ply {board.ply() + 1}")
            break
        board.push(mv)
    res = game.headers.get("Result")
    end = "checkmate" if board.is_checkmate() else "stalemate" if board.is_stalemate() else "resignation_or_agreement"
    consistent = True
    if board.is_checkmate():
        consistent = res == ("0-1" if board.turn == chess.WHITE else "1-0")
    return {"legal": not errors, "errors": errors, "final_fen": board.fen(), "ending": end,
            "result_consistent_with_final_position": consistent}


def check_facts(meta: dict, norm: str) -> list[dict]:
    low = norm.lower()
    out = []
    for f in meta.get("facts", []):
        q = re.sub(r"\s+", " ", f["evidence"].replace("\u2013", "-")).lower()
        out.append({**f, "source": f"wikipedia:{meta['wiki']}", "verified": q in low})
    site_ok = meta["site"].split(",")[0].lower()[:8] in low
    out.append({"vi": f"Địa điểm: {meta['site']}", "evidence": meta["site"], "source": f"wikipedia:{meta['wiki']}",
                "verified": site_ok, "kind": "site"})
    return out


def build(write: bool = True) -> dict:
    sel = json.loads(SELECTION.read_text(encoding="utf-8"))["games"]
    revids = json.loads((SRC / "wikipedia" / "revids.json").read_text()) if (SRC / "wikipedia" / "revids.json").exists() else {}
    wiki_cache: dict[str, tuple[str, list]] = {}
    used_raw: dict[str, Path] = {}
    records, pgns = [], []
    for meta in sel:
        game, path, ref, text = find_game(meta["primary"])
        used_raw[str(path.relative_to(ROOT))] = path
        moves = uci_list(game)
        leg = legality(game)
        pgn = clean_pgn(game, meta, ref)
        checks = []
        for sec in meta.get("secondary", []):
            g2, p2, ref2, _ = find_game(sec)
            used_raw[str(p2.relative_to(ROOT))] = p2
            c = compare(moves, uci_list(g2))
            c.update(source=ref2, result_matches=g2.headers.get("Result") == game.headers.get("Result"))
            checks.append(c)
        page = meta["wiki"]
        if page not in wiki_cache:
            norm = wiki_normalize(wiki_text(page))
            wiki_cache[page] = (norm, wiki_sequences(norm))
            used_raw[f"historical_archive/sources/wikipedia/{page}.wiki"] = SRC / "wikipedia" / f"{page}.wiki"
        norm, seqs = wiki_cache[page]
        best = max((compare(moves, s) for s in seqs), key=lambda c: c["common_plies"], default=None)
        if best and best["common_plies"] >= 10:
            best.update(source=f"wikipedia:{page}")
            checks.append(best)
        facts = check_facts(meta, norm)
        two_source = any(c["status"] == "identical" for c in checks)
        partial = any(c["status"] == "prefix_of_reference" for c in checks)
        longer = any(c["status"] == "longer_than_reference" for c in checks)
        level = ("two_sources_identical" if two_source else
                 "second_source_partial" if partial else
                 "second_source_longer" if longer else
                 "diverging_sources" if checks else "single_source")
        score = match_score(event_games(text, meta["primary"]), meta["primary"], meta["category"])
        rec = {
            "id": meta["id"], "category": meta["category"], "event": meta["event"], "event_vi": meta["event_vi"],
            "year": meta["year"], "site": meta["site"], "phase": meta["phase"], "game_no": meta["game_no"],
            "nature_vi": meta["nature_vi"],
            "round": game.headers.get("Round"), "date": game.headers.get("Date"),
            "white": game.headers.get("White"), "black": game.headers.get("Black"),
            "result": game.headers.get("Result"), "eco": game.headers.get("ECO"),
            "plies": len(moves), "moves_sha256": sha256_bytes(" ".join(moves).encode()),
            "pgn_path": f"{PGN_DIR.relative_to(ROOT).as_posix()}/{meta['id']}.pgn",
            "pgn_sha256": sha256_bytes(pgn.encode()),
            "primary_source": ref, "cross_checks": checks, "verification_level": level,
            "legality": leg, "match_score_from_source": score, "facts": facts,
            "wiki_revision": revids.get(page.replace("%27", "'").replace("_", " ")),
            "license": LICENSE_NOTE,
        }
        records.append(rec)
        pgns.append((meta["id"], pgn))

    summary = summarize(records)
    out = {"summary": summary, "games": records}
    if write:
        PGN_DIR.mkdir(exist_ok=True)
        EVIDENCE.mkdir(parents=True, exist_ok=True)
        for gid, pgn in pgns:
            (PGN_DIR / f"{gid}.pgn").write_text(pgn, encoding="utf-8")
        ALL_PGN.write_text("".join(p for _, p in pgns), encoding="utf-8")
        OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        for r in records:
            (EVIDENCE / f"{r['id']}.json").write_text(json.dumps(
                {k: r[k] for k in ("id", "primary_source", "cross_checks", "verification_level", "legality",
                                   "facts", "moves_sha256", "pgn_sha256", "wiki_revision")},
                ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        write_manifest(used_raw, revids)
    return out


def summarize(records: list[dict]) -> dict:
    from collections import Counter
    return {
        "games": len(records),
        "by_category": dict(Counter(r["category"] for r in records)),
        "decisive": sum(r["result"] in ("1-0", "0-1") for r in records),
        "legal": sum(r["legality"]["legal"] for r in records),
        "result_consistent": sum(r["legality"]["result_consistent_with_final_position"] for r in records),
        "verification_levels": dict(Counter(r["verification_level"] for r in records)),
        "facts_total": sum(len(r["facts"]) for r in records),
        "facts_verified": sum(f["verified"] for r in records for f in r["facts"]),
        "phases": dict(Counter(r["phase"] for r in records)),
    }


def write_manifest(used: dict[str, Path], revids: dict) -> None:
    entries = []
    for rel, p in sorted(used.items()):
        kind = p.parent.name
        if kind == "pgnmentor":
            url = f"https://www.pgnmentor.com/events/{p.name}"
        elif kind == "twic":
            url = f"https://theweekinchess.com/zips/{p.name}"
        else:
            title = p.stem
            rev = revids.get(title.replace("%27", "'").replace("_", " "), {})
            url = f"https://en.wikipedia.org/w/index.php?title={title}&action=raw" + (
                f"&oldid={rev['revid']}" if rev else "")
        entries.append({"path": rel, "url": url, "bytes": p.stat().st_size, "sha256": sha256_file(p)})
    MANIFEST.write_text(json.dumps({"_doc": "Raw sources used by legends.py. Not committed; "
                                    "fetch_sources.py downloads them and checks sha256.",
                                    "files": entries}, indent=1) + "\n", encoding="utf-8")


LEVEL_VI = {
    "two_sources_identical": "Hai nguồn trùng khớp toàn bộ nước đi",
    "second_source_partial": "Nguồn thứ hai chỉ có phần đầu ván, không mâu thuẫn",
    "second_source_longer": "Nguồn thứ hai dài hơn ở cuối ván (ghi chú riêng), phần chung trùng khớp",
    "diverging_sources": "Hai nguồn lệch nhau: chưa dùng cho video",
    "single_source": "Một nguồn nước đi; kết quả và bối cảnh đối chiếu Wikipedia",
}
PHASE_VI = {"classical": "Cờ tiêu chuẩn", "rapid_tiebreak": "Cờ nhanh (tie-break)"}


def write_reports(out: dict) -> None:
    rows = out["games"]
    s = out["summary"]
    md = ["# WORLD CHESS LEGENDS — 30 ván lịch sử đã xác minh", "",
          "Sinh tự động bởi `python -m chess_database.world_championship.legends` từ `legends.json`. Không sửa tay.", "",
          f"- Tổng: **{s['games']}** ván ({s['by_category'].get('title_match', 0)} ván tranh ngôi/chung kết, "
          f"{s['by_category'].get('third_place', 0)} ván tranh hạng ba chính thức)",
          f"- Phân thắng thua: **{s['decisive']}/{s['games']}**; hợp lệ theo luật: **{s['legal']}/{s['games']}**; "
          f"kết quả khớp thế cờ cuối: **{s['result_consistent']}/{s['games']}**",
          f"- Thể thức: {', '.join(f'{PHASE_VI[k]} {v}' for k, v in s['phases'].items())}",
          f"- Mức xác minh: " + "; ".join(f"{LEVEL_VI[k]}: {v}" for k, v in s["verification_levels"].items()),
          f"- Dữ kiện lịch sử có trích dẫn khớp bản Wikipedia đã lưu: **{s['facts_verified']}/{s['facts_total']}**", "",
          "Nguồn nước đi: PGN Mentor (tải tự do) và The Week in Chess. Chỉ giữ biên bản (nước đi, kỳ thủ, kết quả, giải, ván); "
          "bỏ toàn bộ chú thích, biến phụ của nguồn. Không dùng lời bình, ảnh hay âm thanh của bên thứ ba.", "",
          "Ván 3 và 4 trong danh sách tranh hạng ba là ván tie-break cờ nhanh, ghi rõ ở cột Thể thức. "
          "Ván 2023 tranh ngôi là ván tie-break cờ nhanh số 4.", "",
          "| ID | Giải | Năm | Địa điểm | Ván | Thể thức | Trắng | Đen | KQ | ECO | Ply | Xác minh |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['id']} | {r['event']} | {r['year']} | {r['site']} | {r['round']} | {PHASE_VI[r['phase']]} | "
                  f"{r['white']} | {r['black']} | {r['result']} | {r['eco'] or ''} | {r['plies']} | {r['verification_level']} |")
    md += ["", "## Ghi chú đối chiếu", ""]
    for r in rows:
        for c in r["cross_checks"]:
            if c["status"] != "identical":
                md.append(f"- **{r['id']}** — {c['source']}: {c['status']}, trùng {c['common_plies']}/{c['reference_plies']} ply"
                          f" (nguồn kia {c['other_plies']} ply). Video dùng biên bản nguồn chính.")
    md += ["", "## Dữ kiện lịch sử đã xác minh (được phép dùng trong lời bình)", ""]
    for r in rows:
        md.append(f"### {r['id']} — {r['white']} vs {r['black']} ({r['result']})")
        md.append(f"{r['nature_vi']}. {r['event_vi']}, {r['site']}.")
        for f in r["facts"]:
            if f.get("kind") == "site":
                continue
            md.append(f"- {'✔' if f['verified'] else '✘ CHƯA XÁC MINH'} {f['vi']}  \n  _\"{f['evidence']}\"_ ({f['source']})")
        sc = r["match_score_from_source"]
        if sc.get("after_this_game"):
            md.append(f"- Tỉ số sau ván này theo dữ liệu nguồn: " + ", ".join(f"{k} {v:g}" for k, v in sc["after_this_game"].items()))
        md.append("")
    (ROOT / "WORLD_CHESS_LEGENDS.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "HISTORICAL_30"
    head = ["id", "category", "event", "year", "site", "round", "game_no", "phase", "date", "white", "black", "result",
            "eco", "plies", "verification_level", "primary_source", "second_sources", "moves_sha256", "pgn_sha256",
            "pgn_path", "facts_verified", "facts_total", "legal", "license"]
    ws.append(head)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="3A2A10")
    for r in rows:
        ws.append([r["id"], r["category"], r["event"], r["year"], r["site"], r["round"], r["game_no"], r["phase"],
                   r["date"], r["white"], r["black"], r["result"], r["eco"], r["plies"], r["verification_level"],
                   r["primary_source"], "; ".join(f"{c['source']}={c['status']}" for c in r["cross_checks"]),
                   r["moves_sha256"], r["pgn_sha256"], r["pgn_path"], sum(f["verified"] for f in r["facts"]),
                   len(r["facts"]), r["legality"]["legal"], r["license"]])
    ws2 = wb.create_sheet("FACTS")
    ws2.append(["id", "fact_vi", "evidence_quote", "source", "verified"])
    for r in rows:
        for f in r["facts"]:
            ws2.append([r["id"], f["vi"], f["evidence"], f["source"], f["verified"]])
    ws3 = wb.create_sheet("SUMMARY")
    for k, v in s.items():
        ws3.append([k, json.dumps(v, ensure_ascii=False) if isinstance(v, dict) else v])
    for w in (ws, ws2):
        for col in w.columns:
            w.column_dimensions[col[0].column_letter].width = min(60, max(10, max(len(str(c.value or "")) for c in col) + 2))
    wb.save(ROOT / "WORLD_CHESS_LEGENDS_MATRIX.xlsx")


def use_set(name: str) -> None:
    """Point the builder at another hand-curated set (e.g. season02) without touching the Season 01 files."""
    global SELECTION, PGN_DIR, OUT_JSON, ALL_PGN, MANIFEST
    base = ROOT / "chess_database" / name
    SELECTION, PGN_DIR, OUT_JSON, ALL_PGN = (base / "legends_selection.json", base / "pgn", base / "legends.json",
                                             base / "legends_all.pgn")
    MANIFEST = base / "sources_manifest.json"


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2 and sys.argv[1] == "--set":
        use_set(sys.argv[2])
    o = build()
    if OUT_JSON.parent == HERE:
        write_reports(o)
    print(json.dumps(o["summary"], ensure_ascii=False, indent=1))
    for r in o["games"]:
        cc = ", ".join(f"{c['source'].split(':')[0]}={c['status']}({c['common_plies']}/{c['reference_plies']})" for c in r["cross_checks"])
        nf = sum(not f["verified"] for f in r["facts"])
        print(f"{r['id']:16} {r['white'][:18]:18} {r['black'][:18]:18} {r['result']:7} {r['plies']:3} "
              f"legal={r['legality']['legal']} {r['verification_level']:22} unverified_facts={nf} | {cc}")
