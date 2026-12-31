# Phố Sáu Tư: hoạt hình quân cờ vua, 100 Shorts

Loạt Shorts dọc 9:16, mỗi tập 2:30 tới 2:50. Mỗi tập lấy một luật cờ vua có thật làm "luật lạ" của thành phố.

| Ở đâu | Có gì |
|---|---|
| [`PHO_SAU_TU_100_MATRIX.xlsx`](../PHO_SAU_TU_100_MATRIX.xlsx) | 100 tập, lịch đăng 50 ngày, 740 tài sản, luật cờ thật, trang kiểm lặp |
| [`LENH-LAM-PHIM.md`](LENH-LAM-PHIM.md) | Lệnh đầy đủ cho AI/agent nhận việc làm 100 phim |
| `matrix/` | Nguồn chữ của bảng Excel, tiến độ từng phim (`tien-do.csv`), kết quả kiểm từng món (`qa.csv`) và mã sinh bảng |
| `xuong/` | Kho tài sản hình và tiếng, đoạn thử 15 giây (three.js, chạy bằng CPU) |
| `bang/` | Bảng ảnh của mọi món, dùng để tìm món và kiểm bằng mắt |
| `anh/` | Bốn ảnh xem thử |

![Dàn nhân vật chính](anh/03-dan-nhan-vat.jpg)

## Kho tài sản (31/12/2026)

731 trên 740 món đã có. 8 món là giọng riêng cho nhân vật, chờ chủ kênh duyệt; 1 món (dựng song song nhiều máy) đã viết nhưng chưa chạy thật trên GitHub.

| Loại | Số món | Mã | Bảng |
|---|---|---|---|
| Đạo cụ | 252 | `do.js`, `do2.js`, `do3.js` | `bang/dao-cu-*.jpg` |
| Nhân vật | 31 | `nguoi.js`, `nv2.js`, vật liệu và khối chung ở `nen.js` | `bang/nhan-vat-1.jpg` |
| Biến hình, trang phục | 36 | `nv2.js` | `bang/bien-hinh-1.jpg` |
| Bối cảnh; trời, ánh sáng | 32; 4 kiểu mới | `canh.js`, `canh2.js` | `bang/boi-canh-*.jpg` |
| Hiệu ứng | 128 | `hieu.js` | `bang/hieu-ung-*.jpg` |
| Nét mặt, động tác | 14, 28 | `dien2.js` | `bang/net-mat-1.jpg`, `bang/dong-tac-1.jpg` |
| Khung tập, câu hỏi, đăng ký, bìa | 5 | `khung.js` | `bang/khung-tap-1.jpg` |
| Tiếng động | 149 | `am/tieng_dong.py` | `bang/tieng-dong-pho-am.jpg` |
| Nhạc | 13 | `am/nhac.py` | `bang/nhac-pho-am.jpg` |

### Nhân vật

Người lớn hình dáng cứng cáp, mỗi vai mang dấu hiệu của quân cờ mình: Tốt đội mũ tròn có núm, Xe mặc giáp tấm đai gạch và mũ hình tháp, Mã đội mũ đầu ngựa, Tượng đội mũ nhọn có rãnh chéo, Hậu mặc giáp vàng và vương miện nhiều đỉnh, Vua áo choàng lông và vương miện có chữ thập. Phe Trắng màu ngà, đỏ, bạc; phe Đen màu tím, than, đồng. Thiết kế riêng, không lấy từ bộ nhân vật của kênh khác.

Gọi `tot('w', {...})`, `vua`, `hau`, `xe`, `tuong`, `ma`, `dongHo`. Tùy chọn hay dùng: `mu:0` bỏ mũ, `hoi:1` không tóc mái (khi đội mũ khác), `thuong` mặc áo dân thường, `guong:'w'` giữ mặt khi đổi phe, `dan:số` đổi mặt cho lính trong đám đông, `toc`, `rau`, `ria`, `chanT`/`chanP` đặt chân.

