# ARCHITECTURE — Đấu Trường Cờ Vua 3D

```
 Stockfish 19 (2 tiến trình độc lập)          PGN lịch sử (phạm vi công cộng)
        │  chess_engine/match.py                     │
        ▼                                            ▼
 evidence/games/<id>.json  ── tournament/ ──►  chess_database/library.py (SQLite + license register)
   (UCI log, sha256, resumable)                      │
        └───────────────┬────────────────────────────┘
                        ▼
        chess_analysis/analyze.py   (MultiPV, nút sâu cho thế then chốt, Syzygy)
        chess_analysis/tactics.py   (motif + bằng chứng: ghim/xiên/đòn đôi/thí/chiếu…)
        chess_analysis/selection.py (chấm điểm ván, chọn khoảnh khắc)
                        │ evidence/analysis/<id>.json
                        ▼
        commentary/writer.py ── Claude Opus (viết) ─► validate() ─► Claude Haiku (sửa) ─► fallback mẫu
                        │  (claude_client.py: ngân sách, cache, sổ chi phí)
                        ▼
        cinematic_engine/produce.py
          ├─ tts/vieneu_tts.py   (VieNeu-TTS v3 Turbo, CPU, offline, sha256 model)
          ├─ cinematic_engine/episode.py  (timeline tất định: nước, giữ nhịp, shot, overlay, HUD, phụ đề)
          └─ work/episodes/<EP>/{script.json, tts/, episode.json, narration.json, subtitles.srt}
                        │
          ┌─────────────┴──────────────┐
          ▼                            ▼
 audio/mixer.py + synth.py       renderer/render.py ─► renderer/capture.mjs ─► Chromium/SwiftShader
 (nhạc gốc, SFX, ducking,        (chia đoạn 240 khung, song song, resume)     web/arena/js/* (three.js r187)
  −14 LUFS, TP −1.5 dBTP)              │ ffmpeg H.264 yuv420p BT.709
          └─────────────┬──────────────┘
                        ▼
             out/<EP>.mp4 (AAC 48 kHz, phụ đề mov_text, faststart)
                        ▼
 quality_control/qa.py (ffprobe, loudness, đen/đóng băng, độ phủ bàn cờ, nước đi = biên bản, kiểm chứng lời bình, Claude Vision)
                        ▼
 youtube_seo/seo.py (metadata, chương; KHÔNG tự đăng) ─► automation/master_matrix.py ─► MASTER_MATRIX.xlsx
```

## Nguyên tắc

1. **Engine quyết định nước đi; LLM chỉ viết chữ.** Claude không bao giờ thấy hay đề xuất nước cho ván đấu chính thức. Nước trong video đi qua ba lớp kiểm tra:
   - lấy từ biên bản engine hoặc PGN;
   - `episode.replay` dựng lại bằng python-chess, có assert;
   - QA so khớp lại với biên bản.
2. **Mọi khẳng định chiến thuật phải có bằng chứng.** `tactics.detect` trả về motif kèm ô cờ. `writer.validate` chặn câu nhắc tới chiến thuật hoặc ô cờ không có trong dữ kiện, chặn số thập phân, và chặn câu nói "engine chơi" với ván lịch sử.
3. **Tất định.** Trang 3D không dùng `requestAnimationFrame`, `Math.random` hay đồng hồ. `renderAt(t)` là hàm thuần của t, nên render chia đoạn hoặc chạy lại đều cho khung giống hệt.
4. **Resume ở mọi tầng.**
   - Ván cờ: `work/games/*.state.json` cập nhật sau mỗi nước.
   - Lời bình: cache Claude trên đĩa.
   - TTS: cache theo hash câu.
   - Render: đoạn nào xong có tệp `.done`.
   - Autopilot: `work/jobs/<EP>.json`.
5. **Chi phí có trần.** `API_BUDGET_USD` (mặc định 5,00) được kiểm tra trước mỗi lệnh gọi bằng ước lượng xấu nhất; có sổ chi phí riêng. Không dùng API video trả phí.
6. **Không tự đăng YouTube.** Trạng thái tối đa tự động hoá đạt được là OWNER_REVIEW.

## Thư mục

| Thư mục | Vai trò |
|---|---|
| chess_engine/ | build và kiểm tra Stockfish, phát hiện CPU, chế độ chơi, UCI wrapper có log, trận đấu resume, Syzygy |
| chess_database/ | SQLite library, PGN lịch sử, opening book có phiên bản và rollback |
| tournament/ | 16 kỳ thủ hư cấu (cùng engine, khác repertoire và ngân sách nút), Swiss / vòng tròn / knockout |
| chess_analysis/ | phân tích MultiPV, motif chiến thuật, chọn ván và khoảnh khắc |
| commentary/ | Claude client có ngân sách, writer và validator |
| tts/ | VieNeu-TTS (venv riêng) |
| audio/ | nhạc và SFX tổng hợp, mix, master loudness |
| cinematic_engine/ | timeline episode, kế hoạch sản xuất |
| web/arena/ | cảnh three.js: bàn cờ, môi trường, nhân vật, rig, clip, biên đạo, camera, HUD, FX |
| renderer/ | capture Playwright, render chia đoạn và mux |
| quality_control/ | QA đo thật |
| youtube_seo/ | metadata YouTube |
| automation/ | MASTER_MATRIX.xlsx |
| benchmarks/ | benchmark engine |
| evidence/ | bằng chứng: benchmark, biên bản, phân tích, QA, sổ chi phí, chọn giọng |
| .github/workflows/ | CI (test) và render-episode (chạy thủ công, chia shard) |
| studio.py | CLI tổng |
