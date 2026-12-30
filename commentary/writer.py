"""Grounded Vietnamese commentary (Claude API) + deterministic fact check + offline fallback.

Claude only writes prose around a fact sheet built from the engine analysis. It never sees
or decides moves. A validator then rejects any line that names a tactic the position does
not contain, or a square that is not in the relevant moves/lines; rejected lines are repaired
once with the cheap model, and dropped (replaced by a template line) if still wrong.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

import chess

from chess_analysis.analyze import mate_after
from commentary import claude_client as cc
from tts.giong import co_ten

ROOT = Path(__file__).resolve().parents[1]
PIECE_VI = {"p": "Tốt", "n": "Mã", "b": "Tượng", "r": "Xe", "q": "Hậu", "k": "Vua"}
LABEL_VI = {"brilliant": "nước đi xuất sắc (!!)", "great": "nước đi duy nhất giữ thế (!)", "best": "nước tốt nhất",
            "good": "nước tốt", "inaccuracy": "thiếu chính xác (?!)", "mistake": "sai lầm (?)", "blunder": "sai lầm nghiêm trọng (??)",
            "mate": "chiếu hết", "book": "nước khai cuộc theo sách"}
MOTIF_VI = {"fork": "đòn đôi (chĩa đôi)", "pin": "đòn ghim", "skewer": "đòn xiên", "sacrifice": "thí quân",
            "discovered_check": "chiếu mở", "discovered_attack": "tấn công mở", "double_check": "chiếu kép",
            "checkmate": "chiếu hết", "back_rank_mate": "chiếu hết hàng cuối", "smothered_mate": "chiếu hết ngạt",
            "promotion": "phong cấp", "underpromotion": "phong cấp thấp", "en_passant": "bắt tốt qua đường", "castling": "nhập thành",
            "deflection": "đòn chệch hướng (kéo quân phòng thủ khỏi vị trí)"}
# words in narration -> motif that must be present near the anchor ply
KEYWORDS = [
    (r"chĩa đôi|đòn đôi|tấn công kép|bắt đôi", {"fork", "double_check"}),
    (r"\bghim\b|bị ghim|đòn ghim|\bghìm\b|bị ghìm", {"pin"}),
    (r"\bxiên\b|đòn xiên", {"skewer"}),
    (r"chiếu mở", {"discovered_check"}),
    (r"chiếu kép", {"double_check"}),
    (r"\bthí\b|thí quân|hiến tế|dâng (quân|Mã|Tượng|Xe|Hậu)", {"sacrifice"}),
    (r"chiếu hết", {"checkmate"}),
    (r"phong cấp|phong Hậu", {"promotion", "underpromotion"}),
    (r"qua đường", {"en_passant"}),
    (r"nhập thành", {"castling"}),
    (r"chệch hướng|lôi kéo|kéo .{0,24}khỏi", {"deflection"}),
]
SQUARE_RE = re.compile(r"\b([a-h][1-8])\b")

SYSTEM = """Bạn là biên kịch kiêm bình luận viên của kênh YouTube "Đấu Trường Cờ Vua 3D": các quân cờ là chiến binh La Mã
trong một đấu trường. Nơi chốn, thời điểm và ánh sáng lấy đúng theo trường "bối cảnh" của bảng dữ kiện (vd ban đêm thì không
nói nắng, không ở Colosseum thì không gọi là Colosseum). Giọng đọc là nam trưởng thành, trầm, điềm tĩnh và hào hùng.

QUY TẮC BẮT BUỘC
1. Chỉ dựa vào BẢNG DỮ KIỆN. Không tự nghĩ ra nước đi, biến, đánh giá hay chiến thuật. Chỉ gọi tên một chiến thuật
   (đòn đôi, ghim, xiên, thí quân, chiếu mở, chiếu kép, chiếu hết, phong cấp...) khi nó có trong cột "motifs" của đúng nước đó
   hoặc của nước liền kề. Không dùng chữ "thí" hay "hy sinh" theo nghĩa bóng.
2. Chỉ nhắc tới ô cờ (vd e4, f7) có trong nước đi hoặc biến được cung cấp quanh thời điểm đó.
3. Đánh giá chỉ được diễn đạt bằng con số trong bảng (lợi thế tính bằng "tốt", hoặc "cơ hội thắng"). Không nói Elo.
   NGUỒN VÁN (trường "nguồn ván" trong bảng) quyết định cách giới thiệu người chơi:
   - "engine": hai đấu sĩ là nhân vật hư cấu do cùng một engine Stockfish điều khiển, chỉ khác sở thích khai cuộc và ngân sách
     tính toán (hạng S/A/B/C). Không nói đấu sĩ nào thông minh hơn.
   - "lịch sử": đây là ván do chính những kỳ thủ có thật chơi (năm, nơi chốn có trong bảng). Engine Stockfish CHỈ dùng để phân
     tích sau ván. TUYỆT ĐỐI không nói engine điều khiển hay chơi các nước này. Không bịa giai thoại ngoài dữ kiện.
   Có thể tưởng tượng họ như đấu sĩ trong đấu trường, nhưng không đổi sự thật ai đã chơi ván cờ.
