"""Sinh PHO_SAU_TU_100_MATRIX.xlsx từ tap.txt (100 tập), that.txt (luật cờ thật), tai.py (tài sản), muon.json (kho Bi, Bông).

    python pho-sau-tu/matrix/lam_excel.py [ra.xlsx]

Sửa nội dung ở các tệp chữ rồi chạy lại. Tiến độ từng phim ghi ở tien-do.csv; sửa thẳng trong Excel sẽ mất khi sinh lại."""
from __future__ import annotations

import collections
import csv
import datetime as dt
import json
import random
import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL
from openpyxl.worksheet.datavalidation import DataValidation

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
import tai  # noqa: E402

NHOM = ["Luật lạ viễn tưởng", "Biến hình viễn tưởng", "Thời gian", "Không gian, vũ trụ", "Công nghệ, robot", "Đời sống phố", "Trường học", "Lễ hội, thể thao", "Đêm bí ẩn", "Siêu năng lực"]
MO = dict(A="Tin thời sự", B="Con số lạ", C="Giữa sự cố", D="Thoại nhân vật", E="Tiếng động", F="Lời thú nhận", G="So với đời thật", H="Biển báo đọc to", I="Câu hỏi")
TT = dict(co="Đã có", mot="Có một phần", lam="Cần làm", duyet="Chờ duyệt")
CHI_TIEU = ["Hiểu trong 3 giây", "Hài bằng hình", "Gốc cờ vua", "Dễ dựng", "Dễ bình luận"]
# Lịch chủ kênh chốt 31/12/2026: 2 phim mỗi ngày, 50 ngày, đăng trong khung 17-21h. Ngày bắt đầu là tạm, sửa được trong Excel.
MOI_NGAY, NGAY_DAU, GIO_DAU, GIO_CUOI, XONG_TRUOC = 2, dt.date(2027, 1, 11), dt.time(17, 0), dt.time(20, 0), 2
DOT1 = [1, 2, 3, 5, 11, 12, 16, 17, 38, 43, 69, 71]
KHOA = "so luat goc mo moc leo nguy nguoi go cach lat ket hoi bc nv tp dc hu at diem".split()
dong = lambda s: [x.split("|") for x in s.strip().split("\n")]


def doc():
    """100 tập, đã ghép luật cờ thật và nhạc."""
    that = {int(x[0]): x[1:] for x in map(lambda q: q.split("|"), (D / "that.txt").read_text(encoding="utf-8").strip().split("\n"))}
    tap = []
    for l in (D / "tap.txt").read_text(encoding="utf-8").strip().split("\n"):
        r = l.split("|"); e = dict(zip(KHOA, [r[0], *r[3:]])); e["so"] = int(r[0]); e["ten"] = r[2]; e["doi"] = r[1] == "T"
        for k in "bc nv tp dc hu at".split():
            e[k] = [] if e[k] == "-" else e[k].split(";")
        e["tk"], e["that"], e["nguon"] = that[e["so"]]; e["nhom"] = (e["so"] - 1) // 10; e["nh"] = nhac(e); tap.append(e)
    return tap


def nhac(e):
    b, g = set(e["bc"]), e["nhom"]
    chinh = next((n for q, n in [("Phố thời cổ", "Thời cổ trống sáo"), ("Cung điện 1770", "Cung điện nến"), ("Trạm vũ trụ", "Vũ trụ lơ lửng"), ("Lớp học", "Lớp học tinh nghịch"), ("Đường chạy tám làn", "Hội thao rộn ràng")] if q in b), None)
    chinh = chinh or {6: "Lớp học tinh nghịch", 7: "Hội thao rộn ràng", 4: "Máy móc lách cách", 8: "Rón rén bí ẩn"}.get(g) or ("Đêm hội lung linh" if "Phố đêm hội" in b else "Phố ngày nhộn nhịp")
    return [chinh, "Rượt đuổi cuống cuồng" if {"Vệt vút tốc độ", "Tua nhanh"} & set(e["hu"]) else "Nguy cấp đếm ngược", "Ấm lòng quán trà" if e["ket"] in ("Ấm lòng", "Quán Trà Hộp") else "Cú lật cuối tập"]


