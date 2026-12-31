# Lệnh làm 100 phim Phố Sáu Tư

Dành cho AI/agent nhận việc (Muse hay agent khác). Đọc hết trang này trước khi làm. Chủ kênh trả lời bằng tiếng Việt, xem trên điện thoại: báo cáo ngắn, gửi file mở được ngay.

## 1. Việc cần làm

Làm đủ 100 phim Shorts hoạt hình quân cờ vua cho người lớn: dọc 1080×1920, 24 khung/giây, mỗi phim 2:30 tới 2:50. Danh sách, dàn ý và lịch nằm trong [`PHO_SAU_TU_100_MATRIX.xlsx`](../PHO_SAU_TU_100_MATRIX.xlsx). Tới 31/12/2026 mới có dàn ý, kho tài sản và một đoạn thử 15 giây. **Chưa có kịch bản lời đọc, chưa có phim nào xong.**

Đọc theo thứ tự: `AGENTS.md` (luật chung của repo) → phần "Phố Sáu Tư" trong `CHECKPOINT.md` → `pho-sau-tu/README.md` → trang này → Excel.

## 2. Đọc Excel thế nào

| Trang | Dùng để |
|---|---|
| Lịch đăng | **Thứ tự làm phim**: đi từ dòng 1 tới dòng 100, kèm ngày đăng và hạn dựng xong |
| 100 tập | Dàn ý từng phim: luật lạ, câu móc 3 giây, leo thang, lúc nguy, cách gỡ, cú lật, câu hỏi bình luận, bối cảnh, nhân vật, đạo cụ, hiệu ứng, tiếng, nhạc, tiêu đề đăng |
| Nhân vật | Tính cách, câu cửa miệng, trò cười từ cách đi |
| Tập x tài sản, Tài sản | Món cần cho từng phim; cột Tên là tên gọi trong mã, đúng từng chữ |
| Luật cờ thật | Câu nói đúng luật cờ thật ở cuối phim, kèm nguồn |
| Kiểm lặp | Giới hạn số phim trùng kiểu mở, người cứu, kiểu gỡ, kiểu kết |

Không sửa tay file Excel. Ghi tiến độ vào `matrix/tien-do.csv` (`PST001,Đã dựng,ghi chú`), rồi chạy `python pho-sau-tu/matrix/lam_excel.py`, mở bằng LibreOffice hay Excel và lưu lại một lần để công thức có số. Các bước: Chưa viết, Có kịch bản, Đã thu giọng, Đã dựng, Đạt QA, Đã đăng. Chỉ ghi "Đã đăng" khi phim đã công khai trên kênh; phim mới hẹn giờ thì để "Đạt QA" và ghi giờ hẹn ở cột ghi_chu.

## 3. Chủ kênh đã chốt, không tự đổi

- **Nhân vật:** thiết kế trong `nguoi.js` và `nv2.js`. Muốn đổi mặt, áo, màu của ai phải hỏi. Ảnh: `anh/03-dan-nhan-vat.jpg`, `bang/nhan-vat-1.jpg`.
- **Kênh cho người lớn:** chuyện và câu đùa của người đi làm, không gọi khán giả là các bé, không cảnh lớp học trẻ em. Không bạo lực máu me, không tục.
- **Giọng:** một giọng kể duy nhất, lấy từ `config/default.json` qua `tts/giong.py`, đọc nhanh khoảng 1,3 lần (yêu cầu riêng của loạt này). Giọng riêng cho nhân vật chưa được duyệt nên chưa dùng: người kể nói luôn lời nhân vật. Tên giọng không được có trong kịch bản, chữ trên hình hay SEO.
- **Lịch:** 2 phim mỗi ngày trong 50 ngày là hết 100 phim, đăng trong khung 17–21h. Agent hẹn giờ trên YouTube Studio theo mục 11.
- **Tự làm hết:** hình, nhạc, tiếng đều sinh bằng mã trong repo. Không dùng AI tạo video, không dùng dịch vụ trả phí, không lấy nhân vật, nhạc, hình hay lời của người khác.

## 4. Chuẩn bị máy

Cần Linux có quyền chạy lệnh, Node 22, Python 3.12 trở lên, FFmpeg, Google Chrome ở `/usr/bin/google-chrome`. Không cần card hình.

```sh
git clone https://github.com/thuexemayhanoi/covua-clip && cd covua-clip
pip install -r requirements.txt
PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm i -g playwright
(cd pho-sau-tu/xuong && npm ci)
bash tts/setup_voice.sh                         # giọng đọc offline, kiểm SHA-256
python -m pytest -q tests/test_pho_sau_tu.py
(cd pho-sau-tu/xuong && node quay.mjs 540 960 8 /tmp/thu 0-3)   # 4 khung của đoạn thử, để chắc máy dựng được
```

