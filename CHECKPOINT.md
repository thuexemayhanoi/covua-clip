# CHECKPOINT — CP01 đến CP20, V2, V3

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

## V3 — Cinematic Chess Broadcast Studio (cập nhật 2026-12-17)

Khung 1920×1080, 30 fps: 3D bên trái 30 %, bàn 2D ở giữa 45 %, thông tin bên phải 25 %, phụ đề 12 % ở dưới. Các lớp dùng chung một Master Timeline. Lớp 3D và lớp giao diện render riêng rồi ghép bằng ffmpeg.

| Hạng mục | Trạng thái | Bằng chứng / ghi chú |
|---|---|---|
| Hybrid endgame (Syzygy 3–5 offline, lichess 6–7 online có cache, Stockfish sâu dự phòng) | ✅ | `chess_analysis/endgame.py`, `tests/test_endgame.py`. Không tải Syzygy 6 quân (chủ repo không cho phép) |
| Master Timeline, lớp 3D/UI, render tiếp tục được, ghép ffmpeg | ✅ | `cinematic_engine/broadcast.py`, `cinematic_engine/v3_render.py`. Đồng bộ đo được: lệch 3D tối đa 0,5 ms, 2D 0 ms, dung sai 33,3 ms (1 khung) |
| 3 layout PNG cùng một thế cờ thật (sau 10.Nxb5, ván Opera) | ✅ | `docs/v3/V3_LAYOUT_A.png` (imperial_gold), `B` (emerald, đang dùng), `C` (dark_roman), `docs/v3/layouts.json` |
| Mẫu 30–60 giây ván Opera (nước 10–17) | ✅ đã dựng · ❌ chưa đạt QA | `out/V3S01.mp4` (lần 7, 59,8 s, 1080p30, không commit; cũng chép ra `out/V3_SAMPLE_60S.mp4` và bản 720p cho điện thoại `out/samples/V3_SAMPLE_60S_720p.mp4`; bản lần 6 giữ ở `out/V3S01_pass6.mp4`, mẫu cũ ở `out/V3_SAMPLE_60S_prev.mp4`). QA V3 lần 7: **FAIL**, 4/13 hạng mục đạt ≥ 8,5: bàn 2D 8,5, thông tin 8,5, phụ đề 8,5, lịch sử 10. Các hạng mục 3D còn 5–6,5. Âm thanh và giọng: `null` (giám khảo hình ảnh không chấm được). Xem `V3_QA_REPORT.md` |
| QA V3: 15 hạng mục, ngưỡng 8,5, phép đo + giám khảo Opus trên 10 khung chọn theo quy tắc cố định | ✅ công cụ | `quality_control/qa_v3.py`, `evidence/qa/V3S01_v3.json`. Tất cả 13 phép đo đều đạt |
| Benchmark dựng lớp | ✅ | `V3_BENCHMARK.md`: 4,43 s máy cho 1 s video ở lần 7 (lần 6: 3,64 s; nhân vật và nhà hát nặng hơn). V2 một lớp: khoảng 8,4 s |
| V3_MASTER_MATRIX.xlsx | ✅ | `python -m automation.v3_matrix` (sinh từ evidence) |
| Phát hiện chiến thuật chệch hướng, sửa báo nhầm "xiên" | ✅ | `chess_analysis/tactics.py` (`line_motifs`), `tests/test_tactics.py`. 16.Qb8+ giờ là thí Hậu chệch hướng, không còn là "xiên" |
| EP001 V3, World Chess Legends, AI Gladiators | ⛔ | Chưa làm. Làm sau khi mẫu đạt QA |

Điểm QA V3 qua các lần (giám khảo Opus):

| Hạng mục | Lần 2 | Lần 3 | Lần 4 | Lần 5 | Lần 6 | Lần 7 |
|---|---|---|---|---|---|---|
| Bàn 2D | 8 | 7,5 | 8,2 | **8,5** | 8,4 | **8,5** |
| Nhân vật 3D | 4,5 | 4,5 | 5 | 5,5 | 5,5 | 6,5 |
| Chiến đấu | 3,5 | 4 | 4 | 4,5 | 5 | 5 |
| Máy quay | 4,5 | 4,5 | 5 | 5,5 | 5,5 | 5,5 |
| Ánh sáng | 5 | 5 | 5,5 | 6 | 6 | 6,5 |
| Thông tin trận | 8 | 7,5 | 7,8 | **8,5** | 8 | **8,5** |
| Bố cục | 6,5 | 7 | 7,5 | 7,5 | 7,8 | 8 |
| Điện thoại | 6 | 6 | 6,3 | 6,5 | 6,3 | 7 |
| Lời bình | 5,5 | 6,5 | 7 | 6,5 | 7,4 | 7,5 |
| Phụ đề | 7 | 7,5 | 6,8 | 8 | 8,2 | **8,5** |
| Engine | 6,5 | 6,5 | 7,4 | 7,5 | 7,5 | 8 |
| Dựng | 5,5 | 6 | 6 | 6,5 | 7,5 | 6,5 |

Lần 6 đã sửa: phụ đề giữ đến câu kế tiếp, tiêu đề "ĐANG ĐI" khớp bàn 2D khi quân đang chạy, bỏ hiệu ứng làm mờ quân che máy quay, góc đấu qua vai người tấn công và tự lùi máy cho vừa hai quân, nạn nhân ngả người khi trúng đòn, đồ thị đánh giá có trục và lịch sử trước đoạn cắt, lời bình 16 câu viết lại (qua `writer.validate()`), thêm 2 sự kiện lịch sử có trích dẫn nguyên văn. Render tiếp tục được giờ so khóa băm của kế hoạch và mã trang, nên không còn dùng lại đoạn cũ khi mã đã đổi.

