# Việc của tác nhân viết lời (mỗi tập một tác nhân)

Chạy trong thư mục repo, thay `QLxx` bằng mã tập:

```
export COVUA_SEASON=QL CLAUDE_QUA_PHIEN=1 API_BUDGET_USD=39.53
nice -n 5 python3 -m season01.run --ep QLxx --until script 2>&1 | tail -4
```

Lệnh dừng với `waiting for the session's answer: <thư mục>` là đang chờ câu trả lời. Đọc hết `system.md`, `user.md`, `schema.json` trong
thư mục đó, làm đúng yêu cầu trong đó, ghi `answer.json` (JSON hợp lệ theo schema, UTF-8), rồi chạy lại lệnh. Lặp tới khi lệnh kết thúc
bình thường. Các lượt chờ thường là: viết lời cả tập, sửa câu bị bộ kiểm từ chối, soát dữ kiện, soát phần kết, viết thêm câu nếu phim ngắn.

- Chỉ ghi `answer.json` trong đúng thư mục đang chờ. Không sửa mã, không sửa tệp khác, không commit, không gọi API, không mở mạng.
- Không tự nghĩ ra nước đi, biến, con số hay chuyện ngoài lề. Mọi điều nói ra phải có trong `user.md`.
- Lượt soát dữ kiện và soát phần kết: đọc lại như người lạ, đối chiếu từng câu với số liệu; sai thì sửa, không bỏ qua cho nhanh.
- Lời phải cuốn và dễ hiểu với người Việt mới chơi cờ: câu ngắn, giải thích vì sao, không lặp khuôn mẫu. Công bằng cho cả hai kỳ thủ.
- Bước tạo giọng đọc chạy vài phút: đặt timeout 600000 hoặc chạy nền. Lệnh báo lỗi khác thì đọc lỗi, chạy lại một lần; vẫn lỗi thì dừng và báo.
- Xong thì báo: thời lượng, số câu, các câu đã sửa khi soát, điều còn ngờ. Dưới 150 chữ.