def tai_san():
    """Danh sách tài sản: loại, nhóm, tên, mô tả, trạng thái, độ khó, mã mượn, tệp hoặc ghi chú, trạng thái lúc lập bảng, điểm nhìn, số đo máy.

    tai.py giữ trạng thái lúc lập bảng (dùng xếp đợt, để lịch không xáo trộn); qa.csv quyết định trạng thái hiện tại."""
    T = [["Nhân vật", x[2], x[0], f"{x[1]}. {x[3]}", x[7], x[8], x[9], "nv.js" if x[7] == "co" else "khuôn Xe trong nv.js đã có, thiếu tạp dề và khăn" if x[7] == "mot" else ""] for x in dong(tai.NV)]
    T += [["Biến hình, trang phục", x[1], x[0], x[2], "lam", x[3], "", ""] for x in dong(tai.TP)]
    T += [["Bối cảnh", x[1], x[0], x[2], x[3], x[4], x[5], "canh.js" if x[3] == "co" else ""] for x in dong(tai.BC)]
    for loai, nh, co, mot, kho, vua, muon in (("Đạo cụ", tai.DC, tai.DC_CO, tai.DC_MOT, tai.KHO, tai.VUA, tai.MUON_DC), ("Hiệu ứng hình", tai.HU, tai.HU_CO, tai.HU_MOT, tai.HU_KHO, set(), tai.MUON_HU), ("Tiếng động", tai.AT, tai.AT_CO, tai.AT_MOT, set(), set(), tai.MUON_AT)):
        for g, ds in nh.items():
            for t in ds.split(";"):
                s = "co" if t in co else "mot" if t in mot else "lam"
                T.append([loai, g, t, "", s, "Khó" if t in kho else "Vừa" if t in vua else "Dễ", "" if s == "co" else muon.get(t, ""), co.get(t) or mot.get(t, "")])
    T += [["Nhạc", "Nhạc nền", x[0], x[1], x[2], "Vừa", "", x[3]] for x in dong(tai.NH)]
    T += [["Giọng", "Giọng đọc", x[0], x[1], x[2], "Dễ", "", x[3]] for x in dong(tai.GI)]
    T += [["Dùng chung", x[1], x[0], x[2], x[3], "Vừa" if x[1] in ("Động tác", "Nhà cửa", "Hệ thống dựng") else "Dễ", "", x[4]] for x in dong(tai.CH)]
    ma = dict(zip(["Nhân vật", "Biến hình, trang phục", "Bối cảnh", "Đạo cụ", "Hiệu ứng hình", "Tiếng động", "Nhạc", "Giọng", "Dùng chung"], ["NV", "BH", "BC", "DC", "HU", "TD", "NH", "GI", "CH"])); n = collections.Counter()
    for x in T:
        n[x[0]] += 1; x.insert(0, f"PST-{ma[x[0]]}{n[x[0]]:03d}"); q = QA.get((x[1], x[3])); x += [x[5], "", ""]
        if q: x[5], x[8], x[10], x[11] = {"đạt": "co", "một phần": "mot", "chờ duyệt": "duyet"}.get(q["ket"], "lam"), "; ".join(filter(None, (q["tep"], q["ghi_chu"]))), int(q["diem_nhin"]) if q["diem_nhin"] else "", q["so_do"]
    return T


QA = {(q["loai"], q["ten"]): q for q in csv.DictReader(open(D / "qa.csv", encoding="utf-8"))}
LOAI = dict(nv="Nhân vật", tp="Biến hình, trang phục", bc="Bối cảnh", dc="Đạo cụ", hu="Hiệu ứng hình", at="Tiếng động", nh="Nhạc")


BUOC = ["Chưa viết", "Có kịch bản", "Đã thu giọng", "Đã dựng", "Đạt QA", "Đã đăng"]


def tien_do():
    """Tiến độ từng phim trong tien-do.csv (ma,tien_do,ghi_chu); phim không có dòng là Chưa viết."""
    with open(D / "tien-do.csv", encoding="utf-8", newline="") as f: R = {x["ma"]: x["tien_do"] for x in csv.DictReader(f)}
    if sai := [k for k, v in R.items() if v not in BUOC or k not in {f"PST{i:03d}" for i in range(1, 101)}]: raise SystemExit(f"tien-do.csv sai: {sai}")
    return R


def can(e, ma):
    """Mã tài sản một tập cần, gồm cả giọng kể."""
    return [ma[LOAI[k], t] for k in LOAI for t in dict.fromkeys(e[k])] + [ma["Giọng", "Giọng kể chuyện"]]


def xep_dot(tap, T, ma):
    """Đợt 1 theo báo cáo; các đợt sau ưu tiên tập dùng lại nhiều đồ đã dựng. Trong đợt, hai tập liền nhau không trùng kiểu."""
    nang = {x[0]: {"Khó": 3, "Vừa": 2, "Dễ": 1}[x[6]] * {"co": 0, "mot": .5}.get(x[9], 1) * (4 if x[1] == "Bối cảnh" else 1) for x in T}
    E = {e["so"]: e for e in tap}; co, dot, con = set(), [list(DOT1)], set(E) - set(DOT1) - {100}
    for s in DOT1: co |= set(can(E[s], ma))
    while con:
        lo, g = [], collections.Counter()
        while len(lo) < 11 and con:
            s = min((s for s in con if g[E[s]["nhom"]] < 2 or len(con) < 14), key=lambda s: (sum(nang[m] for m in can(E[s], ma) if m not in co) - .8 * sum(map(int, E[s]["diem"])), s))
            lo.append(s); con.remove(s); g[E[s]["nhom"]] += 1; co |= set(can(E[s], ma))
        dot.append(lo)
    dot[-1].append(100)
    R, ra, truoc = random.Random(64), [], None
    phat = lambda a, b: 0 if a is None or b is None else 9 * (a["nguoi"] == b["nguoi"]) + 9 * (a["mo"] == b["mo"]) + 9 * (a["nhom"] == b["nhom"]) + 2 * (a["ket"] == b["ket"]) + 2 * (a["go"] == b["go"])
    for i, lo in enumerate(dot):
        dau, cuoi = ([1] if i == 0 else []), ([100] if 100 in lo else []); giua = [s for s in lo if s not in dau + cuoi]; tot = None
        tinh = lambda g: sum(phat(a and E[a], E[b]) for a, b in zip([truoc] + dau + g + cuoi, dau + g + cuoi))
        for _ in range(60):                                                          # xáo rồi đổi chỗ từng cặp tới khi hết đỡ
            R.shuffle(giua); g = giua[:]; d, cu = tinh(g), None
            while d != cu:
                cu = d
                for x in range(len(g)):
                    for y in range(x + 1, len(g)):
                        g[x], g[y] = g[y], g[x]; m = tinh(g)
                        if m < d: d = m
                        else: g[x], g[y] = g[y], g[x]
            if tot is None or d < tot[0]: tot = (d, dau + g + cuoi)
            if tot[0] == 0: break
        ra.append(tot[1]); truoc = tot[1][-1]
    return ra