Giám khảo lần 6 còn nêu: huy hiệu nhãn nước đè lên quân, nhập thành tô vàng cả 4 ô, lời bình ply 25 nói "mở cột" chưa đúng bản chất (thí đổi để giữ ghim), cột phải quá dày chữ ở 480p, thanh đánh giá khó phân biệt +5,7 với +12,5, cảnh chiếu hết thiếu cao trào.

Lần 7 đã sửa:
- Nhân vật dựng lại bằng mô-đun mới `web/arena/js/sculpt.js`: mặt có mũi, lông mày, hốc mắt, miệng và râu; tay chân có cơ; giáp ngực có cơ ngực; áo choàng có nếp; ngựa có thân, đầu và váy phủ.
- Vật liệu có bản đồ gồ ghề và độ nhám; vải và da có ánh sheen.
- Bối cảnh mới `opera_house` khớp với ván Opera: các tầng lô có khán giả, rèm đỏ, đèn chùm, chân nến.
- Hit-stop khi trúng đòn (dừng 0,09 s rồi bắt kịp), vòng sóng, chùm sáng từ gậy Tượng, tia lửa ở điểm tiếp xúc.
- Máy quay:
  - Đòn đánh lấy hướng cố định từ ô đi tới ô nạn nhân. Trước đây khi Mã lao qua nạn nhân, máy lật ra sau lưng.
  - Mã và Tượng quay từ phía nạn nhân để thấy mặt người ra đòn; các quân khác quay chéo 3/4 sau lưng.
  - Nước đi ngang (Xe, nhập thành) không còn quay lưng.
- Bàn 2D:
  - Huy hiệu nằm ở góc ô.
  - Nhập thành chỉ tô đầy ô của Vua; ô của Xe chỉ có viền.
- Thanh đánh giá thang log có vạch ở 1, 3 và 10 tốt; chiếu hết ghi `+M1` rồi `# 1-0`.
- Nhãn nước đi là khung màu chữ trắng.
- Tiêu đề trận dùng chữ không chân, cỡ lớn hơn; tên kỳ thủ có thẻ TRẮNG/ĐEN.
- Tên kênh dời khỏi vùng phụ đề.
- Lời bình: intro nêu bối cảnh và đối thủ; ply 21 bỏ "nước duy nhất"; ply 25 là "thí đổi để giữ ghim". Qua `writer.validate()`.

Giám khảo lần 7 còn nêu:
- Nhân vật trông như ma-nơ-canh gỗ có khớp cầu; mặt Tốt gần như trống.
- Trắng và Đen khác nhau chủ yếu ở màu.
- Đòn đánh không thấy nạn nhân ngã hay phản ứng, chỉ có hạt sáng.
- Người ở tiền cảnh che khung ở một số cảnh đánh.
- Chữ cột phải ở 480p vẫn nhỏ (danh sách nước, độ sâu, trục đồ thị).
- Lời bình đúng nhưng ngắn và khô.
- Hai cảnh chờ liền nhau ở đầu video (2,4–6,9 s).
- Cảnh cận Vua bị chiếu hết bắt đầu sau khi bàn 2D đã hiện chiếu hết khoảng 0,6 s.

Điểm nghẽn chính: các hạng mục 3D (nhân vật 6,5, chiến đấu 5, máy quay 5,5, ánh sáng 6,5) và dựng (6,5). Cần biên đạo bắt quân có phản ứng nạn nhân thật (ngã, bật lùi, tan biến rõ) và nhân vật có khớp liền, không phải sửa giao diện.

Bị chặn hoặc chờ duyệt:
- lichess.org, chessgames.com và api.github.com ngoài repo này bị proxy hoặc phạm vi phiên chặn. Dùng nguồn thay thế hợp lệ (Wikipedia, sách công cộng); khi thiếu nguồn thì không bịa biên bản.
- Ngân sách API $5,00, đã chi $2,72 (`API_COST.md`; QA lần 7 tốn $0,147). Không tự nâng ngân sách.
- Ước tính chi phí trước mỗi lần gọi từng tính dữ liệu base64 của ảnh như chữ, nên một lần chấm 10 khung bị ước tính $2,85 trong khi chi thật khoảng $0,16. Đã sửa: mỗi ảnh tính theo trần 4784 token hình ảnh mà API công bố. Chốt ngân sách vẫn giữ nguyên (`commentary/claude_client.py`, `tests/test_claude_client.py`).

## V2 (trạng thái tóm tắt)

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| 30 ván World Chess Legends có hai nguồn đối chiếu | ✅ | `historical_archive/verification/` (31 hồ sơ) |
| Video V2 (EP001, EP026, SH001, SH002, SH007) | ❌ QA FAIL | `QA_REPORT.md`: trượt phần chấm hình. Giữ nguyên thành phẩm cũ, không xóa |
| Chế độ engine MASTER/GM/TITAN, khai cuộc 100+ dòng, ván AI MASTER, 36 hoạt cảnh bắt quân | ⛔ | Chưa làm |

## Việc tiếp theo theo thứ tự ưu tiên

1. Biên đạo bắt quân có phản ứng nạn nhân (bật lùi, khuỵu, tan biến có thời lượng), khớp tay chân liền, khác biệt hình dáng Trắng/Đen (V2 #13). Bỏ cảnh chờ đôi ở đầu, đưa cảnh cận Vua sớm hơn lúc chiếu hết. Tăng cỡ chữ cột phải cho 480p. QA một lần (khoảng $0,15).
2. EP001 V3, rồi World Chess Legends và AI Gladiators.
3. Shorts, trailer, video dài từ ván giải.
