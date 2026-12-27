"""WORLD_CHESS_LEGENDS_QUANG_LIEM_CARLSEN_MATRIX.xlsx: sinh từ hub_quang_liem/games.json, không sửa tay.

    python -m hub_quang_liem.matrix           # kiểm rồi ghi bảng
    python -m hub_quang_liem.matrix --check   # chỉ kiểm

Các ô công thức (phút, số ký tự, tuần, tổng) hiện số sau khi mở và lưu bằng Excel, LibreOffice hoặc Google Sheets.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import chess.pgn
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "hub_quang_liem"
OUT = ROOT / "WORLD_CHESS_LEGENDS_QUANG_LIEM_CARLSEN_MATRIX.xlsx"
BASE, PER_PLY = 11.07, 0.139        # đo từ 50 tập đã làm, cùng công thức với season03
LEVEL = {"hai_kho": "Khớp từng nước ở 2 kho PGN", "ban_goc_va_kho": "Khớp bản gốc Chess.com và 2 kho PGN",
         "ban_goc": "Bản gốc Chess.com, chờ kho thứ hai"}
OLD = [("WCL055", "Oslo 2022 ván 1: Quang Liêm thắng Carlsen, 39 nước", "Quang Liêm thắng Carlsen"),
       ("WCL061", "Dortmund 2010: Quang Liêm thắng Ponomariov", "Lê Quang Liêm hạ siêu đại kiện tướng"),
       ("WCL074", "Dortmund 2010: Quang Liêm thắng Leko", "Lê Quang Liêm hạ siêu đại kiện tướng")]
LISTS = ["Quang Liêm thắng Carlsen", "Hòa nghẹt thở với Vua cờ", "Carlsen phục thù"]
# lượt tìm mỗi tháng theo vidIQ, 27/12/2026; VN = riêng Việt Nam, còn lại là toàn cầu
KEYWORDS = [("magnus carlsen", 131875, "VN", 66), ("quang liêm", 71953, "Toàn cầu", 47), ("lê quang liêm", 71359, "VN", 68),
            ("khai cuộc italia", 21820, "Toàn cầu", 34), ("khai cuộc gambit hậu", 18811, "Toàn cầu", 26),
            ("khai cuộc sicilian", 17769, "Toàn cầu", 31), ("cờ vua quang liêm", 11341, "Toàn cầu", 42),
            ("vua cờ magnus carlsen", 10487, "Toàn cầu", 46), ("khai cuộc ruy lopez giới thiệu", 5517, "Toàn cầu", 8),
            ("quang liêm thắng carlsen", 4730, "Toàn cầu", 29), ("lê quang liêm vs carlsen", "<750", "Toàn cầu", None)]
THIN = Border(bottom=Side(style="thin", color="D9D9D9"))
FILL = {"Thắng": "D5F0DC", "Hòa": "FFF1C9", "Thua": "F9DAD6"}


def load() -> dict:
    return json.loads((HERE / "games.json").read_text(encoding="utf-8"))


def check(d: dict) -> list[str]:
    """Danh sách lỗi; rỗng là đạt."""
    err, rows, pgn = [], d["episodes"] + d["reserve"], {}
    with (HERE / "games.pgn").open(encoding="utf-8") as f:
        while (g := chess.pgn.read_game(f)) is not None:
            if g.errors: err.append(f"{g.headers['GameId']}: {g.errors}")
            pgn[g.headers["GameId"]] = (g.headers, [m.uci() for m in g.mainline_moves()])
    done = {g["moves_sha256"] for g in json.loads((ROOT / "chess_database/season03/games.json").read_text(encoding="utf-8"))["games"]}
    for key in ("id", "code", "title_vi", "moves_sha256"):
        if len({r[key] for r in rows}) != len(rows): err.append(f"trùng {key}")
    if len(d["episodes"]) != 30: err.append("hub phải đủ 30 ván")
    for r in rows:
        h, uci = pgn.get(r["id"], ({}, []))
        if hashlib.sha256(" ".join(uci).encode()).hexdigest() != r["moves_sha256"] or len(uci) != r["plies"]: err.append(f"{r['code']}: PGN không khớp")
        if h and (h["Result"], h["White"], h["Black"]) != (r["result"], r["white"], r["black"]): err.append(f"{r['code']}: sai kết quả hoặc màu quân")
        if r["moves_sha256"] in done: err.append(f"{r['code']}: trùng ván Mùa 3")
        if not 15 <= BASE + PER_PLY * r["plies"] <= 40: err.append(f"{r['code']}: ngoài 15-40 phút")
        if len(r["title_vi"]) > 70: err.append(f"{r['code']}: tiêu đề quá 70 ký tự")
        if r.get("keyword", "") not in r["title_vi"].lower(): err.append(f"{r['code']}: tiêu đề thiếu từ khóa chính")
    return err


def sheet(ws, head, rows, freeze="B2"):
    ws.append([h for h, _ in head])
    for r in rows: ws.append(r)
    for i, (_, w) in enumerate(head, 1): ws.column_dimensions[get_column_letter(i)].width = w
    for c in ws[1]:
        c.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3D36")
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[1].height = 32
    for row in ws.iter_rows(min_row=2):
        for c in row:
            link = isinstance(c.value, str) and c.value.startswith("https://")
            c.font = Font(name="Arial", size=10, color="0563C1", underline="single") if link else Font(name="Arial", size=10)
            number = isinstance(c.value, (int, float)) or str(c.value).startswith("=")
            c.alignment = Alignment(wrap_text=True, vertical="top", horizontal="center" if number else None)
            c.border = THIN
            if link: c.hyperlink = c.value
    ws.auto_filter.ref = ws.dimensions
    ws.freeze_panes = freeze
    ws.page_setup.orientation = "landscape"; ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return ws


def keys(r) -> str:
    return "Chưa chấm" if r["key_moves"] is None else "\n".join(r["key_moves"]) or "Không có lỗi lớn"


def result_colors(ws, col, n):
    for word, color in FILL.items():
        ws.conditional_formatting.add(f"{col}2:{col}{n}", CellIsRule(operator="equal", formula=[f'"{word}"'], fill=PatternFill("solid", bgColor=color)))


def build() -> Path:
    d = load()
    if err := check(d): raise SystemExit("\n".join(err))
    wb = Workbook()
    minutes = lambda c: f"=ROUND('Quy tắc'!$B$2+'Quy tắc'!$B$3*{c},0)"
    src = lambda r: (r["sources"] + [None] * 3)[:3]

    head = [("Mã", 8), ("Tiêu đề chính", 46), ("Quang Liêm", 11), ("Phút dự kiến", 9), ("Chữ thumbnail", 25), ("Góc kể", 50),
            ("Cần kiểm trước khi viết lời", 38), ("Trạng thái", 12), ("Đăng tuần", 8), ("Ngày", 12), ("Giải, vòng", 34), ("Nơi", 22),
            ("Thể thức", 14), ("Trắng", 17), ("Đen", 17), ("Kết quả", 9), ("Số nước", 8), ("Nước cả hai bên", 9), ("Khai cuộc", 24), ("ECO", 7),
            ("Nước then chốt (cơ hội của Quang Liêm)", 30), ("Tiêu đề phụ", 44), ("Ký tự tiêu đề", 8), ("Từ khóa chính", 25), ("Từ khóa phụ", 36),
            ("Playlist", 26), ("Đối chiếu biên bản", 26), ("Nguồn 1", 38), ("Nguồn 2", 38), ("Nguồn 3", 38), ("Nguồn câu chuyện", 40), ("Mã ván", 19)]
    ws = wb.active; ws.title = "30 ván"
    sheet(ws, head, [[r["code"], r["title_vi"], r["quang_liem"], minutes(f"R{i}"), r["thumb_vi"], r["angle_vi"], r["check_vi"] or None, r["status"],
                      f"=ROUNDUP({i - 1}/'Quy tắc'!$B$4,0)", r["date"], r["event_vi"], r["site"], r["format_vi"], r["white"], r["black"], r["result"],
                      r["moves"], r["plies"], r["opening_vi"], r["eco"], keys(r), r["subtitle_vi"], f"=LEN(B{i})", r["keyword"], r["keywords2"],
                      r["playlist"], LEVEL[r["source_level"]], *src(r), r["story_source"] or None, r["id"]] for i, r in enumerate(d["episodes"], 2)])
    result_colors(ws, "C", 31)

    head = [("Mã", 8), ("Tiêu đề gợi ý", 46), ("Quang Liêm", 11), ("Phút dự kiến", 9), ("Ghi chú", 46), ("Ngày", 12), ("Giải, vòng", 34), ("Nơi", 22),
            ("Thể thức", 14), ("Trắng", 18), ("Đen", 18), ("Kết quả", 9), ("Số nước", 8), ("Nước cả hai bên", 9), ("Khai cuộc", 22), ("ECO", 7),
            ("Nước then chốt (cơ hội của Quang Liêm)", 30), ("Đối chiếu biên bản", 26), ("Nguồn 1", 38), ("Nguồn 2", 38), ("Nguồn 3", 38), ("Mã ván", 19)]
    ws = sheet(wb.create_sheet("Dự bị"), head,
               [[r["code"], r["title_vi"], r["quang_liem"], minutes(f"N{i}"), r["angle_vi"], r["date"], r["event_vi"], r["site"], r["format_vi"], r["white"],
                 r["black"], r["result"], r["moves"], r["plies"], r["opening_vi"], r["eco"], keys(r), LEVEL[r["source_level"]], *src(r), r["id"]]
                for i, r in enumerate(d["reserve"], 2)])
    result_colors(ws, "C", len(d["reserve"]) + 1)

    lists = [["Lê Quang Liêm vs Magnus Carlsen – Toàn bộ các ván đấu (Bàn cờ 3D)", "Trụ", "WCL055 rồi QL01 đến QL30", "=COUNTA('30 ván'!A2:A31)+1"]]
    for p in LISTS:
        old = [c for c, _, q in OLD if q == p]
        lists.append([p, "Nhánh", ", ".join(old + [r["code"] for r in d["episodes"] if r["playlist"] == p]), f"=COUNTIF('30 ván'!Z2:Z31,A{len(lists) + 2})+{len(old)}"])
    sup = [r["code"] for r in d["reserve"] if "Magnus Carlsen" not in (r["white"], r["black"])]
    lists.append(["Lê Quang Liêm hạ siêu đại kiện tướng", "Mở rộng", ", ".join(["WCL061", "WCL074"] + sup), 2 + len(sup)])
    sheet(wb.create_sheet("Playlist"), [("Playlist", 48), ("Loại", 11), ("Video, theo thứ tự", 70), ("Số video", 9)], lists)

    sheet(wb.create_sheet("Gắn link"), [("Chỗ gắn", 24), ("Nội dung", 100)], [
        ["Màn hình kết thúc", "Video kế tiếp trong playlist trụ và tập WCL055."],
        ["Thẻ giữa video", "QL02, QL11, QL12 gắn WCL055 (cùng trận Oslo 2022). QL05, QL06, QL07, QL17, QL18 gắn lẫn nhau (cùng ngày 18/11/2022). QL15 gắn QL16."],
        ["Bình luận ghim", "Link playlist trụ, kèm câu hỏi: Ván nào của Quang Liêm trước Carlsen bạn muốn xem tiếp?"],
        ["Mô tả video", "Hai dòng đầu nhắc lại tiêu đề chính. Sau đó là mốc thời gian theo nước then chốt, link playlist trụ, link WCL055, WCL061, WCL074."],
        ["Mô tả playlist trụ", "Tất cả các ván đấu thật giữa kỳ thủ số 1 Việt Nam Lê Quang Liêm và Vua cờ Magnus Carlsen, từ cờ chớp thế giới 2012 đến Titled Tuesday 2026. Giữ nguyên biên bản, phân tích bằng Stockfish."]])

    sheet(wb.create_sheet("Từ khóa"), [("Từ khóa", 32), ("Lượt tìm mỗi tháng", 14), ("Phạm vi", 12), ("Cạnh tranh (0-100)", 13), ("Số video dùng làm từ khóa chính", 18)],
          [[k, v, a, c, f"=COUNTIF('30 ván'!X2:X31,A{i})"] for i, (k, v, a, c) in enumerate(KEYWORDS, 2)])
    for c in wb["Từ khóa"]["B"][1:]: c.number_format = "#,##0"; c.alignment = Alignment(horizontal="right", vertical="top")

    ws = sheet(wb.create_sheet("Quy tắc"), [("Mục", 34), ("Giá trị", 14), ("Giải thích", 96)], [
        ["Phút cố định mỗi video", BASE, "Đo từ 50 tập đã làm, cùng công thức với bảng Mùa 3. Là ước tính, chưa phải số đo."],
        ["Phút cho mỗi nước của một bên", PER_PLY, "Nhân với cột Nước cả hai bên."],
        ["Số video đăng mỗi tuần", 2, "Đổi số này thì cột Đăng tuần tự tính lại."],
        ["Tổng phút 30 ván", "=SUM('30 ván'!D2:D31)", "Cộng cột Phút dự kiến."],
        ["Quang Liêm thắng", "=COUNTIF('30 ván'!C2:C31,\"Thắng\")", "Trong 30 ván của hub, chưa tính WCL055."],
        ["Hòa", "=COUNTIF('30 ván'!C2:C31,\"Hòa\")", None],
        ["Quang Liêm thua", "=COUNTIF('30 ván'!C2:C31,\"Thua\")", None],
        ["Chưa làm", "=COUNTIF('30 ván'!H2:H31,\"Chưa làm\")", "Đếm theo cột Trạng thái."],
        ["Tổng số ván đã tìm được", 47, "30 ván hub, 15 ván dự bị gặp Carlsen, WCL055, và ván 21/11/2023 chỉ đi 2 nước nên bỏ."],
        ["Một ván, một video", None, "Không ghép ván, không chia phần. Mỗi video 15-40 phút."],
        ["Khớp ở 2 kho PGN", None, "PGN Mentor và The Week in Chess giống nhau từng nước. Hai kho có thể chép lẫn nhau, nên chưa chắc là hai nguồn độc lập."],
        ["Nước then chốt", None, "Stockfish 16 chấm nhanh, 150.000 nút mỗi nước. Phần trăm là cơ hội thắng của Quang Liêm trước và sau nước đó. Phải chấm lại khi dựng phim."],
        ["Góc kể", None, "Lấy từ biên bản và máy chấm. Chi tiết ngoài bàn cờ (đập bàn, giơ ngón cái, hết giờ) phải dẫn được nguồn mới đưa vào lời bình."],
        ["Tiêu đề", None, "Tối đa 70 ký tự, có từ khóa chính, kèm tên giải hoặc khai cuộc để 30 video không giành nhau một từ khóa."],
        ["Sửa bảng", None, "Sửa hub_quang_liem/games.json rồi chạy python -m hub_quang_liem.matrix. Sửa tay trong Excel sẽ mất khi sinh lại."]])
    for r in (2, 3, 4): ws[f"B{r}"].font = Font(name="Arial", size=10, color="0000FF")
    wb.save(OUT)
    return OUT


if __name__ == "__main__":
    print("\n".join(check(load())) or "ĐẠT" if "--check" in sys.argv else build())
