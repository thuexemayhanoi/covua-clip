# Season 02 — 30 ván, 6 phiên song song

Chủ kênh duyệt ngày 2026-12-19 trong phiên gốc (`session_011a4uftFd2qb12xrbuNcTvf`):
- 30 video mới WCL021–WCL050: 25 ván tranh ngôi vô địch thế giới (1910–2024) + 5 ván giải vô địch quốc gia Liên Xô.
- **Một ván = một video 20–60 phút, không chia phần.** Bản gửi chat là một file duy nhất `<EP>_SEND_1080p.mp4`
  (≤ 395 MiB; bước deliver tự nén lại cả ván nếu master lớn hơn). Không cắt video thành nhiều phần để gửi.
- Ngân sách API Claude mới: **$60** cho cả 30 tập → mỗi phiên phụ tối đa **$10**.
- 6 phiên song song, mỗi phiên 4 vCPU riêng. Video gom về phiên gốc qua nhánh git tạm (chủ kênh chọn cách này).

Danh sách ván, nguồn và dữ kiện đã xác minh: `chess_database/season02/legends.json` (sinh bởi
`python -m chess_database.world_championship.legends --set season02`, không sửa tay). Thứ tự tập: `season02/selection.json`.

| Nhóm | Tập |
|---|---|
| gốc (pilot) | WCL029 |
| A | WCL022, WCL026, WCL040, WCL050 |
| B | WCL031, WCL032, WCL042, WCL044, WCL047 |
| C | WCL033, WCL034, WCL039, WCL043, WCL045 |
| D | WCL025, WCL027, WCL028, WCL037, WCL049 |
| E | WCL021, WCL024, WCL036, WCL038, WCL046 |
| F | WCL023, WCL030, WCL035, WCL041, WCL048 |

## Phiên phụ: các bước

```bash
cd covua-clip && git fetch origin claude/hopeful-fermi-fghpd9 && git checkout claude/hopeful-fermi-fghpd9 && git pull --no-rebase
pip install -r requirements.txt && (cd web && npm ci) && bash tts/setup_voice.sh && bash quality_control/setup_asr.sh
python -m chess_engine.install && python studio.py doctor
export COVUA_SEASON=S02
EPS=<TẬP,CÁCH,NHAU,BẰNG,DẤU,PHẨY> bash season01/analyze_all.sh          # Stockfish 2M/15M/40M nodes, MultiPV 3 (~2-6 phút/ván)
N0=$(wc -l < evidence/api_cost_ledger.jsonl)
export API_BUDGET_USD=$(python3 -c "from commentary.claude_client import spent_usd;print(round(spent_usd()+10,2))")   # trần $10 của nhóm
python -m season01.run --all --eps <TẬP,CÁCH,NHAU,BẰNG,DẤU,PHẨY> --workers 4
```

Chạy lệnh dài bằng nền (nohup, ghi log vào `work/season02/`) và theo dõi; lệnh `--all` tự bỏ qua tập đã xong nên chạy lại an toàn.

Sau mỗi tập xong (thư mục `out/WORLD_CHESS_LEGENDS_S02/<EP>/` có `<EP>_MANIFEST.json`):
1. `python -m season01.run --export <EP>` (chép file nhỏ: SEO, QA, SRT, thumbnail, manifest… vào `evidence/season02/delivered/<EP>/`).
2. `tail -n +$((N0+1)) evidence/api_cost_ledger.jsonl > evidence/season02/ledgers/<NHÓM>.jsonl`
3. Commit CHỈ: `evidence/season02/<EP>.json`, `evidence/season02/delivered/<EP>/`, `evidence/season02/ledgers/<NHÓM>.jsonl`,
   `evidence/analysis/<GAME>.json`, `evidence/qa/<EP>_v3.json`, `evidence/benchmarks/<EP>_v3_render.json` (nếu có).
   Không commit `evidence/api_cost_ledger.jsonl`, CHECKPOINT.md, AGENTS.md, mã nguồn, MP4/WAV/work/out.
   `git pull --no-rebase origin claude/hopeful-fermi-fghpd9 && git push origin claude/hopeful-fermi-fghpd9` (thử lại ≤ 4 lần).
4. Chuyển video về phiên gốc qua nhánh tạm `claude/s02-transfer-<NHÓM>` (nhánh mồ côi, chỉ chứa video tạm; phiên gốc
   ghép, kiểm SHA-256, gửi cho chủ kênh rồi làm rỗng nhánh):
   ```bash
   F=out/WORLD_CHESS_LEGENDS_S02/<EP>/$(python3 -c "import json;print(json.load(open('out/WORLD_CHESS_LEGENDS_S02/<EP>/<EP>_MANIFEST.json'))['send_file']['file'])")
   T=/tmp/xfer-<NHÓM>; [ -d $T ] || git worktree add --detach $T
   cd $T && (git checkout -q claude/s02-transfer-<NHÓM> 2>/dev/null || (git checkout -q --orphan claude/s02-transfer-<NHÓM> && git rm -rqf . 2>/dev/null; true))
   mkdir -p <EP> && split -b 95m -d -a 2 ~/covua-clip/$F <EP>/<EP>.mp4.part && (cd ~/covua-clip && sha256sum $F | cut -d' ' -f1) > <EP>/<EP>.sha256
   git add <EP> && git commit -qm "<EP> transfer" && git push -u origin claude/s02-transfer-<NHÓM>
   ```
   (đổi `~/covua-clip` thành đường dẫn repo thật). Mỗi phần < 100 MB; video vẫn là MỘT file sau khi ghép.
5. Nhắn phiên gốc bằng send_message (session `session_011a4uftFd2qb12xrbuNcTvf`): mã tập, SHA-256 file gửi, thời lượng,
   trạng thái QA. Không gửi video bằng SendUserFile trong phiên phụ (chủ kênh muốn nhận đủ ở phiên gốc).

Quy tắc giữ nguyên: AGENTS.md (không để LLM chọn nước, kỳ phổ giữ nguyên 100%, không ghi khóa API, không vượt trần ngân sách,
không đăng YouTube, không sửa điểm QA, không commit MP4/WAV/work/out). Tập trượt QA để REVIEW kèm lý do rồi làm tập tiếp.
Lỗi mã nguồn: ghi vào `evidence/season02/<EP>.json`, nhắn phiên gốc, làm tập khác trong lúc chờ; không tự sửa mã chung.
Thời lượng: profile `season02` giữ video trong 20–60 phút (ván ngắn được thêm phân tích, không chèn khoảng lặng).