Mọi món gọi bằng đúng tên trong Excel, ví dụ `DO['Bánh mì']()`, `HU['Kính vỡ'](.5)`, `DT['Rơi từ trên xuống'](giây)`, `CANH2['Lớp học'](scene)`.

**Đã kiểm gì.** Máy đo từng món hình: có dựng được không, số tam giác, có hiện rõ trên nền không, hiệu ứng có chuyển động không. Máy đo từng tiếng: độ dài, độ lớn, đỉnh, cắt đỉnh, tiếng trùng nhau. Điểm nhìn từ 1 tới 5 trong Excel do Claude tự chấm trên bảng ảnh. **Tiếng động và nhạc chưa có người nghe.**

```sh
cd pho-sau-tu/xuong && npm ci
node bang.mjs "Đạo cụ" /tmp/bang                       # bảng ảnh một loại, thêm --ten="Bánh mì;Đèn dầu" để chụp vài món
node canh.mjs /tmp/bang --ten="Lớp học"                # ảnh bối cảnh
python am/tieng_dong.py ../../work/pho-sau-tu/tieng-dong   # 149 tiếng, tệp WAV không để trong repo
python am/nhac.py ../../work/pho-sau-tu/nhac               # 13 bài
python am/giong_mau.py ../../work/pho-sau-tu/giong         # mẫu giọng, cần tts/setup_voice.sh
python kiem_tap.py tap.mp4 --ra kiem.json              # kiểm lỗi cả tập
```

**Dựng nhiều máy:** `.github/workflows/pho-sau-tu.yml` chia khung cho nhiều máy của GitHub, ghép lại rồi kiểm. Chỉ chạy tay, và **chưa chạy thật lần nào**: máy GitHub là máy tạm, chưa có nơi cấp số CVW1 bền vững nên chờ chủ repo cho phép. Bản ra chưa có tiếng, chưa đóng dấu.

## Sinh lại bảng Excel

```sh
python pho-sau-tu/matrix/lam_excel.py
```

Nội dung tập nằm ở `matrix/tap.txt` (mỗi dòng một tập), câu luật thật ở `matrix/that.txt`, tài sản ở `matrix/tai.py`, trạng thái hiện tại và số đo ở `matrix/qa.csv` (sinh bằng `gom_qa.py`). Tiến độ từng phim ghi ở `matrix/tien-do.csv`. Sinh lại sẽ ghi đè những gì sửa tay trong Excel. Bảng vừa sinh chưa có số tính sẵn: mở bằng Excel hay LibreOffice rồi lưu lại một lần.

## Chụp ảnh, quay thử

```sh
cd pho-sau-tu/xuong && npm ci
node chup.mjs pho 720 900 24 pho.png        # cảnh: thu, dan, pho, tun, hoi
node quay.mjs 1080 1920 12 khung het        # các khung của đoạn thử, cần am/tl.json (đã kèm)
```

`am/tieng.py` tổng hợp nhạc và tiếng động của đoạn thử. Nó cần tệp giọng ở `am/g/` và mốc chữ ở `am/giong/words.json`, không kèm trong repo.

## Quy ước

- Kênh dành cho người lớn: khi đăng chọn "Không dành cho trẻ em", không bật giới hạn 18+. Chuyện, lời thoại và câu đùa hợp người lớn; không có cảnh lớp học trẻ em (lớp trong phố là lớp buổi tối cho lính mới).
- Giọng kể là giọng kênh trong `config/default.json`. Đoạn thử 15 giây đã thu lại bằng giọng này (31/12/2026), kể cả câu của Móp. Tốc độ đọc khoảng 1,3 lần là yêu cầu của chủ kênh ngày 30/12/2026 cho riêng loạt này.
- Giọng riêng cho nhân vật và mức tốc độ cụ thể: chờ chủ kênh duyệt.
- Đồ mượn từ `bi-video` và `bong` có mã trong Excel; đổi vật liệu cho hợp phố cờ trước khi dùng.
- Điểm từng tập do Claude tự chấm, chưa có số đo từ người xem.
