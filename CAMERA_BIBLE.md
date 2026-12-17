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
- `establishing` dài tối đa 6 s ở video dài; phần còn lại của intro dùng `broadcast_white`. Ở EP001 bản đầu, establishing kéo dài 18 s và kéo độ phủ bàn cờ xuống 84,8%.

### Luật cho video ngắn (Shorts 9:16 và trailer dưới 75 s)

Lần QA đầu của SH001 đo được độ phủ 64,5% và Vision chấm 7,2. Trong 1 phút, mỗi shot không có bàn cờ chiếm tỉ trọng lớn, nên `episode.auto_shots` dùng luật riêng khi `aspect == "9:16"` hoặc `duration < 75`:
- `establishing` tối đa 2,5 s.
- Chiếu hết: `dolly_in` → `king_close` 1,8 s → `orbit`. Không dùng `crowd_sweep`.
- Bắt quân quyết định: `dolly_in` đến `t1 + 0.3`, rồi trở lại `broadcast`.
- Bắt quân thường và nước Mã: không dùng `capture_close`/`follow`. Bàn cờ phải luôn đọc được.
- Chiếu (chưa hết): chỉ `broadcast_white`, không cắt sang `king_close`.

Ước tính độ phủ sau khi đổi luật (tính từ lịch shot, chưa phải số đo khi render): SH001 89,1%, SH002 90,8%, SH007 86,7%, TRAILER01 88,4% (bản trước 59,8%). Số đo thật lấy từ QA khi render xong.

### HUD dọc

- Thanh eval đặt dưới plate tên, lệch khỏi mép trên bàn cờ để không che chữ cột a–h. Nhãn eval là chip riêng.
- Khay quân bị bắt nằm cạnh plate tên, tự co theo bề ngang.
- Tiêu đề có dải gradient tối phía sau, không đè lên đuốc hay khán đài.
- Ký hiệu tọa độ là 32 sprite đứng (luôn quay về máy quay, không bị tone map hay sương mù), thay cho chữ in trên khung bàn.

## Đo độ phủ bàn cờ (mục tiêu 85–90% thời lượng)

Mỗi khung, `boardCoverage()` chiếu lưới 9×9 điểm của bàn cờ lên màn hình và trả về:
- **inside:** tỉ lệ điểm nằm trong khung hình.
- **area:** diện tích bàn trên màn hình.

Một khung được tính là *đọc được* khi `inside ≥ 0.5` và `area ≥ 0.08`. Renderer ghi chỉ số này cho mọi khung vào `work/render/<EP>/seg_*.jsonl`. QA (`quality_control/qa.py::check_board`) tính tỉ lệ trên toàn video và FAIL nếu dưới 85%. Kết quả đo thật của từng video nằm trong QA_REPORT.md.
