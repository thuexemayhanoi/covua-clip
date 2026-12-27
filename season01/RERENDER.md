# Season 01 — dựng lại 14 tập thành một file mỗi ván (2026-12-27)

Chủ kênh duyệt trong phiên gốc (`session_011a4uftFd2qb12xrbuNcTvf`): dựng lại 14 tập Season 01 mà máy phiên phụ cũ
đã mất file video, để gửi đủ 50 tập, **mỗi ván một file**, theo thứ tự 1→50. Video gom về phiên gốc qua nhánh git tạm
(chủ kênh đã chọn cách này cho Season 01 và Season 02). Ngân sách API: nằm trong $60 đã duyệt, mỗi phiên phụ tối đa **$2,5**.

Lời bình và kỳ phổ giữ nguyên: kịch bản đã viết nằm trong `season01/scripts/<EP>.script.json`, phân tích Stockfish trong
`evidence/analysis/`. Không viết lại lời bình, không đổi nước cờ.

| Nhóm | Tập |
|---|---|
| A | WCL006, WCL008, WCL013, WCL017 |
| B | WCL015, WCL016, WCL020 |
| C | WCL005, WCL012, WCL014, WCL018 |
| D | WCL004, WCL007, WCL011 |

## Các bước (phiên phụ)

```bash
cd covua-clip && git fetch origin claude/hopeful-fermi-fghpd9 && git checkout claude/hopeful-fermi-fghpd9 && git pull --no-rebase
pip install -r requirements.txt && (cd web && npm ci) && bash tts/setup_voice.sh && bash quality_control/setup_asr.sh
python -m chess_engine.install && python studio.py doctor
EPS="<TẬP CÁCH NHAU BẰNG DẤU CÁCH>"
mkdir -p evidence/season01/_r1
for e in $EPS; do
  git mv evidence/season01/$e.json evidence/season01/_r1/$e.json      # trạng thái lần dựng trước, giữ lại để đối chiếu
  mkdir -p work/episodes/$e && cp season01/scripts/$e.script.json work/episodes/$e/script.json
done
N0=$(wc -l < evidence/api_cost_ledger.jsonl)
export API_BUDGET_USD=$(python3 -c "from commentary.claude_client import spent_usd;print(round(spent_usd()+2.5,2))")
nohup python -m season01.run --all --eps $(echo $EPS | tr ' ' ',') --workers 4 > work/season01/rerender.log 2>&1 &
```

`COVUA_SEASON` để mặc định (S01). Bước deliver tự tạo `<EP>_SEND_1080p.mp4` (≤ 395 MiB, cả ván một file) khi master lớn hơn.

Sau mỗi tập xong (`out/WORLD_CHESS_LEGENDS_S01/<EP>/<EP>_MANIFEST.json` có):
1. `python -m season01.run --export <EP>`
2. `tail -n +$((N0+1)) evidence/api_cost_ledger.jsonl > evidence/season01/ledgers/R<NHÓM>.jsonl`
3. Commit CHỈ: `evidence/season01/<EP>.json`, `evidence/season01/_r1/<EP>.json`, `evidence/season01/delivered/<EP>/`,
   `evidence/season01/ledgers/R<NHÓM>.jsonl`, `evidence/qa/<EP>_v3.json`, `evidence/benchmarks/<EP>_v3_render.json`.
   Không commit `evidence/api_cost_ledger.jsonl`, CHECKPOINT.md, AGENTS.md, mã nguồn, MP4/WAV/work/out.
   `git pull --no-rebase origin claude/hopeful-fermi-fghpd9 && git push origin claude/hopeful-fermi-fghpd9` (thử lại ≤ 4 lần).
4. Chuyển file gửi về phiên gốc qua nhánh tạm `claude/s01-transfer-<NHÓM>` (đã có sẵn, đang rỗng):
   ```bash
   R=$(pwd); F=out/WORLD_CHESS_LEGENDS_S01/<EP>/$(python3 -c "import json;print(json.load(open('out/WORLD_CHESS_LEGENDS_S01/<EP>/<EP>_MANIFEST.json'))['send_file']['file'])")
   T=/tmp/xfer-<NHÓM>; [ -d $T ] || git worktree add --detach $T
   cd $T && git fetch -q origin claude/s01-transfer-<NHÓM> && git checkout -q -B claude/s01-transfer-<NHÓM> FETCH_HEAD
   mkdir -p <EP> && split -b 95m -d -a 2 $R/$F <EP>/<EP>.mp4.part && sha256sum $R/$F | cut -d' ' -f1 > <EP>/<EP>.sha256
   git add <EP> && git commit -qm "<EP> transfer" && git push -u origin claude/s01-transfer-<NHÓM>; cd $R
   ```
5. Nhắn phiên gốc bằng send_message (session `session_011a4uftFd2qb12xrbuNcTvf`): mã tập, SHA-256 file gửi, thời lượng,
   trạng thái QA. Không gửi video bằng SendUserFile trong phiên phụ.

Quy tắc giữ nguyên: AGENTS.md (kỳ phổ giữ nguyên 100%, không để LLM chọn nước, không ghi khóa API, không vượt trần,
không đăng YouTube, không sửa điểm QA, không commit MP4/WAV/work/out). Tập trượt QA để REVIEW kèm lý do rồi làm tập tiếp.
Lỗi mã nguồn: ghi vào `evidence/season01/<EP>.json`, nhắn phiên gốc, làm tập khác; không tự sửa mã chung.
