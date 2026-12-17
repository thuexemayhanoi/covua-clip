# V3.1 — Nhịp bình luận thích ứng (Adaptive Commentary Pacing)

Ngày: 2026-12-17. Tập thử: **V31EP001** (Ván cờ Opera, 33 nước đơn). Bản cũ **V3EP001** giữ nguyên để rollback.
Bằng chứng: `evidence/qa/V31_pacing_sample.json`. Video mẫu: `out/samples/V31EP001_31_v31_sage_7338_9137.mp4`
(60 s, không commit vì AGENTS.md cấm commit MP4).

## Quy tắc đã cài đặt

| Yêu cầu | Cách làm | Kiểm tra (qa_v3.gate_pacing) |
|---|---|---|
| Không chạy nước liên tục | Nước sau chỉ bắt đầu khi lời bình nước trước đã xong và đã nghỉ thêm | `board_not_still`: bàn cờ đứng yên ≥ 0,4 s sau khi hết động tác |
| Thời gian theo độ phức tạp | Điểm 0–1 từ Stockfish: nhãn, % thắng mất, nước duy nhất (nước thứ hai kém ≥ 15 điểm %), chiếu hết cưỡng bức, trừng phạt sai lầm, chiến thuật | Điểm ghi trong `episode.json → pacing.plies` |
| Nghỉ 1–3 s sau lời bình | Nghỉ = 1 + 2 × điểm. Nước không có lời bình vẫn nghỉ 1,3–2,6 s | `pause_out_of_range`, `rest_out_of_range` |
| Không kéo lời bình sang nước sau | Lời bình bắt đầu khi quân đã đáp + 0,8 s, nước sau chờ | `carry_over`: mọi câu kết thúc ≥ 1 s trước nước sau |
| Không tăng tốc giọng | Thời lượng mở rộng theo giọng; bộ trộn đặt file nguyên bản | `speedup`: độ dài file = độ dài lúc tổng hợp; tốc độ đọc 2,0–6,6 chữ/s |
| Dừng 3–5 s trước nước đặc biệt | Câu hỏi → im lặng 3 + 2 × điểm giây → quân mới đi | `think`: lặng 3–5 s, không có giọng |
| Mời người xem suy nghĩ | Dòng `ask`: không nêu ô, tên quân, chiến thuật (chiếu hết cưỡng bức được nêu như đề bài) | `writer.spoiler_issues` + `think.problems` |
| Tiết lộ rồi giải thích | Dòng `reveal` đọc khi quân xuất phát; giải thích sau khi quân đáp; mũi tên + biến engine sau đó | `reveal_off_move`, `before_landing` |
| Không lộ đáp án trên giao diện | Biến/mũi tên của nước trước bị bỏ nếu chứa nước sắp tới; mọi lớp phủ dừng trước câu hỏi; JS chặn thêm lần nữa | `think.problems`: không mũi tên/biến trong khung hỏi + lặng |
| Đồng bộ 2D, 3D, phụ đề, âm thanh | Một timeline chung; camera 3D không lia tới quân sắp đi; câu hỏi giữ trên phụ đề; nhạc nền giữ thấp 9 dB khi lặng | `gate_sync`, `think.problems`, đo mức âm |

