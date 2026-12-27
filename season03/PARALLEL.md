# Mùa 3 — dựng song song (chủ repo cho phép mở phiên riêng ngày 26/12/2026)

Phiên gốc: `session_011a4uftqitS6AijGQ4emAri`, nhánh `claude/upbeat-einstein-a11sgw`. Phiên gốc làm WCL051 (tập thử) đến WCL056.

| Nhóm | Tập, làm theo đúng thứ tự | Nhánh đẩy |
|---|---|---|
| A | WCL057, WCL062, WCL067, WCL072, WCL077, WCL082, WCL087, WCL092, WCL097 | `claude/s03-nhom-a` |
| B | WCL058, WCL063, WCL068, WCL073, WCL078, WCL083, WCL088, WCL093, WCL098 | `claude/s03-nhom-b` |
| C | WCL059, WCL064, WCL069, WCL074, WCL079, WCL084, WCL089, WCL094, WCL099 | `claude/s03-nhom-c` |
| D | WCL060, WCL065, WCL070, WCL075, WCL080, WCL085, WCL090, WCL095, WCL100 | `claude/s03-nhom-d` |
| E | WCL061, WCL066, WCL071, WCL076, WCL081, WCL086, WCL091, WCL096 | `claude/s03-nhom-e` |

**27/12/2026 03:00 UTC:** phiên gốc xong WCL051–056 nên nhận dựng, chấm, giao thay **WCL097** (nhóm A), **WCL099** (nhóm C), **WCL100** (nhóm D). Các nhóm bỏ ba tập này khỏi hàng đợi.

## Tiền API

Trần cộng dồn của chủ repo là **88,93 USD** cho **tất cả** các phiên: 68,93 cũ, thêm 20 USD ngày 26/12/2026. Chủ repo nhắn "Duyệt cấp thêm 10$ cho Nâng cấp" (17:46 UTC), "Duyệt cấp cho 15$" (17:48, ở phiên nhóm D), rồi chốt "Tóm lại cấp bạn thêm 20$ phân phối nhé"; phiên gốc hiểu 20 USD là số gộp của cả ba tin.

| Phiên | Tổng được dùng |
|---|---|
| Nhóm A, B, C | **10,25 USD** mỗi nhóm |
| Nhóm D | **15,00 USD** (chủ repo duyệt trực tiếp; phần thừa trả lại quỹ chung khi xong danh sách) |
| Nhóm E | **9,40 USD** |
| Phiên gốc | `API_BUDGET_USD=39.53` (cộng dồn, gồm mọi khoản trước khi chia nhóm) |

Chủ repo cho thêm **20 USD dự phòng, chỉ dùng khi thiếu**. Nhóm sắp hết phần của mình thì nhắn phiên gốc: đã dùng bao nhiêu, còn tập nào, vì sao thiếu.
Phiên gốc cấp từng đợt và ghi vào đây; nhóm không tự nâng. Đã cấp: 6 USD cho phiên gốc (3 USD lần hai lúc 17:20 UTC: chấm tập 52–56 dựng lại và chấm thử cảnh đánh; lần đầu 26/12/2026: phần 31,03 USD đã dùng 30,31; còn chấm tập 52–56 và chấm thử bộ quân mới vì cảnh đánh trượt ở tập 52, 59, 60, 61). Hết phần của nhóm thì dừng gọi API và báo
phiên gốc; không tự nâng trần. Đặt một lần ngay sau khi lấy mã về, ghi ra tệp và dùng lại đúng số đó:

```bash
mkdir -p work/season03 && [ -f work/season03/env.sh ] || { wc -l < evidence/api_cost_ledger.jsonl > work/season03/n0; \
python3 -c "from commentary.claude_client import spent_usd as s;print('export COVUA_SEASON=S03 API_BUDGET_USD=%.2f'%(s()+2.6))" > work/season03/env.sh; }
```

Lệnh trên đặt mức đầu 2,60 USD. Nâng lên mức mới, **chạy đúng một lần** (tệp dấu `nang1` chặn chạy lại); nhóm E thay `5.15` bằng `4.30`:

```bash
[ -f work/season03/nang1 ] || { python3 -c "import re;p='work/season03/env.sh';s=open(p).read();open(p,'w').write(re.sub(r'(API_BUDGET_USD=)([0-9.]+)',lambda m:m[1]+'%.2f'%(float(m[2])+5.15),s))" \
&& touch work/season03/nang1 && cat work/season03/env.sh; }
```

