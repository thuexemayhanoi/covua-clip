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
| Mẫu 30–60 giây ván Opera (nước 10–17) | ✅ đã dựng · ❌ chưa đạt QA | `out/V3S01.mp4` (lần 8, 59,8 s, 1080p30, không commit; cũng chép ra `out/V3_SAMPLE_60S.mp4` và bản 720p cho điện thoại `out/samples/V3_SAMPLE_60S_720p.mp4`; các bản trước giữ ở `out/V3S01_pass6.mp4`, `out/V3S01_pass7.mp4`, mẫu cũ ở `out/V3_SAMPLE_60S_prev.mp4`). QA V3 lần 8: **FAIL**, 3/13 hạng mục đạt ≥ 8,5: bàn 2D 8,6, phụ đề 8,7, lịch sử 10. Thông tin trận 8,2 (lần 7: 8,5). Các hạng mục 3D 6,3–7. Âm thanh và giọng: `null` (giám khảo hình ảnh không chấm được). Xem `V3_QA_REPORT.md` |
| QA V3: 15 hạng mục, ngưỡng 8,5, phép đo + giám khảo Opus trên 10 khung chọn theo quy tắc cố định | ✅ công cụ | `quality_control/qa_v3.py`, `evidence/qa/V3S01_v3.json`. Tất cả 13 phép đo đều đạt |
| Benchmark dựng lớp | ✅ | `V3_BENCHMARK.md`: 3,88 s máy cho 1 s video ở lần 8 (lần 7: 4,43 s; lần 6: 3,64 s). V2 một lớp: khoảng 8,4 s |
| V3_MASTER_MATRIX.xlsx | ✅ | `python -m automation.v3_matrix` (sinh từ evidence) |
| Phát hiện chiến thuật chệch hướng, sửa báo nhầm "xiên" | ✅ | `chess_analysis/tactics.py` (`line_motifs`), `tests/test_tactics.py`. 16.Qb8+ giờ là thí Hậu chệch hướng, không còn là "xiên" |
| EP001 V3, World Chess Legends, AI Gladiators | ⛔ | Chưa làm. Làm sau khi mẫu đạt QA |

Điểm QA V3 qua các lần (giám khảo Opus):

| Hạng mục | Lần 2 | Lần 3 | Lần 4 | Lần 5 | Lần 6 | Lần 7 | Lần 8a | Lần 8 |
|---|---|---|---|---|---|---|---|---|
| Bàn 2D | 8 | 7,5 | 8,2 | **8,5** | 8,4 | **8,5** | 8,4 | **8,6** |
| Nhân vật 3D | 4,5 | 4,5 | 5 | 5,5 | 5,5 | 6,5 | 6,8 | 6,5 |
| Chiến đấu | 3,5 | 4 | 4 | 4,5 | 5 | 5 | 5,8 | 6,3 |
| Máy quay | 4,5 | 4,5 | 5 | 5,5 | 5,5 | 5,5 | 5,7 | 6,5 |
| Ánh sáng | 5 | 5 | 5,5 | 6 | 6 | 6,5 | 7 | 7 |
| Thông tin trận | 8 | 7,5 | 7,8 | **8,5** | 8 | **8,5** | **8,5** | 8,2 |
| Bố cục | 6,5 | 7 | 7,5 | 7,5 | 7,8 | 8 | 7,6 | 8 |
| Điện thoại | 6 | 6 | 6,3 | 6,5 | 6,3 | 7 | 6,8 | 7,3 |
| Lời bình | 5,5 | 6,5 | 7 | 6,5 | 7,4 | 7,5 | 8 | 7,8 |
| Phụ đề | 7 | 7,5 | 6,8 | 8 | 8,2 | **8,5** | **8,5** | **8,7** |
| Engine | 6,5 | 6,5 | 7,4 | 7,5 | 7,5 | 8 | 7,5 | 7,8 |
| Dựng | 5,5 | 6 | 6 | 6,5 | 7,5 | 6,5 | 7,4 | 7,6 |

Lần 8a và lần 8 dùng cùng lời bình nhưng điểm lời bình khác nhau 0,2; giữa lần 7 và 8a là 0,5. Giám khảo dao động khoảng ±0,5, nên một hạng mục ở 8,4–8,6 chưa phải là đạt chắc chắn.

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

Lần 8 đã sửa:
- Nạn nhân không còn bị hit-stop đóng băng. Khi trúng đòn, nạn nhân ngả người trong 0,06 s, bị hất lùi và nhấc khỏi mặt đất, tay văng ra. Người ra đòn vẫn dừng hình trên cú đánh.
- Chớp sáng khi va chạm nhỏ lại.
- Góc đòn Mã/Tượng lệch rộng hơn, khung đặt gần nạn nhân hơn, nên nạn nhân không còn bị cắt ở mép.
- Đã thử góc hai người nhìn ngang và bỏ, vì nhân vật chỉ chiếm khoảng 35–45% chiều cao khung.
- Mở đầu quay Vua Trắng rồi Vua Đen.
- Nước chiếu hết: bàn 2D chạm đúng lúc Xe 3D tới d8, và cắt ngay sang cận Vua bị chiếu hết. Cổng đo `sync` cập nhật theo quy tắc này, vẫn dung sai 1 khung.
- Cột phải: tên kỳ thủ dài xuống hai dòng thay vì co chữ; danh sách nước 33 px; độ sâu và tỉ lệ thắng 33 px; trục đồ thị lớn hơn và không chồng chữ; "▲ 2,9 nghiêng về Trắng".
- Thanh đánh giá bỏ vạch chia, có vạch giữa rõ.
- Huy hiệu đặt ngay ngoài góc ô; viền sáng quân Đen dày hơn.

Giám khảo lần 8 còn nêu:
- Nhân vật dạng ma-nơ-canh, giáp ít chi tiết, mặt Vua Đen tối.
- Ở cảnh đòn, người tấn công nhỏ hoặc sát mép, nạn nhân nhòe ở tiền cảnh, tia lửa che chỗ va chạm (Rxd7).
- Cột phải vẫn nhỏ chữ ở 480p.
- Độ sâu engine nhảy 15–29 mà không giải thích.
- Nhịp cắt đều, ít nhấn ở nước then chốt.
- Hai cảnh hero cuối kéo dài.
- Giám khảo nghi địa điểm "Salle Ventadour". Hồ sơ `historical_archive/verification/HIST_OPERA.json` có hai nguồn trùng khớp ghi Salle Ventadour, nên giữ nguyên.

Điểm nghẽn chính: nhân vật (6,5), chiến đấu (6,3), máy quay (6,5), ánh sáng (7). Cột trái dọc hẹp (528×902) khiến cảnh hai người khó vừa khung mà vẫn đủ lớn. Hướng tiếp theo:
- Biên đạo bắt quân có tư thế ra đòn rõ hơn.
- Cảnh đòn chia hai nhịp, cắt từ người ra đòn sang nạn nhân, thay vì một khung hai người.
- Chi tiết giáp và vật liệu quân Đen sáng hơn.

Bị chặn hoặc chờ duyệt:
- lichess.org, chessgames.com và api.github.com ngoài repo này bị proxy hoặc phạm vi phiên chặn. Dùng nguồn thay thế hợp lệ (Wikipedia, sách công cộng); khi thiếu nguồn thì không bịa biên bản.
- Ngân sách API $5,00, đã chi $3,04 (`API_COST.md`). QA lần 7 tốn $0,147, lần 8a $0,140, lần 8 $0,180; lần chạy lại 8a sau khi sửa cổng đo lấy từ bộ nhớ đệm, $0. Không tự nâng ngân sách.
- Ước tính chi phí trước mỗi lần gọi từng tính dữ liệu base64 của ảnh như chữ, nên một lần chấm 10 khung bị ước tính $2,85 trong khi chi thật khoảng $0,16. Đã sửa: mỗi ảnh tính theo trần 4784 token hình ảnh mà API công bố. Chốt ngân sách vẫn giữ nguyên (`commentary/claude_client.py`, `tests/test_claude_client.py`).

## V3.1 — Bàn cờ dễ đọc trên điện thoại + nhịp bình luận thích ứng (cập nhật 2026-12-17 tối)