7. Số đọc thành lời cho TTS: KHÔNG viết số thập phân và KHÔNG dùng ký hiệu %. Làm tròn lợi thế tới nửa tốt rồi nói bằng lời
   ("hơn ba tốt", "khoảng một tốt rưỡi", "gần như cân bằng"); cơ hội thắng làm tròn số nguyên và viết "phần trăm"
   (vd "86 phần trăm").
4. Viết cho máy đọc (TTS): không dùng ký hiệu như Nf3, +, #, !!, ?!. Gọi nước đi bằng lời: "Mã nhảy f3", "Tượng ăn Mã ở f6",
   "Xe chiếu ở e8". Ô cờ viết liền như e4, f7. Số viết bằng chữ số. Mỗi câu ngắn, rõ, tối đa khoảng 40 chữ.
5. Tỉ lệ nội dung: khoảng 60% phân tích chiến thuật (beat "tactical"), 25% kể chuyện La Mã (beat "story": đấu trường, khán
   giả, quân đoàn, hoàng đế, vinh quang), 15% cao trào hùng tráng (beat "epic"). Không bạo lực máu me.
6. Tiếng Việt chuẩn, tự nhiên, không lặp từ sáo rỗng. Không chào hỏi lặp lại.
8. Nói thẳng với người xem, không nhắc tới "bảng dữ kiện", "dữ kiện", "nhãn" hay cách hệ thống chấm điểm. Viết "Engine chấm
   đây là nước tốt nhất", "Đây là một đòn thí quân", không viết "Dữ kiện ghi..." hay "theo nhãn của ván"."""