def kiem(tap, T, ma):
    """Lỗi dữ liệu; rỗng là đạt."""
    loi = []; ten = [e["ten"].casefold() for e in tap]
    if [e["so"] for e in tap] != list(range(1, 101)): loi.append("không đủ 100 tập")
    if len(set(ten)) != 100: loi.append("trùng tiêu đề")
    for k in ("moc", "cach", "lat", "hoi", "that", "tk"):
        if len({e[k].casefold() for e in tap}) != 100: loi.append(f"trùng {k}")
    loi += [f"tập {e['so']}: tiêu đề dài" for e in tap if len(e["ten"]) > 70]
    dung = {m for e in tap for m in can(e, ma)}
    loi += [f"{x[0]} không tập nào dùng" for x in T if x[1] not in ("Dùng chung", "Giọng") and x[0] not in dung]
    for k, mx in (("mo", 30), ("nguoi", 15), ("go", 15), ("ket", 20)):
        loi += [f"{k} {a}: {b} tập, quá {mx}" for a, b in collections.Counter(e[k] for e in tap).items() if b > mx]
    return loi


# ---------------------------------------------------------------- trình bày
F = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k)
TO = lambda m: PatternFill("solid", fgColor=m)
VIEN = Border(bottom=Side(style="thin", color="E3E8E6")); XANH = "1F3D36"
CEN, TREN = Alignment(horizontal="center", vertical="top", wrap_text=True), Alignment(vertical="top", wrap_text=True)
NHAP = "0000FF"


