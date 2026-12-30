# 30 Short Lê Quang Liêm – Carlsen: chạy song song (chủ repo yêu cầu ngày 30/12/2026)

Nguyên văn chủ repo: "Mở thêm 5 tác nhân làm cho nhanh kêu nó làm lưu vidoe và seo hết drive".
Phiên gốc: `session_011a4uftqitS6AijGQ4emAri`, nhánh `claude/upbeat-einstein-a11sgw`, làm QL01–QL06.

| Nhóm | Short, làm đúng thứ tự | Nhánh đẩy |
|---|---|---|
| A | QL07 QL08 QL09 QL10 QL11 | `claude/ql-short-a` |
| B | QL12 QL13 QL14 QL15 QL16 | `claude/ql-short-b` |
| C | QL17 QL18 QL19 QL20 QL21 | `claude/ql-short-c` |
| D | QL22 QL23 QL24 QL25 QL26 | `claude/ql-short-d` |
| E | QL27 QL28 QL29 QL30 | `claude/ql-short-e` |

**Không dùng khóa API**, chỉ dùng hạn mức của phiên (`short.sh` đã đặt sẵn). Lời của cả 30 Short đã viết và soát từng câu bằng máy cờ: `hub_quang_liem/shorts/QLxx.json`.

## Cài máy (một lần)

```bash
pip install -r requirements.txt; (cd web && npm ci); bash tts/setup_voice.sh; bash quality_control/setup_asr.sh; python3 studio.py doctor
```

`doctor` báo thiếu Stockfish hay Syzygy thì bỏ qua. Thiếu thứ khác thì xử lý trước khi làm tiếp.

## Làm Short

Bước dài chạy bằng `nohup setsid … > /dev/null 2>&1 &`, rồi chờ bằng một lệnh nền đợi dòng mới trong nhật ký.

1. `hub_quang_liem/short.sh giong <cả nhóm mã>` ở nền, và ngay sau đó `hub_quang_liem/short.sh dung <cả nhóm mã>` ở nền. Lệnh thứ hai tự chờ giọng của từng mã. Nhật ký: `work/shorts_ql/giong.log`, `work/shorts_ql/hang.log`.
2. Mỗi mã xong: cần đủ 8/8 phép đo, tức `INCOMPLETE []` (chỉ còn chờ chấm). Ghép vài khung của `work/shorts_ql/QLxx.mp4` ra xem bằng mắt: chữ không chạm nhau, hình khớp lời, cảnh cận thấy trọn hai quân.
3. `hub_quang_liem/short.sh cham` in thư mục chờ chấm. Mỗi thư mục giao cho đúng **một** agent mới (general-purpose), dùng nguyên văn lời giao dưới đây, chỉ thay đường dẫn. Không cho agent biết điểm cũ, mức đạt hay mong muốn. Không chấm lại để cầu may.
4. `hub_quang_liem/short.sh chot QLxx`. Mức đạt: mọi mục từ 7 trở lên.
5. **Đạt** thì đưa lên Google Drive 4 tệp trong `work/shorts_ql/drive/QLxx/`, giữ nguyên tên tệp:
   - MP4 vào thư mục "1. Short trailer (30 video)", id `1dbbCBZ_FOiH3CWdTsAEz5cDBHT5EFgRD`
   - SRT, JPG, JSON vào "2. SEO short", id `1CKKtgUfweS_n8fVxtJIMJBkYYhGplN0W`
   - Công cụ `mcp__Google_Drive__create_file` (nạp bằng ToolSearch): `title` = tên tệp, `parentId`, `base64Content` = `sha256:<mã băm in ở bước 4>:<đường dẫn tuyệt đối>`, `contentMimeType` = `video/mp4`, `application/x-subrip`, `image/jpeg`, `application/json`, `disableConversionToGoogleType` = true.
   - Trước khi đưa lên, tìm trong thư mục xem tên ấy đã có chưa để không trùng. Đưa xong, tìm lại và so cỡ tệp.
   - Phiên không có công cụ Google Drive, hoặc Drive từ chối: gửi 4 tệp trong chính phiên bằng SendUserFile rồi báo phiên gốc. Không tìm đường khác để đưa tệp ra ngoài.
6. Commit và đẩy lên nhánh của nhóm, CHỈ các tệp: `seo/hub_quang_liem_shorts/QLxx/`, `evidence/hub_quang_liem/shorts/QLxx*.json`, và `hub_quang_liem/shorts/QLxx.json` nếu có sửa.
7. Nhắn phiên gốc: mã, đạt hay không, trung bình, điểm từng mục, thời lượng, đã lên Drive chưa.

## Khi không đạt

- Đọc lời chê trong `evidence/hub_quang_liem/shorts/QLxx.json`. Được sửa lời hoặc chữ lớn của đúng Short đó khi lời chê chỉ ra lỗi thật (sai cờ, lời lệch hình, câu khó hiểu). Câu mới phải đúng ván: kiểm bằng `python-chess`, rồi chạy `python3 -m cinematic_engine.trailer --spec … --out x.mp4 --check`.
- Dựng lại: đổi tên bản cũ thành `_v1` (tệp trong `work/shorts_ql/` và hồ sơ trong `evidence/`), chạy lại `giong` rồi `dung`. Câu không đổi được dùng lại giọng cũ. Bản mới là phim khác nên được chấm một lần mới.
- Lỗi nằm ở mã chung (máy quay, bố cục, âm thanh): không tự sửa, nhắn phiên gốc kèm số liệu, làm tiếp mã sau. Phiên gốc sửa rồi báo lại để merge.
- Quá hai lần dựng vẫn không đạt thì dừng Short đó và báo phiên gốc.

Lời giao cho người chấm:

> You are an independent judge answering one self-contained request. The folder is <ĐƯỜNG DẪN>
>
> 1. Read system.md there: it is your full instruction for the judging. Read user.md: the request. It names images as [image: path]; open EVERY one of them with the Read tool, in order, before scoring. Read schema.json: the exact JSON shape of your answer.
> 2. Judge strictly as system.md says, from the images and the text of user.md only. Do not open any other file of the repository, and do not use anything else you may know about this project (earlier results, targets, pass marks): your scores must be your own. Nobody needs a particular result; an unjustified high score and an unjustified low score are equally wrong. Decimals such as 7.5 are fine.
> 3. Write your answer as pure JSON (no code fence) to answer.json in that same folder, matching schema.json exactly (all required keys, no extra keys). Check it parses with python3 and the jsonschema package. Write nothing else anywhere.
>
> Reply with one line: done, or what stopped you.

## Không làm

- Không đẩy phim, WAV hay tệp nặng lên repo: repo này công khai. Không đăng YouTube, không chia sẻ công khai tệp trên Drive, không xóa hay đổi tệp có sẵn trên Drive.
- Không sửa mã chung, `AGENTS.md`, `CHECKPOINT.md`, `games.json`. Không sửa điểm QA, không nới mức kiểm, không in khóa API.
- Tiêu đề mọi Short phải mở đầu bằng "Lê Quang Liêm" (chủ repo dặn).
- Không merge hay đổi mã trong lúc máy đang dựng hình.

**Sổ chi phí** `evidence/api_cost_ledger.jsonl`: nhóm được commit. Mỗi lần chấm thêm một dòng 0 USD; `.gitattributes` đặt `merge=union` nên khi gộp nhánh git tự giữ dòng của cả hai bên.
