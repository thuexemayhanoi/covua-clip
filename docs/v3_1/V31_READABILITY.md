# V3.1 — Bàn cờ 2D dễ đọc trên điện thoại

Trạng thái: **CHỜ CHỦ REPO CHỌN MÀU** (A, B hoặc C). Chưa render hàng loạt.
V3 vẫn giữ nguyên để rollback: `ui_version: "3"`, theme `emerald`. Đường V3 render ra JPEG giống hệt từng byte so với mã trước V3.1 (đã kiểm 4 cảnh).

Số liệu sinh từ `python -m quality_control.board_readability --ep V3EP003 --out docs/v3_1`
và nằm ở `evidence/qa/V31_board_readability.json`. Công cụ không dùng AI Vision.
Các bảng dưới chép từ file đó.

## Những gì đã đổi (chỉ khi `ui_version = "3.1"`)

| Hạng mục | V3 | V3.1 |
|---|---|---|
| Bàn cờ | 784 px, ô 98 px | 840 px, ô 105 px (diện tích +14,8%), vẫn vuông tuyệt đối |
| Mặt ô | vân gỗ, khung trang trí, tọa độ ngoài bàn | màu phẳng, viền 4 px, tọa độ nhỏ nằm trong ô góc, vẽ dưới quân |
| Quân | bộ quân V3, viền mảnh, quân đen viền vàng | bộ quân vẽ mới, đầy đặn hơn. Quân trắng viền đen 7 đơn vị. Quân đen có viền sáng (A: 8, B/C: 5) |
| Ô đi / ô đến | cùng màu vàng | ô đi: vàng nhạt, viền nét đứt. Ô đến: vàng đậm, viền liền |
| Mũi tên | vẽ đè lên quân | vẽ **dưới** quân, đầu mũi tên dừng trước tâm ô đích |
| Chiếu / nổi bật | | chiếu: đỏ `#e5342f`; nước nổi bật: vàng `#f2c230` |
| Bảng phải | có khối tên hai kỳ thủ | bỏ khối tên (đã có ở hai dải trên/dưới bàn cờ) |
| Dải kỳ thủ | | rộng bằng bàn cờ: nhãn TRẮNG/ĐEN, tên, quân bị bắt, chênh lệch quân, ĐẾN LƯỢT |

Không đổi: engine, biên bản ván, giọng đọc, logic chiến đấu 3D, dòng thời gian nước đi (2D và 3D dùng chung sự kiện).

## Cách đo

- **Kích thước**: chiều cao và diện tích quân, tính theo phần trăm ô, đã gồm viền, đo ở 1080p.
- **Tương phản bảng màu**: tỉ lệ WCAG giữa màu thân và màu viền của quân với từng màu ô. Đây là chính màu được vẽ, đọc từ `web/broadcast/themes31.json`.
- **Tương phản điểm ảnh sau khi thu nhỏ**: chỉ tính các điểm ảnh quân chiếm. Lấy bằng cách trừ ảnh bàn có quân cho ảnh cùng bàn không quân, rồi thu nhỏ theo khung.
  - **p90**: độ tương phản của phần nổi nhất (viền).
  - **≥3:1**: tỉ lệ diện tích quân đạt từ 3:1 trở lên. WCAG 1.4.11 yêu cầu 3:1 cho phần đồ họa cần để nhận ra hình.

Hai lỗi đo đã phát hiện và sửa trước khi ghi số:
1. Hàng xếp quân thử nằm xen kẽ ô sáng/tối, nên ban đầu một nửa số quân bị so với sai màu ô. Nay mỗi quân được đặt đúng một lần trên ô sáng và một lần trên ô tối, có test kiểm tra.
2. Chỉ số cũ tính phân vị 85 trên cả ô nên phụ thuộc độ phủ: quân nhỏ hơn thì điểm thấp hơn dù màu không đổi. Đã thay bằng phép đo chỉ trên phần quân chiếm.

## Kích thước quân (trắng, trên ô sáng)

| Quân | V3 cao | V3.1 cao | V3 diện tích (px²) | V3.1 diện tích (px²) | Thay đổi |
|---|---|---|---|---|---|
| Vua | 91% ô · 89 px | 87% ô · 91 px | 2910 | 3936 | cao +2%, diện tích +35% (≈ +16% chiều dài) |
| Hậu | 83% ô · 81 px | 88% ô · 92 px | 3169 | 4961 | cao +13%, diện tích +57% (≈ +25% chiều dài) |
| Xe | 74% ô · 73 px | 80% ô · 84 px | 2958 | 4289 | cao +15%, diện tích +45% (≈ +20% chiều dài) |
| Tượng | 90% ô · 88 px | 85% ô · 89 px | 2497 | 3506 | cao +1%, diện tích +40% (≈ +18% chiều dài) |
| Mã | 86% ô · 84 px | 84% ô · 88 px | 3304 | 4399 | cao +5%, diện tích +33% (≈ +15% chiều dài) |
| Tốt | 71% ô · 70 px | 77% ô · 81 px | 2180 | 3065 | cao +16%, diện tích +41% (≈ +19% chiều dài) |

