# CAMERA BIBLE

Mã nguồn:
- `web/arena/js/camera.js`: `CameraDirector` và 13 `SHOT_TYPES`.
- `cinematic_engine/episode.py`: `auto_shots`, lập lịch shot theo nước đi.

## 13 loại shot

| Shot | Mô tả | Thấy bàn cờ |
|---|---|---|
| establishing | Toàn cảnh đấu trường, cẩu máy hạ dần (mở đầu) | không |
| broadcast_white | Góc cao 3/4 phía Trắng (shot chủ đạo) | có |
| broadcast_black | Góc cao 3/4 phía Đen | có |
| top_down | Nhìn thẳng từ trên, đọc chiến thuật | có |
| side_a / side_h | Góc cao bên cánh Hậu / cánh Vua | có |
| follow | Bám theo quân đang đi | có |
| capture_close | Cận trung cảnh ô ăn quân | có |
| dolly_in | Đẩy máy vào ô then chốt | có |
| orbit | Quỹ đạo chậm quanh bàn (kết thúc, chờ lời bình) | có |
| low_hero | Góc thấp anh hùng (khoảnh khắc quyết định) | không |
| king_close | Cận cảnh Vua khi chiếu / chiếu hết | không |
| crowd_sweep | Lia khán đài | không |

## Quy tắc lập lịch

- Mỗi nước có một shot chính có bàn cờ. Nước bắt quân dùng `capture_close` hoặc `follow`. Nước quyết định thêm `low_hero` hoặc `king_close` ngắn rồi trở lại shot có bàn cờ.
- Ô đi và ô đến luôn được tô màu phe. Mũi tên nước đi xuất hiện 0.6 s trước khi quân di chuyển. Khi phân tích, mũi tên PV có màu cyan/cam.
- Portrait 9:16 (Shorts) dùng fov gốc 64° để bàn cờ lấp đầy chiều ngang; landscape dùng 36°.
- Rung máy tất định (hash theo t), chỉ dùng ở impact của khoảnh khắc quyết định.

## Đo độ phủ bàn cờ (mục tiêu 85–90% thời lượng)

Mỗi khung, `boardCoverage()` chiếu lưới 9×9 điểm của bàn cờ lên màn hình và trả về:
- **inside:** tỉ lệ điểm nằm trong khung hình.
- **area:** diện tích bàn trên màn hình.

Một khung được tính là *đọc được* khi `inside ≥ 0.5` và `area ≥ 0.08`. Renderer ghi chỉ số này cho mọi khung vào `work/render/<EP>/seg_*.jsonl`. QA (`quality_control/qa.py::check_board`) tính tỉ lệ trên toàn video và FAIL nếu dưới 85%. Kết quả đo thật của từng video nằm trong QA_REPORT.md.