SCHEMA = {
    "type": "object",
    "properties": {
        "lines": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "anchor": {"type": "string", "enum": ["intro", "ply", "outro"]},
                    "ply": {"type": "integer"},
                    "beat": {"type": "string", "enum": ["tactical", "story", "epic"]},
                    "text": {"type": "string"},
                },
                "required": ["anchor", "ply", "beat", "text"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["lines"],
    "additionalProperties": False,
}


def pawns(cp):
    return None if cp is None else round(cp / 100, 1)


def fact_sheet(an: dict, meta: dict, focus_plies: set[int], max_plain: int = 400) -> str:
    rows = []
    for p in an["plies"]:
        side = "Trắng" if p["side"] == "white" else "Đen"
        wcp = p.get("white_cp_after")
        wm, mated = mate_after(p.get("white_mate_after"), p["side"] == "white")
        if mated:
            ev = f"chiếu hết, {'Trắng' if mated == 'w' else 'Đen'} thắng"
        elif wm:
            ev = f"{'Trắng' if wm > 0 else 'Đen'} chiếu hết sau {abs(wm)} nước nữa"
        elif wcp is not None and abs(wcp) >= 1000:
            # tablebase and near-mate scores (e.g. -88 pawns) mean nothing read aloud: name the side that is winning
            ev = f"{'Trắng' if wcp > 0 else 'Đen'} thắng quyết định (không đọc con số)"
        else:
            ev = f"{pawns(wcp):+} tốt (dương = Trắng hơn)" if wcp is not None else "?"
        line = {"ply": p["ply"], "nước": f"{(p['ply'] + 1) // 2}{'.' if p['side'] == 'white' else '...'} {p['san']}", "bên": side,
                "mô tả": describe(p), "nhãn": LABEL_VI.get(p["label"], p["label"]), "đánh giá sau nước": ev,
                "cơ hội thắng của bên đi (phần trăm)": round(p["wp_played"]),
                "motifs": [MOTIF_VI.get(m["type"], m["type"]) + " " + json.dumps(m["evidence"], ensure_ascii=False) for m in p["motifs"]]}
        if p["ply"] in focus_plies:
            line["nước tốt nhất theo engine"] = p["best_san"]
            line["biến tốt nhất"] = " ".join(p["best_pv_san"][:6])
            line["mất cơ hội thắng (phần trăm)"] = round(p["wp_loss"])
            if p.get("hanging_after"):
                line["quân bị bỏ ngỏ sau nước này"] = p["hanging_after"]
            line["TRỌNG ĐIỂM"] = True
        rows.append(line)
    hist = str(meta.get("source", "")).startswith("PGN lịch sử")
    head = {"nguồn ván": "lịch sử" if hist else "engine", "Trắng": meta.get("white"), "Đen": meta.get("black"),
            "kết quả": meta.get("result"), "kết thúc": meta.get("termination"), "sự kiện": meta.get("event"),
            "nơi": meta.get("site"), "năm": meta.get("year"), "vòng": meta.get("round"), "khai cuộc": meta.get("opening"),
            "bối cảnh": meta.get("setting"),
            "engine phân tích": an.get("engine"), "phân tích": an.get("settings", {}),
            "ghi chú": ("Ván do người thật chơi; engine chỉ phân tích." if hist else
                        meta.get("players_note") or "Hai đấu sĩ hư cấu, cùng engine Stockfish 19, khác repertoire và ngân sách nút.")}
    return "BẢNG DỮ KIỆN (JSON)\n" + json.dumps({"ván": head, "các nước": rows}, ensure_ascii=False)


def describe(p: dict) -> str:
    b = chess.Board(p["fen_before"]) if p.get("fen_before") else None
    if b is None:
        return p["san"]
    mv = chess.Move.from_uci(p["uci"])
    pc = b.piece_at(mv.from_square)
    name = PIECE_VI[pc.symbol().lower()]
    to = chess.square_name(mv.to_square)
    if b.is_castling(mv):
        s = "nhập thành cánh Vua" if b.is_kingside_castling(mv) else "nhập thành cánh Hậu"
    elif b.is_capture(mv):
        cap = b.piece_at(mv.to_square) or chess.Piece(chess.PAWN, not b.turn)
        s = f"{name} {chess.square_name(mv.from_square)} ăn {PIECE_VI[cap.symbol().lower()]} ở {to}"
    else:
        s = f"{name} từ {chess.square_name(mv.from_square)} đến {to}"
    if mv.promotion:
        s += f", phong {PIECE_VI[chess.piece_symbol(mv.promotion)]}"
    b.push(mv)
    if b.is_checkmate():
        s += ", chiếu hết"
    elif b.is_check():
        s += ", chiếu"
    return s


def _allowed(an: dict, ply: int, window: int = 2) -> tuple[set[str], set[str]]:
    motifs, squares = set(), set()
    for p in an["plies"]:
        if abs(p["ply"] - ply) <= window:
            motifs |= {m["type"] for m in p["motifs"]}
            for u in [p["uci"]] + ([p["best_uci"]] if p.get("best_uci") else []):
                if u:
                    squares |= {u[:2], u[2:4]}
            for s in p["best_pv_san"][:8] + [l for ln in p.get("lines", []) for l in ln.get("pv_san", [])[:6]]:
                squares |= set(re.findall(r"[a-h][1-8]", s))   # squares inside SAN tokens such as Qa6, Nxb7
                if s.startswith("O-O"):
                    motifs.add("castling")                      # castling inside an engine line may be named
            for m in p["motifs"]:
                squares |= set(SQUARE_RE.findall(json.dumps(m["evidence"])))
            for h in p.get("hanging_after") or []:
                squares.add(h["square"])
    for p in an["plies"]:  # played_pv stored as uci
        if abs(p["ply"] - ply) <= window:
            for u in p["played_pv"][:6]:
                if len(u) >= 4:
                    squares |= {u[:2], u[2:4]}
    return motifs, squares


def undouble(lines: list[dict]) -> list[dict]:
    """"Đen hơn" + "hơn ba tốt" is written "Đen hơn hơn ba tốt" by the model now and then: one "hơn" is read aloud."""
    for l in lines:
        l["text"] = re.sub(r"\b(hơn)(\s+hơn)+\b", r"\1", l["text"], flags=re.I)
    return lines


def validate(lines: list[dict], an: dict) -> list[dict]:
    issues = []
    all_motifs = {m["type"] for p in an["plies"] for m in p["motifs"]}
    last = an["plies"][-1]["ply"] if an["plies"] else 0
    for i, ln in enumerate(lines):
        text = ln["text"]
        if ln["anchor"] == "ply":
            motifs, squares = _allowed(an, ln["ply"])
        else:  # intro/outro may summarise the whole game
            motifs, squares = all_motifs, set().union(*[_allowed(an, p["ply"], 0)[1] for p in an["plies"]]) if an["plies"] else set()
        for pat, need in KEYWORDS:
            if re.search(pat, text, flags=re.IGNORECASE) and not (need & motifs):
                issues.append({"i": i, "kind": "unsupported_tactic", "pattern": pat, "text": text})
        for s in SQUARE_RE.findall(text):
            if s not in squares:
                issues.append({"i": i, "kind": "unsupported_square", "square": s, "text": text})
        if re.search(r"[A-Z][a-h]?x?[a-h][1-8][+#]?|!!|\?!|\bElo\b", text):
            issues.append({"i": i, "kind": "notation_or_elo", "text": text})
        if co_ten(text):
            issues.append({"i": i, "kind": "voice_name", "text": text})
        if re.search(r"\d[.,]\d|%", text):
            issues.append({"i": i, "kind": "number_format", "text": text})
        if an.get("meta", {}).get("source", "").startswith("PGN lịch sử") and re.search(r"(engine|Stockfish)[^.]*(điều khiển|chơi|cầm quân)", text, re.I):
            issues.append({"i": i, "kind": "false_engine_claim", "text": text})
        if ln["anchor"] == "ply" and not (1 <= ln["ply"] <= last):
            issues.append({"i": i, "kind": "bad_anchor", "text": text})
    return issues


def beat_mix(lines: list[dict]) -> dict:
    tot = sum(len(l["text"]) for l in lines) or 1
    return {b: round(100 * sum(len(l["text"]) for l in lines if l["beat"] == b) / tot, 1) for b in ("tactical", "story", "epic")}


def template_line(p: dict) -> dict:
    s = describe(p)
    extra = ""
    if p["label"] in ("blunder", "mistake") and p.get("best_san"):
        extra = f" Engine cho rằng nước tốt hơn là một nước khác, cơ hội thắng giảm {p['wp_loss']:.0f} phần trăm."
    if p["motifs"]:
        extra += " Đây là " + ", ".join(MOTIF_VI.get(m["type"], m["type"]) for m in p["motifs"][:2]) + "."
    return {"anchor": "ply", "ply": p["ply"], "beat": "tactical", "text": (s[0].upper() + s[1:] + "." + extra).strip(), "source": "template"}


def write(an: dict, meta: dict, key_plies: list[int], *, target_words: int, style_note: str = "", label: str = "",
          effort: str = "medium", max_tokens: int = 24000) -> dict:
    focus = set(key_plies)
    sheet = fact_sheet(an, meta, focus)
    ask = (f"{sheet}\n\nYÊU CẦU: Viết lời bình cho toàn bộ video ván cờ này, khoảng {target_words} chữ tiếng Việt tổng cộng.\n"
           f"- 1 đến 3 câu mở đầu (anchor intro, ply 0) giới thiệu đấu trường và hai đấu sĩ.\n"
           f"- Các TRỌNG ĐIỂM ({sorted(focus)}) cần 3-6 câu mỗi điểm: nước đi, vì sao, nước tốt nhất/biến theo engine nếu khác.\n"
           f"- Các nước bình thường: bình luận ngắn cho khoảng một phần ba số nước, gom ý theo giai đoạn (khai cuộc, trung cuộc, tàn cuộc).\n"
           f"- Kết (anchor outro, ply 0): tổng kết kết quả bằng dữ kiện, mời khán giả theo dõi kênh.\n"
           f"- Mỗi dòng gắn với đúng ply mà nó bình luận. Thứ tự dòng theo thời gian.\n{style_note}")
    try:
        data, res = cc.ask_json("commentary", SYSTEM, ask, SCHEMA, max_tokens=max_tokens, effort=effort, label=label or "commentary")
        lines = data["lines"]
        src = {"model": res.model, "cost_usd": res.cost_usd, "cached": res.cached}
    except (cc.ApiUnavailable, cc.BudgetExceeded) as e:
        if os.environ.get("COVUA_REQUIRE_API") == "1":   # season production: stop, never ship template commentary
            raise
        lines = [template_line(p) for p in an["plies"] if p["ply"] in focus or p["label"] in ("mate",)]
        src = {"model": "offline-template", "reason": str(e)}
    issues = validate(lines, an)
    repaired = 0
    if issues and src.get("model") != "offline-template":
        bad = sorted({x["i"] for x in issues})
        req = {"lines_to_fix": [{"i": i, **lines[i]} for i in bad], "violations": issues}
        rsys = ("Bạn sửa lời bình cờ vua cho khớp dữ kiện. Giữ nguyên anchor/ply/beat, sửa 'text' để bỏ mọi chiến thuật hoặc ô cờ "
                "không có trong dữ kiện; không thêm ký hiệu cờ; không viết số thập phân hay ký hiệu % (đọc thành lời, làm tròn); "
                "với ván lịch sử không nói engine chơi hay điều khiển. Trả về đúng các dòng đã sửa.")
        rs = {"type": "object", "properties": {"fixed": {"type": "array", "items": {"type": "object", "properties": {"i": {"type": "integer"}, "text": {"type": "string"}},
              "required": ["i", "text"], "additionalProperties": False}}}, "required": ["fixed"], "additionalProperties": False}
        try:
            fx, _ = cc.ask_json("fact_check", rsys, sheet + "\n\n" + json.dumps(req, ensure_ascii=False), rs, max_tokens=6000, effort="low", label=(label or "commentary") + ":repair")
            for f in fx["fixed"]:
                if 0 <= f["i"] < len(lines):
                    lines[f["i"]]["text"] = f["text"]
                    repaired += 1
        except (cc.ApiUnavailable, cc.BudgetExceeded):
            pass
        issues2 = validate(lines, an)
        drop = {x["i"] for x in issues2}
        by_ply = {p["ply"]: p for p in an["plies"]}
        new = []
        for i, ln in enumerate(lines):
            if i in drop:
                # a still-invalid line is dropped; a template line is used only if that ply would lose all narration
                others = [j for j, o in enumerate(lines) if j != i and j not in drop and o["anchor"] == "ply" and o["ply"] == ln["ply"]]
                if ln["anchor"] == "ply" and ln["ply"] in by_ply and not others:
                    new.append(template_line(by_ply[ln["ply"]]))
            else:
                new.append(ln)
        lines = new
    final_issues = validate(lines, an)
    return {"lines": lines, "source": src, "issues_initial": issues, "repaired": repaired, "issues_final": final_issues,
            "beat_mix_pct": beat_mix(lines), "words": sum(len(l["text"].split()) for l in lines)}


# ------------------------------------------------------------------ V3.1 adaptive pacing: ask / reveal / explain
SCHEMA_PACED = json.loads(json.dumps(SCHEMA))
SCHEMA_PACED["properties"]["lines"]["items"]["properties"]["anchor"]["enum"] = ["intro", "ask", "reveal", "ply", "outro"]
ASK_TEMPLATE = "Nếu là các bạn, trong tình huống này các bạn sẽ đi quân nào?"
SENT_RE = re.compile(r"(?<=[.!?…])\s+")


def _move_facts(p: dict) -> dict:
    b = chess.Board(p["fen_before"])
    mv = chess.Move.from_uci(p["uci"])
    return {"piece": PIECE_VI[b.piece_at(mv.from_square).symbol().lower()], "to": chess.square_name(mv.to_square),
            "side": "Trắng" if p["side"] == "white" else "Đen", "motifs": {m["type"] for m in p["motifs"]}}


def mate_puzzle(p: dict) -> int | None:
    """Moves to mate for the side to play, counting this move, when the move played keeps a forced mate."""
    m = p.get("mate_played_mover")
    return m if isinstance(m, int) and m > 0 else None


def spoiler_issues(lines: list[dict], an: dict, think: list[int]) -> list[dict]:
    """Lines that would give away a think move before the viewer has had the pause to find it:
    - an ask line naming a square, the moving piece or a tactic (a forced mate may be announced as a puzzle);
    - a line of the three plies before it, or of the intro, naming that piece together with its destination square;
    - a line of the three plies before it naming its tactic when no move just played carries that tactic."""
    by = {p["ply"]: p for p in an["plies"]}
    issues = []
    for m in think:
        if m not in by:
            continue
        f = _move_facts(by[m])
        piece_re = re.compile(rf"(?<!\w){f['piece']}(?!\w)", re.IGNORECASE)
        for i, ln in enumerate(lines):
            txt, a, n = ln["text"], ln["anchor"], ln.get("ply", 0)
            if a == "ask" and n == m:
                if SQUARE_RE.search(txt):
                    issues.append({"i": i, "kind": "ask_names_square", "ply": m, "text": txt})
                if piece_re.search(txt):
                    issues.append({"i": i, "kind": "ask_names_piece", "ply": m, "piece": f["piece"], "text": txt})
                for pat, need in KEYWORDS:
                    if need == {"checkmate"} and mate_puzzle(by[m]):
                        continue
                    if re.search(pat, txt, flags=re.IGNORECASE):
                        issues.append({"i": i, "kind": "ask_names_tactic", "ply": m, "pattern": pat, "text": txt})
                continue
            before = (a == "ply" and m - 3 <= n <= m - 1) or (a == "ask" and n < m and n >= m - 3) or a == "intro"
            if not before:
                continue
            for s in SENT_RE.split(txt):
                if f["to"] in SQUARE_RE.findall(s) and piece_re.search(s):
                    issues.append({"i": i, "kind": "names_think_move_early", "ply": m, "square": f["to"], "text": txt})
                    break
            if a == "intro":
                if "sacrifice" in f["motifs"] and re.search(rf"\bthí\s+{f['piece']}|{f['piece']}\s+bị\s+thí", txt, re.I):
                    issues.append({"i": i, "kind": "intro_names_think_sacrifice", "ply": m, "text": txt})
                continue
            own = set().union(*[{x["type"] for x in by[k]["motifs"]} for k in range(n - 2, n + 1) if k in by])
            for pat, need in KEYWORDS:
                if (need & f["motifs"]) and not (need & own) and re.search(pat, txt, flags=re.IGNORECASE):
                    issues.append({"i": i, "kind": "names_think_tactic_early", "ply": m, "pattern": pat, "text": txt})
    return issues


def ask_template(p: dict) -> dict:
    f = _move_facts(p)
    mt = mate_puzzle(p)
    text = (f"{f['side']} có thể chiếu hết sau {mt} nước. Các bạn có tìm ra không?" if mt and mt <= 3
            else f"{f['side']} đi. {ASK_TEMPLATE}")
    return {"anchor": "ask", "ply": p["ply"], "beat": "tactical", "text": text, "source": "template"}


def reveal_template(p: dict, prev: dict | None, prev2: dict | None) -> dict:
    """A short reveal said as the piece starts moving. Each adjective is backed by a fact: mate, a forced mate, the
    sacrifice motif, an only move, or a reversal (the mover was not ahead before the opponent's mistake and is now)."""
    f = _move_facts(p)
    mt = mate_puzzle(p)
    reversed_ = bool(prev and prev2 and (prev.get("wp_loss") or 0) >= 10 and (p.get("wp_loss") or 0) <= 1
                     and (prev2.get("wp_played") or 0) <= 50 and (p.get("wp_played") or 0) >= 60)
    if p.get("label") == "mate" or p["san"].endswith("#"):
        text = "Và đây rồi, nước chiếu hết!"
    elif mt:
        text = "Và đây là đòn mở màn cho đợt chiếu hết!"
    elif reversed_:
        text = "Và đây chính là nước đi khiến cả thế cờ đảo chiều!"
    elif "sacrifice" in f["motifs"]:
        text = f"Và đây là đòn thí {f['piece']} táo bạo!"
    elif (p.get("second_gap") or 0) >= 15:
        text = "Và đây là nước đi duy nhất giữ được thế trận!"
    else:
        text = f"Và đây là nước đi của {f['side']}!"
    return {"anchor": "reveal", "ply": p["ply"], "beat": "epic", "text": text, "source": "template"}


# Season 03 (UI 3.2): steel medieval pieces on one big board. No arena, stands or Roman legions in the picture, so none in the words.
WORLDS = {"steel": [
    ("các quân cờ là chiến binh La Mã\ntrong một đấu trường.", "các quân cờ là hai đạo quân thép thời trung cổ\nđứng trên một bàn cờ lớn."),
    ("Có thể tưởng tượng họ như đấu sĩ trong đấu trường, nhưng", "Có thể tưởng tượng họ như hai vị tướng cầm quân, nhưng"),
    ('25% kể chuyện La Mã (beat "story": đấu trường, khán\n   giả, quân đoàn, hoàng đế, vinh quang)',
     '25% kể chuyện chiến trận trung cổ (beat "story": áo giáp thép, kỵ binh,\n   voi chiến, chiến xa, thành lũy, hàng quân)'),
]}
WORLD_NOTE = {"steel": "\nBỐI CẢNH HÌNH ẢNH: chỉ có hai đạo quân thép trung cổ trên bàn cờ, không có khán giả hay công trình nào quanh bàn. KHÔNG viết: "
                       "La Mã, đấu trường, đấu sĩ, khán đài, khán giả reo hò, quân đoàn, hoàng đế, Colosseum, đại sảnh, ánh đuốc. Hãy viết: đạo quân thép, hàng giáp, "
                       "kỵ binh, voi chiến, chiến trường, bàn cờ. Gọi đúng quân: voi chiến chỉ là Tượng, kỵ binh chỉ là Mã, chiến xa chỉ là Xe, nữ tướng chỉ là Hậu."
                       "\nBIẾN PHÂN TÍCH: nói ý chính bằng một câu giải thích, không đọc chuỗi nước liên tiếp; không nhắc lại một biến đã nói. Trước nước "
                       "có khoảnh khắc suy nghĩ không được để biến phân tích lộ nước đó. Chỉ nói một quân được bảo vệ, bị ghim hay bị tấn công khi đường đi "
                       "giữa hai quân thật sự trống."}
WORLD_BANNED = {"steel": re.compile(r"la mã|đấu trường|đấu sĩ|khán đài|quân đoàn|hoàng đế|colosseum|đại sảnh|đuốc", re.I)}


def system_for(world: str | None) -> str:
    out = SYSTEM
    for a, b in WORLDS.get(world or "", []):
        assert a in out, a
        out = out.replace(a, b)
    return out + WORLD_NOTE.get(world or "", "")


def world_issues(lines: list[dict], world: str | None) -> list[dict]:
    """Words of another visual world (Season 01/02: a Roman arena) that the picture of this one does not show."""
    rx = WORLD_BANNED.get(world or "")
    return [] if not rx else [{"i": i, "kind": "wrong_world", "text": l["text"], "detail": f"'{rx.search(l['text']).group(0)}' không có trong hình: đổi sang đạo quân thép, "
                               "chiến trường hoặc bàn cờ"} for i, l in enumerate(lines) if rx.search(l["text"])]


def write_paced(an: dict, meta: dict, key_plies: list[int], think: list[int], *, target_words: int,
                style_note: str = "", label: str = "", effort: str = "medium", max_tokens: int = 28000,
                intro_rule: str | None = None, outro_rule: str | None = None, world: str | None = None) -> dict:
    """Commentary for an adaptively paced episode (cinematic_engine.pacing): nearly every move gets a line or two,
    each think move gets an ask line (no square, piece or tactic), a short reveal line and its explanation. The
    usual fact check runs first, then the spoiler check; both get one repair pass with the cheap model, and a line
    still wrong is dropped (ask and reveal fall back to templates built from engine facts)."""
    by = {p["ply"]: p for p in an["plies"]}
    focus = set(key_plies) | set(think) | {p["ply"] for p in an["plies"] if p["label"] in
                                          ("brilliant", "great", "mistake", "blunder", "mate")}
    sheet = fact_sheet(an, meta, focus)
    puzzles = {m: mate_puzzle(by[m]) for m in think}
    hints = "; ".join(f"ply {m}: {by[m]['side'] == 'white' and 'Trắng' or 'Đen'} đi"
                      + (f", có thể nói là chiếu hết sau {puzzles[m]} nước" if puzzles[m] and puzzles[m] <= 3 else "")
                      for m in think)
    ask = (f"{sheet}\n\nYÊU CẦU: Viết lời bình cho toàn bộ video ván cờ này, khoảng {target_words} chữ tiếng Việt.\n"
           "Video có NHỊP CHẬM: sau mỗi nước bàn cờ đứng yên để người xem quan sát. Lời bình của một nước được đọc SAU "
           "khi quân đã đặt xuống và phải nói xong trước nước tiếp theo, nên chỉ bình nước đã đi.\n"
           + (intro_rule or "- Mở đầu (anchor intro, ply 0): 4 đến 8 câu giới thiệu ván đấu, bối cảnh, hai bên. Không hé lộ trước "
           "các nước then chốt phía sau (không nói trước quân nào bị thí, ở ô nào).") + "\n"
           "- Gần như mọi nước (anchor ply) có 1 đến 3 câu: ý đồ, kế hoạch, đe dọa, quân nào hoạt động, vì sao engine "
           "chấm như vậy. Chỉ dựa vào mô tả, nhãn, đánh giá và motifs của đúng nước đó hoặc nước liền trước.\n"
           f"- TRỌNG ĐIỂM {sorted(focus)}: 4 đến 7 câu mỗi điểm: vì sao, chiến thuật, hậu quả, biến tốt nhất của engine "
           "đọc bằng lời (ghi rõ đó là biến phân tích).\n"
           f"- KHOẢNH KHẮC SUY NGHĨ {sorted(think)} ({hints}). Với mỗi ply m trong danh sách:\n"
           "  * 1 dòng anchor \"ask\", ply m: mời người xem tự tìm nước đi, ví dụ \"" + ASK_TEMPLATE + "\". "
           "Được nói bên nào đi và gợi ý mức độ (\"có một đòn rất mạnh\"). TUYỆT ĐỐI không nêu ô cờ, không nêu tên quân "
           "sẽ đi, không nêu tên chiến thuật (thí, ghim, chệch hướng...).\n"
           "  * Sau dòng ask, video dừng 3 đến 5 giây im lặng, giữ nguyên thế cờ, rồi quân mới di chuyển.\n"
           "  * 1 dòng anchor \"reveal\", ply m: câu ngắn tối đa 14 chữ đọc đúng lúc quân bắt đầu đi, ví dụ \"Và đây "
           "chính là nước đi khiến cả thế cờ đảo chiều!\". Chỉ dùng chữ \"đảo chiều\" khi đánh giá thực sự đổi bên.\n"
           "  * Sau đó 4 đến 7 dòng anchor \"ply\", ply m: giải thích ý đồ, chiến thuật, hậu quả và biến của engine.\n"
           "  * Các dòng của ba nước ngay trước m không được nhắc tới nước m hay tên chiến thuật của nó.\n"
           + (outro_rule or "- Kết (anchor outro, ply 0): 2 đến 4 câu tổng kết bằng dữ kiện, mời khán giả theo dõi kênh.") + "\n"
           "- Mỗi dòng 1 đến 2 câu. Thứ tự dòng theo thời gian: intro, rồi theo ply (ask trước reveal, reveal trước "
           f"ply của cùng nước), rồi outro.\n{style_note}")
    try:
        data, res = cc.ask_json("commentary", system_for(world), ask, SCHEMA_PACED, max_tokens=max_tokens, effort=effort,
                                label=label or "commentary")
        lines = data["lines"]
        src = {"model": res.model, "cost_usd": res.cost_usd, "cached": res.cached}
    except (cc.ApiUnavailable, cc.BudgetExceeded) as e:
        if os.environ.get("COVUA_REQUIRE_API") == "1":   # season production: stop, never ship template commentary
            raise
        lines = [template_line(p) for p in an["plies"] if p["ply"] in focus]
        src = {"model": "offline-template", "reason": str(e)}
    # ask and reveal lines are checked like commentary of their own move (squares and tactics near that move)
    check = lambda ls: (validate([dict(l, anchor="ply") if l["anchor"] in ("ask", "reveal") else l for l in ls], an)
                        + spoiler_issues(ls, an, think) + world_issues(ls, world))
    issues = check(undouble(lines))
    repaired = 0
    if issues and src.get("model") != "offline-template":
        bad = sorted({x["i"] for x in issues})
        req = {"lines_to_fix": [{"i": i, **lines[i]} for i in bad], "violations": issues}
        rsys = ("Bạn sửa lời bình cờ vua cho khớp dữ kiện. Giữ nguyên anchor/ply/beat, sửa 'text' để bỏ mọi chiến thuật hoặc ô cờ "
                "không có trong dữ kiện; không thêm ký hiệu cờ; không viết số thập phân hay ký hiệu % (đọc thành lời, làm tròn); "
                "với ván lịch sử không nói engine chơi hay điều khiển. Dòng anchor ask không được nêu ô cờ, tên quân sẽ đi "
                "hay tên chiến thuật; dòng của các nước trước một khoảnh khắc suy nghĩ không được nói trước nước đó. "
                "Trả về đúng các dòng đã sửa.")
        rs = {"type": "object", "properties": {"fixed": {"type": "array", "items": {"type": "object", "properties": {"i": {"type": "integer"}, "text": {"type": "string"}},
              "required": ["i", "text"], "additionalProperties": False}}}, "required": ["fixed"], "additionalProperties": False}
        try:
            fx, _ = cc.ask_json("fact_check", rsys, sheet + "\n\n" + json.dumps(req, ensure_ascii=False), rs, max_tokens=20000,
                                effort="low", label=(label or "commentary") + ":repair")
            for f in fx["fixed"]:
                if 0 <= f["i"] < len(lines):
                    lines[f["i"]]["text"] = f["text"]
                    repaired += 1
        except (cc.ApiUnavailable, cc.BudgetExceeded, cc.Truncated):      # the checks below drop what was not repaired
            pass
    drop = {x["i"] for x in check(undouble(lines))}
    kept = [ln for i, ln in enumerate(lines) if i not in drop]
    dropped = [ln for i, ln in enumerate(lines) if i in drop]
    # every ply that had lines keeps at least one; every think move has exactly its ask and reveal
    have = {(l["anchor"], l.get("ply")) for l in kept}
    for ln in dropped:
        if ln["anchor"] == "ply" and ("ply", ln["ply"]) not in have and ln["ply"] in by:
            kept.append(template_line(by[ln["ply"]]))
            have.add(("ply", ln["ply"]))
    for m in think:
        if ("ask", m) not in have:
            kept.append(ask_template(by[m]))
        if ("reveal", m) not in have:
            kept.append(reveal_template(by[m], by.get(m - 1), by.get(m - 2)))
    order = {"intro": 0, "ask": 1, "reveal": 2, "ply": 3, "outro": 9}
    kept.sort(key=lambda l: (0 if l["anchor"] == "intro" else 2 if l["anchor"] == "outro" else 1,
                             l.get("ply", 0) if l["anchor"] not in ("intro", "outro") else 0, order[l["anchor"]]))
    final = check(kept)
    return {"lines": kept, "source": src, "issues_initial": issues, "repaired": repaired, "issues_final": final,
            "dropped": dropped, "beat_mix_pct": beat_mix(kept), "words": sum(len(l["text"].split()) for l in kept),
            "think": sorted(think), "paced": True}


def extend_paced(an: dict, meta: dict, script: dict, plies: list[int], add_words: int, *, style_note: str = "",
                 label: str = "", effort: str = "medium", max_tokens: int = 32000, world: str | None = None) -> dict:
    """Season 01 length top-up: when a planned episode lands under its minimum length, ask for NEW commentary lines on
    chosen moves (deeper engine variations, plans of both sides, lessons) instead of padding with silence. The new
    lines pass the same fact and spoiler checks; a line that still fails is dropped. Existing lines (and their TTS)
    are kept; new lines get ids X001... and sit after the existing lines of their move."""
    think = script.get("think") or []
    by = {p["ply"]: p for p in an["plies"]}
    plies = [n for n in plies if n in by]
    sheet = fact_sheet(an, meta, set(plies) | set(think))
    have = {}
    for l in script["lines"]:
        if l["anchor"] in ("ply", "reveal") and l.get("ply") in plies:
            have.setdefault(l["ply"], []).append(l["text"])
    ask = (f"{sheet}\n\nVIDEO ĐÃ CÓ LỜI BÌNH nhưng còn ngắn. Viết THÊM khoảng {add_words} chữ tiếng Việt, chỉ cho các nước "
           f"(ply) sau: {plies}. Mỗi nước 2 đến 5 câu MỚI (anchor \"ply\", đúng ply đó), không lặp lại ý đã có. Nội dung ưu tiên: "
           "biến phân tích của máy đọc bằng lời (luôn nói rõ đó là biến phân tích, chưa xảy ra trên bàn cờ), vì sao nước thật "
           "mạnh hay yếu so với phương án khác, kế hoạch của hai bên, cấu trúc Tốt, quân nào hoạt động, bài học rút ra. "
           "Chỉ dựa vào dữ kiện của đúng nước đó hoặc nước liền trước trong bảng trên. Không nhắc trước bất kỳ nước nào "
           "sau nước đang bình. Câu ngắn 6-18 chữ.\n"
           "LỜI BÌNH ĐÃ CÓ CỦA CÁC NƯỚC NÀY:\n" + "\n".join(f"ply {n}: " + " ".join(have.get(n, [])) for n in plies) +
           f"\n{style_note}")
    data, res = cc.ask_json("commentary", system_for(world), ask, SCHEMA_PACED, max_tokens=max_tokens, effort=effort,
                            label=(label or "commentary") + ":extend")
    new = [dict(l, anchor="ply") for l in data["lines"] if l.get("ply") in plies and l.get("text", "").strip()]
    undouble(new)
    base = list(script["lines"])
    check = lambda ls: (validate([dict(l, anchor="ply") if l["anchor"] in ("ask", "reveal") else l for l in ls], an)
                        + spoiler_issues(ls, an, think) + world_issues(ls, world))
    bad = {x["i"] - len(base) for x in check(base + new) if x["i"] >= len(base)}
    kept = [l for i, l in enumerate(new) if i not in bad]
    n0 = sum(1 for l in base if str(l.get("id", "")).startswith("X"))
    for j, l in enumerate(kept):
        l["id"] = f"X{n0 + j + 1:03d}"
        l["source"] = "extend"
    order = {"intro": 0, "ask": 1, "reveal": 2, "ply": 3, "outro": 9}
    lines = base + kept
    lines.sort(key=lambda l: (0 if l["anchor"] == "intro" else 2 if l["anchor"] == "outro" else 1,
                              l.get("ply", 0) if l["anchor"] not in ("intro", "outro") else 0, order[l["anchor"]]))
    out = dict(script, lines=lines, words=sum(len(l["text"].split()) for l in lines), beat_mix_pct=beat_mix(lines))
    out.setdefault("extensions", []).append({"plies": plies, "asked_words": add_words, "added_lines": len(kept),
                                             "dropped_lines": len(new) - len(kept), "model": res.model,
                                             "cost_usd": res.cost_usd, "cached": res.cached})
    out["issues_final"] = check(lines)
    return out
