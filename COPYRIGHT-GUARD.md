# COPYRIGHT-GUARD – cờ vua (CVW1)

Cổng dấu bản quyền pixel chạy CPU, được port từ module XQW1 của repo cờ tướng (cùng chủ repo). Cờ vua dùng magic CVW1, lưới xáo độc lập và mã **CV-00000001**, CV-00000002…; không trùng mã XQ của cờ tướng. Không phụ thuộc GPU/AI API. Chỉ dùng cho video tự sản xuất hoặc có quyền đánh dấu. Không phải Content ID/C2PA, không phải chữ ký số.

## Cấu hình riêng (không đưa lên repo công khai)
Dùng đúng file `copyright-owner.local.json` chủ repo đã cung cấp ở dự án cờ tướng, đặt tại gốc repo cờ vua hoặc trỏ biến môi trường `CV_COPYRIGHT_CONFIG` tới file đó. Cấu trúc:
```json
{"owner":"Tên chủ sở hữu UTF-8 (tối đa 32 byte)","phone":"0000000000"}
```
Không dùng số mẫu cho sản xuất. Tên và số điện thoại thật nằm trong payload pixel, không in lên khung hình hoặc cấu hình Git. Người có bộ giải mã có thể đọc số đó, nên không xem nó là bí mật trong video phát hành.

Giữ registry `out/copyright-chess/registry.sqlite3` liên tục trên cùng máy hoặc đặt `CV_COPYRIGHT_REGISTRY` tới nơi lưu bền vững. **Không tạo mới registry mỗi phiên/runner**; bảo vệ và sao lưu, hoặc dùng một nơi cấp số tập trung. Mỗi lần đánh dấu cấp mã mới, lỗi có thể bỏ số (không tái dùng). Giữ MP4 gốc, kịch bản, nguồn, ledger, ngày phát hành và sidecar riêng. Không commit config, registry hoặc sidecar chứa thông tin cá nhân.

### Sản xuất
- `studio.py autopilot`, `studio.py short`, `studio.py render`: V1/V2 bảo vệ ở cuối mux trước QA; Autopilot kiểm cả hash/ledger rồi mới tiếp tục.
- `python -m cinematic_engine.v3_render --ep <EP>`: V3/V3.1 đánh dấu sau ghép bảng, 3D, lời bình, âm thanh và phụ đề.
- `python -m cinematic_engine.v3_sample ...`: mẫu MP4 có watermark; ảnh review không cần watermark.
- Các segment/layer tạm vẫn giữ khả năng resume, không nhúng lặp. Phụ đề mov_text và audio AAC được stream-copy ở bước watermark; không thay TTS, kỳ phổ, engine hoặc timeline có chủ ý. Bước này mã hóa lại video và có thể thêm chi phí CPU; chưa đo thời gian trên tập dài thật.
- Không ghi đè video cũ. Nếu render lại, dùng tên/ID đầu ra mới. Video cũ giữ nguyên; muốn bảo vệ một bản sao dùng:
  `python -m copyright_guard mark old.mp4 out/marked.mp4` (video CFR, timestamp đầu từ 0; xem QA hình/tiếng/trình tự mới trước khi phát hành).
- GitHub Actions render.yml hiện dùng runner tạm thời, chưa có config/registry bền vững. Không chạy nhánh này trên runner đó khi chưa triển khai cấp số an toàn; dùng máy render có config/registry trước. Không upload config hay registry dưới dạng artifact. Không tự đăng.

### Đọc video nghi sao chép
```bash
python -m copyright_guard decode suspect.mp4
python -m copyright_guard lookup CV-00000001
python -m copyright_guard compare suspect.mp4
```
AI agent có thể chạy các lệnh này rồi đọc JSON. ChatGPT/Claude/YouTube không mặc nhiên nhận ra CVW1, không tự cảnh báo khi ai xóa dấu. `compare` trả sự khớp payload/ledger, hash file, và dHash frame (vị trí đồng nhất; không đáng tin nếu cắt/đổi timeline). Chỉ có ý nghĩa hỗ trợ đối chiếu.

### QA
`OPENBLAS_NUM_THREADS=1 python -m unittest -v tests.test_copyright_guard`

Module lượng tử hệ số mẫu cosin của độ sáng, lặp bit trên lưới chuẩn hóa và nhiều frame, chứa tên/điện thoại/ID với CRC32 để bác kết quả hỏng. Test fixture dọc/ngang H.264 CRF19, giảm nửa kích thước + CRF28, từ chối clip sạch, kiểm mã tăng và không sửa nguồn. Có test luồng V2 với segment có sẵn, ghép V3 thật bằng fixture FFmpeg và đối chiếu packet hash/timestamp audio/subtitle trước/sau. Đã chạy 4/4 test watermark/luồng mux PASS; kiểm riêng cấu hình thật giải mã đúng (không in danh tính ra log). Các test này không thay cho QA phim trường hoặc upload/download YouTube.

Các giới hạn: không bảo đảm hoàn toàn vô hình trên nền phẳng, không bảo đảm qua VP9/AV1, crop, mirror, tái dựng bằng AI hoặc cố phá watermark. CRC phát hiện lỗi nhưng không chống giả mạo có chủ ý. Dữ liệu pixel, ledger và SHA/dHash chỉ hỗ trợ cùng ngày đăng, bản gốc, nguồn/kịch bản độc lập; không tự khẳng định vi phạm bản quyền hoặc quyền đối với kỳ phổ lịch sử. 