Máy nào không chạy được mã thì chỉ viết kịch bản (mục 6) và nói rõ là chưa dựng phim. Không nhận là đã dựng.

## 5. Làm một lần trước phim đầu tiên

`phim.js`, `dien.js` và `am/tieng.py` đang viết cứng cho đoạn thử. Việc đầu tiên là tách thành máy dựng dùng chung:

- `phim.html?tap=PST001` và `quay.mjs … --tap=PST001` đọc `pho-sau-tu/tap/PST001/`; không có `tap` thì đoạn thử vẫn chạy y như cũ.
- Mỗi cảnh giữ khuôn của `dien.js`: `{san(S), dv:[{dung(t),dat(t)}], cam(t), …ánh sáng}`.
- Máy trộn tiếng nhận danh sách nhạc và tiếng động theo tên trong Excel, đặt theo mốc của `tl.json`.
- Trang dựng phải tất định: cùng số khung ra cùng một hình. Không dùng `Math.random` thiếu seed, không dùng `requestAnimationFrame`.

```
pho-sau-tu/tap/PST001/
  kich-ban.json   lời đọc từng câu, cảnh, nhân vật, hành động, chữ to trên hình
  canh.js         các cảnh, máy quay, diễn xuất
  tieng.json      nhạc, tiếng động và mốc
  tl.json         trục thời gian đo từ giọng thật
  dang.json       tiêu đề, mô tả, thẻ, bình luận ghim, "Không dành cho trẻ em"
  qa.json         kết quả kiểm
```

## 6. Viết kịch bản

1. **740 tới 770 chữ**, câu ngắn 6 tới 14 chữ, giọng kể tỉnh bơ mà buồn cười. Đọc xong phải ra 2:30 tới 2:50.
2. **3 giây đầu** dùng đúng câu móc trong Excel, vào thẳng sự cố. Không chào, không giới thiệu kênh.
3. Cứ 8 tới 12 giây có một bất ngờ: trò cười bằng hình, luật bị hiểu sai, hay cú leo thang mới.
4. Mạch: móc → luật lạ → leo thang → lúc nguy → cách gỡ → cú lật → một câu luật cờ thật → câu hỏi bình luận. Lời mời đăng ký nói một câu, gắn vào chuyện.
5. Mỗi phim viết riêng. Không chép khuôn câu từ phim trước, không để Tũn thắng mãi. YouTube có thể tắt kiếm tiền với nội dung làm hàng loạt theo khuôn.
6. Câu luật cờ thật lấy từ trang Luật cờ thật. Dòng nào ghi "kiến thức phổ biến" thì kiểm lại nguồn trước khi dùng.
7. Chạy `python tts/giong.py pho-sau-tu/tap/PST001` để chắc không lộ tên giọng.

## 7. Thu giọng và làm tiếng

- `.cache/tts/venv/bin/python tts/vieneu_tts.py --lines lines.json --out work/tts/PST001`, rồi `ffmpeg -af atempo=1.3`. Câu nào đọc sai chữ thì thu lại câu đó.
- `tl.json` lấy mốc từ **giọng đã thu**, không đoán theo số chữ. Repo chưa có máy đo mốc chữ: đoạn thử đo bằng faster-whisper chạy ngoài. Thêm công cụ nào phải thêm dòng vào `LICENSE_REGISTER.md` trước.
- Nhạc tự hạ dưới lời. Bản cuối −14 ± 1 LUFS, đỉnh không quá −1 dBTP.

## 8. Dựng hình

- Mỗi cảnh 1,5 tới 5 giây, đổi cỡ cảnh liên tục. Mặt nhân vật to và rõ trên điện thoại. Khẩu hình chạy theo tiếng của người đang nói.
- Trước khi quay cả phim: chụp mỗi cảnh một khung nhỏ (`quay.mjs 360 640 4`), ghép bảng ảnh và **nhìn bằng mắt**: có ai đâm xuyên đồ, che mặt, đứng ngoài khung, chữ bị che dấu không.
- Quay 540×960 với 8 lượt rồi phóng lên 1080×1920, chữ vẽ riêng ở 1080×1920 (`--chu`). Đoạn thử đã duyệt làm đúng cách này. Máy 2 nhân mất khoảng 4 giây mỗi khung khi chạy 2 tiến trình, tức hơn 4 giờ một phim. `quay.mjs` bỏ qua khung đã có nên dừng giữa chừng chạy tiếp được.
- Không chạy workflow `.github/workflows/pho-sau-tu.yml` khi chủ kênh chưa cho phép.

## 9. Kiểm trước khi giao

```sh
python pho-sau-tu/xuong/kiem_tap.py PST001.mp4 --chu chu.json --dai 150 170 --ra pho-sau-tu/tap/PST001/qa.json
```

