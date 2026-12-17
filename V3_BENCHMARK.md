# V3_BENCHMARK — dựng hình phát sóng V3 theo lớp

Sinh tự động bởi `python studio.py report` lúc 2026-12-17 15:24 UTC từ `evidence/benchmarks/*_v3_render.json` (do `python -m cinematic_engine.v3_render` ghi sau mỗi lần render). Máy: 4 vCPU, không GPU; Chromium headless + SwiftShader (WebGL trên CPU), ffmpeg 6.1.

Cách dựng: lớp 3D (cột trái 528×902) và lớp giao diện (1920×1080, có lỗ chừa cho 3D) render riêng, mỗi lớp chia đoạn chạy song song và tiếp tục được; ffmpeg ghép lớp 3D vào lỗ, trộn âm thanh và phụ đề.

| Tập | Lớp | Kích thước | Khung | Tiến trình | s/khung (1 tiến trình) | Wall (s) | Khung/s (wall) |
|---|---|---|---|---|---|---|---|
| V3S01 | battle | 528×902 | 1798 | 3 | 0.2148 | 155.7 | 11.55 |
| V3S01 | ui | 1920×1080 | 1798 | 3 | 0.0485 | 38.6 | 46.56 |
| V3S01 | ghép ffmpeg | 1920×1080 | — | — | — | 30.4 | — |

**V3S01**: tổng wall 224.7 s cho 59.9 s video (30 fps) = 3.75 s máy cho mỗi giây video. Đo lúc 2026-12-17T15:21:19Z.

## So với dựng một lớp 1080p (V2)

V2 dựng cả khung 1080p trong WebGL: 0,69 s/khung với 1 tiến trình, 0,28 s/khung hiệu dụng với 4 tiến trình (`BENCHMARK.md`), tức khoảng 8,4 s máy cho mỗi giây video. V3 chỉ dựng 3D ở 528×902 và vẽ giao diện bằng Canvas 2D, nên nhanh hơn dù khung hình có nhiều thông tin hơn.

Ghi chú: các lần đo không chạy trên máy rảnh hoàn toàn (một số bước phân tích hay TTS có thể chạy cùng lúc); số liệu là số đo thật của từng lần render, không phải cam kết.

