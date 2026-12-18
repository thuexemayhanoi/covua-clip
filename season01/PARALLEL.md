# Season 01 — chạy song song nhiều phiên

Chủ kênh duyệt ngày 2026-12-18: chia 18 tập còn lại cho 5 phiên Claude Code (mỗi phiên 4 vCPU) để rút thời gian.
Phiên điều phối (phiên gốc) giữ WCL002, WCL003, WCL009, WCL010 và gom kết quả (Master Matrix, Google Sheet SEO,
CHECKPOINT). Mỗi phiên phụ chỉ làm đúng nhóm tập của mình.

| Nhóm | Tập |
|---|---|
| gốc | WCL002, WCL003, WCL009, WCL010 |
| A | WCL006, WCL008, WCL013, WCL017 |
| B | WCL015, WCL016, WCL020 |
| C | WCL005, WCL012, WCL014, WCL018 |
| D | WCL004, WCL007, WCL011, WCL019 |

## Phiên phụ: các bước

```bash
cd covua-clip && git checkout claude/hopeful-fermi-fghpd9 && git pull
pip install -r requirements.txt && (cd web && npm ci) && bash tts/setup_voice.sh && bash quality_control/setup_asr.sh
python -m chess_engine.install            # doctor cần; phân tích đã có sẵn trong evidence/analysis
python studio.py doctor
# lời bình đã viết sẵn (không viết lại): chép vào work/
for e in <TẬP CỦA NHÓM>; do mkdir -p work/episodes/$e && cp season01/scripts/$e.script.json work/episodes/$e/script.json; done
N0=$(wc -l < evidence/api_cost_ledger.jsonl)
export API_BUDGET_USD=27.3                # trần mỗi phiên phụ (sửa 2026-12-18 18:50): nền $20,76 + $2,54 phần phiên gốc (đã nằm trong sổ chung) + $4 của nhóm; tổng xấu nhất $39,3 ≤ $44,55
python -m season01.run --all --eps <TẬP,CÁCH,NHAU,BẰNG,DẤU,PHẨY> --workers 4
```

Sau mỗi tập xong (thư mục `out/WORLD_CHESS_LEGENDS_S01/<EP>/` có MANIFEST):
1. Gửi `<EP>_MASTER_1080p.mp4` cho chủ kênh bằng SendUserFile (chú thích: mã tập, ván, thời lượng, trạng thái QA, "bản nháp
   chưa watermark CVW1"). Giới hạn gửi là 400 MiB: file lớn hơn thì cắt không nén lại (giữ nguyên chất lượng) rồi gửi các phần:
   `ffmpeg -i <EP>_MASTER_1080p.mp4 -c copy -map 0 -f segment -segment_time 760 -reset_timestamps 1 -movflags +faststart <EP>_MASTER_1080p_part%d.mp4`
   (tăng/giảm segment_time để mỗi phần < 400 MiB).
2. `python -m season01.run --export <EP>` (chép file nhỏ: SEO, QA, SRT, thumbnail, manifest… vào `evidence/season01/delivered/`).
3. `tail -n +$((N0+1)) evidence/api_cost_ledger.jsonl > evidence/season01/ledgers/<NHÓM>.jsonl` (sổ chi riêng của nhóm).
4. Commit CHỈ: `evidence/season01/<EP>.json`, `evidence/season01/delivered/<EP>/`, `evidence/season01/ledgers/<NHÓM>.jsonl`,
   `evidence/qa/<EP>_v3.json`, `evidence/benchmarks/<EP>_v3_render.json`. KHÔNG commit `evidence/api_cost_ledger.jsonl`,
   Master Matrix, file SEO xlsx, CHECKPOINT.md, AGENTS.md (phiên gốc gom). Không sửa mã nguồn; lỗi mã thì ghi vào
   `evidence/season01/<EP>.json` và báo phiên gốc.
5. `git pull --no-rebase && git push origin claude/hopeful-fermi-fghpd9` (thử lại tối đa 4 lần nếu bị từ chối).

Quy tắc giữ nguyên: AGENTS.md (không để LLM chọn nước, không ghi khóa API, không vượt trần ngân sách, không đăng YouTube,
không sửa điểm QA, không commit MP4/WAV/work/out). Tập trượt QA để REVIEW kèm lý do rồi làm tập tiếp theo.

## Sửa âm vượt đỉnh (từ commit sau 245c6d8)

QA của WCL003 đo MP4 ở +1,4 dBTP dù WAV chỉ −1,8 dBTP: bộ mã AAC đẩy đỉnh của tiếng va chạm. Bộ trộn giờ master theo
đỉnh sau mã AAC (`mixer.master_for_aac`). Tập nào QA báo `loudness` false vì true peak > −1 dBTP:

    git pull --no-rebase origin claude/hopeful-fermi-fghpd9
    python -m season01.run --fix-audio WCLxxx      # master lại WAV, ghép lại âm (chép hình, không render lại), bản cũ vào _superseded
    API_BUDGET_USD=<trần nhóm> python -m season01.run --ep WCLxxx   # QA + bàn giao lại trên MP4 mới

WAV đã dựng bằng bộ trộn cũ vẫn được dùng lại khi render, nên tập đang render cũng kiểm tra như trên sau QA.

## Tiếng va chạm lệch (av_sync) — từ commit sau 50d8836

Tiếng whoosh dâng vào sát cú chạm làm limiter bẹp phần tấn công của tiếng va chạm, nên bộ dò bắt whoosh (−55..−149 ms).
Bộ trộn giờ cho whoosh kết thúc trước cú chạm khoảng 60 ms và nhỏ hơn (WCL003 dựng lại: 5/21 lệch → 0/21, lệch −7..−3 ms).
Tập chưa dựng âm thanh (chưa có work/audio/EP.wav) tự dùng bản mới sau git pull và khởi động lại vòng --all.
Tập đã render mà QA trượt av_sync: `python -m season01.run --remix-audio EP` rồi `--ep EP` (dựng lại mix từ stem, ghép lại âm, không render hình).