def bang(ws, cot, hang, r0=1, giua=(), nhap=()):
    for j, (t, w) in enumerate(cot, 1):
        c = ws.cell(r0, j, t); c.font = F(bold=True, color="FFFFFF"); c.fill = TO(XANH); c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        if w: ws.column_dimensions[CL(j)].width = w
    ws.row_dimensions[r0].height = 32
    for i, h in enumerate(hang, r0 + 1):
        for j, v in enumerate(h, 1):
            c = ws.cell(i, j, v); c.font = F(color=NHAP if cot[j - 1][0] in nhap else "000000"); c.alignment = CEN if cot[j - 1][0] in giua else TREN; c.border = VIEN
        # Excel trên điện thoại không tự giãn hàng: tính sẵn số dòng chữ
        ws.row_dimensions[i].height = 5 + 13 * max(sum(-(-len(p) // max(1, int((w or 10) * 1.02))) or 1 for p in str(v).split("\n")) if isinstance(v, str) and v[:1] != "=" else 1 for v, (_, w) in zip(h, cot))


def to_mau(ws, vung, dau):
    for t, m in (("Đã có", "CFEBD6"), ("Có một phần", "FFF0C2"), ("Cần làm", "FBD9D3"), ("Chờ duyệt", "DDE3F7")):
        ws.conditional_formatting.add(vung, CellIsRule(operator="equal", formula=[f'"{t}"'], fill=TO(m)))


def ghi(ra):
    tap, T = doc(), tai_san(); ma = {(x[1], x[3]): x[0] for x in T}; loi = kiem(tap, T, ma)
    if loi: raise SystemExit("\n".join(loi))
    dot = xep_dot(tap, T, ma); thu = {s: (i, d) for i, (s, d) in enumerate(((s, d) for d, lo in enumerate(dot, 1) for s in lo), 1)}
    M = json.loads((D / "muon.json").read_text(encoding="utf-8")); E = {e["so"]: e for e in tap}; PS = lambda s: f"PST{s:03d}"; TD = tien_do()
    ts = [(e["so"], m) for e in tap for m in can(e, ma)]; nT, nL = len(T) + 1, len(ts) + 1
    wb = Workbook(); wq = wb.active; wq.title = "Tổng quan"; w1, wl, wt, wn, wx, wk, wh = (wb.create_sheet(t) for t in ("100 tập", "Lịch đăng", "Tài sản", "Nhân vật", "Tập x tài sản", "Luật cờ thật", "Kiểm lặp"))

    # 100 tập
    cot = [("Mã", 9), ("Tiêu đề", 34), ("Đợt", 6), ("Thứ tự làm", 8), ("Nhóm", 16), ("Luật lạ của phố", 32), ("Gốc cờ vua thật", 24), ("Kiểu mở", 15), ("Câu móc 3 giây", 38), ("Leo thang", 36), ("Lúc nguy", 34), ("Người cứu phố", 14), ("Kiểu gỡ", 15), ("Cách gỡ", 38), ("Cú lật", 38), ("Kiểu kết", 16), ("Câu hỏi bình luận", 30), ("Bối cảnh", 24), ("Nhân vật", 24), ("Biến hình", 20), ("Đạo cụ", 28), ("Hiệu ứng", 24), ("Tiếng động", 22), ("Nhạc", 22), ("Tổng tài sản", 9), ("Còn phải làm", 9)] + [(c, 9) for c in CHI_TIEU] + [("Tổng điểm /25", 9), ("Số ký tự tiêu đề", 9), ("Tiêu đề khi đăng", 66), ("Từ khóa gợi ý", 24), ("Tiến độ", 14), ("Gần ý cũ, cần tránh", 32)]
    K = {t: CL(j) for j, (t, _) in enumerate(cot, 1)}; hang = []
    for i, e in enumerate(tap, 2):
        s = e["so"]; j = lambda k: "\n".join(e[k]) or "không"
        hang.append([PS(s), e["ten"], thu[s][1], thu[s][0], NHOM[e["nhom"]], e["luat"], e["goc"], MO[e["mo"]], e["moc"], e["leo"], e["nguy"], e["nguoi"], e["go"], e["cach"], e["lat"], e["ket"], e["hoi"], j("bc"), j("nv"), j("tp"), j("dc"), j("hu"), j("at"), j("nh"),
                     f"=COUNTIF('Tập x tài sản'!$A$2:$A${nL},A{i})", f"=COUNTIFS('Tập x tài sản'!$A$2:$A${nL},A{i},'Tập x tài sản'!$F$2:$F${nL},\"<>Đã có\")", *map(int, e["diem"]), f"=SUM({K[CHI_TIEU[0]]}{i}:{K[CHI_TIEU[-1]]}{i})", f"=LEN(B{i})", f'=B{i}&" | Hoạt hình cờ vua"', e["tk"], TD.get(PS(s), "Chưa viết"), tai.GAN.get(s, "")])
    so = {"Mã", "Đợt", "Thứ tự làm", "Tổng tài sản", "Còn phải làm", *CHI_TIEU, "Tổng điểm /25", "Số ký tự tiêu đề", "Tiến độ"}
    bang(w1, cot, hang, giua=so, nhap={"Đợt", "Thứ tự làm", "Tiến độ", *CHI_TIEU}); w1.freeze_panes = "C2"; w1.auto_filter.ref = f"A1:{CL(len(cot))}101"
    for i in range(2, 102): w1.cell(i, 2).font = F(bold=True)
    dv = DataValidation(type="list", formula1='"' + ",".join(BUOC) + '"', allow_blank=False); w1.add_data_validation(dv); dv.add(f"{K['Tiến độ']}2:{K['Tiến độ']}101")
    w1.conditional_formatting.add(f"{K['Số ký tự tiêu đề']}2:{K['Số ký tự tiêu đề']}101", CellIsRule(operator="greaterThan", formula=["70"], fill=TO("FBD9D3")))

    # Tài sản
    cot = [("Mã", 13), ("Loại", 17), ("Nhóm", 20), ("Tên", 28), ("Mô tả", 42), ("Trạng thái", 13), ("Độ khó", 9), ("Số tập dùng", 9), ("Đợt cần sớm nhất", 10), ("Mượn được từ kho", 12), ("Mã bên kho", 11), ("Tên bên kho", 30), ("Tệp mã, ghi chú", 34), ("Điểm nhìn /5", 8), ("Máy đo", 40)]
    hang = [[x[0], x[1], x[2], x[3], x[4], TT[x[5]], x[6], "cả loạt" if x[1] == "Dùng chung" else f"=COUNTIF('Tập x tài sản'!$C$2:$C${nL},A{i})", 1 if x[1] == "Dùng chung" else f"=IF(H{i}=0,\"chờ duyệt\",_xlfn.MINIFS('Tập x tài sản'!$B$2:$B${nL},'Tập x tài sản'!$C$2:$C${nL},A{i}))", M[x[7]][0] if x[7] else "", x[7], M[x[7]][1] if x[7] else "", x[8], x[10], x[11]] for i, x in enumerate(T, 2)]
    bang(wt, cot, hang, giua={"Mã", "Trạng thái", "Độ khó", "Số tập dùng", "Đợt cần sớm nhất", "Mượn được từ kho", "Mã bên kho", "Điểm nhìn /5"}, nhap={"Trạng thái"}); wt.freeze_panes = "E2"; wt.auto_filter.ref = f"A1:O{nT}"; to_mau(wt, f"F2:F{nT}", "F2")
    dv = DataValidation(type="list", formula1='"' + ",".join(TT.values()) + '"', allow_blank=False); wt.add_data_validation(dv); dv.add(f"F2:F{nT}")

    # Tập x tài sản
    dong_ts = {x[0]: i for i, x in enumerate(T, 2)}; tim = lambda c, i: f"=INDEX('Tài sản'!${c}$2:${c}${nT},MATCH(C{i},'Tài sản'!$A$2:$A${nT},0))"
    bang(wx, [("Mã tập", 10), ("Đợt", 7), ("Mã tài sản", 13), ("Loại", 20), ("Tên tài sản", 32), ("Trạng thái", 14)], [[PS(s), f"=INDEX('100 tập'!$C$2:$C$101,MATCH(A{i},'100 tập'!$A$2:$A$101,0))", m, tim("B", i), tim("D", i), tim("F", i)] for i, (s, m) in enumerate(ts, 2)], giua={"Mã tập", "Đợt", "Mã tài sản", "Trạng thái"})
    wx.freeze_panes = "A2"; wx.auto_filter.ref = f"A1:F{nL}"; to_mau(wx, f"F2:F{nL}", "F2")

    # Nhân vật
    cuu = "'100 tập'!$" + K["Người cứu phố"] + "$2:$" + K["Người cứu phố"] + "$101"
    bang(wn, [("Mã", 13), ("Tên", 20), ("Quân, phe", 15), ("Vai", 17), ("Hình dáng", 38), ("Tính cách", 34), ("Câu cửa miệng", 28), ("Trò cười từ cách đi", 36), ("Trạng thái", 13), ("Số tập có mặt", 10), ("Số tập cứu phố", 10)],
         [[ma["Nhân vật", x[0]], x[0], x[1], x[2], x[3], x[4], x[5], x[6], f"=INDEX('Tài sản'!$F$2:$F${nT},MATCH(A{i},'Tài sản'!$A$2:$A${nT},0))", f"=INDEX('Tài sản'!$H$2:$H${nT},MATCH(A{i},'Tài sản'!$A$2:$A${nT},0))", f"=COUNTIF({cuu},B{i})"] for i, x in enumerate(dong(tai.NV), 2)], giua={"Mã", "Trạng thái", "Số tập có mặt", "Số tập cứu phố"})
    wn.freeze_panes = "C2"; wn.auto_filter.ref = f"A1:K{len(dong(tai.NV)) + 1}"; to_mau(wn, f"I2:I{len(dong(tai.NV)) + 1}", "I2")

    # Luật cờ thật
    bang(wk, [("Mã", 9), ("Tiêu đề", 52), ("Câu nói đúng luật ở cuối tập", 70), ("Nguồn, loại căn cứ", 40)], [[PS(e["so"]), f"='100 tập'!B{i}", e["that"], e["nguon"]] for i, e in enumerate(tap, 2)], giua={"Mã"}); wk.freeze_panes = "C2"
    r = 104
    for t in ["Nguồn đã mở để đối chiếu ngày 31/12/2026:", "Luật cờ FIDE bản 2023: https://rcc.fide.com/wp-content/uploads/2022/11/Laws_of_Chess-2023.pdf", "Ván cờ ngoài vũ trụ 1970: https://museum.fide.com/exhibits/the-first-ever-chess-set-to-have-traveled-to-outer-space", "Bộ cờ Lewis: https://en.wikipedia.org/wiki/Lewis_chessmen", "Cờ nguyên tử: https://lichess.org/variant/atomic", "Các dòng ghi lịch sử cờ, chiến thuật, tàn cuộc, toán bàn cờ là kiến thức phổ biến, chưa dẫn nguồn riêng: kiểm lại từng câu khi viết kịch bản tập đó."]:
        wk.cell(r, 2, t).font = F(bold=r == 104, italic=r == 109); r += 1

    # Lịch đăng. Các ô nhập nằm ở trang Tổng quan, hàng của từng ô lấy từ TQ
    TQ = {t: f"'Tổng quan'!$C${i}" for i, t in enumerate(("Số phim", "Số tài sản", "Phim đã đăng", "Điểm trung bình /25", "Số phim đăng mỗi ngày", "Ngày đăng đầu tiên", "Giờ đăng phim đầu", "Giờ đăng phim cuối", "Dựng xong trước mấy ngày", "Số ngày đăng", "Ngày đăng cuối cùng", "Giờ đăng trong khung 17-21h", "Phim đạt QA chờ đăng", "Dòng lặp quá mức", "Điểm nhìn TB /5"), 4)}
    n_, d_, g1, g2, x_ = (TQ[t] for t in ("Số phim đăng mỗi ngày", "Ngày đăng đầu tiên", "Giờ đăng phim đầu", "Giờ đăng phim cuối", "Dựng xong trước mấy ngày"))
    cl = [("Thứ tự", 8), ("Ngày số", 8), ("Ngày đăng", 12), ("Thứ", 6), ("Giờ đăng", 9), ("Hạn dựng xong", 12), ("Mã", 9), ("Tiêu đề", 52), ("Tiến độ", 14), ("Nhóm", 20), ("Đợt", 7), ("Kiểu mở", 15), ("Người cứu phố", 15), ("Kiểu gỡ", 17), ("Kiểu kết", 20), ("Còn phải làm", 10), ("Trùng tập liền trước", 18)]
    q = lambda t, i: f"=INDEX('100 tập'!${K[t]}$2:${K[t]}$101,MATCH(G{i},'100 tập'!$A$2:$A$101,0))"; hang = []
    for i, (s, (n, d)) in enumerate(sorted(thu.items(), key=lambda z: z[1]), 2):
        tr = '="đầu loạt"' if i == 2 else f'=IF(L{i}=L{i-1},"kiểu mở ","")&IF(M{i}=M{i-1},"người cứu ","")&IF(N{i}=N{i-1},"kiểu gỡ ","")&IF(O{i}=O{i-1},"kiểu kết","")'
        hang.append([n, f"=ROUNDUP(A{i}/{n_},0)", f"={d_}+B{i}-1", f'=CHOOSE(WEEKDAY(C{i}),"CN","T2","T3","T4","T5","T6","T7")', f"=IF({n_}=1,{g1},{g1}+MOD(A{i}-1,{n_})*({g2}-{g1})/({n_}-1))", f"=C{i}-{x_}", PS(s), *(q(t, i) for t in ("Tiêu đề", "Tiến độ", "Nhóm", "Đợt", "Kiểu mở", "Người cứu phố", "Kiểu gỡ", "Kiểu kết", "Còn phải làm")), tr])
    bang(wl, cl, hang, giua={"Thứ tự", "Ngày số", "Ngày đăng", "Thứ", "Giờ đăng", "Hạn dựng xong", "Mã", "Tiến độ", "Đợt", "Còn phải làm"}); wl.freeze_panes = "A2"; wl.auto_filter.ref = "A1:Q101"
    for i in range(2, 102): wl[f"C{i}"].number_format = wl[f"F{i}"].number_format = "dd/mm/yyyy"; wl[f"E{i}"].number_format = "hh:mm"
    wl.conditional_formatting.add("A2:Q101", FormulaRule(formula=['$I2="Đã đăng"'], fill=TO("CFEBD6"), stopIfTrue=True))
    wl.conditional_formatting.add("F2:F101", FormulaRule(formula=['AND($F2<TODAY(),$I2<>"Đạt QA")'], fill=TO("FBD9D3"), stopIfTrue=True))
    wl.conditional_formatting.add("A2:Q101", FormulaRule(formula=["ISODD($B2)"], fill=TO("F1F6F4")))

    # Kiểm lặp
    r = 1; vung = []
    for t, k, ds, mx in (("Kiểu mở", "mo", list(MO.values()), 30), ("Người cứu phố", "nguoi", sorted({e["nguoi"] for e in tap}), 15), ("Kiểu gỡ", "go", sorted({e["go"] for e in tap}), 15), ("Kiểu kết", "ket", sorted({e["ket"] for e in tap}), 20)):
        gt = lambda e: MO[e[k]] if k == "mo" else e[k]; ds = sorted(ds, key=lambda x: -sum(gt(e) == x for e in tap)); c = f"'100 tập'!${K[t]}$2:${K[t]}$101"
        bang(wh, [(t, 26), ("Số tập", 10), ("Tối đa", 10), ("Đạt", 10)], [[x, f"=COUNTIF({c},A{r+1+i})", mx, f'=IF(B{r+1+i}<=C{r+1+i},"Đạt","Quá")'] for i, x in enumerate(ds)], r0=r, giua={"Số tập", "Tối đa", "Đạt"}, nhap={"Tối đa"})
        vung.append((r + 1, r + len(ds))); r += len(ds) + 2
    wh.column_dimensions["F"].width = 64
    for i, t in enumerate(["Vì sao có trang này", "Bản nghiên cứu đầu để Tũn đi chậm rồi thắng ở gần như mọi tập. Bản này chia việc cứu phố cho cả phố và có 12 kiểu gỡ khác nhau.", "Kiểu mở giữa sự cố đang nhiều nhất nhưng vẫn dưới mức tối đa; thêm tập mới thì ưu tiên kiểu khác.", "YouTube có thể không cho kiếm tiền với nội dung làm hàng loạt theo khuôn, nên giữ mọi dòng ở đây là Đạt khi sửa kịch bản."], 1):
        c = wh.cell(i, 6, t); c.font = F(bold=i == 1); c.alignment = TREN

    # Tổng quan
    for c, w in zip("ABCDEFGHI", (3, 30, 13, 14, 13, 13, 13, 14, 14)): wq.column_dimensions[c].width = w
    wq.sheet_view.showGridLines = False; o = lambda a, v, **k: (setattr(wq[a], "value", v), setattr(wq[a], "font", F(**k)))
    o("B1", "PHỐ SÁU TƯ: matrix 100 video và tài sản", size=16, bold=True, color=XANH); o("B2", "Hoạt hình quân cờ vua cho người lớn, dọc 9:16, mỗi tập 2:30 tới 2:50. Chữ xanh là ô được sửa tay, chữ đen là công thức.", color="5A6B66")
    o_ = {t: a.split("!")[1].replace("$", "") for t, a in TQ.items()}; td = f"'100 tập'!{K['Tiến độ']}2:{K['Tiến độ']}101"
    dong_tk = {"Số phim": ("=COUNTA('100 tập'!A2:A101)", ""), "Số tài sản": (f"=COUNTA('Tài sản'!A2:A{nT})", ""), "Phim đã đăng": (f'=COUNTIF({td},"Đã đăng")', ""), "Điểm trung bình /25": (f"=AVERAGE('100 tập'!{K['Tổng điểm /25']}2:{K['Tổng điểm /25']}101)", "Điểm do Claude tự chấm, chưa phải số đo thật"),
               "Số phim đăng mỗi ngày": (MOI_NGAY, "Chủ kênh chốt 31/12/2026. Sửa số này, trang Lịch đăng tự đổi"), "Ngày đăng đầu tiên": (NGAY_DAU, "Ngày tạm, sửa ô này là cả lịch dời theo"), "Giờ đăng phim đầu": (GIO_DAU, "Giờ Việt Nam"), "Giờ đăng phim cuối": (GIO_CUOI, "Các phim cùng ngày chia đều giữa hai giờ này"), "Dựng xong trước mấy ngày": (XONG_TRUOC, "Để kịp xem lại và hẹn giờ trong YouTube Studio"),
               "Số ngày đăng": (f"=ROUNDUP({o_['Số phim']}/{o_['Số phim đăng mỗi ngày']},0)", ""), "Ngày đăng cuối cùng": (f"={o_['Ngày đăng đầu tiên']}+{o_['Số ngày đăng']}-1", ""), "Giờ đăng trong khung 17-21h": (f'=IF(AND({o_["Giờ đăng phim đầu"]}>=TIME(17,0,0),{o_["Giờ đăng phim cuối"]}<=TIME(21,0,0),{o_["Giờ đăng phim đầu"]}<={o_["Giờ đăng phim cuối"]}),"Đạt","Sửa lại")', ""), "Phim đạt QA chờ đăng": (f'=COUNTIF({td},"Đạt QA")', "Nên có sẵn ít nhất 14 phim (7 ngày) trước khi bắt đầu đăng"),
               "Dòng lặp quá mức": (f"=COUNTIF('Kiểm lặp'!D1:D{r},\"Quá\")", "0 là đạt"), "Điểm nhìn TB /5": (f"=AVERAGE('Tài sản'!N2:N{nT})", "Claude tự chấm bằng mắt; tiếng và nhạc chưa có người nghe nên để trống")}
    for a, (v, g) in dong_tk.items():
        c = o_[a]; i = c[1:]; o(f"B{i}", a); o(c, v, bold=True, color="000000" if str(v).startswith("=") else NHAP); o(f"D{i}", g, color="5A6B66", italic=True); wq[c].alignment = Alignment(horizontal="center")
        wq[c].number_format = "dd/mm/yyyy" if a.startswith("Ngày") else "hh:mm" if a.startswith("Giờ đăng phim") else "0.0" if a.startswith("Điểm") else "0"
    r = 4 + len(TQ) + 1; o(f"B{r}", "Tài sản theo loại", bold=True, size=12, color=XANH); r += 1; dau = r
    for j, t in enumerate(["Loại", *TT.values(), "Tổng", "Đã xong", "Mượn được"], 2):
        c = wq.cell(r, j, t); c.font = F(bold=True, color="FFFFFF"); c.fill = TO(XANH); c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ds = list(dict.fromkeys(x[1] for x in T))
    for i, l in enumerate(ds, r + 1):
        wq.cell(i, 2, l)
        for j, t in enumerate(TT.values(), 3): wq.cell(i, j, f"=COUNTIFS('Tài sản'!$B$2:$B${nT},$B{i},'Tài sản'!$F$2:$F${nT},{CL(j)}${dau})")
        wq.cell(i, 7, f"=SUM(C{i}:F{i})"); wq.cell(i, 8, f"=IF(G{i}=0,0,C{i}/G{i})"); wq.cell(i, 9, f"=COUNTIFS('Tài sản'!$B$2:$B${nT},$B{i},'Tài sản'!$K$2:$K${nT},\"?*\")")
    r = dau + len(ds) + 1; wq.cell(r, 2, "Cộng")
    for j in (3, 4, 5, 6, 7, 9): wq.cell(r, j, f"=SUM({CL(j)}{dau+1}:{CL(j)}{r-1})")
    wq.cell(r, 8, f"=C{r}/G{r}")
    for i in range(dau + 1, r + 1):
        for j in range(2, 10):
            c = wq.cell(i, j); c.font = F(bold=i == r); c.border = VIEN; c.alignment = Alignment(horizontal="left" if j == 2 else "center")
        wq.cell(i, 8).number_format = "0%"
    ch = BarChart(); ch.type = "bar"; ch.grouping = "stacked"; ch.overlap = 100; ch.gapWidth = 45; ch.title = "Tài sản: đã có và còn thiếu"; ch.height, ch.width = 9.5, 19
    ch.add_data(Reference(wq, min_col=3, max_col=6, min_row=dau, max_row=r - 1), titles_from_data=True); ch.set_categories(Reference(wq, min_col=2, min_row=dau + 1, max_row=r - 1))
    for se, m in zip(ch.series, ("3E9B62", "F0B93A", "E2725B", "8C9BD1")): se.graphicalProperties.solidFill = m; se.graphicalProperties.line.solidFill = m
    ch.roundedCorners = False; ch.title.overlay = False; ch.legend.overlay = False; ch.legend.position = "b"; ch.x_axis.delete = ch.y_axis.delete = False; ch.x_axis.scaling.orientation = "maxMin"; wq.add_chart(ch, f"B{r+2}")
    r += 23; o(f"B{r}", "Theo đợt", bold=True, size=12, color=XANH); r += 1; d0 = r
    for j, t in enumerate(["Đợt", "Số tập", "Đồ mới phải làm", "Cộng dồn", "Điểm TB"], 2):
        c = wq.cell(r, j, t); c.font = F(bold=True, color="FFFFFF"); c.fill = TO(XANH); c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for i, _ in enumerate(dot, 1):
        k = r + i
        for j, v in enumerate([i, f"=COUNTIF('100 tập'!$C$2:$C$101,B{k})", f"=COUNTIFS('Tài sản'!$I$2:$I${nT},B{k},'Tài sản'!$F$2:$F${nT},\"<>Đã có\")", f"=SUM(D${r+1}:D{k})", f"=AVERAGEIFS('100 tập'!${K['Tổng điểm /25']}$2:${K['Tổng điểm /25']}$101,'100 tập'!$C$2:$C$101,B{k})"], 2):
            c = wq.cell(k, j, v); c.font = F(); c.border = VIEN; c.alignment = Alignment(horizontal="center")
        wq.cell(k, 6).number_format = "0.0"
    r += len(dot) + 2; o(f"B{r}", "Máy dựng mất bao lâu (đo thật ở đoạn thử)", bold=True, size=12, color=XANH); m0 = r + 1
    for i, (a, v, g) in enumerate([("Giây máy chạy", 2053, "đo ngày 30/12/2026, máy 2 nhân không có card hình"), ("Số khung đã dựng", 378, "15,75 giây phim, 1080x1920"), ("Khung mỗi giây phim", 24, ""), ("Độ dài một tập (giây)", 160, "2 phút 40"), ("Giờ máy cho một tập", f"=C{m0}/C{m0+1}*C{m0+2}*C{m0+3}/3600", "chạy một máy; chia cho nhiều máy thì ngắn lại tương ứng"), ("Giờ máy cần mỗi ngày", f"=C{m0+4}*{o_['Số phim đăng mỗi ngày']}", "để kịp nhịp đăng, chưa kể viết kịch bản, thu giọng và sửa lỗi")], m0):
        o(f"B{i}", a); o(f"C{i}", v, bold=True, color="000000" if str(v).startswith("=") else NHAP); o(f"D{i}", g, color="5A6B66", italic=True); wq[f"C{i}"].alignment = Alignment(horizontal="center"); wq[f"C{i}"].number_format = "0.0" if str(v).startswith("=") else "#,##0"
    r = m0 + 7; o(f"B{r}", "Quy ước của loạt", bold=True, size=12, color=XANH)
    for i, t in enumerate(["Đăng 2 phim mỗi ngày trong 50 ngày, khung 17 tới 21 giờ. Đăng hết đợt 1 (12 phim, 6 ngày) thì đo tỷ lệ ở lại xem và phần trăm xem hết để chỉnh các phim sau, lịch vẫn chạy.", "Mỗi tập có một luật cờ thật làm gốc, cuối tập nói đúng luật thật một câu (trang Luật cờ thật).", "Người cứu phố thay phiên, không để Tũn thắng mãi. Hai tập liền nhau không trùng kiểu mở và người cứu.", "Khoảng 740 tới 770 chữ mỗi tập, đọc 4,6 tới 4,8 âm tiết mỗi giây tính cả nghỉ.", "Giọng kể là giọng kênh đặt trong config/default.json. Giọng riêng cho nhân vật đang chờ chủ kênh duyệt.", "Kênh cho người lớn: đăng với lựa chọn Không dành cho trẻ em, chuyện đời người đi làm, không gọi khán giả là các bé. Không bật giới hạn 18 tuổi.", "Nhân vật là người trưởng thành mặc giáp trung cổ, không má hồng, không mắt tròn kiểu búp bê.", "Không đánh nhau bạo lực, không dùng nhân vật hay nhạc của người khác, không dùng tên và mặt kỳ thủ thật.", "Đồ mượn từ kho Bi và Bông phải đổi vật liệu cho hợp phố cờ; tiếng mượn phải có người nghe lại.", "Bản quyền: thuộc dự án covua-clip, xem COPYRIGHT.md."], r + 1):
        o(f"B{i}", "• " + t)
    for ws in wb: ws.sheet_properties.tabColor = {"Tổng quan": "E2725B", "100 tập": XANH, "Tài sản": "3E9B62"}.get(ws.title, "A9B8B3"); ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0; ws.sheet_properties.pageSetUpPr.fitToPage = True
    wb.save(ra); return len(tap), len(T), len(ts), dot


if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else str(D.parents[1] / "PHO_SAU_TU_100_MATRIX.xlsx")
    print(a, *ghi(a))