| Hạng mục | Trạng thái | Bằng chứng |
|---|---|---|
| Bàn cờ 840 px, 3 bảng màu, mẫu 15 s | ✅ chủ repo chọn **B (v31_sage)** | `docs/v3_1/V31_READABILITY.md`, `evidence/qa/V31_board_readability.json` |
| Nhịp thích ứng + chống lộ đáp án | ✅ `gate_pacing` PASS trên V31EP001 và V31EP002 | `docs/v3_1/V31_PACING.md` |
| V31EP001 (Opera) bản nháp 1, 583 s | ❌ QA FAIL 7,37 (av_sync, phụ đề 22,4 ký tự/s, 3D, mobile) | `evidence/qa/V31EP001_v3.json` |
| V31EP001 bản nháp r2 (sửa: lời tiết lộ trước va chạm, giờ đọc phụ đề, góc 3D chờ đa dạng, chữ 480p) | ❌ QA miễn phí FAIL: chỉ cổng av_sync (10.Nxb5 −129 ms, 13.Rxd7 −97 ms). Phụ đề 20,9 ký tự/s PASS, nhịp PASS, giọng 9,5 | `evidence/qa/V31EP001_r2_v3.json` |
| Nguyên nhân av_sync: limiter master đè tiếng va chạm của nước quyết định (do tiếng boom) | ✅ đã sửa trong mixer (boom trễ 60 ms, chỉ tập nhịp chậm); master dựng lại 12/12 nước ăn quân khớp. ⛔ chưa render lại video r3 | `evidence/qa/V31EP001_avsync_limiter.json`, `audio/mixer.py` |
| V31EP002 (WCh 1886 ván 20): kịch bản 1.664 chữ ($0,2388), giọng, kế hoạch 615,7 s | ✅ kế hoạch · ⛔ chưa render đầy đủ | `work/episodes/V31EP002/` (không commit) |
| Clip mẫu 30 s V31EP002 (khoảnh khắc 7...Qh4+) | ✅ dựng xong · ❌ QA BASIC FAIL 7,85: combat 5,0 (đoạn không có nước ăn quân), ánh sáng 6,2 | `evidence/qa/V31EP002_sample_30s.json`, `evidence/qa/V31EP002_s30_v3.json` |
| V31EP003 (S1R03G03) | ⛔ chưa viết kịch bản | |
| V3EP001–003 (bản V3) | giữ nguyên để rollback | |

Bản nháp V3.1 chưa đóng dấu CVW1 (chủ repo chọn: QA bản nháp trước, đóng dấu sau). Máy này không có
`copyright-owner.local.json`; đóng dấu bằng `python -m copyright_guard mark <nháp> <mới.mp4>` trên máy có cấu hình và registry.

Ngân sách API: chủ repo cấp thêm $20 ngày 2026-12-17, nên trần phiên này là `API_BUDGET_USD=25.00`, đặt bằng biến
môi trường. Mặc định trong mã vẫn là $5,00. Đã chi $4,5475.

## SEASON 01 — HUYỀN THOẠI KỲ ĐÀI THẾ GIỚI (WCL001–WCL020) · bắt đầu 2026-12-18

Lệnh chủ: sản xuất 20 video dài 15–45 phút từ 20 ván lịch sử có thật. Nhánh làm việc `claude/hopeful-fermi-fghpd9`
(dựng trên `claude/affectionate-turing-kvsaek` V3.1 + `main`). Trạng thái từng tập: `evidence/season01/WCLxxx.json`,
bảng tổng: `WORLD_CHESS_LEGENDS_S01_MASTER_MATRIX.xlsx` (sinh bằng `python -m season01.matrix`, không sửa tay).

**Resume (phiên sau):**
```bash
pip install -r requirements.txt && python -m chess_engine.install && (cd web && npm ci) && bash tts/setup_voice.sh
export API_BUDGET_USD=44.55            # $4,55 đã chi trước S01 + $40 chủ repo cấp ngày 2026-12-18 (trần cộng dồn)
bash season01/analyze_all.sh            # bỏ qua ván đã phân tích đủ ngân sách S01
python -m season01.run --scripts-ahead  # viết trước lời bình (chỉ gọi API)
python -m season01.run --all --workers 4
python -m season01.run --status && python -m season01.matrix
```

**Giao hàng (chủ kênh chốt 2026-12-18):** video gửi trực tiếp trong cuộc trò chuyện khi mỗi tập xong (không chép sang nơi khác); SEO cả 20 tập gom vào một bảng: `python -m season01.seo_sheet` → `WORLD_CHESS_LEGENDS_S01_SEO.xlsx`, bản trên Google Drive là Google Sheet `WORLD_CHESS_LEGENDS_S01_SEO` (id `1ergnjUOFIIZpNGZI0ShlXsb6rB2YPUbxEcf2fEVafdc`, thư mục `HUYỀN THOẠI KỲ ĐÀI THẾ GIỚI – Season 01`), cập nhật từng dòng sau mỗi tập. (2026-12-18 16:07 UTC: Sheet và thư mục cũ không còn truy cập được qua Drive đang kết nối, đã tạo lại với id trên; phần lời bình kiểm sự thật toàn bộ bằng `audit_facts` từ commit 4c92def; âm thanh master theo đỉnh sau AAC và có `--fix-audio` từ 29e02ff.)


**Chạy song song (chủ kênh duyệt 2026-12-18):** 18 tập còn lại chia cho phiên gốc + 4 phiên phụ theo `season01/PARALLEL.md` (nhóm A WCL006/008/013/017, B WCL015/016/020, C WCL005/012/014/018, D WCL004/007/011/019; gốc WCL002/003/009/010). Mỗi phiên phụ gửi MP4 trong cuộc trò chuyện của nó, đẩy file nhỏ vào `evidence/season01/delivered/<EP>/` và sổ chi vào `evidence/season01/ledgers/<NHÓM>.jsonl`. Phiên gốc gom Matrix, Google Sheet SEO, CHECKPOINT. Trần API: gốc $28,5, mỗi phiên phụ $24,8 (cùng nền $20,76 đã chi) → tổng ≤ $44,55.

`work/` và `out/` không nằm trong Git: phiên mới phải dựng lại TTS/render của tập chưa giao (kịch bản đã viết chỉ nằm
trong `work/`; bản sao lời bình của tập đã giao nằm ở `out/WORLD_CHESS_LEGENDS_S01/<EP>/<EP>_COMMENTARY.txt`).

| Hạng mục | Trạng thái | Bằng chứng |
|---|---|---|
| Tiếp quản: doctor, Stockfish 19 build lại, Three.js, VieNeu, pytest 101 PASS | ✅ | `evidence/engine_manifest.json`, `python studio.py doctor` |
| Chọn 20 ván (20/20 phân thắng bại, 19 ván tranh ngôi 1886–2024 + 1 ván tranh hạng ba World Cup 2023) | ✅ | `season01/selection.json` |
| Phân tích Stockfish S01: 2 triệu nút/nước MultiPV 3, 15 triệu nút thế quan trọng, 40 triệu nút thế quyết định, Syzygy 3–5 | 🟡 đang chạy | `evidence/analysis/<GAME>.json` (`settings.decisive_nodes = 40000000`) |
| Hồ sơ nhịp `season01`: 900–2700 s, giữ suy nghĩ 5–8 s, 4–8 khoảnh khắc (hạ ngưỡng 0,45 khi ván ít chiến thuật) | ✅ | `cinematic_engine/pacing.py` |
| Hồ sơ QA `production_season_01` (ngưỡng chủ repo đặt; báo cáo QA cũ giữ nguyên) | ✅ | `config/default.json` |
| Từ điển phát âm tên nước ngoài (chỉ giọng đọc; phụ đề giữ chính tả gốc) | ✅ | `tts/pronunciation_vi.json` |
| 3D giản lược ở cảnh tĩnh (`bt_idle`: 15 khung/s lặp khung; đi quân/va chạm 30 khung/s) | ✅ | `renderer/capture.mjs`, `cinematic_engine/broadcast.py` |
| Nhãn biến "BIẾN PHÂN TÍCH – KHÔNG PHẢI DIỄN BIẾN THỰC TẾ" | ✅ | `web/broadcast/js/broadcast.js` |
| CVW1 | ⛔ chờ cấu hình | Máy này không có `copyright-owner.local.json`; bản giao là bản nháp chưa đóng dấu, `<EP>_COPYRIGHT.json` ghi PENDING_MARK và lệnh đóng dấu. Chưa tập nào được DELIVERY_READY |
| WCL001 Steinitz–Zukertort 1886 ván 20 | 🟡 REVIEW (bản nháp đã giao) | 16:07, −14,3 LUFS, TP −3,0, av_sync PASS trên MP4 cuối; QA trượt combat 5,5, camera 5,5, editing 6,5, phụ đề 21,6 ký tự/s; giọng chưa chấm (thiếu ASR lúc QA). `evidence/qa/WCL001_v3.json` |
| **Season 01: 20/20 tập đã dựng và giao bản nháp** (2026-12-18 22:45 UTC) | 🟡 cả 20 REVIEW | Tổng 491 phút (16:07–42:44 mỗi tập). QA `production_season_01` FAIL ở mọi tập, chủ yếu do 3D (combat/camera/characters_3d) và dựng phim; mean 6,77–7,6. Lịch sử 10 ở các tập hai nguồn. MP4 gửi trong cuộc trò chuyện của phiên dựng; SEO 20/20 trong Google Sheet; bảng tổng `WORLD_CHESS_LEGENDS_S01_MASTER_MATRIX.xlsx` |
| Âm thanh còn trượt av_sync trên MP4 cuối | 🟡 chỉ WCL008 | Nước 71 đúng giờ (−5 ms) nhưng tiếng va chạm chỉ nổi 5,7 dB < ngưỡng 6 dB, bị lời/nhạc che. WCL015 đã remix (nhóm B, 2026-12-18 23:10): av_sync PASS. 19/20 tập đạt mọi cổng âm thanh |
| Kịch bản viết trước | ✅ WCL003–WCL020 | `season01/scripts/` |
| Chi API cộng dồn | $27,95 / trần $44,55 (gốc + ledgers A/B/C/D) | `evidence/api_cost_ledger.jsonl`, `evidence/season01/ledgers/` |
| Đối chiếu nguồn thứ hai (Lichess masters) | ✅ 10 ván khớp 100%; 7 ván trước 1961 đã có hai nguồn trong hồ sơ; WCL004 (1927 ván 34), WCL009 (1966 ván 10), WCL010 (1969 ván 19) một nguồn — chủ kênh duyệt giữ nguyên, tiếp tục sản xuất (2026-12-18) | `evidence/season01/cross_checks/` |
| V31EP001 av_sync | 🟡 | Mixer đã sửa từ phiên trước; phiên này kiểm chứng av_sync trên MP4 thật của các tập WCL (cùng mixer). Chưa render lại riêng V31EP001 |

