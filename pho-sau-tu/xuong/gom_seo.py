#!/usr/bin/env python3
"""gom_seo.py: gom bộ SEO của loạt Phố Sáu Tư (92 phim trong matrix/lich-92.csv) vào pho-sau-tu/seo/.

Mỗi phim ba tệp: MA.json (tiêu đề, mô tả, thẻ, hashtag, từ khóa, giờ đăng), MA.srt (phụ đề), MA.jpg (ảnh bìa).
Kèm bang-seo.csv để xem nhanh. Nguồn gốc là tap/MA/dang.json và work/pst/MA; sửa ở nguồn rồi chạy lại, đừng sửa tay trong seo/.
"""
import csv, json, re, shutil
from pathlib import Path

D = Path(__file__).resolve().parent.parent
SEO, VIEC = D / "seo", D.parent / "work/pst"
CAM = re.compile("hải" + r"\s+" + "đăng", re.I)   # tên giọng không được xuất hiện

def main():
    SEO.mkdir(exist_ok=True)
    hen = {r["ma"]: r["id_youtube"] for r in csv.DictReader(open(D / "matrix/da-hen.csv", encoding="utf-8"))}
    lich = list(csv.DictReader(open(D / "matrix/lich-92.csv", encoding="utf-8-sig")))
    dong, thieu = [], []
    for r in lich:
        m = r["ma"]; s = json.loads((D / f"tap/{m}/dang.json").read_text(encoding="utf-8"))
        srt = (VIEC / m / f"{m}.srt")
        assert s["ma"] == m and len(s["tieu_de"]) <= 100 and len(s["mo_ta"]) <= 5000 and len(",".join(s["the"])) <= 500, m
        (SEO / f"{m}.json").write_text(json.dumps(s, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        for t in (srt, VIEC / m / f"{m}.jpg"):
            if t.exists(): shutil.copyfile(t, SEO / t.name)
            elif not (SEO / t.name).exists(): thieu.append(t.name)
        chu = json.dumps(s, ensure_ascii=False) + ((SEO / f"{m}.srt").read_text(encoding="utf-8") if (SEO / f"{m}.srt").exists() else "")
        assert not CAM.search(chu), f"{m}: có tên giọng đọc"
        dong.append([s["so"], m, s["lich_dang"].split(" Asia")[0], s["tieu_de"], s["tu_khoa_chinh"], "; ".join(s["tu_khoa_phu"]), ", ".join(s["the"]),
                     " ".join(s["hashtag"]), s["mo_ta"], s["binh_luan_ghim"], hen.get(m, "")])
    with open(SEO / "bang-seo.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["thứ tự", "mã", "giờ đăng (VN)", "tiêu đề", "từ khóa chính", "từ khóa phụ", "thẻ", "hashtag", "mô tả", "bình luận ghim", "id YouTube"]); w.writerows(dong)
    print(len(dong), "phim; thiếu:", " ".join(thieu) or "không")

if __name__ == "__main__": main()
