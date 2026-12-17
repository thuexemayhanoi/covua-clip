# CHECKPOINT — CP01 đến CP20

Trạng thái lấy từ bằng chứng trong repo. ✅ = đã làm và đã kiểm chứng. 🟡 = đã làm một phần, hoặc đã làm nhưng chưa kiểm chứng đủ. ⛔ = chưa làm hoặc bị chặn. Mỗi dòng ghi bằng chứng ở đâu.

Cập nhật: 2026-12-17 (phiên autopilot đầu tiên). Nhánh `claude/affectionate-turing-kvsaek`.

| CP | Hạng mục | Trạng thái | Bằng chứng / ghi chú |
|---|---|---|---|
| CP01 | Nhận diện CPU, build và xác minh Stockfish 19 | ✅ | `evidence/engine_manifest.json`: SHA-256 binary, NNUE khớp tên, arch `x86-64-vnni512` |
| CP02 | Benchmark ngân sách nút 100k–300M và thời gian 10+5…90+30 | ✅ | `evidence/benchmarks/engine_bench.json`, `BENCHMARK.md`. Một số lần đo không chạy trên máy rảnh (ghi chú trong `BENCHMARK.md`) |
| CP03 | Luật cờ, perft, log UCI từng nước | ✅ | `tests/test_rules.py` (perft python-chess và Stockfish `go perft`), bản ghi ván có SHA-256 của log UCI |
| CP04 | Thư viện SQLite, sổ đăng ký giấy phép, sổ khai cuộc có phiên bản và rollback | ✅ | `chess_database/library.sqlite` (6 nguồn, 7 ván, 18 khai cuộc, 1 phiên bản sổ), `chess_database/books/ACTIVE`, `LICENSE_REGISTER.md` |
| CP05 | 16 kỳ thủ hư cấu, giải Swiss/vòng tròn/loại trực tiếp, tiến trình engine độc lập, chạy tiếp được | 🟡 | Mùa 1 Swiss 7 vòng đang chạy (`tournament/seasons/S1.json`, `evidence/games/`). Swiss ghép bằng backtracking, không gặp lại. Kết quả đo: các ván đầu đều hòa; xem `ENGINE_REPORT.md` |
| CP06 | Phân tích MultiPV, nhãn có bằng chứng, Game Selection Engine | ✅ | `evidence/analysis/*.json` (7 ván lịch sử, phân tích sâu; ván S1 sàng lọc nhanh 150k nút), `chess_analysis/selection.py`, `tests/test_tactics.py` |
| CP07 | Đấu trường 3D: Colosseum và 4 bối cảnh khác, giữ bàn 8×8 | ✅ | `web/arena/js/environment.js`; ảnh kiểm tra cả 5 bối cảnh (không commit, tạo lại bằng `capture.mjs still`) |
| CP08 | 12 nhân vật gốc: mesh, xương, skin, LOD, clip, asset ID, checksum, giấy phép | ✅ | `character_library/manifest.json`: 12 GLB glTF 2.0, 22–33 xương, 9–10 clip, SHA-256 khớp, 3 mức LOD |
| CP09 | Thư viện chuyển động | ✅ | `ANIMATION_LIBRARY.md`, `web/arena/js/clips.js` |
| CP10 | Biên đạo bắt quân 8 bước, 36 cặp tấn công, không máu me | 🟡 | `web/arena/js/choreo.js` (`CAPTURE_STEPS`, `pairParams`). 36 cặp khác nhau qua tham số tầm với, lực đẩy và phản ứng, chưa có 36 hoạt cảnh riêng |
| CP11 | Máy quay: 13 loại shot, bàn cờ thấy 85–90%, ô đi/đến, mũi tên | ✅ | `CAMERA_BIBLE.md`, `web/arena/js/camera.js`. Độ phủ đo trên từng khung (`render_report.json`) |
| CP12 | Lời bình Claude dựa trên số liệu engine, kiểm tra sự thật | ✅ | `commentary/writer.py` (validator), `evidence/api_cost_ledger.jsonl`, `API_COST.md` |
| CP13 | TTS tiếng Việt offline, SFX, nhạc gốc, ducking, −14 LUFS / −1 dBTP, phụ đề | ✅ | `tts/`, `audio/`, `evidence/voice_selection.json`. EP001 mix −14,2 LUFS, TP −1,5 dBTP |
| CP14 | Video thử EP001 | 🟡 | Đang render (xem `QA_REPORT.md` khi xong) |
| CP15 | Trailer 45–60 giây | ⛔ | Chưa làm |
| CP16 | Video dài đầy đủ từ ván giải | ⛔ | Chưa làm; ván được chọn bằng `selection.rank` |
| CP17 | 3 Shorts 9:16, 40–60 giây | 🟡 | Đã có kịch bản và giọng đọc (SH001 dài 54,7 giây sau khi tự cắt câu phụ); chưa render |
| CP18 | QA tự động, có Claude Vision | 🟡 | `quality_control/qa.py`; chạy thật lần đầu trên EP001 |
| CP19 | CLI `studio.py`, GitHub Actions, Master Matrix | ✅ | `studio.py`, `.github/workflows/{ci,render}.yml`, `MASTER_MATRIX.xlsx` (161 dòng, trạng thái suy từ evidence) |
| CP20 | Tài liệu bàn giao | 🟡 | README, AGENTS, SKILL, RESEARCH, ARCHITECTURE, các bible và báo cáo sinh tự động đã có; cập nhật lần cuối khi các sản phẩm xong |

## Việc tiếp theo theo thứ tự ưu tiên

1. Render xong EP001, chạy QA đầy đủ, sửa mọi lỗi.
2. Render 3 Shorts (SH001 Opera, SH002 Bất Tử, SH007 Bẫy Légal).
3. Phân tích sâu ván S1 được chọn, rồi làm video dài từ ván đó.
4. Trailer.
5. Chạy hết Mùa 1, sinh lại báo cáo, commit.
