"""COVUA_SHORTS_60_MATRIX.xlsx: sinh từ hub_shorts/shorts.json và hub_shorts/keywords.json, không sửa tay.

    python -m hub_shorts.matrix           # kiểm rồi ghi bảng
    python -m hub_shorts.matrix --check   # chỉ kiểm

Các ô công thức hiện số sau khi mở và lưu bằng Excel, LibreOffice hoặc Google Sheets.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import chess
import chess.pgn
from openpyxl import Workbook
from openpyxl.styles import Font

from hub_quang_liem.matrix import sheet

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "hub_shorts"
OUT = ROOT / "COVUA_SHORTS_60_MATRIX.xlsx"
YT = "https://support.google.com/youtube/answer/15424877"
SCRIPT = [
    ("45 giây", "Bẫy ngắn, luật. Ví dụ SH02", "0-3 giây", "Câu móc và chữ khung đầu, thấy trọn bàn cờ."),
    ("45 giây", "", "3-15 giây", "Đi nhanh các nước đầu, đếm to từng nước."),
    ("45 giây", "", "15-22 giây", "Dừng hình trước nước ở cột Câu đố: Bạn đi gì?"),
    ("45 giây", "", "22-35 giây", "Ra đòn kết, quân ăn nhau."),
    ("45 giây", "", "35-42 giây", "Cách tránh: lấy từ cột Điểm cần nói."),
    ("45 giây", "", "42-45 giây", "Mời xem phim dài. Cảnh cuối nối lại cảnh đầu để vòng lặp."),
    ("90 giây", "Ván thật có một đòn. Ví dụ SH22", "0-3 giây", "Câu móc."),
    ("90 giây", "", "3-15 giây", "Hai người chơi, giải, năm. Một câu là đủ."),
    ("90 giây", "", "15-35 giây", "Ba bốn nước dẫn tới thế then chốt."),
    ("90 giây", "", "35-45 giây", "Câu đố. Với SH22: Đen có chiếu hết trong 5 nước, bạn thấy không?"),
    ("90 giây", "", "45-70 giây", "Lời giải, đếm ngược từng nước."),
    ("90 giây", "", "70-82 giây", "Nước đi thật và hậu quả."),
    ("90 giây", "", "82-90 giây", "Kết quả ván, mời xem trọn ván."),
    ("150 giây", "Chuỗi thí quân. Ví dụ SH53", "0-3 giây", "Câu móc."),
    ("150 giây", "", "3-20 giây", "Bối cảnh ngắn gọn."),
    ("150 giây", "", "20-40 giây", "Đường tới thế then chốt, đi nhanh."),
    ("150 giây", "", "40-50 giây", "Câu đố thứ nhất: có dám bỏ quân này không?"),
    ("150 giây", "", "50-80 giây", "Đòn thí, hoạt cảnh lớn nhất."),
    ("150 giây", "", "80-90 giây", "Câu đố thứ hai để đổi nhịp."),
    ("150 giây", "", "90-125 giây", "Chuỗi nước tiếp theo, đếm từng quân bị ăn."),
    ("150 giây", "", "125-140 giây", "So thế cờ trước và sau."),
    ("150 giây", "", "140-150 giây", "Kết quả, mời xem trọn ván."),
]


def load() -> tuple[dict, dict]:
    return tuple(json.loads((HERE / f).read_text(encoding="utf-8")) for f in ("shorts.json", "keywords.json"))


def record(r) -> chess.pgn.Game:
    if r["record"].startswith("hub_quang_liem"):
        ids = {x["code"]: x["id"] for x in json.loads((ROOT / "hub_quang_liem/games.json").read_text(encoding="utf-8"))["episodes"]}
        with (ROOT / r["record"]).open(encoding="utf-8") as f:
            while (g := chess.pgn.read_game(f)) is not None:
                if g.headers["GameId"] == ids[r["game"]]: return g
        raise ValueError(f"{r['code']}: không thấy ván {r['game']}")
    with (ROOT / r["record"]).open(encoding="utf-8") as f: return chess.pgn.read_game(f)


def check(d: dict, kw: dict) -> list[str]:
    """Danh sách lỗi; rỗng là đạt."""
    rows, err = d["shorts"] + d["reserve"], []
    names = {k["keyword"] for k in kw["keywords"]}
    eps = {e["ep"] for s in ("season01", "season02", "season03") for e in json.loads((ROOT / s / "selection.json").read_text(encoding="utf-8"))["episodes"]}
    eps |= {e["code"] for e in json.loads((ROOT / "hub_quang_liem/games.json").read_text(encoding="utf-8"))["episodes"]}
    if len(d["shorts"]) != 60: err.append("phải đủ 60 Short")
    for key in ("code", "title_vi", "hook_vi", "frame_vi"):
        if len({r[key] for r in rows}) != len(rows): err.append(f"trùng {key}")
    clips = [(c["fen"], c["line"]) for r in rows for c in r["clips"]]
    if len(set(clips)) != len(clips): err.append("trùng đoạn cờ")
    for a, b in zip(d["shorts"], d["shorts"][1:]):
        if a["group"] == b["group"]: err.append(f"{a['code']} và {b['code']} cùng nhóm đứng liền nhau")
    for r in rows:
        c = r["code"]
        if not 40 <= r["seconds"] <= 170: err.append(f"{c}: ngoài 40-170 giây")
        if len(r["title_vi"]) > 70: err.append(f"{c}: tiêu đề quá 70 ký tự")
        if len(r["frame_vi"]) > 25: err.append(f"{c}: chữ khung đầu quá 25 ký tự")
        if r["keyword"] not in names or r["keyword"] not in r["title_vi"].lower().replace("-", " "): err.append(f"{c}: tiêu đề thiếu từ khóa chính")
        if r["long_video"] not in eps: err.append(f"{c}: không có phim dài {r['long_video']}")
        plies = sum(x["plies"] for x in r["clips"])
        if plies and r["seconds"] / plies < 2.5: err.append(f"{c}: đi quá nhanh, dưới 2,5 giây một nước")
        for x in r["clips"]:
            b = chess.Board(x["fen"])
            try:
                for san in x["moves"]:
                    m = b.parse_san(san)
                    if b.san(m) != san: raise ValueError(f"{san} phải ghi là {b.san(m)}")
                    b.push(m)
            except ValueError as e: err.append(f"{c}: nước sai, {e}")
        if "record" in r:
            b = record(r); board, seen = b.board(), {}
            line = []
            for m in b.mainline_moves(): seen[board.fen()] = len(line); line.append(board.san(m)); board.push(m)
            for x in r["clips"]:
                i = seen.get(x["fen"])
                if i is None or line[i:i + x["plies"]] != x["moves"]: err.append(f"{c}: không khớp biên bản {r['record']}")
    return err


def lines(r, key) -> str:
    return "\n".join(": ".join(t for t in (x.get("label"), x[key]) if t) for x in r["clips"])


def build() -> Path:
    d, kw = load()
    if err := check(d, kw): raise SystemExit("\n".join(err))
    wb = Workbook()
    n = len(kw["keywords"]) + 1
    look = lambda col, i: f"INDEX('Từ khóa'!${col}$2:${col}${n},MATCH(S{i},'Từ khóa'!$B$2:$B${n},0))"
    head = [("Mã", 7), ("Tiêu đề", 44), ("Dài", 8), ("Câu móc 3 giây đầu", 30), ("Chữ khung đầu", 24), ("Nội dung", 48), ("Nước cờ chiếu trên bàn", 46),
            ("Câu đố giữa phim", 14), ("Điểm cần nói", 38), ("Nhóm", 20), ("Loại", 17), ("Ván", 34), ("Phim dài gắn kèm", 11), ("Vì sao gắn", 32), ("Phim dài đã có", 10),
            ("Ngày đăng", 12), ("Giờ", 8), ("Trạng thái", 11), ("Từ khóa chính", 26), ("Lượt tìm mỗi tháng", 11), ("Phạm vi", 11), ("Cạnh tranh", 9), ("Từ khóa phụ", 36),
            ("Ký tự tiêu đề", 8), ("Giây mỗi nước", 8), ("Thế cờ bắt đầu (FEN)", 40), ("Cần kiểm trước khi viết lời", 36), ("Nguồn", 44), ("Biên bản trong repo", 40)]

    def row(r, i, posted):
        plies = sum(x["plies"] for x in r["clips"])
        return [r["code"], r["title_vi"], r["seconds"] / 86400, r["hook_vi"], r["frame_vi"], r["body_vi"], lines(r, "line"), r["puzzle"] or None, r["lesson_vi"] or None,
                r["group"], r["kind"], r.get("players"), r["long_video"], r["long_why"], "Có" if r["long_ready"] else "Chưa",
                f"='Quy tắc'!$B$2+{(i - 2) // 2}" if posted else None, d["slots"][i % 2] if posted else None, r["status"], r["keyword"],
                f"=IF({look('C', i)}=\"\",{look('D', i)},{look('C', i)})", f"=IF({look('C', i)}=\"\",\"Toàn cầu\",\"Việt Nam\")", f"=IF({look('E', i)}=\"\",\"\",{look('E', i)})", r["keywords2"],
                f"=LEN(B{i})", f"=ROUND(C{i}*86400/{plies},1)" if plies else None, lines(r, "fen"), r["check_vi"] or None, r["source"] or None, r.get("record")]

    for name, rows, posted in (("60 Short", d["shorts"], True), ("Dự bị", d["reserve"], False)):
        ws = wb.active if posted else wb.create_sheet()
        ws.title = name
        sheet(ws, head, [row(r, i, posted) for i, r in enumerate(rows, 2)])
        for i in range(2, ws.max_row + 1):
            ws[f"C{i}"].number_format = "[m]:ss"; ws[f"P{i}"].number_format = "dd/mm/yyyy"; ws[f"T{i}"].number_format = "#,##0"

    sheet(wb.create_sheet("Khung kịch bản"), [("Độ dài", 12), ("Dùng cho", 34), ("Mốc", 16), ("Làm gì", 80)], [list(x) for x in SCRIPT], freeze="A2")
    ws = sheet(wb.create_sheet("Từ khóa"), [("Nhóm", 24), ("Từ khóa", 38), ("Việt Nam", 11), ("Toàn cầu", 12), ("Cạnh tranh (0-100)", 11), ("Điểm vidIQ", 9), ("Xu hướng (%)", 10), ("Cờ", 18), ("Ghi chú", 50), ("Số Short dùng làm từ khóa chính", 14)],
               [[k["group"], k["keyword"], k["vn"], k["world"], k["comp"], k["score"], k["trend"], k["flag"] or None, k["note"] or None, f"=COUNTIF('60 Short'!$S$2:$S$61,B{i})"] for i, k in enumerate(kw["keywords"], 2)], freeze="C2")
    for r in ws.iter_rows(min_row=2, min_col=3, max_col=4):
        for c in r: c.number_format = "#,##0"
    ws = sheet(wb.create_sheet("Video mẫu"), [("Nhóm", 26), ("Tiêu đề của kênh khác, chỉ để tham khảo", 60), ("Kênh", 24), ("Dài", 9), ("Lượt xem lúc đo", 13), ("Ngày đăng", 12), ("Link", 44)],
               [[*v[:4], int(v[4]), v[5], f"https://www.youtube.com/watch?v={v[6]}" if v[6] else None] for v in kw["samples"]])
    for c in ws["E"][1:]: c.number_format = "#,##0"

    groups = list(dict.fromkeys(r["group"] for r in d["shorts"]))
    ws = sheet(wb.create_sheet("Quy tắc"), [("Mục", 36), ("Giá trị", 14), ("Giải thích", 96)], [
        ["Ngày bắt đầu đăng", dt.date.fromisoformat(d["start_date"]), "Ngày tạm. Đổi ô này thì cột Ngày đăng tự tính lại."],
        ["Tổng số Short", "=COUNTA('60 Short'!A2:A61)", "2 Short mỗi ngày, lúc 18:00 và 18:45, đủ 30 ngày. Hai Short liền nhau không cùng nhóm."],
        ["Dài 0:40 tới 1:00", "=COUNTIF('60 Short'!C2:C61,\"<=\"&60.5/86400)", "Bẫy ngắn và luật."],
        ["Dài hơn 1:00 tới 1:40", "=COUNTIF('60 Short'!C2:C61,\"<=\"&100.5/86400)-B4", "Ván thật có một đòn then chốt."],
        ["Dài hơn 1:40", "=COUNTIF('60 Short'!C2:C61,\">\"&100.5/86400)", "Ván có chuỗi thí quân, hướng dẫn khai cuộc."],
        *[[f"Nhóm: {g}", f"=COUNTIF('60 Short'!J2:J61,\"{g}\")", None] for g in groups],
        ["Chưa làm", "=COUNTIF('60 Short'!R2:R61,\"Chưa làm\")", "Đếm theo cột Trạng thái."],
        ["Độ dài tối đa của Short", "3 phút", "Khung dọc hoặc vuông. Nguồn: " + YT],
        ["Nhạc cho Short trên 1 phút", None, "Bị nhận bản quyền thì Short bị chặn toàn cầu. Chỉ dùng nhạc tự sinh của repo hoặc YouTube Audio Library. Nguồn: " + YT],
        ["Gắn phim dài", None, "Dùng mục Related Video trong YouTube Studio. Kênh phải mở tính năng nâng cao, phim được gắn phải công khai hoặc không công khai (unlisted). Nguồn: https://support.google.com/youtube/answer/14075157"],
        ["Phim dài ghi Chưa", None, f"Tính tới {dt.date.fromisoformat(d['long_ready_as_of']):%d/%m/%Y}. Trong lúc chờ thì gắn tạm WCL055 (Quang Liêm hạ Carlsen), có phim rồi đổi lại."],
        ["Rủi ro khi làm dài", None, "Short cờ tiếng Việt đạt triệu lượt trong mẫu phần lớn dưới 45 giây. Short dài phải có câu đố và đổi nhịp, không kể lể."],
        ["Bẫy và thế minh họa", None, "Lời đọc hoặc chữ trên hình phải nói rõ đây là bẫy lý thuyết hoặc thế minh họa, không phải ván thật."],
        ["Nước cờ", None, "Đi thử từng nước bằng python-chess. Ván thật khớp biên bản trong repo. Cột Điểm cần nói lấy từ Stockfish 16, 2 triệu nút; dựng phim phải chấm lại."],
        ["Lượt tìm", None, "vidIQ, đo ngày 27/12/2026. Có số riêng Việt Nam thì lấy số đó, không có thì lấy toàn cầu."],
        ["Sửa bảng", None, "Sửa hub_shorts/shorts.json rồi chạy python -m hub_shorts.matrix. Sửa tay trong Excel sẽ mất khi sinh lại."]])
    ws["B2"].number_format = "dd/mm/yyyy"; ws["B2"].font = Font(name="Arial", size=10, color="0000FF")
    wb.save(OUT)
    return OUT


if __name__ == "__main__":
    print("\n".join(check(*load())) or "ĐẠT" if "--check" in sys.argv else build())
