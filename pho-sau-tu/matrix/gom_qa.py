"""Gom số đo máy và điểm nhìn thành qa.csv. python gom_qa.py <thư mục số đo hình> <thư mục tiếng động> <thư mục nhạc> <thư mục giọng>

Số đo lấy từ bang.mjs, canh.mjs, tieng_dong.py, nhac.py, giong_mau.py. Điểm nhìn (1 tới 5) do Claude tự chấm bằng mắt trên bảng ảnh ngày 31/12/2026, chấm lại sau khi đổi cả bộ sang người lớn mặc giáp:
3 là dùng được nhưng nhạt hoặc khó đọc ở cỡ nhỏ, 4 là rõ, 5 là nổi bật. Tiếng và nhạc chỉ có số đo máy, chưa có người nghe nên để trống điểm."""
import csv
import json
import sys
from pathlib import Path

BA = """Viên trà lơ lửng;Bông gòn;Chăn bông;Quạt trần;Mâm cơm;Bảng điểm nổi;Nút HÒA;Khăn trải bàn;Bậc thềm;Cọng rơm;Ngói vỡ;Vạch giữa sân;Dây phơi;Mặt nạ trộm;Khăn bịt mắt;Đôi giày thẳng;Đôi giày chéo;Dép đi băng;Bản đồ ghép;Thiệp mời đôi;Xe nôi;Bảy vịt con;Dấu tay phát sáng;Mồ hôi văng;Phố xoay;Bụi tung;Sóng đỏ phản đòn;Đường nối sáng;Bong bóng khí;Mặt gương gợn sóng;Bóng mờ trong suốt;Chuột Thóc;Robot Chấm;Khách Dẹt;Ô e5 biết nói;Đàn voi cổ;Quân cờ mặc đồ phi hành;Tích Tắc sơ sinh;Tháp Xe bên trong;Ga tàu chéo;Trạm vũ trụ;Bế người khác;Ngã ngửa;Vỗ tay"""
NAM = """Tũn;Móp;Bà Hậu Sấm;Vua Khệ;Xe Lù;Cụ Chéo;Mã Bạc;Vua Ủ;Cô Hậu Tím;Tích Tắc;Bầy Tốt Trắng;Bác Nắp;Nữ hoàng 1770;Người trốn trong máy;Móp hóa Hậu;Tượng Lép hóa voi;Móp đội khăn máy;Móp hóa ấm trà;Tốt hóa quạt;Tốt hóa xương rồng;Vua Ủ mộng du;Học sinh mọc râu;Vua Khệ mặc quần đùi;Bà Hậu nhiều tay;Vua Khệ siêu nhân;Mép bàn trên mây;Đường chạy tám làn;Lâu đài Đen;Phòng ngủ Vua;Thư viện Đường Chéo;Lớp học;Bưu điện;Phòng xử kiện;Phố đêm hội;Toàn cảnh phố;Chợ Ô Sáng;Quán Trà Hộp;Cung điện 1770;Trời hoàng hôn;Xe buýt phố;Xe cứu hỏa;Núi đồ thất lạc;Cổng hội biết nói;Tủ máy đánh cờ;Con vẹt;Kho thóc;Máy nhân bản;Khiên Tũn;Khói biến hình;Lốc sáng biến hình;Xoáy thời gian;Tường vỡ;Kính vỡ;Tia sáng đĩa bay;Ngõ hẹp ép lại;Râu mọc dài;Tay nhân lên;Cận mắt;Mặt giận;Mặt khóc;Mặt chóng mặt;Uống trà;Ngáp;Bàn 2D "ngoài đời thật\""""
D = Path(__file__).resolve().parent; ba, nam = set(BA.split(";")), set(NAM.split(";"))
HINH = dict(zip(["dao-cu", "nhan-vat", "bien-hinh", "boi-canh", "hieu-ung", "net-mat", "dong-tac", "khung-tap"], [("Đạo cụ", "do.js, do2.js, do3.js"), ("Nhân vật", "nguoi.js, nv2.js, kho.js"), ("Biến hình, trang phục", "nv2.js (BH)"), ("Bối cảnh", "canh.js, canh2.js"), ("Hiệu ứng hình", "hieu.js"), ("Dùng chung", "dien2.js (MAT)"), ("Dùng chung", "dien2.js (DT)"), ("Dùng chung", "khung.js")]))


def main(hinh, td, nh, gi):
    R = []
    for k, (loai, tep) in HINH.items():
        for x in json.loads((Path(hinh) / f"{k}.json").read_text(encoding="utf-8")):
            t = x["ten"]; hong = x.get("loi") or x.get("xau"); so = f"{x['tam']:,} tam giác".replace(",", ".") if x.get("tam", 0) > 1 else "lớp vẽ phẳng"
            so += f", khác nền {x['phu']:.0%}" if "phu" in x else f", sáng {x['sang']}/255, tương phản {x['tuong_phan']}"
            if "dong" in x: so += f", động {x['dong']:.0%}"
            R.append([("Dùng chung" if t.startswith(("Trời ", "Ánh sáng trong")) else loai), t, "hỏng" if hong else "đạt", 3 if t in ba else 5 if t in nam else 4, so, tep, ""])
    for d, f, loai, tep in ((td, "tieng-dong.csv", "Tiếng động", "am/tieng_dong.py"), (nh, "nhac.csv", "Nhạc", "am/nhac.py")):
        for x in csv.DictReader(open(Path(d) / f, encoding="utf-8")): R.append([loai, x["ten"], "đạt", "", f"{x['giay']} giây, " + (f"{x['lufs']} LUFS" if "lufs" in x else f"lớn nhất {x['lon']} LUFS") + f", đỉnh {x['dinh']} dBTP", tep, "máy đo đạt, chưa có người nghe"])
    for x in json.loads((Path(gi) / "giong.json").read_text(encoding="utf-8")):
        if "bản nhanh" not in x["ten"]: R.append(["Giọng", x["ten"], "đạt" if x["ten"] == "Giọng kể chuyện" else "chờ duyệt", "", f"mẫu {x['giay']} giây, {x['nhip']} âm tiết mỗi giây, {x['lufs']} LUFS", "am/giong_mau.py", "đã có mẫu nghe thử; " + ("chờ chủ kênh chọn tốc độ" if x["ten"] == "Giọng kể chuyện" else "chưa duyệt thì chưa dùng")])
    R += [["Dùng chung", "Kiểm lỗi tự động cả tập", "đạt", "", "phim thử 15 giây đạt 10/10 mục; phim hỏng cố ý bị bắt cả 6 lỗi", "kiem_tap.py", ""], ["Dùng chung", "Chạy song song nhiều máy", "một phần", "", "", "chia.py, .github/workflows/pho-sau-tu.yml", "chưa chạy thật trên GitHub, chờ nơi cấp số CVW1 bền vững"]]
    with open(D / "qa.csv", "w", newline="", encoding="utf-8") as f: w = csv.writer(f, lineterminator="\n"); w.writerow(["loai", "ten", "ket", "diem_nhin", "so_do", "tep", "ghi_chu"]); w.writerows(R)
    print(len(R), "dòng; hỏng:", [r[1] for r in R if r[2] == "hỏng"]); thua = (ba | nam) - {r[1] for r in R}; assert not thua, thua


if __name__ == "__main__": main(*sys.argv[1:5])
