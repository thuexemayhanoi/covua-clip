"""Sinh tiêu đề, mô tả, thẻ, hashtag và lịch đăng cho 92 tập: python3 pho-sau-tu/matrix/lam_seo.py
Nguồn: PHO_SAU_TU_100_MATRIX.xlsx (tiêu đề khi đăng, từ khóa gợi ý, luật cờ thật, câu hỏi), seo-92.txt (tóm tắt viết riêng từng tập | thẻ tiếng Anh),
COVUA_SHORTS_60_MATRIX.xlsx sheet "Từ khóa" (126 từ khóa đo bằng vidIQ ngày 27/12/2026). Ra: tap/<MA>/dang.json và matrix/lich-92.csv."""
import csv, datetime as dt, json, re, unicodedata
from pathlib import Path
import openpyxl
D = Path(__file__).resolve().parent; G = D.parents[1]
S = lambda f, n: list(openpyxl.load_workbook(G / f, data_only=True, read_only=True)[n].iter_rows(values_only=True))
M = "PHO_SAU_TU_100_MATRIX.xlsx"; t = S(M, "100 tập"); T = {r[0]: dict(zip(t[0], r)) for r in t[1:]}; L = {r[0]: r for r in S(M, "Luật cờ thật")[1:]}
THU = [r[6] for r in S(M, "Lịch đăng")[1:]][8:]  # tám tập đầu đã hẹn từ trước
TK = {r[1]: r[2] for r in S("COVUA_SHORTS_60_MATRIX.xlsx", "Từ khóa")[1:]}
bo_dau = lambda s: unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D")).encode("ascii", "ignore").decode()
nhan = lambda s: "#" + "".join(w[:1].upper() + w[1:] for w in re.sub(r"[^0-9A-Za-z ]", " ", bo_dau(s)).split())

def lich(n, d=dt.date(2027, 1, 2)):
    """Thứ hai tới thứ sáu 15:45; thứ bảy, chủ nhật 9:00 và 18:45 (giờ Việt Nam)."""
    ra = []
    while len(ra) < n: ra += [f"{d} {h}" for h in (("09:00", "18:45") if d.weekday() > 4 else ("15:45",))]; d += dt.timedelta(1)
    return ra[:n]

NHOM = [(r"khai cuộc|Khai cuộc|Bẫy khai", ["khai cuộc cờ vua", "bẫy cờ vua"]), (r"[Tt]àn cuộc", ["tàn cuộc cờ vua", "cách thắng cờ vua"]), (r"Chiến thuật|chiến thuật", ["chiến thuật cờ vua", "các chiến thuật cờ vua"]), (r"Chiến lược", ["cờ vua chiến lược", "chiến thuật cờ vua"]), (r"Biến thể", ["biến thể cờ vua", "game cờ vua"]), (r"Lịch sử|Bảo tàng", ["lịch sử cờ vua", "chess history"]), (r"Toán", ["toán học và cờ vua", "câu đố cờ vua"]), (r"FIDE", ["luật cờ vua", "cờ vua cơ bản"])]

def the(ma, tk, en, nguon):
    """Thẻ: từ khóa của tập trước, rồi nhóm, rồi trụ của kênh; tổng dưới 480 ký tự kể cả ngoặc kép YouTube tự thêm."""
    nh = next((v for k, v in NHOM if re.search(k, nguon)), ["kiến thức cờ vua", "luật cờ vua"])
    ds = [tk, tk + " cờ vua" if "cờ" not in tk and len(tk) < 22 else "", bo_dau(tk), *[e.strip() for e in en.split(",")], *nh, "cờ vua", "co vua", "hoạt hình cờ vua", "cờ vua 3d", "phố sáu tư", "học cờ vua", "chơi cờ vua", "quân cờ biết nói", "hoạt hình hài", "chess animation", "chess"]
    ra, dai = [], 0
    for x in dict.fromkeys(x for x in ds if x):
        k = len(x) + (2 if " " in x else 0) + 1
        if dai + k <= 480: ra.append(x); dai += k
    return ra

def main():
    seo = {}
    for l in (D / "seo-92.txt").read_text(encoding="utf-8").splitlines(): m, a, b = l.split("|"); seo[m] = (a, b)
    assert len(THU) == 92 and set(THU) == set(seo); gio = lich(92); dong = []
    for i, (ma, g) in enumerate(zip(THU, gio), 1):
        d = T[ma]; tk = d["Từ khóa gợi ý"].split("\n")[0].strip(); that, nguon = L[ma][2].strip(), str(L[ma][3]); tom, en = seo[ma]; hoi = d["Câu hỏi bình luận"].strip()
        td = f"{d['Tiêu đề']} | Hoạt hình cờ vua"; assert len(td) <= 100, td
        ht = list(dict.fromkeys(["#CoVua", "#HoatHinhCoVua", nhan(tk), "#CoVua3D", "#PhoSauTu", "#Shorts"]))
        mo = f"{tom}\n\nLuật cờ vua thật ở cuối phim ({tk}): {that}\n\n{hoi} Bình luận cho cả phố biết nhé!\n\nPhố Sáu Tư là loạt phim hoạt hình 3D về những quân cờ vua biết nói: mỗi tập một luật lạ, cuối tập là một điều có thật trên bàn cờ. Đăng ký Cờ Vua 3D để xem tập tiếp theo.\n\n{' '.join(ht)}"
        j = dict(ma=ma, so=i, tieu_de=td, mo_ta=mo, the=the(ma, tk, en, nguon), hashtag=ht, tu_khoa_chinh=tk, tu_khoa_phu=[e.strip() for e in en.split(",")], binh_luan_ghim=f"{hoi} Ai chọn giống Tũn giơ tay nào!" if "Tũn" in tom else f"{hoi} Kể cho cả phố nghe với!", luat_that=that, nguon_luat=nguon,
                 doi_tuong="Không dành cho trẻ em", noi_dung_chinh_sua="Có khai (giọng đọc AI), như các tập đã hẹn trước", ngon_ngu="vi", danh_muc="Giáo dục (mặc định của kênh)", kenh="@chessgunner12 (Cờ Vua 3D)", lich_dang=f"{g} Asia/Ho_Chi_Minh", tep=dict(phim=f"{ma}.mp4", bia=f"{ma}.jpg", phu_de=f"{ma}.srt"))
        (D.parent / f"tap/{ma}/dang.json").write_text(json.dumps(j, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"); dong.append([i, ma, d["Tiêu đề"], g])
    with open(D / "lich-92.csv", "w", newline="", encoding="utf-8") as f: w = csv.writer(f); w.writerow(["so", "ma", "tieu_de", "gio_dang_viet_nam"]); w.writerows(dong)
    print(dong[0], dong[1], dong[4], dong[-1], sep="\n")

if __name__ == "__main__": main()
