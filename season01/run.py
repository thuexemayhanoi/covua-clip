"""HUYỀN THOẠI KỲ ĐÀI THẾ GIỚI — Season 01 production runner (WCL001-WCL020).

    python -m season01.run --ep WCL001            # one episode, every stage (resumable)
    python -m season01.run --all                  # every episode in order, skipping finished ones
    python -m season01.run --status               # print the state table

Stages (each writes to disk and is skipped when its output exists, so a rerun continues where it stopped):
  verify   PGN SHA-256 and legality against chess_database/world_championship/legends.json, analysis present
  script   Claude commentary from the Stockfish fact sheet (writer.validate + spoiler check), VieNeu TTS,
           Season 01 pacing (15-45 min), V3.1 broadcast plans (theme v31_sage), simplified 3D on quiet holds
  render   3D + UI layers, audio mix (-14 LUFS, <= -1 dBTP), composite. Unmarked draft: no CVW1 owner config here
  qa       quality_control.qa_v3 with the PRODUCTION_SEASON_01 profile (measured gates + one vision pass)
  deliver  out/WORLD_CHESS_LEGENDS_S01/<EP>/: master, 720p preview, thumbnail, SRT, commentary, PGN, Stockfish JSON,
           SEO, QA, sources, copyright record, manifest with SHA-256 of every file

Video and audio never go to Git. evidence/season01/<EP>.json (committed) records every stage with timings.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
import traceback
from pathlib import Path

import chess
import chess.pgn

from cinematic_engine import pacing as PACE

ROOT = Path(__file__).resolve().parents[1]
# COVUA_SEASON=S02 runs Season 02 (WCL021-WCL050) with the same stages; S01 stays the default.
SEASON = os.environ.get("COVUA_SEASON", "S01")
_S = {"S01": {"dir": "season01", "legends": "chess_database/world_championship/legends.json", "pacing": "season01",
              "qa": "production_season_01", "ui": "3.1"},
      "S02": {"dir": "season02", "legends": "chess_database/season02/legends.json", "pacing": "season02",
              "qa": "production_season_02", "ui": "3.1"},
      # S03 (WCL051-WCL100): steel board (UI 3.2), the approved 10 s opening in front, SRT + JPG + JSON packed under seo/season03/
      "S03": {"dir": "season03", "legends": "chess_database/season03/legends.json", "pacing": "season03",
              "qa": "production_season_03", "ui": "3.2", "opening": True, "effort": "low", "world": "steel", "no": 3},
      # QL (QL01-QL30): Lê Quang Liêm against Magnus Carlsen, made like Season 03; titles and keywords come from the matrix
      "QL": {"dir": "hub_quang_liem", "legends": "chess_database/hub_quang_liem/legends.json", "pacing": "season03",
             "qa": "production_season_03", "ui": "3.2", "opening": True, "effort": "low", "world": "steel", "no": 4,
             "matrix": "hub_quang_liem/games.json",
             "one_pass": True, "plan": {"phone": 2, "vua": True, "chien": 2, "elev": 71, "chan_dung": True},
             "plan_ep": {"QL02": {"elev": 66, "chan_dung": False}}}}[SEASON]      # large right column; the close-up frames both fighters; second version of the fight (QA QL01: combat 6.74, then 6.94)
SEL = json.loads((ROOT / _S["dir"] / "selection.json").read_text())
LEGENDS = {g["id"]: g for g in json.loads((ROOT / _S["legends"]).read_text())["games"]}
WORK = ROOT / "work"
os.environ.setdefault("COVUA_REQUIRE_API", "1")   # WCL023 (S02) once shipped offline-template commentary after a budget stop
EVID = ROOT / "evidence" / _S["dir"]
DELIV = ROOT / "out" / f"WORLD_CHESS_LEGENDS_{SEASON}"
PACING = _S["pacing"]
QA_PROFILE = _S["qa"]
UI_VERSION = _S.get("ui", "3.2")   # steel 3D board in the middle (channel owner, 25/12/2026); delivered seasons keep 3.1
SEND_MAX = 395 * 1024 * 1024     # chat delivery limit is 400 MiB: one file per game, never split
SERIES = SEL["series"]

DISPLAY = {
    "Steinitz, William": "William Steinitz", "Zukertort, Johannes Hermann": "Johannes Zukertort",
    "Lasker, Emanuel": "Emanuel Lasker", "Capablanca, Jose Raul": "José Raúl Capablanca",
    "Alekhine, Alexander": "Alexander Alekhine", "Euwe, Max": "Max Euwe", "Botvinnik, Mikhail": "Mikhail Botvinnik",
    "Bronstein, David I": "David Bronstein", "Smyslov, Vassily": "Vasily Smyslov", "Tal, Mihail": "Mikhail Tal",
    "Petrosian, Tigran V": "Tigran Petrosian", "Spassky, Boris V": "Boris Spassky", "Fischer, Robert James": "Bobby Fischer",
    "Karpov, Anatoly": "Anatoly Karpov", "Kortschnoj, Viktor": "Viktor Korchnoi", "Kasparov, Gary": "Garry Kasparov",
    "Kasparov,G": "Garry Kasparov", "Kramnik,V": "Vladimir Kramnik", "Anand,V": "Viswanathan Anand",
    "Anand, Viswanathan": "Viswanathan Anand", "Carlsen, Magnus": "Magnus Carlsen", "Carlsen,M": "Magnus Carlsen",
    "Nepomniachtchi,I": "Ian Nepomniachtchi", "Ding Liren": "Ding Liren", "Gukesh,D": "Gukesh D",
    "Caruana,F": "Fabiano Caruana", "Abasov,N": "Nijat Abasov",
    "Schlechter, Carl": "Carl Schlechter", "Janowsky, Dawid Markelowicz": "Dawid Janowski",
    "Beliavsky, Alexander G": "Alexander Beliavsky", "Salov, Valery": "Valery Salov", "Leko,P": "Peter Leko",
    "Topalov,V": "Veselin Topalov", "Gelfand,B": "Boris Gelfand", "Karjakin, Sergey": "Sergey Karjakin",
}
SITE_VI = {"New Orleans": "New Orleans", "Montreal": "Montreal", "Havana": "Havana", "Buenos Aires": "Buenos Aires",
           "Netherlands": "Hà Lan", "Moscow": "Moscow", "Reykjavik": "Reykjavik", "Baguio": "Baguio", "London": "London",
           "Bonn": "Bonn", "Chennai": "Chennai", "Dubai": "Dubai", "Astana": "Astana", "Singapore": "Singapore", "Baku": "Baku",
           "New York City": "New York", "Seville": "Seville"}

STYLE = (
    "PHONG CÁCH SEASON 01 — BÌNH LUẬN CỜ VUA ĐIỆN ẢNH, SỬ THI, ĐẤU TRƯỜNG LA MÃ, ĐẤU TRÍ CHIẾN THUẬT. "
    "Giọng dẫn nam trẻ, mạnh mẽ, hùng hồn nhưng có nhịp nghỉ và cao trào; kể chuyện có kiến thức cờ thật. "
    "Tỉ lệ nội dung: khoảng 55 phần trăm phân tích chiến thuật và giải thích ý đồ nước đi, 25 phần trăm kể chuyện, "
    "không khí và diễn biến, 15 phần trăm biến phân tích của máy (luôn nói rõ đó là biến phân tích, chưa xảy ra trên "
    "bàn cờ), 5 phần trăm tương tác với khán giả. "
    "Câu ngắn 6-18 chữ để giọng đọc tự nhiên. Không đọc ký hiệu cờ (không viết Nf3, exd5, O-O...): nói bằng lời "
    "(Mã trắng nhảy lên f3, Tốt e ăn sang d5, nhập thành cánh Vua). Không số thập phân, không ký hiệu phần trăm. "
    "Không lạm dụng lời sáo rỗng, không biến mọi nước thành tuyệt chiêu, không hét liên tục: chỉ dùng giọng cao trào "
    "ở đúng nước then chốt mà số liệu máy xác nhận. "
    "Không giới thiệu tên người dẫn, không tự xưng tên, không đọc tên phần mềm (gọi là 'máy phân tích' hoặc 'engine'), "
    "không đọc mã nội bộ hay hướng dẫn sản xuất. Không nhắc Elo. "
    "Đây là ván cờ lịch sử do hai người thật chơi: máy chỉ phân tích, không nói máy chơi hay điều khiển ván. "
    "Không gán suy nghĩ, cảm xúc hay lời nói cho kỳ thủ nếu không có trong dữ kiện đã xác minh. "
    "Khi ván chuyển giai đoạn, có một câu dẫn ngắn (khai cuộc khép lại, trung cuộc bùng nổ, bước vào tàn cuộc). "
    "Tên kỳ thủ viết đúng chính tả gốc như trong FACTS (giọng đọc có từ điển phát âm riêng). "
    "Không lặp một câu khuôn mẫu quá hai lần trong cả tập (ví dụ 'máy chấm đây là nước tốt nhất'): đổi cách nói, "
    "hoặc giải thích vì sao nước đó tốt thay vì chỉ nhắc điểm máy. "
    "Không tả thời tiết, ánh nắng, giờ trong ngày hay cảnh vật của ván lịch sử nếu dữ kiện không nói. "
    "Gọi một nước là thí quân chỉ khi bên đi chủ động để mất quân mà không lấy lại ngay; đã gọi thì nói nhất quán cả tập."
)
INTRO_RULE = (
    "- Mở đầu (anchor intro, ply 0): 12 đến 20 câu, gồm hai phần. HOOK (2 đến 3 câu đầu): một câu hỏi hoặc tình huống "
    "gây tò mò về trận đấu, không tiết lộ ai thắng và không nói trước nước then chốt nào. BỐI CẢNH LỊCH SỬ (10 đến 16 câu): "
    "hai kỳ thủ, giải đấu, năm, địa điểm, ván số mấy, tỉ số nếu có, ý nghĩa trận đấu, giới thiệu khai cuộc sắp diễn ra. "
    "Chỉ dùng dữ kiện trong DỮ KIỆN LỊCH SỬ ĐÃ XÁC MINH và META; không thêm năm, địa danh, danh hiệu hay giai thoại nào khác. "
    "Không hé lộ trước các nước then chốt phía sau (không nói trước quân nào bị thí, ở ô nào)."
)
OUTRO_RULE = (
    "- Kết (anchor outro, ply 0): 10 đến 16 câu. Nói đúng kết quả thực tế của ván (theo biên bản: chiếu hết hay đầu hàng). "
    "Chỉ gọi MỘT nước là sai lầm lớn nhất của ván: nước làm mất nhiều lợi thế nhất theo số liệu máy; các nước khác gọi là sai lầm hay thiếu chính xác. "
    "Sau đó BÀI HỌC: 3 đến 5 bài học chiến thuật, mở đầu bằng 'Bài học thứ nhất', 'Bài học thứ hai'..., mỗi bài 1 đến 2 câu "
    "gắn với một nước đã thật sự xảy ra trong ván. Tiếp theo một câu hỏi mời khán giả bình luận về một thời điểm của ván. "
    "Cuối cùng một câu ngắn mời theo dõi kênh."
)


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def episodes() -> list[dict]:
    return SEL["episodes"]


def by_ep(ep: str) -> dict:
    return next(e for e in episodes() if e["ep"] == ep)


def name(raw: str) -> str:
    return DISPLAY.get(raw, raw)


# ------------------------------------------------------------------ state
def state_path(ep: str) -> Path:
    return EVID / f"{ep}.json"


def load_state(ep: str) -> dict:
    p = state_path(ep)
    if p.exists():
        return json.loads(p.read_text())
    e = by_ep(ep)
    return {"ep": ep, "game": e["game"], "status": "RESEARCH", "stages": {}, "created_utc": now()}


def save_state(st: dict) -> None:
    EVID.mkdir(parents=True, exist_ok=True)
    st["updated_utc"] = now()
    state_path(st["ep"]).write_text(json.dumps(st, ensure_ascii=False, indent=1))


def stage(st: dict, key: str, status: str, fn):
    """Run one stage once; record its wall time and result. A stage already done is skipped."""
    if st["stages"].get(key, {}).get("done"):
        return st["stages"][key].get("result")
    t0 = time.time()
    st["stages"][key] = {"started_utc": now(), "done": False}
    save_state(st)
    res = fn()
    st["stages"][key] = {"started_utc": st["stages"][key]["started_utc"], "finished_utc": now(),
                         "wall_s": round(time.time() - t0, 1), "done": True, "result": res}
    st["status"] = status
    save_state(st)
    return res


# ------------------------------------------------------------------ stage: verify
def verify(ep: str) -> dict:
    e = by_ep(ep)
    g = LEGENDS[e["game"]]
    pgn_p = ROOT / g["pgn_path"]
    if sha256(pgn_p) != g["pgn_sha256"]:
        raise RuntimeError(f"{e['game']}: PGN SHA-256 differs from legends.json")
    game = chess.pgn.read_game(open(pgn_p))
    b = game.board()
    ucis = []
    for mv in game.mainline_moves():
        if mv not in b.legal_moves:
            raise RuntimeError(f"illegal move {mv} in {e['game']}")
        ucis.append(mv.uci())
        b.push(mv)
    an_p = ROOT / "evidence" / "analysis" / f"{e['game']}.json"
    if not an_p.exists():
        raise RuntimeError(f"analysis missing: {an_p} (run season01/analyze_all.sh)")
    an = json.loads(an_p.read_text())
    if an["moves"] != ucis:
        raise RuntimeError("analysis moves differ from the PGN")
    if an["settings"].get("decisive_nodes") != 40_000_000:
        raise RuntimeError("analysis was not run with the Season 01 budget")
    final_ok = g["legality"]["result_consistent_with_final_position"]
    return {"pgn_sha256": g["pgn_sha256"], "moves_sha256": g["moves_sha256"], "plies": len(ucis), "legal": True,
            "verification_level": g["verification_level"], "primary_source": g["primary_source"],
            "cross_checks": g["cross_checks"], "result": g["result"], "result_consistent": final_ok,
            "final_fen": b.fen(), "analysis_settings": an["settings"], "analysis_seconds": an["seconds"]}


# ------------------------------------------------------------------ episode config
def config(ep: str) -> dict:
    e = by_ep(ep)
    g = LEGENDS[e["game"]]
    w, bl = name(g["white"]), name(g["black"])
    site = SITE_VI.get(g["site"], g["site"])
    rnd = g.get("nature_vi", "")
    n_moves = (g["plies"] + 1) // 2
    facts = [f["vi"] for f in g.get("facts", []) if f.get("verified") and f.get("kind") != "site"]
    ms = g.get("match_score_from_source") or {}
    score = ""
    if ms.get("after_this_game") and g.get("category") not in ("national_championship", "title_tournament") \
            and e.get("match_score", True):
        score = "Tỉ số trận sau ván này theo dữ liệu nguồn: " + ", ".join(f"{name_last(k, w, bl)} {fmt_score(v)}"
                                                                        for k, v in ms["after_this_game"].items())
    fmt = g["format_vi"] if g.get("format_vi") else "Cờ nhanh, ván tie-break" if "tie" in (g.get("phase") or "").lower() or "TB" in e["game"] else "Cờ tiêu chuẩn"
    note = (f"Trắng: {w}. Đen: {bl}. {g['event_vi']}, {rnd}, {site} {g['year']}. Thể thức: {fmt}. "
            f"Kết quả ván theo biên bản: {g['result']}. Khai cuộc mã ECO {g['eco']}. "
            "Đấu trường 3D là bối cảnh hư cấu của kênh: không nói ván lịch sử diễn ra ở đó. "
            + ("Chỉ nhắc quốc tịch khi có trong DỮ KIỆN ĐÃ XÁC MINH. Phim tường thuật công bằng cho cả hai bên." if _S.get("matrix") else
               "Quốc tịch kỳ thủ chưa được xác minh trong hồ sơ: không nhắc quốc tịch."))
    style = [STYLE if _S.get("world") != "steel" else
             STYLE.replace("PHONG CÁCH SEASON 01", "PHONG CÁCH").replace("ĐẤU TRƯỜNG LA MÃ", "CHIẾN TRẬN THÉP TRUNG CỔ"), "META:\n" + note]
    if fmt.startswith("Người và máy"):    # Deep Blue, Deep Fritz: one side really was a computer
        machine = next(n for n in (w, bl) if n.startswith("Deep"))
        style.append(f"RIÊNG VÁN NÀY: {machine} là máy tính chơi cờ thật sự ngồi một bên bàn cờ, không phải người. Được nói {machine} chơi, "
                     f"tính và thắng thua; không gán cảm xúc cho nó. Engine phân tích ngày nay là máy khác, luôn gọi là 'máy phân tích', "
                     f"không lẫn với {machine}.")
    if facts or score:
        style.append("DỮ KIỆN LỊCH SỬ ĐÃ XÁC MINH (trích nguồn) - chỉ được dùng các câu này, không thêm dữ kiện, năm, "
                     "địa danh hay giai thoại nào khác:\n" + "\n".join(f"- {f}" for f in facts + ([score] if score else [])))
    else:
        style.append("Không có dữ kiện lịch sử nào được phép dùng ngoài META, biên bản ván và số liệu engine.")
    meta = {"kicker": SERIES, "event": g["event_vi"], "line2": f"{short_site(site)} · {g['year']} · {rnd.split(', ')[-1] if rnd else ''}".strip(" ·"),
            "line3": f"Toàn bộ ván đấu, {n_moves} nước", "white": {"name": w, "tag": "Trắng"}, "black": {"name": bl, "tag": "Đen"},
            "engine_label": "STOCKFISH 19 · PHÂN TÍCH", "source_note": f"historical_archive/verification/{e['game']}.json",
            "env3d": e["env3d"]}
    return {"game": e["game"], "env": "night" if e["env3d"] == "night_hall" else "colosseum", "env3d": e["env3d"],
            "title": f"{w} - {bl}", "subtitle": f"{g['event_vi']}, {rnd}", "event": f"{site} {g['year']}",
            "style": "\n".join(style), "meta": meta, "white": w, "black": bl, "format": fmt, "site": site,
            "year": g["year"], "round": rnd, "eco": g["eco"], "result": g["result"], "score_note": score}


def name_last(k: str, w: str, b: str) -> str:
    for full in (w, b):
        if k.split(",")[0].strip().lower() in full.lower():
            return full
    return k


def fmt_score(v) -> str:
    v = float(v)
    return f"{int(v)} rưỡi" if v % 1 else str(int(v))


# ------------------------------------------------------------------ stage: script + voice + plans
def script(ep: str) -> dict:
    from cinematic_engine import broadcast as B
    from cinematic_engine import produce as P
    c = config(ep)

    def make():
        return P.produce(c["game"], ep_id=ep, target_words=0, **({"effort": _S["effort"]} if _S.get("effort") else {}), env=c["env"], event=c["event"], title=c["title"],
                         subtitle=c["subtitle"], style_note=c["style"], k_moments=10, pacing=PACING,
                         writer_opts={"intro_rule": INTRO_RULE, "outro_rule": OUTRO_RULE, "world": _S.get("world"), "max_tokens": 64000})
    audit_facts(ep, c)          # existing script (written ahead): check it before any voice is made
    audit_outro(ep, c)
    info = make()
    fa = audit_facts(ep, c)     # script written just now: check, then re-plan so the voice uses the fixed lines
    audit = audit_outro(ep, c)
    if (audit and audit["fixes"]) or (fa and fa.get("fixes")):
        info = make()
    ep_dir = P.WORK / ep
    extended = []
    for _ in range(2):      # length top-up (never silence): new analysis lines on the richest moves, then re-plan
        lo_s = PACE.PROFILES[PACING]["target_s"][0]
        if info["duration_s"] >= lo_s:
            break
        extended.append(extend(ep, c, lo_s + 40 - info["duration_s"]))
        audit_facts(ep, c)      # the new lines are checked like the rest
        info = make()
    ep_dir = P.WORK / ep
    epj = ep_dir / "episode.json"
    e = json.loads(epj.read_text())
    e["calm_stride"] = 2            # simplified 3D on quiet holds (Season 01 scope lock, section 10)
    e["hold_sizes"] = True          # QA WCL001 round 1: three shot sizes on long holds
    e["caption_max_cps"] = 19.8     # QA WCL001 round 1: subtitles 21.6 chars/s > 21
    e["caption_lead_s"] = 0.25
    epj.write_text(json.dumps(e, ensure_ascii=False))
    (ep_dir / "v3").mkdir(parents=True, exist_ok=True)
    (ep_dir / "v3" / "meta.json").write_text(json.dumps(c["meta"], ensure_ascii=False, indent=1))
    built = B.build(ep_dir, c["game"], c["meta"], theme="v31_jade" if UI_VERSION == "3.2" else "v31_sage", ui_version=UI_VERSION)
    season_plan(ep_dir / "v3", ep)
    sc = json.loads((ep_dir / "script.json").read_text())
    return {"duration_s": info["duration_s"], "lines": info["lines"], "words": info["words"], "extended": extended,
            "outro_audit_fixes": len((sc.get("outro_audit") or {}).get("fixes", [])),
            "fact_audit_fixes": sum(len(x["fixes"]) for x in (sc.get("fact_audit") or {}).get("runs", [])),
            "script_source": info["source"], "issues_final": info["issues_final"], "pacing": info.get("pacing"),
            "dropped_lines": len(sc.get("dropped", [])) if isinstance(sc.get("dropped"), list) else None,
            "built": {k: v for k, v in built.items() if k != "plans"} if isinstance(built, dict) else None}


AUDIT_SYSTEM = (
    "Bạn kiểm tra sự thật cho lời bình tiếng Việt của một video cờ vua lịch sử. ENGINE là kết luận của Stockfish về ván "
    "này (nhãn từng nước, nước thiệt nặng nhất của mỗi bên). LINES là phần kết và bài học. Tìm mọi câu khẳng định trái "
    "với ENGINE: gọi một nước là sai lầm quyết định/nước thua/bước ngoặt khi ENGINE không gán nhãn đó cho nước ấy, nhầm "
    "số nước, nhầm bên, nhầm quân. Với mỗi câu sai, viết lại câu cùng ý, cùng độ dài, đúng với ENGINE, giọng văn giữ "
    "nguyên, không thêm số thập phân hay ký hiệu phần trăm, không thêm dữ kiện ngoài ENGINE và câu gốc. Câu đúng thì bỏ qua."
)
AUDIT_SCHEMA = {"type": "object", "properties": {"fixes": {"type": "array", "items": {
    "type": "object", "properties": {"id": {"type": "string"}, "problem": {"type": "string"}, "new_text": {"type": "string"}},
    "required": ["id", "problem", "new_text"], "additionalProperties": False}}},
    "required": ["fixes"], "additionalProperties": False}


_PIECE_VI = {"K": "Vua", "Q": "Hậu", "R": "Xe", "B": "Tượng", "N": "Mã"}


def speakable(t: str) -> str:
    """Rewrite raw SAN left in model text (e.g. 'Bxd3', 'exd5', 'Nf3') into spoken Vietnamese."""
    import re
    t = re.sub(r"\b([KQRBN])[a-h1-8]?x([a-h][1-8])[+#]?",
               lambda m: f"{_PIECE_VI[m.group(1)]} ăn {m.group(2)}", t)
    t = re.sub(r"\b([KQRBN])[a-h1-8]?([a-h][1-8])[+#]?(?![a-z0-9])",
               lambda m: f"{_PIECE_VI[m.group(1)]} {m.group(2)}", t)
    t = re.sub(r"\b([a-h])x([a-h][1-8])(=[QRBN])?[+#]?",
               lambda m: f"Tốt {m.group(1)} ăn {m.group(2)}", t)
    return t


def move_no(ply: int) -> str:
    return f"{(ply + 1) // 2}{'.' if ply % 2 else '...'}"


def audit_outro(ep: str, c: dict) -> dict | None:
    """Engine check of the outro and lessons before the voice is made (QA WCL002: the outro named 26...Rd7 as the
    losing move while the engine's blunder was 27...Ke7). Claims that contradict the analysis are rewritten; the
    audit is stored in script.json["outro_audit"] and done once per script."""
    from commentary import claude_client as cc
    sp = WORK / "episodes" / ep / "script.json"
    if not sp.exists():
        return None
    sc = json.loads(sp.read_text())
    if sc.get("outro_audit") or sc.get("reviewed"):
        return sc.get("outro_audit")
    for i, l in enumerate(sc["lines"]):     # scripts written ahead have no ids yet: same rule as produce.py
        l["id"] = l.get("id") or f"L{i + 1:03d}"
    an = json.loads((ROOT / "evidence" / "analysis" / f"{c['game']}.json").read_text())
    marks = [p for p in an["plies"] if p["label"] in ("inaccuracy", "mistake", "blunder")]
    worst = {}
    for p in an["plies"]:
        if p.get("wp_loss") is not None and p["wp_loss"] > worst.get(p["side"], {}).get("wp_loss", -1):
            worst[p["side"]] = p
    engine = {"result": an["meta"].get("result") if isinstance(an.get("meta"), dict) else None,
              "flagged_moves": [f"{move_no(p['ply'])}{p['san']} ({'Trắng' if p['side'] == 'white' else 'Đen'}): {p['label']}, "
                                f"engine muốn {p['best_san']}" for p in marks],
              "largest_loss": {("Trắng" if k == "white" else "Đen"): f"{move_no(v['ply'])}{v['san']} ({v['label']})"
                               for k, v in worst.items()},
              "every_move": " ".join(f"{move_no(p['ply'])}{p['san']}" for p in an["plies"])}
    lines = [{"id": l["id"], "text": l["text"]} for l in sc["lines"] if l["anchor"] == "outro"]
    data, r = cc.ask_json("fact_check", AUDIT_SYSTEM, "ENGINE:\n" + json.dumps(engine, ensure_ascii=False) +
                          "\n\nLINES:\n" + json.dumps(lines, ensure_ascii=False), AUDIT_SCHEMA,
                          model="claude-sonnet-5-5", max_tokens=4000, effort="medium", label=f"outro_audit:{ep}")
    by = {l["id"]: l for l in sc["lines"]}
    applied = []
    for f in data["fixes"]:
        t = speakable(f["new_text"].strip())
        if f["id"] in by and by[f["id"]]["anchor"] == "outro" and t and "%" not in t:
            applied.append({"id": f["id"], "old": by[f["id"]]["text"], "new": t, "problem": f["problem"]})
            by[f["id"]]["text"] = t
    sc["outro_audit"] = {"model": r.model, "cost_usd": r.cost_usd, "fixes": applied, "utc": now()}
    sp.write_text(json.dumps(sc, ensure_ascii=False, indent=1))
    return sc["outro_audit"]


FACT_SYSTEM = (
    "Bạn kiểm tra sự thật cho lời bình tiếng Việt của một video cờ vua lịch sử. MOVES là dữ kiện máy tính tính được cho "
    "từng nửa nước (ply): nước đi, bên đi, quân bị bắt, chiếu, cân bằng vật chất sau nước (điểm Trắng trừ Đen, Tốt=1 "
    "Mã=Tượng=3 Xe=5 Hậu=9), nhãn và nước tốt nhất của Stockfish, đánh giá sau nước (centipawn theo phía Trắng), FEN "
    "sau nước. "
    "LINES là các câu bình, mỗi câu gắn với một ply (hoặc phần mở/kết). Tìm mọi câu khẳng định trái với MOVES: sai "
    "quân, sai ô, sai bên; nói 'lần đầu tiên bắt quân/ăn quân' khi trước đó đã có nước bắt; gọi là thí quân khi vật chất "
    "không bị mất (ví dụ ăn Tốt, đổi quân ngang giá, bắt lại ngay); nói chiếu khi không chiếu; nói một bên hơn/kém quân "
    "trái với cân bằng vật chất; nói nước hay/sai lầm trái với nhãn engine; ghim, tấn công, quân đứng ở ô nào: kiểm tra "
    "bằng FEN của ply đó. Cân bằng vật chất giữa một loạt đổi quân là tạm thời: chỉ xét sau khi loạt đổi kết thúc. Chỉ "
    "báo lỗi khi dữ kiện chứng minh câu sai; nếu câu đúng hoặc không kiểm được thì bỏ qua, không đưa vào danh sách. "
    "Không bắt lỗi văn phong, cảm xúc, kế hoạch hay nhận định chiến lược dài hạn. Với mỗi câu sai, viết lại câu cùng ý, độ dài tương đương, đúng với MOVES, giữ giọng văn, "
    "không ký hiệu SAN, không số thập phân, không ký hiệu phần trăm, không thêm dữ kiện ngoài MOVES và câu gốc."
)
PIECE_VI = {1: "Tốt", 2: "Mã", 3: "Tượng", 4: "Xe", 5: "Hậu", 6: "Vua"}


def ply_facts(an: dict) -> list[str]:
    import chess
    from commentary.writer import mate_after
    b = chess.Board()
    val = {1: 1, 2: 3, 3: 3, 4: 5, 5: 9, 6: 0}
    out = []
    for p in an["plies"]:
        mv = chess.Move.from_uci(p["uci"])
        cap = b.piece_at(mv.to_square) if b.is_capture(mv) and not b.is_en_passant(mv) else (
            chess.Piece(chess.PAWN, not b.turn) if b.is_en_passant(mv) else None)
        mover = b.piece_at(mv.from_square)
        b.push(mv)
        mat = sum(val[pc.piece_type] * (1 if pc.color else -1) for pc in b.piece_map().values())
        f = [f"ply {p['ply']}: {move_no(p['ply'])}{p['san']}", "Trắng" if p["side"] == "white" else "Đen",
             PIECE_VI[mover.piece_type]]
        if cap:
            f.append(f"bắt {PIECE_VI[cap.piece_type]}")
        if b.is_check():
            f.append("chiếu" + (" hết" if b.is_checkmate() else ""))
        f.append(f"vật chất {mat:+d}")
        f.append(f"engine: {p['label']}" + (f", muốn {p['best_san']}" if p.get("best_san") and p["best_san"] != p["san"] else ""))
        wm, mated = mate_after(p.get("white_mate_after"), p["side"] == "white")   # moves left after this move, as the writer counts them
        if wm:
            f.append(f"còn {abs(wm)} nước nữa là chiếu hết ({'Trắng' if wm > 0 else 'Đen'} thắng)")
        elif p.get("white_cp_after") is not None:
            f.append(f"cp {p['white_cp_after']:+d}")
        f.append("FEN " + b.board_fen())
        out.append(", ".join(f))
    return out


def audit_facts(ep: str, c: dict) -> dict | None:
    """Fact check of every not-yet-checked commentary line against computed move facts, before the voice is made
    (QA WCL005: 'lần đầu tiên ra tay cướp vật chất' at ply 41 after four captures; 'đòn thí quân' for a pawn grab).
    Lines already checked carry fc=1, so lines added later (length top-up) are checked on the next call."""
    from commentary import claude_client as cc
    sp = WORK / "episodes" / ep / "script.json"
    if not sp.exists():
        return None
    sc = json.loads(sp.read_text())
    for i, l in enumerate(sc["lines"]):
        l["id"] = l.get("id") or f"L{i + 1:03d}"
    if sc.get("reviewed"):      # read line by line with python-chess: this audit once turned right lines into wrong ones (WCL058)
        for l in sc["lines"]:
            if l.get("source") != "extend":
                l["fc"] = 1
        sp.write_text(json.dumps(sc, ensure_ascii=False, indent=1))
    todo = [l for l in sc["lines"] if not l.get("fc")]
    if not todo:
        return sc.get("fact_audit")
    an = json.loads((ROOT / "evidence" / "analysis" / f"{c['game']}.json").read_text())
    lines = [{"id": l["id"], "at": f"ply {l['ply']}" if l["anchor"] == "ply" else l["anchor"], "text": l["text"]} for l in todo]
    data, r = cc.ask_json("fact_check", FACT_SYSTEM, "MOVES:\n" + "\n".join(ply_facts(an)) +
                          "\n\nLINES:\n" + json.dumps(lines, ensure_ascii=False), AUDIT_SCHEMA,
                          model="claude-sonnet-5-5", max_tokens=32000, effort="high", label=f"fact_audit:{ep}")
    by = {l["id"]: l for l in sc["lines"]}
    ids = {l["id"] for l in todo}
    applied = []
    for f in data["fixes"]:
        t = speakable(f["new_text"].strip())
        if f["id"] in ids and t and "%" not in t and t != by[f["id"]]["text"].strip():
            applied.append({"id": f["id"], "old": by[f["id"]]["text"], "new": t, "problem": f["problem"]})
            by[f["id"]]["text"] = t
    for l in todo:
        l["fc"] = 1
    fa = sc.get("fact_audit") or {"model": r.model, "runs": []}
    fa["runs"].append({"cost_usd": r.cost_usd, "checked": len(todo), "fixes": applied, "utc": now()})
    sc["fact_audit"] = fa
    sp.write_text(json.dumps(sc, ensure_ascii=False, indent=1))
    return {"checked": len(todo), "fixes": applied}


def extend(ep: str, c: dict, deficit_s: float) -> dict:
    """Add commentary worth `deficit_s` seconds of speech to the moves with the most engine content."""
    from commentary import writer
    from cinematic_engine import episode as E
    ep_dir = WORK / "episodes" / ep
    sp = ep_dir / "script.json"
    script_ = json.loads(sp.read_text())
    an = json.loads((ROOT / "evidence" / "analysis" / f"{c['game']}.json").read_text())
    sc = PACE.scores(an, 1, len(an["plies"]))
    words = int(deficit_s * 4.1 * 1.15)
    n = max(4, min(24, words // 45))
    ranked = sorted(sc, key=lambda k: -sc[k]["rank"])
    plies = sorted(ranked[:n])
    meta = dict(an["meta"], setting=None)
    out = writer.extend_paced(an, meta, script_, plies, words, style_note=c["style"], label=ep, world=_S.get("world"))
    (ep_dir / f"script_before_extend_{len(out['extensions'])}.json").write_text(json.dumps(script_, ensure_ascii=False))
    sp.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return {"deficit_s": round(deficit_s, 1), "asked_words": words, "plies": plies, **out["extensions"][-1]}


def script_ahead(ep: str) -> dict:
    """Commentary only (one Claude call + fact/spoiler checks), so it can be written while another episode renders."""
    from cinematic_engine import produce as P
    c = config(ep)
    return P.produce(c["game"], ep_id=ep, target_words=0, env=c["env"], event=c["event"], title=c["title"], **({"effort": _S["effort"]} if _S.get("effort") else {}),
                     subtitle=c["subtitle"], style_note=c["style"], k_moments=10, pacing=PACING,
                     writer_opts={"intro_rule": INTRO_RULE, "outro_rule": OUTRO_RULE, "world": _S.get("world"), "max_tokens": 64000}, script_only=True)


# ------------------------------------------------------------------ stage: render
def master_path(ep: str) -> Path:
    return DELIV / ep / f"{ep}_MASTER_1080p.mp4"


def render(ep: str, workers: int) -> dict:
    from cinematic_engine import v3_render as R
    out = master_path(ep)
    stamp_p = out.with_suffix(".stamp.json")
    sp = WORK / "episodes" / ep / "script.json"
    stamp = {"game": by_ep(ep)["game"], "script_sha256": hashlib.sha256(sp.read_bytes()).hexdigest() if sp.exists() else None}
    if _S.get("plan"):
        stamp["plan"] = json.dumps(plan_for(ep), sort_keys=True)      # QL02: the rebuild with a new plan reused the old picture
    if out.exists():
        old = json.loads(stamp_p.read_text()) if stamp_p.exists() else None
        if old == stamp:
            return {"out": str(out.relative_to(ROOT)), "reused": True}
        # A master from another game or script (WCL032 S02: the slot changed game, the old master was reused):
        # set it and its render segments aside, never reuse them.
        tag = f"stale_{int(time.time())}"
        out.rename(out.with_name(f"{out.stem}_{tag}.mp4"))
        if stamp_p.exists():
            stamp_p.rename(stamp_p.with_name(f"{stamp_p.stem}_{tag}.json"))
        for d in (WORK / "render").glob(f"{ep}_v3_*"):
            d.rename(d.with_name(f"{d.name}_{tag}"))
    tmp = WORK / _S["dir"] / "drafts" / f"{ep}_{int(time.time())}.mp4"
    rep = R.run(ep, workers=workers, seg=240, out=tmp, draft=True, composite_preset="faster")
    out.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(tmp), out)
    stamp_p.write_text(json.dumps(stamp))
    lay = rep["layers"]
    return {"out": str(out.relative_to(ROOT)), "battle_wall_s": lay["battle"].get("wall_s"),
            "ui_wall_s": lay["ui"].get("wall_s"), "composite_wall_s": rep["composite"]["wall_s"],
            "bytes": out.stat().st_size, "draft_unmarked": True}


# ------------------------------------------------------------------ stage: qa
def qa(ep: str, vision: bool) -> dict:
    from quality_control import qa_v3
    c = config(ep)
    rep = qa_v3.run(ep, master_path(ep), c["game"], vision, QA_PROFILE, None, None)
    v = rep["profiles"][QA_PROFILE]
    return {"verdict": v["verdict"], "mean": v["mean"], "failed": v["failed"], "unchecked": v["unchecked"],
            "report": f"evidence/qa/{ep}_v3.json",
            "scores": {k: c2["score"] for k, c2 in rep["categories"].items()}}


# ------------------------------------------------------------------ stage: deliver
def ffprobe(p: Path) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,bit_rate:stream=codec_type,bit_rate,codec_name,width,height,r_frame_rate,"
                        "color_primaries,sample_rate", "-of", "json", str(p)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def chapters(ep: str) -> list[tuple[float, str]]:
    """Chapters at the real structure of the episode: intro (hook + context), opening, middlegame, the think
    moments, endgame (if any), finish and lessons. Times come from episode.json / narration placements."""
    ep_dir = WORK / "episodes" / ep
    e = json.loads((ep_dir / "episode.json").read_text())
    plies = [p for p in e["plies"] if p.get("t0", -1) >= 0]
    narr = {n["id"]: n for n in json.loads((ep_dir / "narration.json").read_text())}
    sc = json.loads((ep_dir / "script.json").read_text())
    out = [(0.0, "Mở đầu và bối cảnh lịch sử")]
    first = plies[0]["t0"] if plies else 0

    def add(t, label):
        if t - out[-1][0] >= 20 and t < e["duration"] - 20:
            out.append((t, label))
    add(max(0.0, first - 1.0), "Khai cuộc")
    n = len(plies)
    if n > 30:
        add(plies[min(n - 1, 24)]["t0"], "Trung cuộc")
    think = (sc.get("think") or [])
    for p in plies:
        if p["ply"] in think:
            mv = (p["ply"] + 1) // 2
            add(p["t0"] - 12, f"Thời khắc quyết định: nước {mv}")
    an = json.loads((ROOT / "evidence" / "analysis" / f"{e.get('game_id') or by_ep(ep)['game']}.json").read_text())
    endg = next((pa["ply"] for pa in an["plies"] if _material(pa["fen_before"]) <= 26 and pa["ply"] > 30), None)
    if endg:
        p = next((x for x in plies if x["ply"] == endg), None)
        if p:
            add(p["t0"], "Tàn cuộc")
    add(plies[-1]["t0"] if plies else e["duration"] - 60, "Kết thúc ván đấu")
    outro = [narr[l["id"]]["t"] for l in sc["lines"] if l.get("anchor") == "outro" and l.get("id") in narr]
    if outro:
        add(min(outro), "Bài học và tổng kết")
    out.sort()
    return out


def _material(fen: str) -> int:
    v = {"q": 9, "r": 5, "b": 3, "n": 3}
    return sum(v.get(ch.lower(), 0) for ch in fen.split()[0])


def fmt_t(t: float) -> str:
    t = int(round(t))
    return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


SEO_SYSTEM = (
    "Bạn viết bộ SEO YouTube tiếng Việt cho series 'HUYỀN THOẠI KỲ ĐÀI THẾ GIỚI': mỗi tập tái hiện một ván cờ vua lịch sử có "
    "thật, bình luận tiếng Việt, phân tích bằng engine, dựng đấu trường 3D minh họa. Quy tắc: chỉ dùng dữ kiện trong FACTS; "
    "không bịa danh hiệu, Elo, quốc tịch, lượng tìm kiếm hay giai thoại; không giật tít sai sự thật; tiêu đề nêu tên danh thủ, "
    "ván đấu và tình huống chiến thuật, tối đa 95 ký tự; không tiết lộ người thắng trong tiêu đề và chữ thumbnail; "
    "thumbnail_text tối đa 4 từ, viết hoa, dễ đọc; mô tả 900-1600 ký tự gồm tóm tắt bối cảnh, những gì người xem sẽ học, ghi chú "
    "phương pháp (kỳ phổ lịch sử giữ nguyên, engine chỉ phân tích, đấu trường 3D là minh họa hư cấu), nguồn kỳ phổ; "
    "không chèn chương (hệ thống tự thêm); từ khóa chính 1 cụm, từ khóa liên quan 12-20 cụm; hashtag 3-6, chỉ gồm tên người, giải, khai cuộc của ván này hoặc chủ đề cờ vua, viết đúng chính tả như trong FACTS; bình luận ghim 1-3 câu; "
    "câu hỏi tương tác 1 câu. Không emoji quá 2. score_note là tỉ số SAU ván này (không phải trước ván)."
)
SEO_SCHEMA = {
    "type": "object",
    "properties": {"titles": {"type": "array", "items": {"type": "string"}}, "main_title": {"type": "string"},
                   "description": {"type": "string"}, "primary_keyword": {"type": "string"},
                   "related_keywords": {"type": "array", "items": {"type": "string"}},
                   "hashtags": {"type": "array", "items": {"type": "string"}}, "pinned_comment": {"type": "string"},
                   "engagement_question": {"type": "string"}, "thumbnail_text": {"type": "string"}},
    "required": ["titles", "main_title", "description", "primary_keyword", "related_keywords", "hashtags",
                 "pinned_comment", "engagement_question", "thumbnail_text"],
    "additionalProperties": False,
}


def matrix_rows() -> list[dict]:
    return json.loads((ROOT / _S["matrix"]).read_text())["episodes"] if _S.get("matrix") else []


def matrix_row(ep: str) -> dict | None:
    """The owner's title, thumbnail words and keywords for this film (hub_quang_liem/games.json)."""
    return next((x for x in matrix_rows() if x["code"] == ep), None)


def seo(ep: str, ch: list[tuple[float, str]], duration: float) -> dict:
    from commentary import claude_client as cc
    c = config(ep)
    g = LEGENDS[c["game"]]
    sc = json.loads((WORK / "episodes" / ep / "script.json").read_text())
    facts = {"series": SERIES, "episode": ep, "white": c["white"], "black": c["black"], "event": g["event_vi"],
             "round": c["round"], "site": c["site"], "year": c["year"], "format": c["format"], "eco": c["eco"],
             "result_do_not_reveal_in_title": c["result"], "score_note": c["score_note"],
             "verified_facts": [f["vi"] for f in g.get("facts", []) if f.get("verified") and f.get("kind") != "site"],
             "duration": fmt_t(duration), "chapters": [f"{fmt_t(t)} {n}" for t, n in ch],
             "moves": (g["plies"] + 1) // 2, "pgn_source": g["primary_source"],
             "intro_excerpt": " ".join(l["text"] for l in sc["lines"] if l.get("anchor") == "intro")[:1500]}
    m = matrix_row(ep)
    system = SEO_SYSTEM
    if m:
        facts.pop("result_do_not_reveal_in_title")
        facts["result"] = c["result"]
        facts["matrix"] = {k: m[k] for k in ("title_vi", "keyword", "keywords2", "playlist", "opening_vi", "thumb_vi")}
        facts["related_videos"] = sorted({x["title_vi"] for x in matrix_rows() if x["date"] == m["date"] and x["code"] != ep})
        system += (" RIÊNG TẬP NÀY có FACTS.matrix do chủ kênh duyệt: main_title chép nguyên title_vi (được nêu kết quả), thumbnail_text chép nguyên "
                   "thumb_vi, primary_keyword chép nguyên keyword; related_keywords gồm keywords2 trước rồi các cụm hợp với ván này; hai câu đầu của mô tả "
                   "nhắc lại ý tiêu đề và có từ khóa chính; cuối mô tả ghi tên playlist và tên các video liên quan (không bịa đường dẫn).")
    data, r = cc.ask_json("seo", system, "FACTS:\n" + json.dumps(facts, ensure_ascii=False, indent=1), SEO_SCHEMA,
                          max_tokens=6000, effort="low", label=f"seo:{ep}")
    data["chapters"] = facts["chapters"]
    data["description"] = data["description"].rstrip() + "\n\nChương:\n" + "\n".join(facts["chapters"])
    for k in ("titles",):
        data[k] = [t[:100] for t in data[k]][:3]
    data["main_title"] = data["main_title"][:100]
    if m:
        data["main_title"], data["thumbnail_text"], data["primary_keyword"] = m["title_vi"], m["thumb_vi"], m["keyword"]
    data["model"], data["cost_usd"] = r.model, r.cost_usd
    return data


def thumbnail_ply(plies: list[dict], think: list[int], text: str, ply: int | None = None) -> dict:
    """The move whose position the thumbnail shows. When the words name a move number ("NƯỚC 18 QUYẾT ĐỊNH") it is that
    move, a think moment first (group D, WCL070: the picture was move 11); otherwise the first think moment. A matrix
    row can name the move itself (thumb_ply), for words about one moment (QL09: "CARLSEN BỎ LỠ CHIẾU HẾT" over an opening)."""
    if ply:
        return next(p for p in plies if p["ply"] == ply)
    m = re.search(r"nước\s+(?:thứ\s+)?(\d+)", text.lower())
    if m:
        named = [p for p in plies if (p["ply"] + 1) // 2 == int(m.group(1))]
        if named:
            return next((p for p in named if p["ply"] in think), named[0])
    return next((p for p in plies if p["ply"] in think), plies[len(plies) // 2])


def thumbnail(ep: str, mp4: Path, text: str, out: Path) -> None:
    """1280x720: a frame from the first think moment (before the answer is shown) with the episode text and the two
    names. The result is never shown on the thumbnail."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    e = json.loads((WORK / "episodes" / ep / "episode.json").read_text())
    sc = json.loads((WORK / "episodes" / ep / "script.json").read_text())
    plies = [p for p in e["plies"] if p.get("t0", -1) >= 0]
    think = sc.get("think") or []
    tp = thumbnail_ply(plies, think, text, (matrix_row(ep) or {}).get("thumb_ply"))
    t = max(1.0, tp["t0"] - 2.0)
    frame = out.with_suffix(".frame.png")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(mp4), "-frames:v", "1",
                    str(frame)], check=True)
    if _S.get("ui") == "3.2":
        thumbnail_32(ep, Image.open(frame).convert("RGB"), text).save(out, "JPEG", quality=92)
        frame.unlink()
        return
    im = Image.open(frame).convert("RGB").resize((1280, 720), Image.LANCZOS)
    frame.unlink()
    shade = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(shade)
    for y in range(720):   # darker band at the bottom for the text
        a = int(max(0, (y - 380) / 340) * 215)
        d.line([(0, y), (1280, y)], fill=(8, 10, 14, a))
    im = Image.alpha_composite(im.convert("RGBA"), shade)
    d = ImageDraw.Draw(im)
    bold = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
    if not Path(bold).exists():
        bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    c = config(ep)
    big = text.upper()
    size = 104
    while size > 50:
        f = ImageFont.truetype(bold, size)
        if d.textlength(big, font=f) <= 1180:
            break
        size -= 4
    f_big = ImageFont.truetype(bold, size)
    f_mid = ImageFont.truetype(bold, 46)
    f_small = ImageFont.truetype(bold, 30)
    d.rectangle([0, 0, 1280, 64], fill=(10, 12, 18, 235))
    d.text((24, 14), SERIES, font=f_small, fill=(232, 196, 92))
    yr = f"{c['year']}"
    d.text((1256 - d.textlength(yr, font=f_small), 14), yr, font=f_small, fill=(240, 240, 240))
    vs = f"{c['white']}  vs  {c['black']}"
    while d.textlength(vs, font=f_mid) > 1220 and f_mid.size > 28:
        f_mid = ImageFont.truetype(bold, f_mid.size - 2)
    d.text((40, 720 - 70 - size - 66), vs, font=f_mid, fill=(255, 255, 255), stroke_width=3, stroke_fill=(0, 0, 0))
    d.text((40, 720 - 54 - size), big, font=f_big, fill=(255, 214, 74), stroke_width=5, stroke_fill=(0, 0, 0))
    im.convert("RGB").save(out, "JPEG", quality=92)


THUMB_PAIRS = {("RUY", "LOPEZ"), ("BÓP", "NGHẸT"), ("HƠN", "TỐT"), ("VẪN", "THUA")}


def thumb_cuts(text: str) -> list[list[list[str]]]:
    """Every way to set the thumbnail words in one to three lines. A number stays with the word it names or counts, and a pair
    stays whole, unless each half has a line to itself ("103 / NƯỚC!"). Seen: "NƯỚC / 17 QUYẾT / ĐỊNH" (WCL100), "VÁN / 1 CHUNG
    / KẾT" (QL17), "THẮNG LẦN / 2 TRONG / NGÀY" (QL06)."""
    ws = text.upper().split()
    cuts = [[ws]] + [[ws[:i], ws[i:]] for i in range(1, len(ws))] + \
        [[ws[:i], ws[i:j], ws[j:]] for i in range(1, len(ws)) for j in range(i + 1, len(ws))]

    def parted(p: list[str], q: list[str]) -> bool:
        a, b = p[-1], q[0].rstrip("!?")
        pair = (a in ("NƯỚC", "VÁN", "LẦN") and b.isdigit()) or (a.isdigit() and b == "NƯỚC") or (a, b) in THUMB_PAIRS
        return pair and len(p) + len(q) > 2
    return [ls for ls in cuts if not any(parted(p, q) for p, q in zip(ls, ls[1:]))]


def thumbnail_32(ep: str, frame, text: str):
    """V3.2: the steel board alone on the right, the words on a plain ground on the left. Text over the whole frame covered
    the players' names, the 2D board and the caption (group D, WCL060)."""
    from PIL import Image, ImageDraw, ImageFont
    c = config(ep)
    x, y, w, h = json.loads((WORK / "episodes" / ep / "v3" / "ui.json").read_text())["layout"]["hole"]
    board = frame.crop((x, y, x + w, y + h)).resize((round(w * 720 / h), 720), Image.LANCZOS)
    im = Image.new("RGB", (1280, 720), (5, 26, 20))
    left = 1280 - board.width
    im.paste(board, (left, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([left - 6, 0, left - 1, 719], fill=(232, 196, 92))
    path = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
    if not Path(path).exists():
        path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    room = left - 6 - 36 - 28

    def fit(t: str, size: int):
        while d.textlength(t, font=ImageFont.truetype(path, size)) > room and size > 24:
            size -= 2
        return ImageFont.truetype(path, size)

    d.text((36, 30), SERIES, font=fit(SERIES, 32), fill=(232, 196, 92))
    # the words in two or three lines, whichever gives the larger letters
    cuts = thumb_cuts(text)
    size, lines = max(((min(min(fit(" ".join(l), 150).size for l in ls), 400 // len(ls) * 100 // 122), [" ".join(l) for l in ls]) for ls in cuts),
                      key=lambda v: v[0])
    f = ImageFont.truetype(path, size)
    step = round(size * 1.22)
    ty = 290 - step * len(lines) // 2
    for ln in lines:
        d.text((36, ty), ln, font=f, fill=(255, 214, 74))
        ty += step
    f_name = min((fit(n, 50) for n in (c["white"], c["black"])), key=lambda v: v.size)
    for i, n in enumerate((c["white"], c["black"])):
        d.text((36, 520 + i * 66), n, font=f_name, fill=(255, 255, 255))
    d.text((36, 662), str(c["year"]), font=ImageFont.truetype(path, 34), fill=(232, 196, 92))
    return im


def opening_file() -> Path:
    """The approved 10 s opening (AGENTS.md), rendered once per machine."""
    from cinematic_engine import intro
    p = WORK / _S["dir"] / "opening.mp4"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        intro.build(p, WORK / "intro")
    return p


def shift_chapters(ch: list[tuple[float, str]], s: float) -> list[tuple[float, str]]:
    """Chapters of the film with the opening in front: 0:00 stays (YouTube rule), the rest move."""
    return [(t if i == 0 else t + s, n) for i, (t, n) in enumerate(ch)]


def publish_pack(ep: str, film: dict, srt: Path, thumb: Path, s: dict, ch: list[tuple[float, str]], dur: float) -> Path:
    """What the owner uploads next to the film, committed to the repo: seo/season03/<EP>/<EP>.srt, .jpg, .json."""
    c = config(ep)
    d = ROOT / "seo" / _S["dir"] / ep
    d.mkdir(parents=True, exist_ok=True)
    shutil.copy(srt, d / f"{ep}.srt")
    shutil.copy(thumb, d / f"{ep}.jpg")
    tags, used = [], 0
    for t in [s["primary_keyword"], *s["related_keywords"]]:      # YouTube: 500 characters of tags in all
        if t not in tags and used + len(t) + 1 <= 480:
            tags.append(t)
            used += len(t) + 1
    (d / f"{ep}.json").write_text(json.dumps({
        "title": s["main_title"], "alternative_titles": [t for t in s["titles"] if t != s["main_title"]], "description": s["description"],
        "primary_keyword": s["primary_keyword"], "keywords": s["related_keywords"], "tags": tags, "hashtags": s["hashtags"],
        "chapters": [{"time": fmt_t(t), "seconds": round(t, 1), "title": n} for t, n in ch], "pinned_comment": s["pinned_comment"],
        "engagement_question": s["engagement_question"], "thumbnail_text": s["thumbnail_text"],
        "metadata": {"episode_code": ep, "series": SERIES, "season": _S.get("no") or int(SEASON[1:]), "category": "Gaming", "category_id": "20", "language": "vi",
                     "audio_language": "vi", "caption_file": f"{ep}.srt", "caption_language": "vi", "thumbnail_file": f"{ep}.jpg",
                     "video_file": film["file"], "video_sha256": film["sha256"], "duration_seconds": round(dur, 2), "resolution": "1920x1080", "fps": 30,
                     "made_for_kids": False, "game": {"white": c["white"], "black": c["black"], "event": c["subtitle"], "site": c["site"],
                                                     "year": c["year"], "format": c["format"], "eco": c["eco"]},
                     "opening_seconds": 10, "copyright_mark": "PENDING_MARK"}}, ensure_ascii=False, indent=1) + "\n")
    return d


def deliver(ep: str) -> dict:
    c = config(ep)
    g = LEGENDS[c["game"]]
    d = DELIV / ep
    d.mkdir(parents=True, exist_ok=True)
    ep_dir = WORK / "episodes" / ep
    mp4 = master_path(ep)
    probe = ffprobe(mp4)
    dur = float(probe["format"]["duration"])
    files = {}
    prev = d / f"{ep}_PREVIEW_720p.mp4"
    if not prev.exists() and not _S.get("one_pass"):
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(mp4), "-map", "0:v:0", "-map", "0:a:0",
                        "-vf", "scale=1280:720:flags=lanczos", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
                        "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(prev)], check=True)
    lead = 0
    if _S.get("opening"):      # the QA'd master stays as it is; the film the owner gets is opening + master
        from cinematic_engine import intro
        lead = intro.SECONDS
        film = d / f"{ep}_FILM_1080p.mp4"
        if not film.exists():
            tmp = d / f"{ep}_FILM.tmp.mp4"
            for x in (tmp, tmp.with_suffix(".srt")):
                x.unlink(missing_ok=True)
            intro.attach(opening_file(), mp4, tmp, ep_dir / "subtitles.srt", max_bytes=SEND_MAX if _S.get("one_pass") else None)
            tmp.with_suffix(".srt").replace(d / f"{ep}_SUBTITLE.srt")
            tmp.replace(film)
        got = float(ffprobe(film)["format"]["duration"])
        if abs(got - dur - lead) > 0.3:
            raise RuntimeError(f"{ep}: film {got:.2f}s, expected {dur + lead:.2f}s")
        dur = got
    else:
        shutil.copy(ep_dir / "subtitles.srt", d / f"{ep}_SUBTITLE.srt")
    sc = json.loads((ep_dir / "script.json").read_text())
    narr = {n["id"]: n for n in json.loads((ep_dir / "narration.json").read_text())}
    (d / f"{ep}_COMMENTARY.txt").write_text("\n".join(
        f"[{fmt_t(narr[l['id']]['t'])}] {l['text']}" for l in sc["lines"] if l.get("id") in narr) + "\n")
    shutil.copy(ROOT / g["pgn_path"], d / f"{ep}_GAME.pgn")
    shutil.copy(ROOT / "evidence" / "analysis" / f"{c['game']}.json", d / f"{ep}_STOCKFISH.json")
    ch = shift_chapters(chapters(ep), lead)
    seo_p = d / f"{ep}_SEO.json"
    if seo_p.exists():
        s = json.loads(seo_p.read_text())
    else:
        s = seo(ep, ch, dur)
        seo_p.write_text(json.dumps(s, ensure_ascii=False, indent=1))
    (d / f"{ep}_SEO.txt").write_text(
        "TIÊU ĐỀ CHÍNH ĐỀ XUẤT:\n" + s["main_title"] + "\n\n3 TIÊU ĐỀ:\n" + "\n".join(f"- {t}" for t in s["titles"]) +
        "\n\nMÔ TẢ:\n" + s["description"] + "\n\nTỪ KHÓA CHÍNH: " + s["primary_keyword"] +
        "\nTỪ KHÓA LIÊN QUAN: " + ", ".join(s["related_keywords"]) + "\nHASHTAG: " + " ".join(s["hashtags"]) +
        "\n\nBÌNH LUẬN GHIM:\n" + s["pinned_comment"] + "\n\nCÂU HỎI TƯƠNG TÁC:\n" + s["engagement_question"] +
        "\n\nCHỮ TRÊN THUMBNAIL: " + s["thumbnail_text"] + "\n")
    thumb = d / f"{ep}_THUMBNAIL.jpg"
    if not thumb.exists():
        thumbnail(ep, mp4, s["thumbnail_text"], thumb)
    qa_src = ROOT / "evidence" / "qa" / f"{ep}_v3.json"
    if qa_src.exists():
        shutil.copy(qa_src, d / f"{ep}_QA.json")
    v = json.loads((ROOT / "historical_archive" / "verification" / f"{c['game']}.json").read_text())
    src = [f"# {ep} — Nguồn dữ liệu\n", f"- Ván: {c['white']} – {c['black']}, {g['event']} ({g['event_vi']}), {c['round']}, "
           f"{c['site']} {c['year']}", f"- Kết quả: {g['result']} · ECO {g['eco']} · {g['plies']} nước đơn · {c['format']}",
           f"- Nguồn kỳ phổ chính: `{v['primary_source']}`", f"- Mức xác minh: `{v['verification_level']}`",
           f"- PGN SHA-256: `{g['pgn_sha256']}` · nước đi SHA-256: `{g['moves_sha256']}`", "", "## Đối chiếu"]
    src += [f"- {x['source']}: {x['status']}, trùng {x.get('common_plies')} nước đơn" for x in v.get("cross_checks", [])]
    src += ["", "## Dữ kiện lịch sử dùng trong lời bình (trích dẫn nguyên văn)"]
    src += [f"- {f['vi']} — _\"{f['evidence']}\"_ ({f['source']})" for f in v.get("facts", []) if f.get("verified")]
    if c["score_note"]:
        src.append(f"- {c['score_note']} (dữ liệu tỉ số trong tệp PGN nguồn)")
    src += ["", "Chỉ dùng biên bản nước đi và dữ kiện; không dùng lời bình, hình ảnh, âm thanh hay đồ họa của bên thứ ba. "
            "Lời bình, hình, nhạc và hiệu ứng do phim trường tự tạo. Đấu trường 3D là bối cảnh hư cấu minh họa."]
    (d / f"{ep}_SOURCES.md").write_text("\n".join(src) + "\n")
    if SEASON != "S01":
        files["_send"] = send_copy(ep, film if lead else None)
    (d / f"{ep}_COPYRIGHT.json").write_text(json.dumps({
        "episode": ep, "watermark": "CVW1", "status": "PENDING_MARK",
        "reason": "Máy dựng không có copyright-owner.local.json và registry bền vững; bản giao là bản nháp chưa đóng dấu.",
        "mark_command": f"python -m copyright_guard mark {mp4.relative_to(ROOT)} out/WORLD_CHESS_LEGENDS_{SEASON}/{ep}/{ep}_MASTER_1080p_CVW1.mp4",
        "draft_sha256": sha256(mp4), "copyright_video_id": None}, ensure_ascii=False, indent=1))
    send = files.pop("_send", None)
    for p in sorted(d.iterdir()):
        if p.name.endswith("_MANIFEST.json") or ".tmp." in p.name:
            continue
        files[p.name] = {"bytes": p.stat().st_size, "sha256": sha256(p)}
    v0 = next(s2 for s2 in probe["streams"] if s2.get("width"))
    man = {"episode": ep, "series": SERIES, "game": c["game"], "white": c["white"], "black": c["black"],
           "duration_s": round(dur, 2), "video": {k: v0.get(k) for k in ("codec_name", "width", "height", "r_frame_rate", "color_primaries")},
           "files": files, "send_file": send, "uploaded_to_youtube": False, "created_utc": now()}
    (d / f"{ep}_MANIFEST.json").write_text(json.dumps(man, ensure_ascii=False, indent=1))
    if lead:
        publish_pack(ep, {"file": send["file"], "sha256": files[send["file"]]["sha256"]}, d / f"{ep}_SUBTITLE.srt", thumb, s, ch, dur)
    return {"dir": str(d.relative_to(ROOT)), "duration_s": round(dur, 2), "files": len(files) + 1,
            "master_sha256": files[mp4.name]["sha256"], "chapters": len(ch), "seo_title": s["main_title"]}


def send_copy(ep: str, mp4: Path | None = None) -> dict:
    """One file per game for chat delivery (limit 400 MiB): the master itself when it fits, else a 1080p30 re-encode
    of the whole game at the bitrate that fits (audio copied, BT.709 tags kept). Never split into parts."""
    d = DELIV / ep
    mp4 = mp4 or master_path(ep)
    out = d / f"{ep}_SEND_1080p.mp4"
    pr = ffprobe(mp4)
    dur = float(pr["format"]["duration"])
    if mp4.stat().st_size <= SEND_MAX:
        return {"file": mp4.name, "bytes": mp4.stat().st_size, "reencoded": False}
    a_br = next((int(x.get("bit_rate") or 0) for x in pr["streams"] if x.get("codec_type") == "audio"), 0) or 192_000
    factor = 0.94
    for _ in range(3):
        if out.exists() and out.stat().st_size <= SEND_MAX:
            break
        v_br = int(SEND_MAX * 8 / dur * factor - a_br - 20_000)
        tmp = out.with_suffix(".tmp.mp4")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(mp4), "-map", "0:v:0", "-map", "0:a:0", "-map", "0:s?",
                        "-c:v", "libx264", "-preset", "faster", "-b:v", str(v_br), "-maxrate", str(int(v_br * 1.6)),
                        "-bufsize", str(int(v_br * 3)), "-pix_fmt", "yuv420p", "-r", "30", "-color_primaries", "bt709",
                        "-color_trc", "bt709", "-colorspace", "bt709", "-c:a", "copy", "-c:s", "copy", "-movflags", "+faststart",
                        str(tmp)],
                       check=True)
        tmp.replace(out)
        factor *= 0.9
    p2 = ffprobe(out)
    d2 = float(p2["format"]["duration"])
    if out.stat().st_size > SEND_MAX or abs(d2 - dur) > 0.5:
        raise RuntimeError(f"send copy {out.name}: {out.stat().st_size} bytes, {d2:.1f}s vs master {dur:.1f}s")
    return {"file": out.name, "bytes": out.stat().st_size, "reencoded": True, "duration_s": round(d2, 2),
            "video_kbps": round(int(p2["format"]["bit_rate"]) / 1000)}


# ------------------------------------------------------------------ driver
def fix_audio(ep: str, remix: bool = False) -> dict:
    """Re-master the audio of a rendered episode against the AAC-encoded true peak and re-mux it (video copied,
    no re-render). The old master, preview, QA and manifest move to _superseded/<EP>_r<n>_audio; QA and deliver
    run again on the new master with the next `--ep EP`."""
    from audio import mixer
    st = load_state(ep)
    mp4 = master_path(ep)
    wav = WORK / "audio" / f"{ep}.wav"
    if not mp4.exists() or not wav.exists():
        raise FileNotFoundError(f"{ep}: needs {mp4} and {wav}")
    n = 1 + sum(1 for p in (DELIV / "_superseded").glob(f"{ep}_r*")) if (DELIV / "_superseded").exists() else 1
    bak = DELIV / "_superseded" / f"{ep}_r{n}_audio"
    bak.mkdir(parents=True, exist_ok=False)
    old_wav = wav.with_name(f"{ep}.r{n}.wav")
    shutil.copy(wav, old_wav)
    if remix:   # rebuild the mix from the stems with the current sound design (same voice, music and timings)
        from cinematic_engine.v3_render import impact_times
        ep_dir = WORK / "episodes" / ep
        stats = mixer.build(json.loads((ep_dir / "episode.json").read_text()),
                            json.loads((ep_dir / "narration.json").read_text()), wav,
                            impact_at=impact_times(ep_dir / "v3" / "timeline.json"))
    else:
        stats = mixer.master_for_aac(old_wav, wav)
    for f in (DELIV / ep).iterdir():
        if f.suffix == ".mp4" or f.name.endswith(("_QA.json", "_MANIFEST.json")):
            shutil.move(str(f), bak / f.name)
    dur = float(ffprobe(bak / mp4.name)["format"]["duration"])
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(bak / mp4.name), "-i", str(wav),
                    "-map", "0:v", "-map", "1:a", "-map", "0:s?", "-c:v", "copy", "-c:s", "copy", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-ac", "2", "-t", f"{dur:.3f}", "-movflags", "+faststart", str(mp4)], check=True)
    final = mixer.measure(mp4)
    if final["true_peak_dbtp"] > -1.0:
        raise RuntimeError(f"{ep}: MP4 true peak still {final['true_peak_dbtp']} dBTP")
    st.setdefault("audio_fixes", []).append({"utc": now(), "remix": remix, "superseded": str(bak.relative_to(ROOT)), "mp4": final,
                                             "passes": stats.get("aac_passes")})
    for k in ("qa", "deliver"):
        st["stages"].pop(k, None)
    st["status"] = "FIXING"
    save_state(st)
    return final


def lines_sha(ep: str) -> str | None:
    sp = WORK / "episodes" / ep / "script.json"
    if not sp.exists():
        return None
    return hashlib.sha256(json.dumps([[l.get("id"), l["text"]] for l in json.loads(sp.read_text())["lines"]], ensure_ascii=False).encode()).hexdigest()[:16]


def plan_for(ep: str) -> dict:
    """The season's plan options, with the film's own ones on top (QL04: at 66 degrees full columns hid each other, camera 6.98)."""
    return {**(_S.get("plan") or {}), **(_S.get("plan_ep") or {}).get(ep, {})}


def plan_sig(ep: str) -> str:
    """The code that turns a voiced script into the render plan (layout, captions, timings), and the season's plan options."""
    sig = hashlib.sha256((ROOT / "cinematic_engine" / "broadcast.py").read_bytes()).hexdigest()[:16]
    return sig + (":" + json.dumps(plan_for(ep), sort_keys=True) if _S.get("plan") else "")


def short_site(site: str) -> str:
    """With the large right column "Trực tuyến (chess24)" shrinks the whole line: name the server alone (the narration says it was online)."""
    m = re.fullmatch(r"Trực tuyến \(([^()]+)\)", site)
    return m.group(1) if m and _S.get("plan") else site


def season_plan(v3: Path, ep: str) -> None:
    """Options that earlier seasons switched on film by film: layout.phone (ui.json), canCanh.vua, boardView.chien and boardView.elev (battle.json)."""
    opt = plan_for(ep)
    for name, key, field, value in (("ui.json", "layout", "phone", opt.get("phone")), ("battle.json", "canCanh", "vua", opt.get("vua")), ("battle.json", "boardView", "chien", opt.get("chien")), ("battle.json", "boardView", "elev", opt.get("elev"))):
        if value:
            plan = json.loads((v3 / name).read_text())
            plan[key][field] = value
            (v3 / name).write_text(json.dumps(plan, ensure_ascii=False))
    if opt.get("chan_dung"):
        from cinematic_engine.broadcast import add_portraits
        ui, battle = (json.loads((v3 / n).read_text()) for n in ("ui.json", "battle.json"))
        add_portraits(ui, battle)
        (v3 / "ui.json").write_text(json.dumps(ui, ensure_ascii=False)); (v3 / "battle.json").write_text(json.dumps(battle, ensure_ascii=False))


def reopen_edited_script(st: dict) -> bool:
    """A line edited after the voice was made must be read again: reopen the script stage and everything built on it."""
    rec = st["stages"].get("script", {})
    if not rec.get("done") or st["stages"].get("deliver", {}).get("done"):
        return False
    sha = lines_sha(st["ep"])
    if rec.get("lines_sha"):
        changed = sha is not None and sha != rec["lines_sha"]
    else:       # voiced before the hash was kept: the file's time tells
        t = dt.datetime.fromisoformat(rec["finished_utc"].replace("Z", "+00:00")).timestamp()
        changed = sha is not None and (WORK / "episodes" / st["ep"] / "script.json").stat().st_mtime > t + 2
    if _S.get("opening") and rec.get("plan_sig") != plan_sig(st["ep"]) and not st["stages"].get("render", {}).get("done"):
        changed = True      # Season 03: planned with an older layout and not rendered yet, so plan again (the voice is cached)
    if changed:
        for k in ("script", "render", "qa"):
            st["stages"].pop(k, None)
        save_state(st)
    return changed


STAGES = ("verify", "script", "render", "qa", "deliver")


def run_ep(ep: str, workers: int = 4, vision: bool = True, until: str = "deliver") -> dict:
    st = load_state(ep)
    last = STAGES.index(until)
    try:
        stage(st, "verify", "VERIFIED", lambda: verify(ep))
        if last < 1:
            return st
        reopen_edited_script(st)
        stage(st, "script", "VOICE_READY", lambda: script(ep))
        rec = st["stages"].get("script")
        if rec and not rec.get("lines_sha"):
            rec["lines_sha"], rec["plan_sig"] = lines_sha(ep), plan_sig(ep)
            save_state(st)
        if last < 2:
            return st
        if not st["stages"].get("render", {}).get("done"):
            st["status"] = "RENDERING"; save_state(st)
        stage(st, "render", "RENDERED", lambda: render(ep, workers))
        if last < 3:
            return st
        q = stage(st, "qa", "QA_PASS", lambda: qa(ep, vision))
        if q["verdict"] != "PASS":
            # visual fixes are batched across the season (one re-render round per fix set), so a failed episode
            # waits as REVIEW with the failing measurements instead of blocking the next episode
            st["status"] = "REVIEW"
            st["review_reason"] = f"QA {q['verdict']}: " + ", ".join(
                f"{k} {v}" for k, v in (q.get("scores") or {}).items() if k in (q.get("failed") or []))
            save_state(st)
            if _S.get("opening"):      # Season 03: the owner gets only what passed (every item 7/10 or more)
                return st
        else:
            st["status"] = "QA_PASS"   # also when the stage was done in an earlier run (WCL052, 054 and 080 stayed at RENDERING)
        if last < 4:
            return st
        stage(st, "deliver", st["status"], lambda: deliver(ep))
        # DELIVERY_READY needs a CVW1 mark; without the owner config the episode waits at its QA status
        st["copyright"] = "PENDING_MARK"
        save_state(st)
    except Exception as ex:
        st.setdefault("errors", []).append({"utc": now(), "error": f"{type(ex).__name__}: {ex}",
                                            "trace": traceback.format_exc()[-2000:]})
        st["status"] = "HOLD" if "illegal" in str(ex) or "PGN" in str(ex) else st["status"]
        save_state(st)
        raise
    return st


def status() -> None:
    for e in episodes():
        st = load_state(e["ep"])
        sc = st["stages"].get("script", {}).get("result") or {}
        q = st["stages"].get("qa", {}).get("result") or {}
        print(f"{e['ep']} {e['game']:<14} {st['status']:<12} dur={sc.get('duration_s')} qa={q.get('verdict')} {q.get('mean')}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--scripts-ahead", action="store_true", help="write the commentary of every episode whose analysis is ready")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--vision", type=int, default=1)
    ap.add_argument("--until", default="deliver", choices=STAGES, help="stop after this stage (verify, script, render, qa, deliver)")
    ap.add_argument("--eps", help="comma list of episodes for --all (parallel sessions split the season)")
    ap.add_argument("--export", help="copy the small deliverables (everything but MP4) of EP to evidence/season01/delivered/")
    ap.add_argument("--fix-audio", help="re-master EP's audio for the AAC true peak and re-mux (then run --ep EP)")
    ap.add_argument("--remix-audio", help="rebuild EP's mix with the current sound design, re-master and re-mux (then --ep EP)")
    a = ap.parse_args()
    if a.fix_audio or a.remix_audio:
        print(json.dumps(fix_audio(a.fix_audio or a.remix_audio, remix=bool(a.remix_audio))))
        return
    if a.status:
        status()
        return
    if a.scripts_ahead:
        for e in episodes():
            if (WORK / "episodes" / e["ep"] / "script.json").exists():
                continue
            try:
                verify(e["ep"])
            except Exception as ex:
                print(f"{e['ep']}: not ready ({ex})", flush=True)
                continue
            print(e["ep"], json.dumps(script_ahead(e["ep"]), ensure_ascii=False), flush=True)
        return
    if a.export:
        src, dst = DELIV / a.export, EVID / "delivered" / a.export
        dst.mkdir(parents=True, exist_ok=True)
        for f in src.iterdir():
            if f.suffix != ".mp4" and f.stat().st_size < 2_000_000:
                shutil.copy2(f, dst / f.name)
        print(dst)
        return
    eps = [e["ep"] for e in episodes()] if a.all else [a.ep]
    if a.eps:
        want = set(a.eps.split(","))
        eps = [x for x in eps if x in want]
    for ep in eps:
        st = load_state(ep)
        if st["stages"].get("deliver", {}).get("done"):
            continue
        print(f"=== {ep} ===", flush=True)
        try:
            run_ep(ep, a.workers, bool(a.vision), a.until)
        except Exception as ex:
            print(f"{ep} stopped: {ex}", flush=True)
            if not a.all:
                raise


if __name__ == "__main__":
    main()