Vua và Tượng V3 đã cao 90–91% ô. Muốn giữ trong khoảng 80–88% thì không thể cho chúng cao thêm, nên phần tăng nằm ở độ đầy đặn: thân rộng hơn, nét dày hơn. Diện tích tăng 33–57%, nhiều hơn mức 10–15% yêu cầu, vì quân được làm đầy đặn theo mục 3. Tốt cao 77% ô, thấp hơn 80% một chút: Tốt vốn là quân thấp nhất.

## Tương phản bảng màu (WCAG, càng cao càng rõ)

| Bảng | Ô sáng | Ô tối | Ô-với-ô | Trắng/ô sáng | Trắng/ô tối | Đen/ô sáng | Đen/ô tối | Kém nhất |
|---|---|---|---|---|---|---|---|---|
| V3 | #efe9d8 | #1f6b55 | 5.26 | 12.31 | 5.41 | 12.08 | 4.14 | 4.14 |
| A | #efe9d8 | #1f6b55 | 5.26 | 15.19 | 5.55 | 12.8 | 4.93 | 4.93 |
| B | #f1eedc | #7c9a68 | 2.7 | 15.79 | 5.86 | 13.31 | 4.94 | 4.94 |
| C | #efdcb2 | #a47f5d | 2.69 | 13.64 | 5.06 | 11.49 | 4.27 | 4.27 |

Cổng `qa_v3.gate_contrast` đọc cùng file `themes31.json`, nên cũng cho các số A 4,93 · B 4,94 · C 4,27 (≥ 3 → PASS).

## Tương phản điểm ảnh theo cỡ màn hình (p90 · % diện tích quân ≥ 3:1; số kém nhất trong 6 loại quân)

| Bảng | Cỡ | Ô (px) | Trắng/ô sáng | Trắng/ô tối | Đen/ô sáng | Đen/ô tối |
|---|---|---|---|---|---|---|
| V3 | 1080p | 98.0 | 12.31 · 35.6% | 5.6 · 38.1% | 13.04 · 32.3% | 4.85 · 45.5% |
| V3 | 720p | 65.3 | 12.79 · 32.0% | 5.57 · 36.2% | 12.72 · 30.8% | 4.9 · 45.8% |
| V3 | 480p | 43.6 | 10.86 · 34.6% | 5.6 · 35.2% | 12.34 · 31.1% | 4.79 · 44.5% |
| V3 | 390px | 19.9 | 4.73 · 29.6% | 5.3 · 20.7% | 10.36 · 28.4% | 4.73 · 33.9% |
| A | 1080p | 105.0 | 15.19 · 39.7% | 5.69 · 37.3% | 14.92 · 42.0% | 4.93 · 36.8% |
| A | 720p | 70.0 | 16.03 · 39.8% | 5.66 · 46.5% | 14.93 · 42.4% | 4.87 · 33.3% |
| A | 480p | 46.7 | 15.32 · 37.2% | 5.71 · 48.1% | 14.78 · 42.4% | 5.01 · 37.5% |
| A | 390px | 21.3 | 9.25 · 42.2% | 5.35 · 26.0% | 13.88 · 48.3% | 3.58 · 24.6% |
| B | 1080p | 105.0 | 15.79 · 39.1% | 5.86 · 34.2% | 15.66 · 57.8% | 5.81 · 46.3% |
| B | 720p | 70.0 | 16.66 · 39.7% | 6.08 · 36.4% | 15.66 · 58.9% | 5.81 · 44.6% |
| B | 480p | 46.7 | 15.95 · 37.8% | 6.22 · 33.6% | 15.67 · 63.3% | 5.76 · 41.9% |
| B | 390px | 21.3 | 9.6 · 42.2% | 4.4 · 30.4% | 15.06 · 68.0% | 5.58 · 35.9% |
| C | 1080p | 105.0 | 13.64 · 38.8% | 5.06 · 61.9% | 13.52 · 55.0% | 5.02 · 45.7% |
| C | 720p | 70.0 | 14.38 · 39.1% | 5.24 · 62.3% | 13.52 · 55.8% | 5.02 · 43.0% |
| C | 480p | 46.7 | 13.75 · 36.5% | 5.35 · 61.4% | 13.52 · 55.8% | 4.97 · 40.6% |
| C | 390px | 21.3 | 8.51 · 37.4% | 3.92 · 41.1% | 12.99 · 63.4% | 4.82 · 30.4% |

