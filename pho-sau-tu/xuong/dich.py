"""Dịch kịch bản một tập (kich-ban.txt) sang dữ liệu cho máy đạo diễn. Kiểm mọi tên trước khi thu giọng.

    python dich.py PST069 [PST017 ...]          kiểm, ghi loi.json (lời cho máy đọc) và canh.json (chỉ dẫn hình)
    python dich.py --thu PST069                 ghi luôn tl.json với giờ ước lượng, để chụp thử hình trước khi có giọng

Mỗi dòng là một câu lời và một cú máy, các phần cách nhau bằng " | ":
  Lời đọc, *từ khóa* màu vàng, [[chữ hiện|cách đọc]] | diễn viên, diễn viên | t:CHỮ TO | c:can | d:Đạo cụ@x,z!roi | h:Hiệu ứng=chữ 1/chữ 2 | a:Tiếng@0.3 | b:FEN;e2e4;tô ô;mũi tên | q:câu hỏi;đáp 1;đáp 2 | dk:lời mời
Diễn viên: Tên*:động tác+nét mặt~đồ cầm^đồ đội@x,z#cỡ>   (* là đang nói, > quay phải, < quay trái)
[Bối cảnh] đổi sân. nhac: Tên bài đổi nhạc từ câu sau. bia: số câu;DÒNG 1;DÒNG 2"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

D = Path(__file__).resolve().parent
TAP = D.parent / "tap"
TAT = {"Sấm": "Bà Hậu Sấm", "Khệ": "Vua Khệ", "Lù": "Xe Lù", "Chéo": "Cụ Chéo", "Bạc": "Mã Bạc", "Ủ": "Vua Ủ", "Tím": "Cô Hậu Tím", "Lép": "Tượng Lép", "LòXo": "Mã Lò Xo", "Tắc": "Tích Tắc", "Gạch": "Dì Gạch", "Nắp": "Bác Nắp", "Bé": "Bé Tốt Lạc", "AnhHọ": "Anh Họ Tũn", "Chuột": "Chuột Thóc", "Vịt": "Vịt Cao Su", "Robot": "Robot Chấm", "Dẹt": "Khách Dẹt", "e5": "Ô e5 biết nói", "DựPhòng": "Hậu Dự Phòng", "Làng": "Dân làng cổ", "Voi": "Đàn voi cổ", "NữHoàng": "Nữ hoàng 1770", "TrốnMáy": "Người trốn trong máy", "XeCổ": "Xe Cổ Cắn Khiên", "VuaCổ": "Vua Cổ", "HậuCổ": "Hậu Cổ"}
NHOM = {"TTrắng": "w", "TĐen": "b", "Đám": "hon"}
g = lambda f, m: re.findall(m, (D / f).read_text(encoding="utf-8"))
DO = set(g("do.js", r"\n\s*'([^'\n]+)'\s*:")) | set(g("do2.js", r"'([^'\n]+)'\s*:\s*\(")) | set(g("do3.js", r"'([^'\n]+)'\s*:\s*\("))
DAO = (D / "dao-dien.js").read_text(encoding="utf-8")
DONG = set(re.findall(r"\n(\w+):\(t,u", DAO))
MAT = set(re.findall(r"(\w+):\['Mặt", DAO))
HU = set(g("hieu.js", r"\n'([^'\n]+)':"))
SAN = set(g("canh2.js", r"\n'([^'\n]+)':"))
NV2 = set(g("nv2.js", r"\n'([^'\n]+)':"))
CAM = {"can", "mat", "vua", "trung", "rong", "cao", "thap", "nghieng", "lao", "do", "toan"}
LAMDO = {"roi", "nay", "rung", "xoay", "lac", "bay", "chay", "chaytoi", "do", "nhay", "to", "nho"}


def ten_am():
    s = (D / "am/tieng_dong.py").read_text(encoding="utf-8"); n = (D / "am/nhac.py").read_text(encoding="utf-8")
    import openpyxl
    wb = openpyxl.load_workbook(D.parents[1] / "PHO_SAU_TU_100_MATRIX.xlsx", read_only=True, data_only=True)
    t, m, d = set(), set(), set()
    for r in wb["Tài sản"].iter_rows(values_only=True):
        if r[1] == "Tiếng động": t.add(r[3])
        if r[1] == "Nhạc": m.add(r[3])
        if r[1] == "Đạo cụ": d.add(r[3])
    return {x for x in t if x in s}, {x for x in m if x in n}, d


TIENG, NHAC, DOX = ten_am()
so = lambda s: [float(x) for x in s.split(",")]


def dien_vien(s, loi):
    m = re.match(r"\s*([^\W\d_][\w/ ]*?|e5)(\*)?(?=[:~^@#<>]|$)(.*)$", s, re.S)
    if not m: loi.append(f"không hiểu diễn viên: {s}"); return None
    ten, n, q = m.group(1).strip(), bool(m.group(2)), m.group(3)
    a = dict(ten=TAT.get(ten, ten), lam=[], noi=n, cam=[], doi=[])
    if ten in NHOM: a.update(nhom=1, phe=NHOM[ten])
    elif a["ten"] not in NV2 and f"'{a['ten']}'" not in DAO: loi.append(f"không có nhân vật: {ten}")
    for k, v in re.findall(r"([:+~^@#<>])([^:+~^@#<>]*)", q):
        v = v.strip()
        if k in ":+" and v:
            if v not in DONG | MAT: loi.append(f"không có động tác: {v}")
            a["lam"].append(v)
        elif k == "~": a["cam"].append(v); v in DOX or loi.append(f"không có đạo cụ: {v}")
        elif k == "^": a["doi"].append(v); v in DOX or loi.append(f"không có đạo cụ: {v}")
        elif k == "@":
            p = so(v); a["cx"] = p[0]; a["cz"] = p[1] if len(p) > 1 else 0
            if len(p) > 2: a["y"] = p[2]
        elif k == "#": a["so" if ten in NHOM else "k"] = float(v)
        elif k == "<": a["huong"] = -1
        elif k == ">": a["huong"] = 1
    return {k: v for k, v in a.items() if v not in ([], False, None)} | {"lam": a["lam"]}


def nuoc_co(v, loi):
    """FEN;e2e4 g8f6;tô e4 d5;mũi e2e4 — nước đi kiểm bằng python-chess (bỏ kiểm khi có dấu ! ở đầu)."""
    import chess
    p = [x.strip() for x in v.split(";")] + ["", "", ""]
    fen, tu_do = p[0].lstrip("!"), p[0].startswith("!")
    r = dict(fen=fen, di=[], o=p[2].split(), mui=[[x[:2], x[2:4]] for x in p[3].split()])
    try: b = chess.Board(fen if len(fen.split()) > 3 else fen + (" - - 0 1" if len(fen.split()) == 2 else " w - - 0 1"))
    except ValueError as e: loi.append(f"FEN hỏng {fen}: {e}"); return r
    if not tu_do and not b.is_valid(): loi.append(f"thế cờ không hợp lệ {fen}: {b.status()!r}")
    for u in p[1].split():
        try: m = chess.Move.from_uci(u)
        except ValueError: loi.append(f"nước hỏng {u}"); continue
        if m not in b.legal_moves and not tu_do: loi.append(f"nước sai luật {u} trong {b.fen()}"); continue
        q = [u[:2], u[2:4], 0]
        pc = u[4:] and (u[4].upper() if b.turn else u[4]) or None
        xoa = chess.square_name(chess.square(chess.square_file(m.to_square), chess.square_rank(m.from_square))) if b.is_en_passant(m) else None
        if pc or xoa: q += [pc, xoa]
        xe = b.is_castling(m); k = m.to_square > m.from_square; h = u[1]
        b.push(m); r["di"].append(q)
        if xe: r["di"].append([("h" if k else "a") + h, ("f" if k else "d") + h, -1])
    r["cuoi"] = dict(fen=b.fen(), chieu=b.is_check(), het=b.is_checkmate(), hoa=b.is_stalemate())
    return r


def doc(ma):
    f = TAP / ma / "kich-ban.txt"; loi, cau, san, nhac, bia = [], [], "Phố chính", [], None
    for i, d in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
        d = d.strip()
        if not d or d.startswith("#"): continue
        L0 = len(loi)
        if re.fullmatch(r"\[[^\]|]+\]", d): san = d[1:-1]; san in SAN or loi.append(f"không có bối cảnh {san}")
        elif d.startswith("nhac:"): t = d[5:].strip(); t in NHAC or loi.append(f"không có nhạc {t}"); nhac.append([len(cau), t])
        elif d.startswith("bia:"): p = d[4:].split(";"); bia = dict(cau=int(p[0]), dong1=p[1].strip(), dong2=p[2].strip() if len(p) > 2 else "")
        else:
            p = [x.strip() for x in d.split(" | ")]; c = dict(id=f"L{len(cau)+1:03d}", san=san, nv=[], do=[], hu=[], am=[])
            c["text"] = re.sub(r"\[\[([^|\]]*)\|[^\]]*\]\]", r"\1", p[0]); c["doc"] = re.sub(r"\[\[[^|\]]*\|([^\]]*)\]\]", r"\1", p[0]).replace("*", "")
            for q in p[1:]:
                m = re.match(r"(dk|[tcdhabq]):(.*)$", q, re.S)
                if not m: c["nv"] += [x for x in (dien_vien(y, loi) for y in re.split(r",\s+", q)) if x]; continue
                k, v = m.groups(); v = v.strip()
                if k == "t": c["to"] = v
                elif k == "c": c["cam"] = v.split("@")[0]; c["cam"] in CAM or loi.append(f"không có cỡ cảnh {v}"); "@" in v and c.update(caim=int(v.split("@")[1]))
                elif k == "dk": c["dk"] = v or "Phố còn nhiều luật lạ!"
                elif k == "q": x = v.split(";"); c["hoi"] = dict(hoi=x[0].strip(), a=x[1].strip() if len(x) > 2 else None, b=x[2].strip() if len(x) > 2 else None)
                elif k == "b": c["ban"] = nuoc_co(v, loi)
                elif k == "a":
                    for y in re.split(r",\s+", v):
                        t, _, s = y.partition("@"); t in TIENG or loi.append(f"không có tiếng {t}"); c["am"].append([t, float(s or 0)])
                elif k == "d":
                    for y in re.split(r",\s+(?=[^\d-])", v):
                        m = re.match(r"([^@#!]+)(?:@([-\d.,]+))?(?:#([\d.]+))?(?:!(\w+))?$", y)
                        if not m or m[1] not in DOX: loi.append(f"không có đạo cụ {y}"); continue
                        e = dict(ten=m[1]); q2 = so(m[2]) if m[2] else []; e.update(zip(("x", "z", "y", "ry"), q2))
                        if m[3]: e["k"] = float(m[3])
                        if m[4]: e["lam"] = m[4]; m[4] in LAMDO or loi.append(f"không có kiểu {m[4]}")
                        c["do"].append(e)
                elif k == "h":
                    for y in re.split(r",\s+(?=[^\d-])", v):
                        y, _, chu = y.partition("=")
                        m = re.match(r"(!)?([^@#!]+)(?:@([-\d.,]+))?(?:#([\d.]+))?(?:!(\d))?$", y.strip())
                        if not m or m[2] not in HU: loi.append(f"không có hiệu ứng {y}"); continue
                        e = dict(ten=m[2]); q2 = so(m[3]) if m[3] else []; e.update(zip(("x", "z", "y"), q2))
                        if m[1]: e["ca"] = 1
                        if chu: e["o"] = dict(chu=[z.strip() for z in chu.split("/")])
                        if m[4]: e["k"] = float(m[4])
                        if m[5]: e["ai"] = int(m[5])
                        c["hu"].append(e)
            cau.append({k: v for k, v in c.items() if v not in ([], None)})
        for j in range(L0, len(loi)): loi[j] = f"{ma}:{i}: {loi[j]}"
    n = sum(len(c["doc"].split()) for c in cau)
    if not bia: loi.append(f"{ma}: thiếu dòng bia")
    if not nhac: loi.append(f"{ma}: thiếu nhạc")
    return dict(ma=ma, cau=cau, nhac=nhac, bia=bia, chu=n), loi


def xep(k, dai, env=None, gian=None, dan=False):
    """Đặt giờ cho từng câu. dai[i] = độ dài giọng (giây, đã tăng tốc). Trả về tl.json của tập."""
    n, sn = len(dai), sum(c.get("san") != k["cau"][i - 1].get("san") for i, c in enumerate(k["cau"]) if i)
    nen = min(.44, max(.24, (152.5 - sum(dai) - .85 - sn * .12) / max(1, n - 1))) if dan else .28  # phim hơi ngắn thì nghỉ giữa câu dài thêm một chút
    t, C, S = .1, [], []
    for i, c in enumerate(k["cau"]):
        g = nen if not gian else gian[i]
        if c.get("san") != (k["cau"][i - 1].get("san") if i else None) and i: g += .12
        if i: t += g
        q = dict(c); q.pop("doc", None); q.pop("am", None); q["a"] = round(t, 3); t += dai[i]; q["b"] = round(t, 3); C.append(q)
        if c.get("ban"): q["ban"] = dict(c["ban"], t0=q["a"])
        if c.get("hoi"): q["hoi"] = dict(c["hoi"], t0=q["a"])
    # bàn cờ và câu hỏi kéo sang câu sau nếu câu sau viết b:= hoặc q:=
    DAI = -(-(t + .75) * 24 // 1) / 24
    S = [0.0] + [round(round((C[i]["a"] - .07) * 24) / 24, 4) for i in range(1, len(C))]
    for i, c in enumerate(C):
        ket = S[i + 1] if i + 1 < len(C) else DAI
        if "ban" in c:
            b = c["ban"]; n = len([q for q in b["di"] if q[2] >= 0]); d = ket - c["a"]; b["dai"] = round(d + .02, 3); j = 0
            for q in b["di"]:
                if q[2] < 0: q[2] = b["di"][b["di"].index(q) - 1][2]
                else: q[2] = round(.45 + (d - .9) * j / max(1, n), 2); j += 1
        if "hoi" in c: c["hoi"]["dai"] = round(ket - c["a"] + .1, 3)
    b = k["bia"]; cb = C[b["cau"] - 1]; kb = S[b["cau"]] if b["cau"] < len(C) else DAI
    return dict(ma=k["ma"], dao=1, dai=round(DAI, 4), fps=24, canh=S, cau=C, env=env or [0.35 if i % 7 < 4 else .1 for i in range(int(DAI * 24))], bia=dict(b, luc=round((S[b["cau"] - 1] + kb) / 2 + .1, 3)))


if __name__ == "__main__":
    thu = "--thu" in sys.argv; hong = 0
    for ma in [a for a in sys.argv[1:] if not a.startswith("--")]:
        k, loi = doc(ma)
        for x in loi: print("LỖI", x)
        hong += len(loi); d = TAP / ma
        (d / "loi.json").write_text(json.dumps([dict(id=c["id"], text=c["doc"]) for c in k["cau"]], ensure_ascii=False, indent=0), encoding="utf-8")
        (d / "canh.json").write_text(json.dumps(k, ensure_ascii=False), encoding="utf-8")
        dai = [max(.7, len(c["doc"].split()) / 5.45) for c in k["cau"]]; tl = xep(json.loads(json.dumps(k)), dai)
        if thu: (d / "tl.json").write_text(json.dumps(tl, ensure_ascii=False), encoding="utf-8")
        print(ma, len(k["cau"]), "câu", k["chu"], "chữ, ước", round(tl["dai"]), "giây", [(c["id"], c["ban"]["cuoi"]) for c in k["cau"] if "ban" in c and "cuoi" in c["ban"]])
    sys.exit(bool(hong))
