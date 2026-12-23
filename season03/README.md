# Season 03: 50 ván mới (WCL051-WCL100)

Trạng thái: **kế hoạch**, chưa dựng tập nào.

- Mỗi ván một video 10-40 phút, không ghép ván, không chia phần.
- Danh sách tập: `season03/selection.json`. Biên bản và nguồn: `chess_database/season03/games.json`, `pgn/`.
- Bảng Excel: `WORLD_CHESS_LEGENDS_S03_MASTER_MATRIX.xlsx`, sinh bằng `python -m season03.matrix`.
- Kiểm hợp lệ và chống trùng: `python -m season03.check`.

## Việc còn lại trước khi dựng

1. Chủ kênh chốt 4 tập có `needs_owner_decision` (khác ván nhưng cùng trận tranh ngôi với tập cũ).
2. Lập hồ sơ dữ kiện có trích dẫn như Season 02 (`legends_selection.json`), rồi khai báo `S03` trong `season01/run.py`.
   `title_vi` và `angle_vi` chưa có trích dẫn, không đưa thẳng vào lời bình.
3. Các ván có `record_note` có dị bản biên bản, cần nói rõ trong video.