Chưa làm (giới hạn ghi nhận, không giả PASS): phát lại biến phân tích trên bàn 2D (hiện là mũi tên + khối chữ biến);
quốc tịch kỳ thủ (không có nguồn trong hồ sơ, không dùng); tablebase 6–7 quân trực tuyến (lichess bị proxy chặn ở phiên trước).

## V2 (trạng thái tóm tắt)

| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| 30 ván World Chess Legends có hai nguồn đối chiếu | ✅ | `historical_archive/verification/` (31 hồ sơ) |
| Video V2 (EP001, EP026, SH001, SH002, SH007) | ❌ QA FAIL | `QA_REPORT.md`: trượt phần chấm hình. Giữ nguyên thành phẩm cũ, không xóa |
| Chế độ engine MASTER/GM/TITAN, khai cuộc 100+ dòng, ván AI MASTER, 36 hoạt cảnh bắt quân | ⛔ | Chưa làm |

## Việc tiếp theo theo thứ tự ưu tiên

0. (V3.1, làm tiếp ngày mai) Render lại V31EP001 r3 với mixer đã sửa, chạy QA. Render đầy đủ V31EP002, chạy QA. Viết
   kịch bản V31EP003 (S1R03G03, ước tính ~$0,45), làm giọng đọc, render, chạy QA. Mỗi tập chấm vision một lần, khoảng $0,2.
   Gợi ý từ giám khảo cho clip 30 s:
   - ẩn nhãn "nước duy nhất giữ thế" của nước trước trong lúc chờ;
   - không treo phụ đề câu hỏi suốt khoảng im lặng;
   - không ngắt phụ đề giữa câu.

