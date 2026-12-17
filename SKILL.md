---
name: chess-arena-3d-studio
description: Sản xuất video cờ vua 3D điện ảnh (YouTube 16:9 và Shorts 9:16) từ ván Stockfish hoặc ván lịch sử, chạy CPU, lời bình tiếng Việt dựa trên số liệu engine, giọng VieNeu-TTS offline, QA tự động. Dùng khi cần làm tập mới, Shorts, trailer, chạy giải, phân tích ván, hoặc kiểm định video trong repo covua-clip.
---

# Chess Arena 3D Studio

## Khi nào dùng

- Làm tập video từ một ván: `python studio.py autopilot --ep EPxxx --game <GAME_ID>`
- Làm Shorts 40–60 giây: `python studio.py short --ep SHxxx --game <GAME_ID> --plies A:B --words 110`
- Chạy giải hoặc ván mới: `python studio.py tournament ...` / `match ...`
- Kiểm định một video: `python studio.py qa --ep EPxxx --vision 6`

## Quy trình

1. Chạy `python studio.py doctor`. Mọi dòng phải `ok`.
2. Chọn ván:
   - Ván lịch sử (`HIST_*`): đã có biên bản và phân tích trong `evidence/analysis/`.
   - Ván giải: phân tích bằng `python studio.py analyze --game <ID>`, rồi xếp hạng bằng `python -c "from chess_analysis import selection as s; print(s.rank([...]))"`.
3. Chạy autopilot. Các bước:
   1. phân tích (nếu chưa có);
   2. `cinematic_engine/produce.py`: kịch bản, lời bình Claude và kiểm tra sự thật, TTS, phụ đề;
   3. `audio/mixer.py`: nhạc và SFX tự tổng hợp, ducking, chuẩn hóa −14 LUFS và true peak ≤ −1 dBTP;
   4. `renderer/render.py`: render theo đoạn, có `.done` để chạy tiếp;
   5. `quality_control/qa.py`;
   6. `youtube_seo/seo.py`;
   7. thumbnail và cập nhật Master Matrix.
4. Đọc `evidence/qa/<EP>.json`. FAIL thì sửa nguyên nhân rồi chạy lại. Bước đã xong được bỏ qua.
5. Cập nhật báo cáo bằng `python studio.py report`. Commit code và evidence, không commit video.

## Kiểm tra bắt buộc trước khi giao

- Container: H.264, yuv420p, BT.709, 30 fps, AAC 48 kHz, faststart. Bản dài 1920×1080; Shorts 1080×1920 dài 40–60 giây.
- Âm lượng: −14 ±1 LUFS, true peak ≤ −1,0 dBTP.
- Bàn cờ nhìn thấy (≥ 50% diện tích khung) trong ≥ 85% thời lượng.
- Nước đi trong video khớp biên bản, phát lại bằng python-chess.
- Lời bình không nhắc ô, quân hay mô-típ nào ngoài fact sheet; không khẳng định Elo.

## Bẫy đã gặp

- `python-chess` `is_pinned()` trả True cho ô trống trên tia ghim. Phải lọc theo ô có quân.
- Bộ đo độ phủ bàn cờ: diện tích chiếu phải cộng từng ô và chặn ở 1. Công thức cũ cho ra 64 khi quay cận cảnh.
- `loudnorm` một lượt của ffmpeg không đạt −14 LUFS khi có limiter. Dùng vòng đo, gain, limiter oversample như trong `audio/mixer.py`.
- Lời bình ván lịch sử không được nói engine điều khiển ván. Người thật đã chơi; engine chỉ phân tích.
- Số thập phân và ký hiệu "%" làm TTS đọc sai. Phải làm tròn và viết "phần trăm".