Ở 390px, phần nổi nhất của mọi quân đạt ≥ 3,58:1 ở cả ba bảng màu (V3: ≥ 4,73:1). Quân V3 không thiếu tương phản ở viền. Chúng khó đọc vì nhỏ, nét mảnh, có vân gỗ phía sau, và quân đen viền vàng trông như quân vàng.

## Nhận xét bằng mắt (ảnh trong thư mục này)

- `V31_lineup_480p.png`, `V31_lineup_390px.png`: ở 390px vẫn nhận ra ngay Vua (chữ thập), Hậu (vương miện có hạt), Tượng (mũ có khe) và Tốt (đầu tròn). Quân V3 ở 390px mảnh và nhòe.
- `V31_390px_scenes.png`, `V31_480p_scenes.png` gồm bốn cảnh: đông quân, sắp ăn quân 21.Nxg7, chiếu 25.Bd5+, chiếu hết 52.Qg7#.
  - Ô đích bị ăn quân tô đỏ; ô Vua bị chiếu tô đỏ.
  - Mũi tên nằm dưới quân, không che quân.
  - Huy hiệu "!" nằm ở góc ô, không đè lên quân.
- **A**: quân đen trên ô xanh ngọc đậm tách kém nhất, kém cả V3 (24,6% so với 33,9% ở 390px). Lý do là ô tối quá đậm, quân đen chỉ còn dựa vào viền sáng.
- **B**: tách quân rõ nhất. Ở 390px là bảng duy nhất tốt hơn V3 ở cả bốn trường hợp, tính theo tỉ lệ diện tích quân ≥3:1. Hai màu ô dịu, tương phản ô-với-ô 2,7:1. Hai loại ô vẫn phân biệt rõ trên ảnh.
- **C**: quân trắng trên ô nâu rõ nhất (41,1%). Quân đen trên ô nâu thấp hơn V3 một chút (30,4% so với 33,9%).
- Hạn chế nhỏ: số hàng ở cột a (ví dụ "3" ở a3) bị quân rộng như Hậu che một phần. Đây là chủ ý: tọa độ nằm dưới quân, không che quân.
- Ô 3D bên trái màu đen trong các ảnh này vì đây là lớp giao diện. Lớp 3D chỉ được ghép khi dựng video.

## Đề xuất

**B · Xanh lá dịu + trắng ngà**: số đo tốt nhất ở cỡ điện thoại, và dịu mắt khi xem lâu.

**Quyết định (2026-12-17):** chủ repo chọn **B** (`v31_sage`). Tập đầu tiên dựng với B là V31EP001 (ván Opera, nhịp thích ứng). V3EP001–003 giữ nguyên bảng màu V3 để rollback.

## Bật / tắt

- `cinematic_engine.broadcast.build(..., ui_version="3.1")` hoặc `with_ui_version(ui, "3.1", "v31_sage")`.
- Rollback: `ui_version="3"`, theme `emerald`. Không cần sửa gì khác. Lớp 3D đã render không đổi, nên dùng lại được.

## Video mẫu 15 giây (phương án B)

`python -m cinematic_engine.v3_sample --ep V3EP001 --ui-version 3.1 --theme v31_sage --start 143.17 --end 158.83`
→ `out/samples/V3EP001_31_v31_sage_4295_4764.mp4` (không commit). Thông số: 15,7 s, 1080p30, 470 khung. Nội dung: 16.Qb8+ (chiếu), 16...Nxb8, 17.Rd8# (chiếu hết) trong ván Opera.
Lớp 2D được render mới cho đúng đoạn này. Lớp 3D và âm thanh cắt từ bản V3 đã dựng, không đổi gì.
Bằng chứng nằm ở `evidence/qa/V31_sample_B.json`:
- **Lớp 3D**: so từng khung trong 470 khung với khung nguồn, sai khác tối đa 2,34/255 (chỉ là nhiễu nén). Lần cắt đầu lệch sớm 1 khung do ffmpeg làm tròn mốc cắt; đã sửa trong `v3_sample.py`.
- **Âm thanh**: lệch 0,3 ms so với bản V3 (tương quan 0,989). Độ ồn −13,7 LUFS, đỉnh −3,1 dBTP.
- **Sửa thêm sau khi xem video** (chỉ V3.1):
  - Sau chiếu hết, không còn bên nào hiện "ĐẾN LƯỢT".
  - Mũi tên giữa hai ô kề nhau không vẽ nữa; ô đi/đến và ô Vua bị chiếu đã đủ báo nước đi.
  - Tên kỳ thủ dài được rút gọn thay vì chạm vào nhãn.
- **Chưa làm**: nghe thử bằng tai người. AI Vision chấm trên bản đầy đủ V31EP001 (xem `docs/v3_1/V31_PACING.md`).