1. Cảnh đòn hai nhịp (người ra đòn rồi nạn nhân), tư thế ra đòn rõ, chi tiết giáp và quân Đen sáng hơn, khớp tay chân liền (V2 #13). Rút gọn cột phải cho 480p. QA một lần (khoảng $0,15–0,18). Còn khoảng $1,96 ngân sách.
2. EP001 V3, rồi World Chess Legends và AI Gladiators.
3. Shorts, trailer, video dài từ ván giải.

## CP-COPYRIGHT • 18/12/2026
- Port module CVW1 từ XQW1, prefix CV riêng; tích hợp mux V1/V2, V3/V3.1, mẫu V3; bảo vệ MP4 cũ khỏi ghi đè. Private config dùng cùng chủ sở hữu, registry cờ vua giữ riêng.
- Thêm cổng SHA-256/ledger trước QA Autopilot và CLI mark/decode/lookup/compare. Xem COPYRIGHT-GUARD.md.
- Kiểm thử cục bộ 4/4 PASS: dọc/ngang + nén/scale; registry/không ghi đè; V2 mux segment cache; V3 composite + bảo toàn packet audio/phụ đề. Kiểm riêng config thật PASS.
- Chưa chạy render tập V3.1 đầy đủ hoặc kiểm upload/download YouTube; không sửa điểm QA phim đã có. Doctor trên snapshot cục bộ thiếu engine/Chromium/TTS và một số thư viện; chỉ kiểm thử watermark/FFmpeg, không gọi API. Không đăng video.

## SEO đủ 50 trận (2026-12-19)
- `season02/seo50_pack.py` gom SRT + thumbnail JPG + SEO JSON cho WCL001–WCL050 vào `work/seo50/` (không commit). Mỗi trận là một video trọn vẹn: chapters, phụ đề và metadata tính trên toàn bộ video, không theo các phần đã cắt để gửi trong chat.
- Đã xoá mã nội bộ WCLxxx khỏi tiêu đề, mô tả và hashtag. Metadata ghi `full_video: true`, trạng thái REVIEW, CVW1 PENDING_MARK.
- Drive: thư mục "HUYỀN THOẠI KỲ ĐÀI THẾ GIỚI – SEO ĐỦ 50 TRẬN" (1IBZq1JyaOhKGxEiscZgNsJcUXH0TkOi5): SRT/THUMBNAIL/SEO_JSON mỗi thư mục 50 file. Sheet danh mục 1a3rB4A6-VO4ybfZ-C7HqE4gGz6c6onAmxsDHF_fmCYI gồm 2 tab: SEO_50_TRAN (có link file) và SEO_CHI_TIET.
- Chạy lại: `python3 season02/seo50_pack.py`.

## Góc bàn cờ cho ô 3D bên trái (2026-12-22)
- Ô trái video dài trước đây quay sát từng chiến binh và cắt cảnh liên tục nên không theo dõi được ván cờ. Nay mặc định là một góc cao đứng yên, thấy trọn bàn (`web/arena/js/boardView.js`), cùng kiểu với `cotuong-clip`.
- Đã đo: 12/12 nước ăn quân ván Opera khớp thời điểm va chạm (lệch dưới 1 ms); góc cũ (`COVUA_LEFT3D=can`) cho ảnh giống hệt từng byte so với trước khi sửa. Dựng một khung khoảng 0,69 s (góc cũ 0,56 s) trên máy 2 nhân.
- Đã nhìn bằng mắt 6 bối cảnh, nước thường, ăn quân, chiếu, nhập thành, chiếu hết và mẫu 11,5 s. Chưa dựng lại tập nào, chưa chạy lại QA; MP4 đã giao giữ nguyên.
- Shorts 9:16 không đổi: vốn đã dùng `broadcast_white` thấy trọn bàn.

## Quân và bàn dễ nhìn hơn cho ô 3D bên trái (2026-12-23)
- Chủ repo báo: bàn trái nhỏ, quân trùng màu bàn, khó nhận ra quân. Đã đổi sang đạo quân trung cổ (`web/arena/js/medieval.js`, thay quân tượng cổ điển dùng tạm trong ngày), bàn gỗ vàng mật ong, vệt nước đi màu lam, ô cờ vuông và to hơn, bỏ sương làm bạc màu, máy quay đứng yên cả ván (không zoom khi ăn quân).
- Đã nhìn bằng mắt ở nhà hát: thế ban đầu, đòn đánh của cả sáu loại quân, chiếu, chiếu hết; mẫu 15 s có tiếng. Đã xem một thế ở năm sân còn lại. Góc quay cũ (Shorts, `COVUA_LEFT3D=can`) cho khung giống hệt từng byte so với trước.
- Thêm mở màn 10 giây `web/intro/` (xem `CAMERA_BIBLE.md`), chưa gắn vào quy trình phim dài. Chưa dựng lại tập nào, chưa chạy lại QA; MP4 đã giao giữ nguyên.
- Còn tồn: ở nước không ăn quân, bàn 2D tới ô đến trước quân 3D (luật `anim_t0`/`anim_t1` có từ trước), chờ chủ repo quyết.

## Giao diện 3.2: bàn thép ở giữa, dùng cho mùa mới (2026-12-25)
- Chủ kênh duyệt bố cục: bàn xanh 2D giữa cột trái với tên hai đối thủ trên và dưới, bàn 3D quân thép ở giữa, thông tin bên phải. Đã nối vào `broadcast.build(ui_version="3.2")`, bộ trộn tiếng, cổng QA và `season01/run.py`. Mùa 1 và 2 giữ 3.1: một khung 3D và một khung 2D của giao diện 3.1 giống hệt từng điểm ảnh so với trước khi sửa.
- QA có giám khảo trên đoạn mẫu 15,2 s (`evidence/qa/STEEL15_r2..r5_v3.json`, hồ sơ production_season_02): 7,57 → 7,95 → 8,0 → **8,35 PASS**, mục thấp nhất là chiến đấu 7,0. Điểm mỗi lần chấm dao động khoảng nửa điểm. Đây là đoạn mẫu, không phải QA của một tập đầy đủ.
- Đã thử đường sản xuất với ván URS1960_SPABRO (có ăn quân kèm phong cấp): 11/11 lần ăn quân khớp tiếng, đã nhìn 4 khung quanh nước phong cấp. Chưa dựng tập đầy đủ nào.
- Ngân sách API: chủ kênh cấp thêm $20 ngày 2026-12-25; trần cộng dồn `API_BUDGET_USD=43.93` (đã chi $23,93 trước đó). Cấp thêm $25 ngày 2026-12-26 cho Mùa 3: trần cộng dồn `68.93`. Cùng ngày cho thêm $20 dự phòng, chỉ dùng khi thiếu. Sau đó chốt cho thêm $20 (gộp các lần duyệt lúc 17:46–17:49 UTC): trần `88.93`, tối đa `108.93` khi dùng cả dự phòng.
- Còn tồn: khai báo `S03` cần hồ sơ dữ kiện (`season03/README.md`); chưa có bản 9:16. Kênh yêu cầu chưa dựng clip.

## Mở màn 10 giây dùng quân thép (2026-12-26)
- `web/intro/` đổi sang quân thép và bàn gỗ óc chó; tiếng do `cinematic_engine/intro.py` sinh bằng mã, trùng mốc hình (`tests/test_v3.py`). Nhạc 10 giây chủ kênh từng giao không có trong phiên này; có tệp thì truyền `--music`.
- PR #4 đã đóng theo lời chủ kênh (mã của PR đã nằm trong `main`).
- Mẫu 20 giây gồm mở màn và 10 giây vào trận: bản nháp chưa đóng dấu, chủ kênh đã duyệt mở màn làm intro chính thức (chỉ âm thanh, không giọng đọc). Bước gắn intro vào đầu tập: `cinematic_engine/intro.py --attach`, đã thử trên clip mẫu, chưa dùng cho tập đầy đủ.
- Điểm giám khảo hình ảnh cho riêng mở màn (chấm ngoài `qa_v3`, 8 mục, 3 bản): trung bình 5,9 → 6,3 → 6,1; **chưa đạt mức 7 chủ kênh yêu cầu**. Bản cuối: nhân vật 6, chiến đấu 5, góc máy 6, ánh sáng 6,5, bối cảnh 5,5, tên kênh 7, xem điện thoại 6,5, nhịp dựng 6,5. Bản cuối được chấm trên 11 khung, hai bản trước trên 9 khung. Lỗi còn lại chủ yếu do kịch bản cảnh: nửa đầu dàn quân dài, ba cú đấu cùng một kiểu khoá kiếm, rừng thông đơn giản, tên kênh hiện đủ chỉ 0,6 giây.
- Sửa lỗi: khoá bộ nhớ đệm khi dựng mở màn nay tính cả mã `web/intro` và `web/arena`; trước đó sửa mã xong vẫn ra hình cũ.

## Mùa 3: tiến độ giao phim (26/12/2026)

- WCL051 đạt QA 8,2/10, thấp nhất 7,5 (`evidence/qa/WCL051_v3.json`; hai vòng trước không đạt, giữ ở `_r1`, `_r2`). Phim đã gửi trong phiên gốc, gói SEO ở `seo/season03/WCL051/`. Chưa đóng dấu CVW1 (`PENDING_MARK`).
- `season03/PILOT_PASS` đã có: phiên gốc dựng WCL052–056, năm nhóm dựng phần của mình và gửi phim trong phiên của nhóm (chủ repo chọn cách này).

### Mùa 3, 27/12/2026 10:45 UTC: 49/50 tập đạt (WCL051, 052, 053, 054, 055, 056, 057, 058, 059, 060, 061, 062, 063, 064, 065, 066, 067, 068, 069, 070, 071, 072, 073, 074, 075, 076, 077, 078, 079, 080, 082, 083, 084, 085, 086, 087, 088, 089, 090, 091, 092, 093, 094, 095, 096, 097, 098, 099, 100); bộ quân và cảnh đánh mới đã được chủ repo đồng ý lúc 16:49 UTC

- Đạt QA và đã giao ở phiên của từng nhóm: WCL051 (8,2), WCL057 (8,13), WCL058 (8,03), WCL060 (8,23), WCL061 (8,0). Bốn tập sau có cảnh đánh đúng 7,0, sát ngưỡng.
- Trượt ở bản cũ, phải dựng lại: WCL052 (cảnh đánh 6,6), WCL059 (6,5), WCL053 (cảnh đánh 6,5 và điện thoại 6,5), WCL063 (cảnh đánh 6,5 và tiếng Vua ăn quân; phần tiếng đã sửa ở 1d0167a).
- **Điểm thật đầu tiên của bản mới (WCL052, 17:05 UTC): trung bình 8,19 nhưng cảnh đánh 6,8, trượt.** Hai quân dính thành một khối đúng lúc chạm, vũ khí không đọc được, vòng sáng và hạt phủ kín ô đích.
- **Sửa lần hai (17:27 UTC, 12367b0):** quân đánh đứng lùi, giữ thế chém với vũ khí duỗi ra; bỏ vòng sáng, bụi, chớp trên ô đích của bộ thép; tia lửa nhỏ lại. Chấm thử trên đúng khung QA: cảnh đánh 7,5 ở cả WCL052 và WCL053. **Điểm phim thật (WCL052, 19:29 UTC): đạt, trung bình 8,1, cảnh đánh 7,5, thấp nhất 7 (điện thoại).** Mở màn 10 giây không đổi (lệch 0 điểm ảnh ở 5 mốc).
- Thanh đánh giá: vạch vàng giữa thanh bị đọc nhầm là ranh giới Trắng/Đen (WCL053 chấm thử mục engine 5,5 dù số đúng), thay bằng hai khấc nhỏ.
- **Chữ cho điện thoại (20:15 UTC):** WCL071 trượt riêng mục điện thoại 6,9. Cột phải 3.2: bỏ năm đã có trong tên giải, dòng Stockfish 36 px, huy hiệu nước đi to hơn, biểu đồ bỏ số ở trục và vẽ nét đậm. Đã đo tên giải của cả 50 tập: không tập nào tràn. Chưa có điểm phim thật với bản này.
- **WCL053 trượt (20:12 UTC):** trung bình 7,87, riêng máy quay 6,5; phim chưa giao. Sửa chung: góc máy 57° lên 60°, quân to hơn, mỗi loại một đòn, quân bị bắt gộp theo loại kèm số lượng, tọa độ bàn xanh 44 px. Chấm thử trên khung WCL053 (trước khi gộp quân bị bắt và phóng tọa độ): máy quay 7,3, giao chiến 7,0, điện thoại 6,9, các mục khác từ 7,2. Chưa có điểm phim thật với bản này.
- WCL054 đang vẽ bằng mã cũ thì dừng, dựng lại cùng WCL053, 055, 056 bằng mã mới.
- WCL065 đã giao còn 5 câu nói sai hướng: 2 câu "Xe lui" khi Xe tiến (39.Rd2; Xe đen h3-h2), 3 câu "Vua lui" khi Vua đi ngang. Chưa sửa. Lời bình WCL053–056 đã đối chiếu từng nước; còn đúng một câu cùng loại ở WCL053 (25...Kh8, "Vua lui vào h8" trong khi Vua đi ngang), chưa sửa.
- **WCL053 đạt (22:38 UTC, bản dựng lại bằng mã mới):** trung bình 8,16, thấp nhất là cảnh đánh 7,3, điện thoại 7,4. Giám khảo chê ô quân bị bắt thiếu Tốt ở 9...cxd4; đối chiếu khung phim thì ô này hiện đúng.
- **WCL071 đạt (nhóm E, 22:47 UTC, chỉ vẽ lại lớp bảng):** trung bình 8,2; điện thoại 7 (trước 6,9), cảnh đánh 7.
- **WCL073 đạt (nhóm B, 22:59 UTC, dựng bằng 02d8560):** trung bình 8,1, thấp nhất 7,5.
- **WCL070 đạt (nhóm D, 23:08 UTC):** trung bình 8,2, thấp nhất 7,5.
- Ảnh bìa có chữ "NƯỚC N ..." nay chiếu đúng thế trước nước N (trước đó lấy khoảnh khắc nghĩ đầu tiên: WCL052 và WCL070 sai). Đã làm lại ảnh WCL052; nhóm D đã làm lại ảnh WCL070 và sửa hai hashtag sai (WCL070, WCL065), 23:12 UTC.
- **WCL076 đạt (nhóm E, 23:28 UTC, chấm lần đầu):** trung bình 8,27, thấp nhất là cảnh đánh 7,2.
- **Tiếng voi rống (`audio/steel.py`, `_roar`):** WCL079 trượt cổng `av_sync` vì ở nước 28…Bxg4 tiếng rống lấn tiếng thép (nổi 5,0 dB, cần 6). Phần chói trên 2,8 kHz của tiếng rống nay được hạ bằng bộ lọc dốc; độ to giữ nguyên (chênh 0,2 dB). Đo trên phần tiếng động của WCL055, 056: 7 pha Tượng ăn quân nổi thêm 8–10 dB. Chỉ đổi tiếng, không đổi hình; phim đã giao giữ nguyên.
- **API bị chặn từ khoảng 03:59 UTC (đã thử lại 04:11 ở phiên gốc, cùng lỗi 400):** hạn mức chi tiêu đặt trong tài khoản API đã hết, tự mở lại 01/01/2027 00:00 UTC, hoặc khi chủ repo nâng. Đây không phải `API_BUDGET_USD` (phiên gốc còn khoảng 1,97 USD). Dựng hình, giọng và các cổng đo máy vẫn chạy; chấm bằng giám khảo thì chờ, không thay bằng cách khác, không ghi PASS. Tập đã PASS mà thiếu SEO: viết `<TẬP>_SEO.json` trong phiên từ dữ kiện đã xác minh, ghi rõ nguồn.
- **WCL079 đạt (nhóm C):** 7,97. Điểm hình lấy từ bộ nhớ đệm đúng yêu cầu cũ (hình không đổi), cổng tiếng đo lại trên phim mới. SEO viết trong phiên.
- **WCL093 đạt (nhóm B, 07:33 UTC, giám khảo của phiên):** trung bình 8,34, thấp nhất là điện thoại 7,2 (gốc 8,1). Đã giao ở phiên nhóm B, gói SEO đã soát.
- **WCL091 đạt 8,23 (thấp nhất điện thoại 7,2) và WCL096 đạt 8,06 (điện thoại đúng 7,0, cảnh đánh 7,04), nhóm E, giám khảo của phiên, 07:35 UTC.** WCL096 đạt sát nút, đúng vùng giám khảo phiên kém nhạy. Gói SEO đang đóng, chưa soát.
- **WCL097 đạt 8,26 và WCL099 đạt 8,16 (phiên gốc, giám khảo của phiên, thấp nhất đều là điện thoại 7,2); đã giao ở phiên gốc.** WCL091 và 096 (nhóm E) đã giao, gói SEO đã soát. Nhóm E xong hết, chỉ còn WCL081 chờ chủ repo; phim MASTER của 081 chỉ nằm trên máy tạm của nhóm E.
- **WCL100 đạt 8,21 (phiên gốc, bản chữ to cho điện thoại):** điện thoại 7,3 (bản cũ 6,9), thấp nhất vẫn là mục này. Đã giao ở phiên gốc. Phiên gốc hết tập phải làm.
- **WCL077 đạt 8,22 (nhóm A, giám khảo của phiên, 07:49 UTC):** thấp nhất điện thoại 7,1. Đã giao ở phiên nhóm A, gói SEO đã soát.
- **WCL088 đạt 8,26 và WCL098 đạt 8,22 (nhóm B, giám khảo của phiên, 08:01 UTC):** thấp nhất điện thoại 7,2 và 7,1. Đã giao, gói SEO đã soát. Nhóm B xong cả 9 tập. Lỗi nhỏ đã biết, chưa sửa: WCL078 ô cận cảnh cắt dòng "Cơ hội Trắng"; WCL063 khoảng 5 câu dùng "về/lên" chưa chuẩn hướng.
- **WCL087 (nhóm A), 08:12 UTC:** câu X021 sai (Tốt đen bắt Hậu ở b4; thật ra chỉ Hậu e7 bắt được). Đã báo nhóm A sửa trước khi giao.
- **WCL084 (nhóm C) đạt 8,32:** thấp nhất là mục điện thoại 7,3; dài 954,1 giây kể cả intro. Lần đo máy đầu trượt cổng phụ đề (21,07 ký tự/giây), nhóm C sửa rồi đo lại 20,7.
- **Rà lời bình theo nhận xét giám khảo (27/12):** đối chiếu dữ kiện engine của 17 tập. Hai câu sai nhỏ trong phim đã giao, chưa sửa, chờ chủ repo: WCL099 câu L059 nói cơ hội Trắng "lên 58 phần trăm" trong khi giảm từ 61; WCL098 câu L078 nói Tốt f5 "chặn đường Tượng", thật ra chặn đường Hậu c2. Vài câu ở WCL077, WCL089 lệch 1 điểm phần trăm, bỏ qua.
- **WCL085 (nhóm D) đạt 8,36:** thấp nhất là mục điện thoại 7,2; dài 1021,9 giây kể cả intro. Mở đầu có nhắc tỉ số trận 4,5–5,5 nên lộ một phần kết cục; không sai dữ kiện. Việc để sau Mùa 3: `tts/vieneu_tts.py` nên loại bản thu có đỉnh 1,0 (WCL090 đã phải thu lại 4 câu).
- **WCL082 (nhóm A) đạt 8,34:** thấp nhất là mục điện thoại 7,3; dài 960 giây.
- **WCL089 (nhóm C) đạt 8,17:** thấp nhất là mục điện thoại 7,1; dài 917,2 giây. Chữ ảnh bìa đổi thành "THÍ HẬU NƯỚC 11" cho khớp thế cờ trên ảnh.
- **WCL090 (nhóm D) đạt 8,06:** thấp nhất là mục điện thoại 7,1; giọng lên 8,5 sau khi thu lại 4 câu (lần đầu 6,5); dài 966,3 giây.
- **WCL094 (nhóm C) đạt 8,29:** thấp nhất là mục điện thoại 7,2; dài 1025,3 giây. Bình luận ghim đã sửa mốc 7:48 thành 8:23 (ff4bd40), phim không đổi. Nhóm C xong cả 8 tập.
- **WCL095 (nhóm D) đạt 8,27:** thấp nhất là mục điện thoại 7,3; dài 1004 giây. Câu mở đầu L001 ("chưa mất quân nào") nói quá: hai bên đã đổi quân và Đen kém một Tốt lúc kết thúc; chưa sửa, chờ chủ repo như các câu khác. Nhóm D xong cả 8 tập.
- **WCL087 (nhóm A) đạt 8,27** (bản đã sửa câu X021, chấm lại một lần): thấp nhất là mục điện thoại 7,2, cảnh đánh 7,34; dài 981 giây; đã giao, gói SEO đã soát.
- **WCL092 trượt cảnh đánh (6,74 sau trừ, 27/12 09:33 UTC):** ô cận cảnh cắt hoặc che nạn nhân. Đã thêm máy cận cảnh tự canh khung (`canCanh.vua`, `web/arena/js/main.js`), bật riêng từng tập bằng `reuse_segments --vua`; tắt cờ thì hình trùng từng điểm ảnh với mã cũ. Động tác không đổi. Nhóm A dựng lại các đoạn ăn quân rồi chấm lại một lần. WCL081 có thể dùng cùng cách nếu chủ repo muốn làm lại.
- **WCL092 (nhóm A) đạt 8,10** sau khi dựng lại 32 đoạn ăn quân bằng ô cận cảnh tự canh khung, chấm đúng một lần: cảnh đánh 7,04 (trước 6,74), điện thoại 7,1; dài 1071 giây. Sát ngưỡng, đúng vùng giám khảo phiên kém nhạy. Bản trượt lưu ở WCL092_r1_v3.json. Nhóm A xong cả 8 tập.
- **Chủ repo duyệt (27/12, sau 10:45 UTC, "Duyệt mà bao video r"):** (1) nhóm E dựng lại WCL081 với ô cận cảnh mới và cột chữ to, chấm lại một lần; (2) bản sửa lời đọc cho WCL063, 065, 072, 095, 098, 099. Công cụ `season03/sua_loi.py`, câu sửa ở `season03/sua_loi_cau/`. WCL099_v2 đạt 8,07 (chấm một lần), đã giao ở phiên gốc 27/12. WCL098_v2 đạt 8,14, đã giao ở phiên nhóm B. WCL095_v2 đạt 8,18, đã giao ở phiên nhóm D. WCL065_v2 (bảng kiểu cũ) trượt điện thoại 6,9, không giao; bản mang bảng kiểu mới chờ chủ repo. WCL072_v2 (3 câu) đạt 8,18, đã giao ở phiên nhóm A; còn ba câu nhỏ có sẵn từ phim cũ chưa sửa (X042, L042, X036). WCL063_v2 (bảng kiểu mới) đạt 7,98, điện thoại 7,0 đúng ngưỡng, đã giao ở phiên nhóm B. Đã giao việc: nhóm A 072, nhóm B 063 và 098, nhóm D 065 và 095.
- **`sua_loi --bang-moi`:** tập dựng trước 20:55 UTC 26/12 (WCL063, có thể cả WCL065) có bảng thông tin kiểu cũ; bản sửa lời mang bảng kiểu mới, đúng tiền lệ `relabel`. Bàn 3D vẫn phải y nguyên; độ lệch cả khung ghi trong `sua_loi.json`.
- **Short mẫu 15 giây (27/12): đạt QA, đã gửi chủ repo.** WCL099 Carlsen – Ernst, khung dọc, bố cục kiểu 3 chủ repo chọn (câu đố trên bàn lớn, intro 0,9 giây, đáp án, cận cảnh Vua ngã, mời xem cả ván). Kịch bản `season03/shorts/WCL099.json`; dựng `python -m cinematic_engine.short --spec … --out work/shorts/<tên>.mp4`; chấm `python -m quality_control.qa_short --spec … --video …`. Điểm hình 11/11 mục từ 7, trung bình 7,38 (`evidence/qa/WCL099_r5_short.json`); mã được người soát độc lập chấm 5,5 rồi 6,5 rồi 7,2, các lỗi nêu ở lần cuối đã vá thêm sau đó và chưa chấm lại. Chưa đóng dấu CVW1. Chưa có phép làm hàng loạt. Giới hạn: câu đố mà ô chiếu hoặc Vua thua nằm ở h1–h4 bị nút YouTube che, máy sẽ từ chối.
- **WCL081 bản 3 chưa đạt (nhóm E, 6385bc6):** trung bình 8,06, 16/16 cổng; cảnh đánh 7,14 (đã qua), điện thoại 6,9 (cần 7). Không giao, không chấm lại bản này. Đã có sẵn mức chữ to thứ hai (`layout.phone = 2`: dòng địa điểm bỏ tên nước, nhãn TRẮNG/ĐEN to hơn), chưa bật. Chủ repo nhắn ở phiên nhóm E "Gửi 801" (hiểu là 081): nhóm E đã gửi bản 3 kèm ghi chú chưa đạt; tập vẫn tính là CHƯA ĐẠT (49/50). Gói SEO của bản này đã có và đã soát (nhóm E, 884ad68). Dựng lại với chữ to và chấm thêm một lần: chờ chủ repo.
- **Chấm bằng quota tài khoản Claude của phiên:** chủ repo nhắn "Hết hạn mức dùng rồi. Chạy bằng quota nick đi" (27/12/2026). Đặt `CLAUDE_QUA_PHIEN=1`: yêu cầu giữ nguyên từng chữ, ghi ra `work/phien/<mã>/`, một tác nhân độc lập của phiên xem ảnh rồi viết `answer.json`, lượt chạy sau đọc lại. Báo cáo và sổ chi ghi `claude-code-session`, 0 USD, không ghi tên model API. Đối chứng lần đầu: WCL056 lệch trung bình −0,02 so với điểm API; bản WCL053 từng trượt (máy quay 6,5) được chấm 7,7, lệch +0,68, tức giám khảo phiên dễ hơn. **Luật chốt trước khi xem ba đối chứng tiếp theo (WCL052 r1, r2; WCL053 r1, đều từng trượt):** với từng mục, độ lệch = trung bình (điểm phiên − điểm API) trên cả năm đối chứng; phim chỉ đạt khi điểm phiên trừ độ lệch dương của mục đó vẫn từ 7 trở lên ở mọi mục. Báo cáo ghi cả điểm gốc lẫn điểm đã trừ. **Kết quả:** độ lệch lớn nhất ở mục điện thoại (+0,9), phụ đề (+0,5), quân 3D (+0,34). Sau khi trừ, hai trong bốn phim từng trượt vẫn trượt đúng mục cảnh đánh; hai phim trượt sát nút (máy quay 6,5 và cảnh đánh 6,8) thì lọt với 7,1 và 7,0: giám khảo phiên kém nhạy hơn ở vùng sát 7. Số liệu ở `quality_control/session_judge_bias.json`. WCL097 và 099 đạt (thấp nhất 7,2); WCL100 trượt mục điện thoại (gốc 7,8, sau trừ 6,9), không nới luật. **Sửa theo ý chủ repo (27/12, "Sửa WCL100 cho dễ xem trên điện thoại đi"):** `layout.phone` trong `ui.json`, chỉ bật cho WCL100: bỏ nhãn "NƯỚC ĐI", hai nước gần nhất thay vì ba, chữ to hơn, biến phân tích chia hai dòng, quân bị bắt không chồng nhau, thẻ kết quả to. Lớp bàn 3D và tiếng giữ nguyên, bản cũ cất thành `cu_*`. Hình đổi nên được chấm lại một lần.
- **Dựng xong, chờ API để chấm (06:56 UTC):** WCL077 (A), 084 (C), 085 (D), 088 (B), 091 (E), 097, 099, 100 (gốc). Chủ repo đang nhờ người nhà mở hạn mức và bảo dừng thử API: chỉ thử lại khi chủ repo nhắn đã mở. Lúc chấm lại phải mở lại bước `qa` nếu nó đã ghi xong với điểm null.
- **WCL100 (phiên gốc):** dựng xong 06:55 UTC, 962 giây, 14/14 pha ăn quân khớp tiếng (thấp nhất 9,5 dB), không vỡ tiếng.
- **Hai lỗi nhóm D tìm ra ở WCL085:** (1) `no_clipping` báo oan vì `decode` gộp stereo thành mono 0,707·(L+R); nay đếm trên từng kênh của phim (`clipped_samples`), tiếng vỡ thật vẫn bị bắt. (2) Hậu ăn quân: tiếng rút kiếm kéo tới sát nhát đầu, nén AAC xong thì nhát chém thứ hai bị đo nhầm là lúc chạm (+128 ms); nay tiếng rút kiếm tắt trước khi chạm. Đo 13 pha Hậu ăn của WCL055, 097, 099 qua 4 kiểu nén: khoảng cách hẹp nhất từ 1,0 lên 7,7 dB. Đo khớp tiếng phải đo trên MP4, không phải WAV.
- **WCL099 (phiên gốc):** dựng xong, 16/16 pha ăn quân khớp tiếng (thấp nhất 8,9 dB); đã vẽ lại lớp chữ vì tên giải rớt chữ "C" xuống dòng (dấu cách không ngắt trong `v3/ui.json`). Chờ API để chấm. WCL100 dựng tiếp theo.
- **WCL097 (phiên gốc):** dựng xong; lượt đo đầu trượt `av_sync` ở nước 28…Bxe5 (5,4 dB) vì tiếng được trộn từ đầu buổi dựng, trước bản sửa voi rống. Đã trộn lại (05:13 UTC): 24/24 pha đạt, thấp nhất 8,2 dB, nước 28…Bxe5 lên 12,7 dB; hình giữ nguyên, chờ API để chấm. `v3_render.run` nay trộn tiếng sau khi vẽ xong hình.
- **WCL080 đạt (nhóm D):** 8,13, chấm trước khi bị chặn.
- **WCL072 đạt (nhóm A):** 7,97. Lỗi lọt vào phim đã giao: câu X051 ở nước 18 nói Tượng g3 sắp ăn Tốt f5, nhưng Tượng g3 đi ô đen, f5 là ô trắng. Chờ chủ repo quyết có làm bản `_v2` không (cùng WCL065).
- **WCL086 đạt (nhóm E):** 8,27, chấm lần đầu.
- **WCL083 đạt (nhóm B):** trung bình 7,9; quân 3D và engine vừa đúng 7.
- **WCL056 đạt (phiên gốc):** trung bình 8,3, mọi mục từ 7,5; đã giao 02:50 UTC, ảnh bìa theo nước 25.Re7+. Lần đo đầu trượt cổng nhịp kể (`WCL056_r1_v3.json`): hai câu mang nhãn câu đố/đáp án ở nước 29.Ra7, nước không phải lúc đố. `produce.py` vốn xếp chúng như câu thường; `gate_pacing` nay đo theo đúng cách đó (có test, vẫn bắt lỗi khi câu nói trước lúc quân chạm ô). Phim và điểm giám khảo giữ nguyên, lấy từ bộ nhớ đệm.
- **WCL055 đạt (phiên gốc):** trung bình 8,29, thấp nhất 7,3 (điện thoại, lời bình); đã giao 01:50 UTC. Ảnh bìa làm lại theo nước 39.Qe4+ (chữ "nước đi quyết định" không có số nước nên máy lấy nước 18). **WCL067 đạt (nhóm A):** trung bình 8,03; cảnh đánh và điện thoại vừa đúng 7; một câu hơi sai còn lại: "Mã d7 trở về f6" (Mã này chưa từng ở f6).
- **WCL078 đạt (nhóm B):** trung bình 8,12; quân 3D, cảnh đánh, điện thoại đều vừa đúng 7. **WCL075 đạt (nhóm D):** trung bình 8,17, điện thoại vừa đúng 7.
- Tên giải và địa điểm cùng xuống hai dòng thì ô cận cảnh cắt ngang dòng "Cơ hội Trắng" (WCL078): nay dòng này chờ hết pha đánh mới hiện.
- **WCL081 trượt (nhóm E, 27/12 01:00 UTC):** trung bình 7,86, riêng cảnh đánh 6,5. Lỗi thật ở mã chung: lúc trúng đòn, nạn nhân đã văng khỏi ô bị ăn nên ô đích gần như trống.
- **Đã thử sửa pha ăn quân rồi trả lại mã cũ (27/12, `web/arena` = b97e561):** hai kiểu mới đều không hơn. Kiểu 1 (3cea678, nạn nhân ngã gần ô): WCL081 chấm lại vẫn 6,5; chấm thử khung WCL054 được 7,0. Kiểu 2 (quân đánh lao hẳn vào ô, mỗi loại quân một lực, vòng xung kích; chưa từng đưa vào nhánh): 6,5 trên khung WCL056. Mã cũ trên đúng các khung đó: 7,0. Mọi tập đã đạt đến lúc này đều dựng bằng mã cũ, cảnh đánh 7,0 đến 7,8. Chênh nửa điểm nằm trong khoảng dao động của giám khảo, nên không đổi tiếp khi chưa có cách đo tốt hơn.
- **WCL081 chấm lần 2 (3cea678):** vẫn trượt, cảnh đánh 6,5 và điện thoại 6,5, trung bình 7,8. Để lại, chưa giao.
- **WCL054 đạt (27/12 00:35 UTC, chấm lần đầu):** trung bình 8,03, thấp nhất là cảnh đánh 7,0.
- **WCL074 đạt (nhóm C, 27/12 00:29 UTC, chấm lần đầu):** trung bình 8,30, thấp nhất 7,5.
- **WCL069 đạt (nhóm C, 23:50 UTC):** lần 1 trượt vì lời bình 6,5; thay 8 câu rồi chấm lại được trung bình 8,24, thấp nhất 7,4 (lời bình 7,8). Báo cáo lần 1: `evidence/qa/WCL069_r1_v3.json` trên nhánh nhóm C.
- WCL051 có bản `_v2` bỏ 3 nhãn "không phải ván thật" đặt nhầm; bản cũ giữ nguyên.
- Bản mới: quân có dấu hiệu riêng từng loại, hai quân đang đánh to hơn, tia lửa và vết nung thay khối đỏ, ô cận cảnh ở góc dưới cột phải lúc ăn quân. Chấm thử trên đúng khung QA: WCL059 cảnh đánh 7,5, WCL052 cảnh đánh 7,4, mọi mục từ 7 trở lên. Đây là chấm thử trên khung tĩnh, chưa phải QA của phim hoàn chỉnh.
- Mở màn 10 giây không đổi: 9 mốc so từng điểm ảnh, lệch 0.
- Các nhóm được gộp bản này từ 26/12/2026 16:55 UTC; tập trượt (052, 053, 059, 062, 063) dựng lại bằng bản mới.
- Nhãn "không phải ván thật" hiện nhầm ở phim đã giao: WCL051 (3 chỗ), WCL058 (1), WCL060 (2). Sửa bằng `season03/relabel.py`.
- Sổ chi phí bị ghi đè lúc 15:09 UTC, đã dựng lại 8 dòng từ `.cache/claude` (có `note`), tổng khớp 30,3097 USD mà chốt ngân sách in ra trước đó.

## Loạt Lê Quang Liêm – Carlsen (cập nhật 28/12/2026)

- **QL02:** đạt QA (trung bình 8,04, mục thấp nhất 7,00), đã giao, SEO ở `seo/hub_quang_liem/QL02/`.
- **QL03:** đạt QA ở bản dựng thứ tư (trung bình 8,17; thấp nhất: điện thoại 7,30, pha đánh 7,34, máy quay 7,38, nhân vật 7,46), đã giao 28/12, SEO ở `seo/hub_quang_liem/QL03/`. Ba bản trước trượt: pha đánh 6,94; nhân vật 6,96; nhân vật 6,96. Bản đạt có dáng người rõ hơn từ trên cao (`dangNguoi`) và ô chân dung quân vừa đi (`chan_dung`, `add_portraits`); các tập sau dùng đúng bản này.
- **QL04:** đạt QA ngay lần đầu (trung bình 8,37; thấp nhất: điện thoại 7,30, nhân vật 7,66), đã giao 28/12, SEO ở `seo/hub_quang_liem/QL04/`.
- **QL05:** đạt QA ngay lần đầu (trung bình 8,10; thấp nhất: điện thoại 7,10, nhân vật 7,26), đã giao 28/12, SEO ở `seo/hub_quang_liem/QL05/`.
- **QL06:** đạt QA ngay lần đầu (trung bình 8,24; thấp nhất: điện thoại 7,30, pha đánh 7,34), đã giao 28/12, SEO ở `seo/hub_quang_liem/QL06/`.
- **QL07:** đạt QA ngay lần đầu (trung bình 8,15; thấp nhất: nhân vật 7,06, điện thoại 7,10), đã giao 29/12, SEO ở `seo/hub_quang_liem/QL07/`.
- **QL08:** đạt QA ngay lần đầu (trung bình 8,32; thấp nhất: điện thoại 7,20, máy quay 7,48), đã giao 29/12, SEO ở `seo/hub_quang_liem/QL08/`. Intro các phim QL02–QL07 đã giao bị vỡ khối nhẹ vì trần dữ liệu chung; từ QL08 đã sửa (`intro.attach`).
- **QL09:** đạt QA ngay lần đầu (trung bình 8,14; thấp nhất: điện thoại 7,20, pha đánh 7,34), đã giao 29/12, SEO ở `seo/hub_quang_liem/QL09/`. Ảnh bìa chụp thế trước nước 31…Bd4 nhờ `thumb_ply` trong `games.json`.
- **QL01:** lần đầu trượt vì chỉ có một nguồn biên bản; dựng lại bằng hình mới sau khi The Week in Chess số 1677 có ván này (trùng cả 62 nước). Đạt QA (trung bình 8,24; thấp nhất: nhân vật 7,26, pha đánh 7,34), đã giao 29/12, SEO ở `seo/hub_quang_liem/QL01/`.
- **QL11:** đạt QA 16/16, trung bình 8,22, thấp nhất điện thoại 7,30; dài 26:30; đã giao 29/12, SEO ở `seo/hub_quang_liem/QL11/`.
- **QL10:** đạt QA 16/16, trung bình 8,49, thấp nhất điện thoại 7,50; dài 43:42; đã giao 29/12, SEO ở `seo/hub_quang_liem/QL10/`. Lỗi nhỏ còn lại: từ nước 100, số nước dính sát tên nước trong ô ghi nước.
- **QL12:** đạt QA 16/16, trung bình 8,32, thấp nhất điện thoại 7,40; dài 22:02; đã giao 29/12, SEO ở `seo/hub_quang_liem/QL12/`.
- **QL19:** đạt QA 16/16, trung bình 8,26, thấp nhất điện thoại 7,20; dài 23:49; nhóm E đã giao trong phiên nhóm E 29/12, SEO ở `seo/hub_quang_liem/QL19/`.
- **QL16:** đạt QA 16/16, trung bình 8,34, thấp nhất điện thoại 7,30; dài 27:37; nhóm B đã giao trong phiên nhóm B 29/12, SEO ở `seo/hub_quang_liem/QL16/`.
- **QL17:** đạt QA 16/16, trung bình 8,09, thấp nhất ánh sáng 7,16; dài 30:28; nhóm C đã giao trong phiên nhóm C 29/12, SEO ở `seo/hub_quang_liem/QL17/`. Ảnh bìa QL06 và QL17 đã sửa ngắt dòng (`thumb_cuts` trong `season01/run.py`).
- **QL15:** đạt QA 16/16, trung bình 8,30, thấp nhất điện thoại 7,30; dài 25:19; nhóm A đã giao trong phiên nhóm A 29/12, SEO ở `seo/hub_quang_liem/QL15/`.
- **QL18:** đạt QA 16/16, trung bình 8,30, thấp nhất điện thoại 7,20; dài 41:18; nhóm D đã giao trong phiên nhóm D 29/12, SEO ở `seo/hub_quang_liem/QL18/`.
- **QL20:** đạt QA 16/16, trung bình 8,36, thấp nhất điện thoại 7,30; dài 23:13; nhóm A đã giao trong phiên nhóm A 29/12, SEO ở `seo/hub_quang_liem/QL20/`.
- **QL13:** đạt QA 16/16, trung bình 8,20, thấp nhất cảnh đánh 7,14; dài 39:56; đã giao 29/12, SEO ở `seo/hub_quang_liem/QL13/`.
- **QL24:** đạt QA 16/16, trung bình 8,34, thấp nhất điện thoại 7,30; dài 23:13; nhóm E đã giao trong phiên nhóm E 29/12, SEO ở `seo/hub_quang_liem/QL24/`.
- **QL21:** đạt QA 16/16, trung bình 8,34, thấp nhất cảnh đánh 7,34; dài 32:13; nhóm B đã giao trong phiên nhóm B 29/12, SEO ở `seo/hub_quang_liem/QL21/`.
- **QL14:** đạt QA 16/16, trung bình 8,34, thấp nhất điện thoại 7,50; dài 25:01; đã giao 29/12, SEO ở `seo/hub_quang_liem/QL14/`.
- **QL22:** đạt QA 16/16, trung bình 8,23, thấp nhất điện thoại 7,00 (đúng mức đạt); dài 27:16; nhóm C đã giao trong phiên nhóm C 29/12, SEO ở `seo/hub_quang_liem/QL22/`.
- **QL25:** đạt QA 16/16, trung bình 8,24, thấp nhất điện thoại 7,20; dài 32:18; nhóm A đã giao trong phiên nhóm A 29/12, SEO ở `seo/hub_quang_liem/QL25/`. Nhóm A xong cả ba tập.
- **QL23:** đạt QA 16/16, trung bình 8,31, thấp nhất điện thoại 7,20; dài 29:32; nhóm D đã giao trong phiên nhóm D 29/12, SEO ở `seo/hub_quang_liem/QL23/`. Nhóm D xong phần mình (QL18, QL23).
- **QL29:** đạt QA 16/16, trung bình 8,34, thấp nhất điện thoại 7,20; dài 20:50; nhóm E đã giao trong phiên nhóm E 29/12, SEO ở `seo/hub_quang_liem/QL29/`.
- **QL26:** đạt QA 16/16, trung bình 8,32, thấp nhất giao chiến 7,44; dài 29:30; đã giao 29/12, SEO ở `seo/hub_quang_liem/QL26/`. Phần dựng ở phiên gốc đã hết.
- **QL27:** đạt QA 16/16, trung bình 8,31, thấp nhất điện thoại 7,10; dài 24:54; nhóm C đã giao trong phiên nhóm C 30/12, SEO ở `seo/hub_quang_liem/QL27/`. Nhóm C xong cả ba tập.
- **QL28:** đạt QA 16/16, trung bình 8,34, thấp nhất điện thoại 7,30; dài 23:06; nhóm B đã giao trong phiên nhóm B 30/12, SEO ở `seo/hub_quang_liem/QL28/`. Nhóm B xong phần mình (QL16, QL21, QL28).
- **QL30:** đạt QA 16/16, trung bình 8,44, thấp nhất điện thoại 7,30; dài 19:37; nhóm E đã giao trong phiên nhóm E 30/12, SEO ở `seo/hub_quang_liem/QL30/`. **Đủ 30/30 phim của loạt.**
- **30 Short dọc của loạt (30/12/2026): xong 30/30, đã lên Google Drive.** Mỗi Short đạt 8/8 phép đo và mọi mục từ 7,0 trở lên; trung bình cả loạt 7,71 (cao nhất QL06 7,98; thấp nhất QL03, QL04, QL12 7,52). Kịch bản `hub_quang_liem/shorts/`, SEO `seo/hub_quang_liem_shorts/`, điểm và các bản trượt `evidence/hub_quang_liem/shorts/`. Đã đếm trên Drive: 30 MP4 và 90 tệp SRT/JPG/JSON, không trùng. Tiêu đề nào cũng mở đầu bằng "Lê Quang Liêm" (chủ repo yêu cầu). Cách làm: `hub_quang_liem/PARALLEL_SHORTS.md`. Bài học: đáp án phải có pha ăn quân hoặc chiếu thật; QL05 và QL10 bản đầu trượt vì đoạn không có cú ăn quân nào. Màu bàn và cỡ quân của các Short làm trước (như QL07, QL08) hơi khác các Short làm sau 4d29c951. QL26 còn khoảng 2 giây Xe bị cắt đỉnh (giây 18).
- **Dấu CVW1:** chủ repo trả lời 30/12/2026 là không cần đóng dấu cho 30 phim của loạt này. Hồ sơ giao vẫn ghi PENDING_MARK vì phim thật sự chưa có dấu.
- **Độ nhiễu của giám khảo:** 25 lượt chấm loạt QL có điểm thô nhân vật từ 7,2 đến 8,0 trong khi ngưỡng thô là 7,34. Chưa đổi cách chấm; chờ chủ repo quyết.
- **Bộ quân bản 2 (28/12):** sửa theo lời chê của giám khảo: Mã Trắng tối lẫn phe, mặt Hậu không rõ, váy giáp rối. Chấm thử sau khi sửa (không phải điểm chính thức): QL03 nhân vật 7,16, pha đánh 7,24, máy quay 7,68; QL04 lần lượt 7,36, 7,44, 7,68. Sau lần chấm thử đó còn chỉnh thêm màu Mã Đen, chưa chấm lại.
- **Góc máy:** từ QL03 dùng 71 độ; ở 66 độ QL04 chấm thử máy quay 6,98 vì quân cùng cột che nhau.
- **Lời và giọng đọc:** xong cả 30 tập (QL01–QL30).
- **Chạy song song (29/12, chủ repo: "Mở thêm 5 phiên riêng vậy"):** nhóm A `session_011a4ufspMWH7vRgK7CPRXkd` (QL15, 20, 25), B `session_011a4ufvofA6LrvgwbDgEa85` (QL16, 21, 26), C `session_011a4ufuJK3Yykpk96qxHTh2` (QL17, 22, 27), D `session_011a4ufsdzuhjZGKUyZKCUah` (QL18, 23, 28), E `session_011a4ufwwCrrhPMvJy8WCxzM` (QL19, 24, 29, 30); phiên gốc làm QL01–QL14. Cách làm: `hub_quang_liem/PARALLEL.md`.
- **Giọng của kênh (30/12/2026):** chủ repo chốt `Hải Đăng` cho mọi phim và Short mới, đặt ở `config/default.json`; phim đã giao (Mùa 1–3, QL01–QL30) giữ `Thiện Minh`. Tên giọng bị chặn trong mọi kịch bản và SEO (`tts/giong.py`, `tests/test_giong.py`). Số đo: `tts/GIONG_TRE.md`.
