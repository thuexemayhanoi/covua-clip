# V3 BASIC PRODUCTION — chốt cấu hình sản xuất

Chốt ngày 2026-12-17 theo chỉ thị của chủ repo: dừng chạy theo ngưỡng 8,5 cho mọi hạng mục, nghiệm thu V3 theo chuẩn BASIC,
sản xuất thử 3 ván hoàn chỉnh, nâng chất lượng 3D để dành cho V4.

## Điều kiện chốt và bằng chứng

| Điều kiện | Kết quả | Bằng chứng |
|---|---|---|
| Mẫu V3S01 (ván Opera, nước 10–17, 59,8 s) đạt chuẩn BASIC | ✅ PASS, điểm trung bình 7,99 | `evidence/qa/V3S01_v3.json` (QA BASIC lần 2) |
| Toàn bộ phép đo kỹ thuật đạt | ✅ | cùng file: `moves`, `record`, `sync`, `av_sync`, `loudness`, `no_clipping`, `voice_lines`, `layout`, `contrast`, `subtitles`, `commentary`, `spoilers`, `camera`, `engine`, `history`, container, khung đen/đứng hình |
| Biên bản ván và dữ kiện lịch sử chính xác | ✅ | `gate_record`: nước đi khớp `moves_sha256` của `historical_archive/verification/HIST_OPERA.json` (hai nguồn trùng khớp); 7/7 dữ kiện có trích dẫn |
| Âm thanh và giọng đọc đo trên âm thanh thật | ✅ âm thanh 10, giọng 9,5 | `quality_control/audio_v3.py`: nhận dạng lại từng câu trên bản trộn cuối, tiếng va chạm lệch hình 0–13 ms (chuẩn EBU R37: sớm ≤ 40 ms, trễ ≤ 60 ms) |

QA BASIC lần 1 trên cùng mẫu trước khi sửa cột phải: FAIL (điện thoại 6,5; engine 6,0), lưu nguyên ở
`evidence/qa/history/V3S01_v3_basic_run1.json`. Ở lần đó giám khảo cho rằng sau 14...Qe6 có chiếu hết bắt buộc sau 3 nước;
Stockfish 19 ở độ sâu 34 cho thấy Đen tránh được bằng 15...Qxd7 (+11,96), nên con số +12,5 trên màn hình đúng. Báo cáo
không bị sửa: điểm lần 1 giữ nguyên là FAIL; lần 2 là lần chấm mới sau khi sửa giao diện, cùng quy tắc chọn khung.

Biên độ còn mỏng ở các hạng mục 3D: máy quay 6,2, chiến đấu 6,3, nhân vật 6,8 (tối thiểu 6). Giám khảo dao động khoảng
±0,5 giữa các lần chấm, nên một tập mới vẫn có thể trượt ở các hạng mục này.

## Chuẩn nghiệm thu (config/default.json → `qa_v3`)

| Hạng mục | Tối thiểu BASIC | Mục tiêu phát sóng (V4) |
|---|---|---|
| Điểm trung bình 15 hạng mục | 7,5 | — |
| Nhân vật 3D, chiến đấu, máy quay | 6 | 8,5 |
| Ánh sáng / vật liệu | 6,5 | 8,5 |
| Bàn cờ 2D, phụ đề | 8 | 8,5 |
| Các hạng mục còn lại | 7 | 8,5 |

Không nới: luật cờ, biên bản so với nguồn, đồng bộ 3D/2D (1 khung), đồng bộ tiếng/hình (EBU R37), âm lượng −14 ± 1 LUFS và
đỉnh ≤ −1 dBTP, bố cục, tương phản, kỹ thuật container. Mỗi lần QA ghi kết luận theo cả hai chuẩn (`profiles`).

## Cấu hình được chốt

| Thành phần | Phiên bản |
|---|---|
| Engine | Stockfish 19 (`sf_19`, SHA-256 trong `evidence/engine_manifest.json`), phân tích 1,5 triệu nút/nước, 8 triệu+ ở nước then chốt, MultiPV 3 |
| Tàn cuộc | Syzygy 3–5 offline (`chess_analysis/endgame.py`) |
| Lời bình | Claude Opus 5.5 qua `commentary/writer.py`, mọi câu qua `writer.validate()`; ngân sách `API_BUDGET_USD` $5 |
| Giọng đọc | VieNeu-TTS v3 Turbo (Apache-2.0, ONNX int8, CPU), giọng "Hải Đăng" (phim giao trước 30/12/2026: "Thiện Minh"); checksum `tts/model.sha256` |
| Âm thanh | `audio/mixer.py` (tổng hợp bằng mã, không mẫu), tiếng va chạm theo Master Timeline, master −14 LUFS |
| Dựng hình | three.js r187 + Chromium headless (SwiftShader); lớp 3D 528×902 và lớp giao diện 1920×1080, ghép ffmpeg |
| Giao diện | `web/broadcast/js/broadcast.js`, giao diện `emerald` |
| QA | `quality_control/qa_v3.py` (giám khảo Claude Opus 5.5 trên 10 khung chọn theo quy tắc cố định) + `quality_control/audio_v3.py` (faster-whisper large-v3-turbo offline, `bash quality_control/setup_asr.sh`) |

## Quy trình sản xuất một ván

```
python -m chess_analysis.analyze --pgn <nguồn.pgn> --index <n> --id <GAME>     # hoặc --game S1RxxGyy
# thêm một mục <EP> vào cinematic_engine/v3_episodes.json (ván, số chữ, sân 3D, dòng thẻ trận có nguồn)
python -m cinematic_engine.v3_episode --ep <EP>                                # lời bình (API) + TTS + kế hoạch V3
python -m cinematic_engine.v3_render --ep <EP> --workers 4
python -m quality_control.qa_v3 --ep <EP> --game <GAME> --vision 1
python studio.py report
```

Mọi bước ghi ra đĩa và chạy tiếp được; không bước nào để LLM chọn nước đi. Lời bình đã lưu (`script.json`) được dùng lại;
câu sửa tay ghi vào `script["edits"]` (trước, sau, lý do) và phải qua lại `writer.validate()`. Dữ kiện lịch sử chỉ đến
từ `historical_archive/verification/<GAME>.json` mức `two_sources_identical`.

Ánh sáng 3D theo sân: `BATTLE_TUNE` (nhà hát opera, sảnh đêm) và `BATTLE_ENV_TUNE` cho sân ban ngày (Colosseum: ánh sáng
môi trường 0,25, phơi sáng 0,72), chọn bằng khung tĩnh trước khi render (`cinematic_engine/broadcast.py`).

## Không thuộc phạm vi BASIC (để dành cho V4)

- Nhân vật 3D chi tiết hơn (giáp, mặt, vật liệu), biên đạo chiến đấu hai nhịp, cảnh đòn không bị cắt mép trong cột dọc hẹp.
- Nâng các hạng mục lên 8,5.
- Pipeline V1/V2 giữ nguyên: QA V1/V2 (`quality_control/qa.py`) không đổi; bộ trộn chỉ đổi vị trí tiếng va chạm khi có Master Timeline V3.
