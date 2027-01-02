# Bộ SEO 92 phim Phố Sáu Tư

Mỗi phim có ba tệp cùng mã:

| Tệp | Nội dung |
|---|---|
| `PSTxxx.json` | Tiêu đề, mô tả, thẻ, hashtag, từ khóa chính và phụ, bình luận ghim, giờ đăng |
| `PSTxxx.srt` | Phụ đề khớp lời thoại |
| `PSTxxx.jpg` | Ảnh bìa 1080×1920 |

`bang-seo.csv` gom tiêu đề, từ khóa, thẻ, mô tả và giờ đăng của cả 92 phim vào một bảng, mở được bằng Excel hoặc Google Sheets.

Thư mục này sinh ra từ `tap/PSTxxx/dang.json` bằng `python pho-sau-tu/xuong/gom_seo.py`. Muốn đổi thì sửa ở `dang.json` rồi chạy lại.
