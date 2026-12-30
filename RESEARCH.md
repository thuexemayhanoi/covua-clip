# RESEARCH — nguồn tham khảo và lý do chọn

Mỗi mục ghi lựa chọn, lý do và nguồn. Đây không phải lời quảng cáo về hiệu năng: số đo thật nằm ở `BENCHMARK.md` và `ENGINE_REPORT.md`.

## Engine

| Chủ đề | Lựa chọn | Lý do / nguồn |
|---|---|---|
| Engine | Stockfish 19, build từ tag `sf_19` | Engine mã nguồn mở mạnh nhất có giấy phép rõ ràng (GPL-3.0). Mã nguồn: github.com/official-stockfish/Stockfish |
| Kiến trúc build | `x86-64-vnni512` | CPU có avx512 và vnni nhưng không có avx512_vbmi, nên loại `avx512icl` (xem `chess_engine/hardware.py`) |
| Thiết lập mạnh nhất | Skill 20, LimitStrength tắt, không giới hạn độ sâu, engine tự quản lý đồng hồ | Theo tài liệu UCI options của Stockfish; không can thiệp nước đi |
| Tablebase | Syzygy 3-4-5 từ tablebase.lichess.ovh, kiểm sha256 | Đủ nhỏ (~1 GB) cho máy CPU; 6-7 quân quá nặng (~150 GB) |
| Kiểm tra luật | perft các thế chuẩn (start, Kiwipete, thế 3–6 của Chess Programming Wiki) | Số node perft là chuẩn công khai, phát hiện lỗi sinh nước |
| Thang thắng % | Công thức logistic của Lichess: `50 + 50·(2/(1+e^(−0.00368208·cp)) − 1)` | Dùng để gán nhãn inaccuracy/mistake/blunder theo mức tụt thắng %, nhất quán với cách Lichess chấm |
| Nhãn nước đi | Ngưỡng tụt thắng %: inaccuracy ≥ 5, mistake ≥ 10, blunder ≥ 15; brilliant/great cần thêm bằng chứng (hy sinh có đền bù, khoảng cách với nước thứ hai) | Mỗi nhãn lưu `label_evidence` để kiểm chứng |
| Giảm hòa | (Đề xuất) thế khai cuộc lệch cân bằng, như cách các giải engine-vs-engine làm | S1 đo được 0 ván thắng thua trong các ván đầu (xem `ENGINE_REPORT.md`) |

## Dựng hình

| Chủ đề | Lựa chọn | Lý do |
|---|---|---|
| Renderer | Three.js r187 (MIT) trong Chromium headless + SwiftShader | Chạy được trên CPU không GPU, tất định khung theo khung, dễ song song theo đoạn |
| Nhân vật | 12 mẫu tạo thủ tục bằng mã (mesh, skeleton, skin, LOD, clip) | Không dính bản quyền; có asset ID và checksum (`CHARACTER_BIBLE.md`) |
| Tone mapping | ACES Filmic | Giữ chi tiết vùng sáng của đuốc và vàng kim, tương phản điện ảnh |
| Độ phủ bàn cờ | Chiếu 64 ô lên màn hình, cộng diện tích từng ô nằm trong khung | Đo được tỉ lệ thời lượng thấy bàn cờ, mục tiêu 85–90% |

## Âm thanh và giọng

| Chủ đề | Lựa chọn | Lý do |
|---|---|---|
| TTS | VieNeu-TTS v3 Turbo (Apache-2.0), ONNX int8, CPU | Giọng tiếng Việt offline, giấy phép thương mại. Chỉ dùng giọng có sẵn, không nhân bản giọng |
| Giọng cũ (tới 30/12/2026; nay là "Hải Đăng", xem `tts/GIONG_TRE.md`) | "Thiện Minh", F0 trung vị 108 Hz | Đo F0 mọi giọng nam có sẵn, chọn giọng trầm nhất mà tên không trùng người thật (`evidence/voice_selection.json`) |
| Loudness | −14 LUFS tích hợp, true peak ≤ −1 dBTP (ITU-R BS.1770 / EBU R128) | Mức chuẩn hóa phổ biến của nền tảng video; đo bằng bộ lọc `ebur128` của ffmpeg |
| Nhạc, SFX | Tổng hợp bằng numpy/scipy | Không có mẫu ghi âm nên không có rủi ro bản quyền |

## Lời bình

| Chủ đề | Lựa chọn | Lý do |
|---|---|---|
| Model viết | Claude Opus 5.5 | Viết lời bình dài tiếng Việt, bám fact sheet |
| Model kiểm tra, SEO | Claude Haiku 5.5 | Rẻ, đủ cho kiểm tra và sửa câu ngắn |
| Dự phòng | Server-side fallback (beta `server-side-fallback-2026-07-01`, `fallbacks: "default"`) | Khi model chính từ chối, yêu cầu được chuyển sang model khác thay vì hỏng cả bước |
| Chống bịa | Fact sheet chỉ chứa dữ liệu engine. Validator chặn ô, quân, mô-típ ngoài fact sheet, chặn khẳng định Elo, chặn "engine điều khiển" với ván lịch sử | Lời bình phải kiểm chứng được |
| Cơ cấu | 60% chiến thuật, 25% kể chuyện La Mã, 15% sử thi | Đo trên kịch bản EP001: 67,5 / 24,5 / 8,0 (từ theo loại câu) |

## Ván lịch sử

7 ván kinh điển 1750–1956: Légal 1750, Immortal 1851, Evergreen 1852, Opera 1858, Réti–Tartakower 1910, Lasker–Thomas 1912 và "Ván cờ thế kỷ" Byrne–Fischer 1956. Biên bản nước đi là dữ kiện lịch sử, không phải tác phẩm có bản quyền. Chỉ dùng biên bản nước đi, không chép lời bình hay sách. Xem `LICENSE_REGISTER.md`.