- Máy đo phải ĐẠT hết. Mục chưa đo thì ghi "chưa đo", không ghi đạt.
- Tự xem hết phim một lượt bằng bảng ảnh (ít nhất 2 khung mỗi cảnh) và sửa lỗi nhìn thấy.
- Chấm từ 1 tới 10: móc 3 giây, độ hài, nhân vật, hình, tiếng, dễ hiểu. Mục nào dưới 7 thì sửa hoặc báo đúng điểm. Ghi rõ là agent tự chấm.
- Tiếng động và nhạc trong kho chưa có người nghe. Nói rõ điều này cho tới khi chủ kênh nghe và duyệt.

## 10. Giao phim

1. **Phim 1 (PST001) làm xong thì dừng**, gửi chủ kênh xem và chờ duyệt.
2. Được duyệt rồi thì làm liên tục theo trang Lịch đăng, giao từng phim ngay khi xong, không cần hỏi lại từng phim. Hết đợt 1 (12 phim) gửi một bảng tổng kết.
3. Gửi file `PST001.mp4`, ảnh bìa và chữ để đăng cho chủ kênh. **Không để MP4 trong repo, GitHub Release hay link công khai**: phim chưa đăng mà lộ là hỏng.
4. Dấu bản quyền CVW1 (`COPYRIGHT-GUARD.md`) cần tệp riêng và sổ cấp số của chủ kênh. Không có thì ghi "CHƯA ĐÓNG DẤU" và báo chủ kênh. Không tự tạo tệp hay sổ số mới.
5. Mỗi phim một commit nhỏ trên nhánh `pho-sau-tu/PST001`, chạy `pytest -q`, chờ CI đạt rồi mới gộp vào `main`. Cập nhật `matrix/tien-do.csv` và `CHECKPOINT.md`.

## 11. Hẹn giờ đăng YouTube

Chủ kênh cho phép ngày 31/12/2026, **chỉ cho loạt Phố Sáu Tư**. Đây là ngoại lệ của luật "không tự đăng YouTube" trong `AGENTS.md`; các loạt khác vẫn theo luật cũ.

1. Chỉ hẹn giờ sau khi chủ kênh duyệt phim 1. Từ phim 2, phim nào đạt mục 9 mới được hẹn.
2. Mỗi ngày đúng 2 phim, 17:00 và 20:00 giờ Việt Nam (GMT+7). Ngày, giờ, phim nào: lấy đúng dòng trong trang Lịch đăng. Kiểm múi giờ của YouTube Studio trước khi đặt.
3. Hẹn trước giờ đăng ít nhất 2 ngày rồi báo chủ kênh link xem trước, để chủ kênh kịp xem và chặn nếu chưa ưng.
4. Ngày bắt đầu 11/01/2027 là ngày tạm. Tới 09/01 chưa có đủ 14 phim đạt thì không đăng, báo chủ kênh để dời ngày (sửa `NGAY_DAU` trong `matrix/lam_excel.py`). Đang đăng mà thiếu phim thì báo, không đăng phim chưa đạt để lấp chỗ.
5. Mỗi phim: tiêu đề ở cột "Tiêu đề khi đăng", mô tả và thẻ trong `dang.json`, chọn "Không, nội dung này không dành cho trẻ em", không bật giới hạn 18+, chế độ Lên lịch. Tải xong mở lại để kiểm hình, tiếng, giờ hẹn.
6. Trước khi tải, tìm tiêu đề trên kênh để không đăng trùng. Không xóa, không sửa video cũ, không đổi tên, ảnh hay cài đặt kênh. YouTube báo lỗi, giới hạn tải hay cảnh báo thì dừng và báo chủ kênh.

## 12. Không được làm

- Không đăng ngay, không đăng phim chưa đạt, không đổi cài đặt kênh.
- Không hỏi xin hay ghi mật khẩu, khóa, token vào chat, log, repo.
- Không commit MP4, WAV, `.cache/`, `work/`, `out/`, `node_modules/`.
- Không sửa, dựng lại hay ghi đè các mùa phim cờ vua dài (`season01`, `season02`, `season03`, `hub_*`).
- Không sửa điểm QA, không gỡ bài kiểm cho qua, không báo xong khi chưa có file.
- Không xóa nhánh, không ép đẩy (`--force`).

## 13. Mẫu báo cáo mỗi phim

```
PST001 · Đi Vội Qua Mặt Tốt Là Bị Mời Uống Trà · 2:41
File: PST001.mp4 (kèm ảnh bìa, chữ để đăng)
Máy đo: đạt hết · Tự chấm: móc 8, hài 7, hình 8, tiếng 7
Còn lỗi / chưa kiểm: …
Hẹn đăng: T2 11/01/2027 17:00 · link xem trước: …
Tiếp theo: PST012
```
