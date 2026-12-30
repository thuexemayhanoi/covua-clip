# Phố Sáu Tư: hoạt hình quân cờ vua, 100 Shorts

Loạt Shorts dọc 9:16, mỗi tập 2:30 tới 2:50. Mỗi tập lấy một luật cờ vua có thật làm "luật lạ" của thành phố.

| Ở đâu | Có gì |
|---|---|
| [`PHO_SAU_TU_100_MATRIX.xlsx`](../PHO_SAU_TU_100_MATRIX.xlsx) | 100 tập, lịch làm 9 đợt, 740 tài sản, luật cờ thật, trang kiểm lặp |
| `matrix/` | Nguồn chữ của bảng Excel và mã sinh bảng |
| `xuong/` | Mã dựng thành phố, 12 nhân vật và đoạn thử 15 giây (three.js, chạy bằng CPU) |
| `anh/` | Bốn ảnh xem thử |

![Toàn cảnh Phố Sáu Tư](anh/01-pho-sau-tu.jpg)

## Sinh lại bảng Excel

```sh
python pho-sau-tu/matrix/lam_excel.py
```

Nội dung tập nằm ở `matrix/tap.txt` (mỗi dòng một tập), câu luật thật ở `matrix/that.txt`, tài sản ở `matrix/tai.py`. Sinh lại sẽ ghi đè tiến độ và trạng thái đã sửa tay trong Excel. Bảng vừa sinh chưa có số tính sẵn: mở bằng Excel hay LibreOffice rồi lưu lại một lần.

## Chụp ảnh, quay thử

```sh
cd pho-sau-tu/xuong && npm ci
node chup.mjs pho 720 900 24 pho.png        # cảnh: thu, dan, pho, tun, hoi
node quay.mjs 1080 1920 12 khung het        # các khung của đoạn thử, cần am/tl.json (đã kèm)
```

`am/tieng.py` tổng hợp nhạc và tiếng động của đoạn thử. Nó cần tệp giọng ở `am/g/` và mốc chữ ở `am/giong/words.json`, không kèm trong repo.

## Quy ước

- Giọng kể là giọng kênh trong `config/default.json`. Đoạn thử 15 giây dùng giọng khác, khi làm thật phải thu lại. Tốc độ đọc khoảng 1,3 lần là yêu cầu của chủ kênh ngày 30/12/2026 cho riêng loạt này.
- Giọng riêng cho nhân vật và mức tốc độ cụ thể: chờ chủ kênh duyệt.
- Đồ mượn từ `bi-video` và `bong` có mã trong Excel; đổi vật liệu cho hợp phố cờ trước khi dùng.
- Điểm từng tập do Claude tự chấm, chưa có số đo từ người xem.
