# V3_BENCHMARK — dựng hình phát sóng V3 theo lớp

Sinh tự động bởi `python studio.py report` lúc 2026-12-17 20:14 UTC từ `evidence/benchmarks/*_v3_render.json` (do `python -m cinematic_engine.v3_render` ghi sau mỗi lần render). Máy: 4 vCPU, không GPU; Chromium headless + SwiftShader (WebGL trên CPU), ffmpeg 6.1.

Cách dựng: lớp 3D (cột trái 528×902) và lớp giao diện (1920×1080, có lỗ chừa cho 3D) render riêng, mỗi lớp chia đoạn chạy song song và tiếp tục được; ffmpeg ghép lớp 3D vào lỗ, trộn âm thanh và phụ đề.

| Tập | Lớp | Kích thước | Khung | Tiến trình | s/khung (1 tiến trình) | Wall (s) | Khung/s (wall) |
|---|---|---|---|---|---|---|---|
| V31EP001 | battle | 528×902 | 17498 | 4 | 0.3741 | 1718.9 | 10.18 |
| V31EP001 | ui | 1920×1080 | 17498 | 4 | 0.0541 | 323.9 | 54.03 |
| V31EP001 | ghép ffmpeg | 1920×1080 | — | — | — | 237.3 | — |

**V31EP001**: tổng wall 2280.1 s cho 583.3 s video (30 fps) = 3.91 s máy cho mỗi giây video. Đo lúc 2026-12-17T20:02:15Z.

| V3EP001 | battle | 528×902 | 5270 | 4 | 0.3862 | 561.7 | 9.38 |
| V3EP001 | ui | 1920×1080 | 5270 | 4 | 0.0553 | 101.4 | 51.99 |
| V3EP001 | ghép ffmpeg | 1920×1080 | — | — | — | 84.0 | — |

**V3EP001**: tổng wall 747.1 s cho 175.7 s video (30 fps) = 4.25 s máy cho mỗi giây video. Đo lúc 2026-12-17T17:26:56Z.

| V3S01 | battle | 528×902 | 1795 | 4 | 0.3539 | 173.0 | 10.38 |
| V3S01 | ui | 1920×1080 | 1795 | 4 | 0.061 | 37.4 | 47.96 |
| V3S01 | ghép ffmpeg | 1920×1080 | — | — | — | 26.5 | — |

**V3S01**: tổng wall 236.9 s cho 59.8 s video (30 fps) = 3.96 s máy cho mỗi giây video. Đo lúc 2026-12-17T16:56:05Z.

## So với dựng một lớp 1080p (V2)

V2 dựng cả khung 1080p trong WebGL: 0,69 s/khung với 1 tiến trình, 0,28 s/khung hiệu dụng với 4 tiến trình (`BENCHMARK.md`), tức khoảng 8,4 s máy cho mỗi giây video. V3 chỉ dựng 3D ở 528×902 và vẽ giao diện bằng Canvas 2D, nên nhanh hơn dù khung hình có nhiều thông tin hơn.

Ghi chú: các lần đo không chạy trên máy rảnh hoàn toàn (một số bước phân tích hay TTS có thể chạy cùng lúc); số liệu là số đo thật của từng lần render, không phải cam kết.

