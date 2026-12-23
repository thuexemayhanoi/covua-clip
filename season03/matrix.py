"""WORLD_CHESS_LEGENDS_S03_MASTER_MATRIX.xlsx: sinh từ games.json và selection.json, không sửa tay.

    python -m season03.matrix
"""
from __future__ import annotations

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from season03 import check as C

OUT = C.ROOT / "WORLD_CHESS_LEGENDS_S03_MASTER_MATRIX.xlsx"
LEVEL = {"khop_nhieu_kho": "Khớp ở nhiều kho PGN", "mot_kho": "Một kho PGN, cần đối chiếu thêm"}
HEAD = [("Tập", 9), ("Tiêu đề gợi ý", 44), ("Trắng", 23), ("Đen", 23), ("Sự kiện", 34), ("Nơi", 22), ("Năm", 7),
        ("Ngày", 12), ("Thể thức", 17), ("Kết quả", 9), ("Số nước", 8), ("Phút dự kiến", 9), ("ECO", 7),
        ("Nước then chốt", 26), ("Góc kể", 42), ("Trùng ván cũ?", 26), ("Đối chiếu biên bản", 24), ("Ghi chú", 46),
        ("Trạng thái", 13), ("Mã ván", 22), ("Nguồn 1", 40), ("Nguồn 2", 40)]
THIN = Border(bottom=Side(style="thin", color="D9D9D9"))


def _sheet(ws, head, rows, wrap=True):
    ws.append([h for h, _ in head])
    for r in rows:
        ws.append(r)
    for i, (_, w) in enumerate(head, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for c in ws[1]:
        c.font = Font(name="Arial", size=10, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3D36")
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[1].height = 32
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.font = Font(name="Arial", size=10)
            c.alignment = Alignment(wrap_text=wrap, vertical="top")
            c.border = THIN
            if isinstance(c.value, str) and c.value.startswith("https://"):
                c.hyperlink = c.value
                c.font = Font(name="Arial", size=10, color="0563C1", underline="single")
    ws.auto_filter.ref = ws.dimensions
    ws.freeze_panes = "C2"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def _row(ep, status, g):
    dup = f"Khác ván, cùng trận với {g['same_match_as']}" if g.get("same_match_as") else "Không trùng"
    s = g["sources"]
    return [ep, g["title_vi"], g["white"], g["black"], g["event_vi"], g["site"], g["year"], g["date"], g["format_vi"],
            g["result"], g["moves"], g["target_minutes"], g["eco"], "; ".join(g["key_moves"]), g["angle_vi"], dup,
            LEVEL[g["source_level"]], g["record_note"], status, g["id"], s[0], s[1] if len(s) > 1 else None]


def build():
    games = {g["id"]: g for g in C._j(C.GAMES)["games"]}
    sel = C._j(C.SELECTION)
    vi = {"PLANNED": "Chưa làm"}
    wb = Workbook()
    ws = wb.active
    ws.title = "50 video mới"
    rows = []
    for e in sel["episodes"]:
        r = _row(e["ep"], vi.get(e["status"], e["status"]), games[e["game"]])
        if e.get("needs_owner_decision"):
            r[18] = "Chờ chốt"
            sub = games[e["suggested_replacement"]]
            r[17] = "; ".join(x for x in (r[17], f"Nếu muốn khác hẳn trận cũ, thay bằng {sub['white']} - {sub['black']} {sub['year']}") if x)
        rows.append(r)
    _sheet(ws, HEAD, rows)
    for row in ws.iter_rows(min_row=2):
        if row[18].value == "Chờ chốt":
            for c in row[:20]:
                c.fill = PatternFill("solid", fgColor="FFF2CC")
    _sheet(wb.create_sheet("8 ván dự phòng"), HEAD,
           [_row(f"DP{i}", "Dự phòng", games[g]) for i, g in enumerate(sel["reserve"], 1)])
    _sheet(wb.create_sheet("Video cũ đã loại"),
           [("Tập cũ", 10), ("Trắng", 28), ("Đen", 28), ("Sự kiện", 34), ("Kết quả", 9), ("Số nước", 9), ("Mã ván", 22)],
           [[o["ep"], o["white"], o["black"], o["event"], o["result"], (len(o["uci"]) + 1) // 2, o["game"]]
            for o in C.old_episodes()])
    ws = wb.create_sheet("Quy tắc")
    _sheet(ws, [("Mục", 24), ("Nội dung", 100)], [
        ["Một ván, một video", "Không ghép ván, không chia phần. Mỗi video 10-40 phút."],
        ["Phút dự kiến", "Tính từ 50 tập đã làm: 11,07 + 0,139 x số nước đi của cả hai bên. Đây là ước tính, chưa phải số đo."],
        ["Chống trùng", "python -m season03.check so từng nước đi với WCL001-WCL050 và ván Opera."],
        ["Chờ chốt", "4 tập là ván khác nhưng cùng trận tranh ngôi với tập cũ. Mùa 2 từng thay những ván như vậy."],
        ["Khớp ở nhiều kho PGN", "Nước đi giống hệt ở từ hai kho trở lên. Các kho có thể chép lẫn nhau, nên chưa chắc là hai nguồn độc lập."],
        ["Góc kể và tiêu đề", "Chưa có trích dẫn nguồn. Kiểm dữ kiện trước khi đưa vào lời bình."]])
    wb.save(OUT)
    return OUT


if __name__ == "__main__":
    print(build())
