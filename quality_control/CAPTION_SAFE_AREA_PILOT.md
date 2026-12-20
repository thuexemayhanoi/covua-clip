# QA vùng an toàn phụ đề Cờ Vua 3D

Điểm xuất phát: `claude/affectionate-turing-kvsaek` commit `b38c7cc`. Mượn ý kiểm nhãn hai tỷ lệ từ Explainer Video, hiện thực riêng không lấy tài sản/footage. Canvas đo chữ và nét viền tại thời điểm vẽ. Đưa vào báo cáo riêng `caption_safe_area_diagnostic` (arena) hoặc `safe_area_diagnostic` (broadcast V3). Không thay layout, phụ đề, Stockfish, mũi tên bàn cờ, thời điểm hiện đáp án hay cổng release.

```sh
node --test web/shared/text-safe.test.mjs
python -m py_compile quality_control/qa.py quality_control/qa_v3.py quality_control/text_safe.py
```

Đã chạy fixture ngang/dọc: nhận ra chữ cắt, nhãn ngoài vùng và dòng bị bỏ. Không có dữ liệu render thật tại lúc tích hợp; vẫn cần kiểm video pilot. Ngưỡng là quy ước của repo, không phải bảo đảm giao diện từng thiết bị.

## P1: Không ghi đạt khi thiếu số đo

- Cả arena và Broadcast V3 ghi `captionExpected` cho mỗi khung. Khung được ghi rõ không có phụ đề (kể cả đầu/cuối hiệu ứng mờ ở mức trong suốt hoàn toàn) không làm thiếu dữ liệu.
- Thiếu trường, `null` không có cờ xác nhận, hoặc số đo thiếu/không đúng kiểu đều tính vào `unmeasured_frames`. Kết quả là `pass: null` nếu chưa thấy lỗi thật; nếu đã xác nhận chữ thiếu, bị cắt hoặc vượt lề thì trả `pass: false`, kể cả khi một số khung chưa đo được.
- `pass: true` cần ít nhất một khung đo đủ và không có khung thiếu số đo trong log cung cấp. Nếu ghép log cũ/mới mà có khung thiếu, dựng lại log của cùng phiên bản trước khi kết luận. Báo cáo không xác nhận các khung không có trong log hay bảo đảm chất lượng thiết bị.
- Kiểm thử cục bộ: 7 ca hồi quy Python (xác nhận bản cũ thất bại; bản sửa đạt toàn bộ), kiểm cú pháp 3 tệp JS đã đổi và kiểm thử Node có sẵn. Chưa dựng lại 15 ảnh Chromium của Work; giữ nguyên bố cục và các lỗi hình học cũ, không đổi cổng phát hành.

```sh
python -m unittest discover -s tests -p 'test_caption_safe_area.py' -v
node --test web/shared/text-safe.test.mjs
```