Chọn khoảnh khắc suy nghĩ: người đi phải tìm đúng nước tốt nhất (đề có đáp án), là thí quân / nước duy nhất / mở màn chiếu
hết / trừng phạt sai lầm, cách nhau ≥ 6 nước đơn, khoảng 1 lần mỗi 12 nước đơn (tối đa 4). Nước chỉ hoàn tất một đòn chiếu
hết đã báo trước (33.Xd8#) không được chọn.

Độ dài mục tiêu: 240 + 8 × số nước đơn + 45 × số khoảnh khắc, giới hạn 600–1500 s (10–25 phút).

## Kết quả trên ván Opera

| | V3EP001 (cũ) | V31EP001 (mới) |
|---|---|---|
| Độ dài | 175,7 s | 583,2 s (9 phút 43 giây) |
| Khoảng cách giữa hai nước (min / trung vị / max) | 1,52 / 2,4 / 13,4 s | 6,97 / 12,2 / 39,2 s |
| Câu kết thúc < 1 s trước nước sau | 7 | 0 |
| Khoảnh khắc suy nghĩ | 0 | 3: 10.Mxb5 (!!), 13.Xxd7 (!!), 16.Hb8+ (chiếu hết sau 2 nước) |
| Lời bình | 376 chữ | 1597 chữ, 99 dòng, mọi nước đều có lời bình |

Cổng `gate_pacing`: **PASS**, 0 vi phạm. Mỗi khoảnh khắc có 3,8–5,0 s câu hỏi + 5,0 s im lặng.
Độ dài 583 s ngắn hơn mốc mềm 600 s 17 s (Claude viết 1597/1712 chữ yêu cầu). Không chèn thêm chữ để đủ phút.

Video mẫu 60 s (244,6–304,6 s, bảng màu B đề xuất): 9…b5 và lời bình → câu hỏi → 5 s lặng có đếm ngược → 10.Mxb5
(câu tiết lộ, va chạm 3D) → giải thích.

- Đồng bộ 3D/2D lệch tối đa 0,5 ms (ngưỡng 33 ms).
- −14,2 LUFS, true peak −4,3 dBTP, lệch tiếng 0,0 s.
- Mức nền: có thoại −13,1 dBFS, lặng −22,5 dBFS. Trước khi sửa là −13,2 dBFS: nhạc trào lên khi giọng dừng.

Soát bằng mắt 4 khung đã ghép:

- Trong lúc hỏi và lặng, không có mũi tên, biến engine hay ô cờ nào của 10.Mxb5.
- Camera 3D ở trên con Tốt Đen vừa đi.
- Nhãn "!!" chỉ hiện sau va chạm.

## Kịch bản

Viết bằng `writer.write_paced` (claude-opus-5-5, $0,2252 + sửa $0,0010).

- Kiểm tra dữ kiện: 0 lỗi cuối. Lần đầu bắt được 1 câu lộ nước 13.Xxd7, đã được sửa.
- Đã đối chiếu với hồ sơ xác minh và biến engine:
  - năm, địa điểm, người chơi;
  - 18…Vd8 là nước engine thích hơn;
  - biến 10…Hb4+;
  - biến 16.Hb8+ Mxb8 17.Xd8#.

## Shorts

Hồ sơ `short` gồm nghỉ 0,6–1,2 s, một lần lặng 3 s, tối đa 58 s. `pacing.short_window` chọn một tình huống:

| Ván | Đoạn | Tình huống |
|---|---|---|
| Opera | nước đơn 27–33 | Hb8+ Mxb8 Xd8# |
| WCh 1886 ván 20 | nước đơn 29–35 | |
| S1R03G03 | nước đơn 55–61 | |

Khi vượt 58 s, câu phụ được bỏ bớt nhưng luôn giữ câu hỏi và câu tiết lộ. Đã kiểm thử bằng kế hoạch; chưa dựng Short nào.

## Bản nháp, sửa lỗi và clip mẫu (2026-12-17 tối)

- **Bản nháp 1 V31EP001** bị QA FAIL với điểm 7,37. Đã sửa bốn điểm:
  - lời tiết lộ được nói trước va chạm (`reveal_clear`);
  - phụ đề có thêm thời gian đọc, tối đa 20,5 ký tự/s, lấy từ khoảng nghỉ phía sau;
  - góc 3D lúc chờ luân phiên giữa nhiều quân;
  - chữ 480p to hơn.
- **Bản r2:**
  - các cổng nhịp, phụ đề (20,9 ký tự/s) và camera đều PASS;
  - còn FAIL ở av_sync. Nguyên nhân là limiter ở khâu master, không phải lời bình: xem `evidence/qa/V31EP001_avsync_limiter.json`;
  - đã sửa bằng cách cho tiếng boom của nước quyết định trễ 60 ms. Master dựng lại có 12/12 nước khớp. Video r3 chưa render.
- **V31EP002 (WCh 1886 ván 20):**
  - dài 615,7 s, 101 dòng lời bình, 2 khoảnh khắc suy nghĩ (7...Qh4+ và nước đơn 33);
  - `gate_pacing` PASS, mỗi lần im lặng 5,0 s.
- **Clip mẫu 30 s** (184,8–214,8 s):
  - gồm câu hỏi, 5 s im lặng, lời tiết lộ, nước đi và 3 câu giải thích;
  - QA bằng chế độ `--window` mới: cổng kế hoạch kiểm cả tập; vỏ video, âm thanh, giọng và giám khảo chỉ kiểm clip;
  - kết quả BASIC FAIL 7,85: combat 5,0 vì đoạn không có nước ăn quân, ánh sáng 6,2;
  - cửa sổ được chọn trước khi QA và không đổi sau đó.

## Chưa làm / cần chủ repo quyết

- Render đầy đủ V31EP001 r3 và V31EP002, rồi chạy QA. Viết kịch bản V31EP003. Trần ngân sách hiện là $25 (chủ repo cấp thêm $20).
- Đóng dấu CVW1 cho bản nháp trên máy có cấu hình riêng.
