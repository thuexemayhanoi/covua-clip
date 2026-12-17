# ANIMATION LIBRARY

Mã nguồn:
- `web/arena/js/clips.js`: các clip keyframe.
- `web/arena/js/choreo.js`: biên đạo theo nước đi.

Mọi chuyển động là **hàm thuần của thời gian t**: không dùng `requestAnimationFrame`, `Math.random` hay đồng hồ hệ thống. Vì vậy cùng episode luôn cho cùng khung hình, và render chia khúc ghép lại không lộ mối nối.

## Clip

| Nhóm | Clip | Thời lượng | Ghi chú |
|---|---|---|---|
| Người | idle | 2.4 s, lặp | thở, đổi trọng tâm, áo choàng đung đưa |
| | walk / run | chu kỳ | bước chân khớp quãng đường (STRIDE 1.4 m) |
| | alert | 0.8 s | khi Vua bị chiếu, hoặc nạn nhân sắp bị tấn công |
| | react | 0.8 s | lúc trúng đòn |
| | defeat | 1.2 s | quỳ gục |
| | victory | 1.2 s | quân chiếu hết, quân phong cấp |
| | yield | 1.6 s | Vua bị chiếu hết cúi đầu |
| Tấn công | attack_thrust (Tốt) | 1.0 s, impact 0.50 | đâm gladius |
| | attack_smash (Xe) | 1.0 s, impact 0.52 | búa bổ xuống |
| | attack_blast (Tượng) | 1.0 s, impact 0.50 | gậy phép phóng năng lượng, kèm hiệu ứng `blast` |
| | attack_lunge (Hậu) | 1.0 s, impact 0.50 | lao giáo |
| | attack_cleave (Vua) | 1.0 s, impact 0.52 | chém kiếm |
| Ngựa | idle, walk, run (phi), leap, attack_charge (impact 0.55), react, defeat, victory | | rider ngồi theo yên |

Xuất ra `THREE.AnimationClip` gồm QuaternionKeyframeTrack lấy mẫu 30 fps (`toAnimationClip`), đóng gói trong GLB của thư viện nhân vật.

## Biên đạo nước đi (`Choreographer`)

| Loại nước | Hành động |
|---|---|
| Đi thường | walk, hoặc run khi đi xa hơn 2.2 m |
| Mã | leap theo cung cao 1.05 m, không xuyên qua quân khác |
| Nhập thành | Vua đi; Xe đi vòng ra sau một làn để không xuyên qua Vua |
| Bắt quân / bắt tốt qua đường | 8 bước, xem bên dưới |
| Phong cấp | Tốt thu nhỏ và phát sáng, quân mới lớn lên và làm động tác victory |
| Phong cấp kèm bắt quân | bắt quân trước, biến hình ở 72% thời gian của nước |
| Chiếu | Vua bị chiếu làm động tác alert, ô Vua tô đỏ |
| Chiếu hết | Vua làm yield, quân chiếu hết làm victory |

### 8 bước bắt quân (`CAPTURE_STEPS`, tính theo tỉ lệ thời gian của nước)

1. Anticipation (0–0.10): quay mặt về mục tiêu.
2. Approach (0.10–0.35): tiến đến khoảng đánh; Mã nhảy.
3. Windup (0.35–0.47).
4. Strike (0.47–0.55).
5. Impact (0.55–0.60): tia lửa, nạn nhân bị đẩy lùi.
6. Reaction (0.60–0.68).
7. Defeat (0.66–0.86): nạn nhân quỳ, tan biến hẳn ở 0.85, bụi màu phe.
8. Occupy (0.86–1.00): kẻ tấn công bước vào đúng ô kết thúc theo biên bản. Nạn nhân đã biến mất trước bước này nên hai thân không xuyên nhau. Bản cũ (0.84, nạn nhân còn khoảng 40% độ đục) bị QA Vision của SH001 bắt lỗi.

Thời lượng nước bắt quân: 1.9 s, đạt yêu cầu 1–2 s. Khoảnh khắc quyết định kéo dài 4.2 s, đạt yêu cầu 3–6 s. Khoảnh khắc quyết định gồm: hy sinh, đòn đôi, xiên, chiếu hết, và nước được nhãn brilliant/great/blunder.

### 36 cặp tấn công

Có 6 loại kẻ tấn công × 6 loại nạn nhân. `pairParams(att, vic)` trả về bộ tham số riêng cho từng cặp:
- **reach:** khoảng cách đánh, bằng tầm vũ khí của kẻ tấn công cộng bán kính thân của nạn nhân. Ngựa to nên kẻ tấn công đứng xa hơn.
- **knock:** độ đẩy lùi, bằng trọng lượng vũ khí × khối lượng nạn nhân.
- **react:** cường độ phản ứng.

Clip đánh lấy theo kẻ tấn công. Phản ứng lấy theo nạn nhân: người hoặc ngựa.

Giới hạn hiện tại (ghi trung thực): 36 cặp khác nhau ở **tham số**, chưa có 36 clip keyframe viết tay riêng.

## Độ chính xác bàn cờ

Biên đạo chỉ đọc nước đi từ `episode.plies`, vốn được dựng lại bằng python-chess từ biên bản engine (`cinematic_engine/episode.py`, có assert toàn vẹn). Quân luôn kết thúc đúng ô theo biên bản. QA kiểm tra lại toàn bộ nước bằng `check_moves`.