Đợt 10 USD (26/12/2026): thêm 1,50 USD mỗi nhóm (trừ D), **chạy đúng một lần, sau lệnh `nang1`**:

```bash
[ -f work/season03/nang1 ] && { [ -f work/season03/nang2 ] || { python3 -c "import re;p='work/season03/env.sh';s=open(p).read();open(p,'w').write(re.sub(r'(API_BUDGET_USD=)([0-9.]+)',lambda m:m[1]+'%.2f'%(float(m[2])+1.5),s))" \
&& touch work/season03/nang2 && cat work/season03/env.sh; }; }
```

Đợt chốt 20 USD: nhóm A, B, C, E thêm 1,00 USD nữa, **chạy đúng một lần, sau `nang2`**. Nhóm D đã đặt đủ 15 USD, không chạy:

```bash
[ -f work/season03/nang2 ] && { [ -f work/season03/nang3 ] || { python3 -c "import re;p='work/season03/env.sh';s=open(p).read();open(p,'w').write(re.sub(r'(API_BUDGET_USD=)([0-9.]+)',lambda m:m[1]+'%.2f'%(float(m[2])+1.0),s))" \
&& touch work/season03/nang3 && cat work/season03/env.sh; }; }
```

Khi merge nhánh gốc mà sổ chi phí trên máy có dòng mới, git sẽ từ chối. Cất sổ của máy, merge, rồi trả lại đúng sổ đó (trần của nhóm tính theo sổ này):

```bash
cp evidence/api_cost_ledger.jsonl work/season03/ledger_keep.jsonl; git checkout -- evidence/api_cost_ledger.jsonl
git fetch origin claude/upbeat-einstein-a11sgw && git merge --no-edit FETCH_HEAD; cp work/season03/ledger_keep.jsonl evidence/api_cost_ledger.jsonl
```

## Các bước

1. Lấy mã: nhánh của nhóm tách từ `claude/upbeat-einstein-a11sgw`. Cài: `pip install -r requirements.txt`, `(cd web && npm ci)`, `bash tts/setup_voice.sh`,
   `bash quality_control/setup_asr.sh`, `python -m chess_engine.install`, `python studio.py doctor`.
2. Phân tích ván chưa có tệp trong `evidence/analysis/`: `EPS=<tập> bash season01/analyze_all.sh` (chạy trước 1–2 tập là đủ).
3. Lời bình, **soát trước khi tạo giọng** (WCL052–055: mỗi kịch bản có 35–59 câu phải sửa, nhiều câu sai cờ mà bộ kiểm tự động không thấy):
   - Viết: `python -m season03.write_script <TẬP>` (một lần gọi API, không viết lại nếu đã có `script.json`).
   - Soát từng câu trong `work/episodes/<TẬP>/script.json` bằng python-chess, `evidence/analysis/<VÁN>.json` và `chess_database/season03/facts.json`: đường
     đi bị chặn mà nói là bảo vệ/ghim/tấn công, sai quân, sai màu, sai vật chất, biến của engine kể như nước đã đi, lộ đáp án trước câu `ask`, lịch sử
     ngoài hồ sơ, đọc chuỗi nước khô, hai câu trùng ý. Sửa tối thiểu, giữ anchor/ply/beat, không thêm bớt dòng, ghi `{index, old, new, why}` vào `edits`.
   - Lỗi hay gặp: lẫn điểm của máy với quân số ("hơn một tốt" khi quân số bằng nhau thì viết "thế cờ tốt hơn"); câu hỏi gợi ý ở nước
     không nằm trong `think` (được đọc sau khi quân đã đi); chữ tiếng Anh như "blunder" (máy đọc sai).
   - Không gọi "ghim" cho quân vẫn đi hoặc ăn được theo đường ghim; không nói Vua "buộc phải" đi một ô khi còn nước hợp lệ khác.
   - Câu tự thêm (id `X…`) phải soát như câu thường (WCL062: 9/69 câu sai), nhất là câu đứng ngay trước nước trong `think` mà gợi ra đáp án:
     `spoiler_issues` không bắt hết. Sửa xong chạy lại `--until script`: câu nào đổi thì được đọc lại, phần dựng hình và QA cũ của tập bị bỏ.
   - Trước khi phân tích ván chưa có trong `evidence/analysis/` (từ tập 72): chạy `bash chess_engine/syzygy.sh` (khoảng 1 GB), rồi `python studio.py doctor`.
   - Soát xong thì thêm `"reviewed": true` ở cấp ngoài cùng của `script.json`: bước kiểm tự động (Sonnet) sẽ không viết đè lên câu đã soát.
     Kịch bản đã qua bước đó trước khi có dấu này thì xem lại `fact_audit` và `outro_audit`, trả lại câu bị sửa sai.
   - `writer.validate`, `writer.world_issues(…, 'steel')` và `writer.spoiler_issues` phải ra danh sách rỗng.
   - Giọng đọc: `python -m season01.run --ep <TẬP> --until script`. Nếu bước này tự thêm câu (id `X…`), soát các câu đó rồi chạy lại lệnh.
