# Loạt Lê Quang Liêm – Carlsen: chạy song song (chủ repo cho mở thêm 5 phiên riêng ngày 29/12/2026)

Phiên gốc: `session_011a4uftqitS6AijGQ4emAri`, nhánh `claude/upbeat-einstein-a11sgw`, làm QL01–QL14 và QL26 (nhận từ nhóm B lúc 21:33 ngày 29/12 vì máy gốc rảnh).

| Nhóm | Tập, làm đúng thứ tự | Nhánh đẩy |
|---|---|---|
| A | QL15, QL20, QL25 | `claude/ql-nhom-a` |
| B | QL16, QL21, QL28 (nhận từ nhóm D 29/12) | `claude/ql-nhom-b` |
| C | QL17, QL22, QL27 | `claude/ql-nhom-c` |
| D | QL18, QL23 | `claude/ql-nhom-d` |
| E | QL19, QL24, QL29, QL30 | `claude/ql-nhom-e` |

**Không dùng khóa API**, chỉ dùng hạn mức của phiên (`CLAUDE_QUA_PHIEN=1`, `tap.sh` đã đặt sẵn). Lời của cả 16 tập đã viết và soát xong, nằm ở `evidence/hub_quang_liem/scripts/`: không viết lại, không sửa.

## Cài máy (một lần)

```bash
pip install -r requirements.txt; (cd web && npm ci); bash tts/setup_voice.sh; bash quality_control/setup_asr.sh; python3 studio.py doctor
```

`doctor` báo thiếu Stockfish hay Syzygy thì bỏ qua: các ván đã phân tích xong. Thiếu thứ khác thì xử lý trước khi làm tiếp.

## Mỗi tập

Mọi lệnh chạy từ gốc repo. Bước dài hơn 10 phút thì chạy bằng `nohup setsid … > tệp.log 2>&1 &`: lệnh nền thường bị ngắt sau 2 giờ.

1. `hub_quang_liem/tap.sh chuan-bi QLxx`: giọng đọc và kế hoạch hình, khoảng 30–60 phút. Phải in `VOICE_READY`, `lời giữ nguyên: True`, phụ đề tối đa 21 chữ/giây, và không có dòng `CẦN TRẢ LỜI`.
   Chạy giọng **riêng**, lúc máy không dựng hình: một mình chỉ mất khoảng 10 phút, còn chạy chung với dựng hình thì nhóm D đo được chậm khoảng 14 lần và kéo chậm cả phần dựng.
   Nếu lỡ đang chạy chung: `echo -15 > /proc/<pid của vieneu_tts.py>/autogroup` để giọng xong sớm (`renice` không có tác dụng giữa các `setsid`). Không dựng hai tập cùng lúc.
2. `hub_quang_liem/tap.sh dung QLxx`: dựng hình (khoảng 2–3 giờ) rồi đo. Cần đủ 16/16 phép đo. Lần đầu trên máy còn dựng 10 giây mở màn ở bước đóng gói.
3. Xem bằng mắt vài khung của `out/WORLD_CHESS_LEGENDS_QL/QLxx/QLxx_MASTER_1080p.mp4`.
4. Chấm: đúng **một** agent mới (general-purpose), dùng nguyên văn lời giao dưới đây, chỉ thay đường dẫn. Không cho agent biết điểm cũ, mức đạt hay mong muốn. Không chấm lại để cầu may.
5. `hub_quang_liem/tap.sh chot QLxx`: chốt QA (mức đạt: mọi mục từ 7 trở lên sau khi trừ độ lệch), nén bản gửi (30–60 phút), in thư mục SEO.
   Không đạt: không giao, không dựng lại, nhắn phiên gốc điểm từng mục và lời chê, rồi làm tập kế.
6. Viết SEO: đọc `system.md`, `user.md`, `schema.json` trong thư mục đó, ghi `answer.json`, kiểm bằng `jsonschema`. Mẫu: `seo/hub_quang_liem/QL01/QL01.json`, `QL08`, `QL09`. Chỉ dùng dữ kiện trong FACTS và
   `hub_quang_liem/games.json`; `main_title` = `title_vi`, `primary_keyword` = `keyword`, `thumbnail_text` = `thumb_vi` (chép nguyên); mô tả 900–1600 ký tự; 12–20 từ khóa liên quan, `keywords2` đứng đầu; 5 hashtag có dấu. Để ý `check_vi`.
7. `hub_quang_liem/tap.sh giao QLxx NN_QLxx_<Trắng>_<Đen>_<Giải>_<Năm>.mp4` (ví dụ `09_QL09_Quang_Liem_Carlsen_Titled_Tuesday_2024.mp4`), rồi mở ảnh ghép ra xem: mở màn nét, hai bàn cờ khớp, chữ không bị che, ảnh bìa hợp với chữ.
8. Gửi trong chính phiên của nhóm bằng SendUserFile: phim, JPG, SRT, JSON. Nhắc một câu là phim chưa đóng dấu CVW1.
9. Commit và đẩy lên nhánh của nhóm, CHỈ các tệp: `seo/hub_quang_liem/QLxx/`, `evidence/hub_quang_liem/QLxx.json`, `evidence/qa/QLxx_v3.json`, `evidence/benchmarks/QLxx_v3_render.json`. Nhắn phiên gốc: mã tập, trung bình, điểm từng mục, thời lượng, tên tệp.

Lời giao cho người chấm:

> You are an independent judge answering one self-contained request. The folder is <ĐƯỜNG DẪN>
>
> 1. Read system.md there: it is your full instruction for the judging. Read user.md: the request. It names images as [image: path]; open EVERY one of them with the Read tool, in order, before scoring. Read schema.json: the exact JSON shape of your answer.
> 2. Judge strictly as system.md says, from the images and the text of user.md only. Do not open any other file of the repository, and do not use anything else you may know about this project (earlier results, targets, pass marks): your scores must be your own. Nobody needs a particular result; an unjustified high score and an unjustified low score are equally wrong. Decimals such as 7.5 are fine.
> 3. Write your answer as pure JSON (no code fence) to answer.json in that same folder, matching schema.json exactly (all required keys, no extra keys). Check it parses with python3 and the jsonschema package. Write nothing else anywhere.
>
> Reply only with "done" and the scores as one line of JSON.

## Không làm

- Không đẩy phim, WAV hay tệp nặng lên repo: repo này công khai. Không đăng YouTube.
- Không sửa mã chung, `AGENTS.md`, `CHECKPOINT.md`, `games.json`, tệp Excel, `evidence/api_cost_ledger.jsonl`. Lỗi mã thì nhắn phiên gốc kèm log.
- Không sửa điểm QA, không nới mức kiểm, không in khóa API.
- Không merge hay đổi mã trong lúc máy đang dựng hình.