4. **Chưa dựng hình khi chưa có tệp `season03/PILOT_PASS`** trên nhánh gốc (tập thử WCL051 phải đạt QA trước). Trong lúc chờ, làm bước 2–3 cho tập kế.
   Có tệp rồi thì `git fetch` và merge nhánh gốc để lấy mã mới nhất.
5. Dựng, chấm, đóng gói: `python -m season01.run --ep <TẬP> --workers 4` (chạy nền, ghi log vào `work/season03/`). Mỗi lúc một tập.
6. Đạt QA (mọi mục từ 7 trở lên): xem bằng mắt thumbnail và vài khung phim, rồi gửi phim trong chính phiên của nhóm bằng SendUserFile (tệp gửi ghi trong
   manifest, một tệp cho cả ván). Không đạt: để `REVIEW`, không gửi, báo phiên gốc điểm và lý do, làm tập kế.
7. Soát xong kịch bản nào thì chép `work/episodes/<TẬP>/script.json` vào `evidence/season03/scripts/<TẬP>.json` và đẩy ngay (đã tốn tiền API, máy có thể bị thu hồi).
   Commit CHỈ: `evidence/season03/scripts/<TẬP>.json`, `seo/season03/<TẬP>/`, `evidence/season03/<TẬP>.json`, `evidence/analysis/<VÁN>.json`, `evidence/qa/<TẬP>_v3.json`,
   `evidence/benchmarks/<TẬP>_v3_render.json`, và `evidence/season03/ledgers/<NHÓM>.jsonl`
   (`tail -n +$(( $(cat work/season03/n0) + 1 )) evidence/api_cost_ledger.jsonl`). Đẩy lên nhánh của nhóm; phiên gốc gộp.
   Không commit `evidence/api_cost_ledger.jsonl`, mã nguồn, AGENTS.md, CHECKPOINT.md, MP4, WAV.
8. Sau mỗi tập, nhắn phiên gốc bằng `send_message`: mã tập, điểm QA từng mục, thời lượng, tiền API đã dùng của nhóm.

Repo này công khai: **không đẩy phim lên repo dưới mọi hình thức**. Lỗi mã chung thì báo phiên gốc, không tự sửa. Mọi quy tắc trong `AGENTS.md` giữ nguyên.
Phim chưa có dấu CVW1 (`PENDING_MARK`), nhắc chủ repo điều này khi gửi.

**Trước khi dựng mỗi tập:** bước đọc giọng có thể tự thêm câu `X…` sau khi kịch bản đã soát. Soát lại các câu đó, cùng mọi câu có "ghim", "buộc phải", "duy nhất", bằng `python-chess` (`legal_moves`). WCL052 có 3 câu sai kiểu này.

**Cảnh đánh mới (26/12, sau khi WCL060 trượt mục combat 6,5):** quân tấn công lao vào ô đích, nạn nhân văng ra chỗ trống. Tập đã dựng bằng mã cũ thì không phải dựng lại cả phim: merge nhánh gốc rồi chạy

```bash
python3 -m cinematic_engine.reuse_segments --ep WCLxxx --from-commit <commit trên máy lúc dựng bản cũ>
```

Lệnh giữ các đoạn không có quân ăn quân (đã so từng điểm ảnh: giống hệt), rồi chạy lại `season01.run` như thường. `kept` bằng 0 nghĩa là sai commit. Lệnh cũng tự cất phim cũ sang tên `cu_…`, chép báo cáo QA cũ thành `<TẬP>_r<n>_v3.json` và mở lại bước render, qa; tập đã giao thì lệnh từ chối. **Không merge khi máy đang dựng hình**: trang đọc mã trực tiếp nên phim sẽ lẫn hai bản.
