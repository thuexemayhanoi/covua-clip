# API_COST — chi phí Claude API

Sinh tự động bởi `python studio.py report` lúc 2026-12-17 21:27 UTC từ `evidence/api_cost_ledger.jsonl`.

## Ngân sách

- `API_BUDGET_USD` hiện tại: **$25.00**. Đặt bằng biến môi trường theo mức chủ repository cấp (xem CHECKPOINT.md); mặc định trong mã vẫn là $5.00. Đổi bằng biến môi trường hoặc GitHub Actions variable `API_BUDGET_USD`. Không có chế độ không giới hạn.
- Đã chi: **$4.5475** (18.2% ngân sách) qua 64 lần gọi (2 lần lấy từ bộ nhớ đệm đĩa, $0).
- Trước mỗi lần gọi, client ước tính chi phí tối đa; nếu vượt phần còn lại thì từ chối gọi.
- Khóa API chỉ đọc từ `ANTHROPIC_API_KEY` (biến môi trường / GitHub Secret); không ghi vào mã, log hay artifact.
- Không dùng API tạo video trả phí. Render 100% CPU cục bộ.

## Theo tác vụ

| Tác vụ | Model | Lần gọi | Từ cache | Token vào | Token ra | Chi phí |
|---|---|---|---|---|---|---|
| commentary | `claude-opus-5-5` | 16 | 1 | 137,450 | 58,416 | $1.6008 |
| fact_check | `claude-haiku-5-5` | 9 | 0 | 75,731 | 6,497 | $0.0108 |
| seo | `claude-haiku-5-5` | 9 | 0 | 13,030 | 23,529 | $0.0132 |
| simple | `claude-haiku-5-5` | 1 | 0 | 67 | 29 | $0.0000 |
| vision_qa | `claude-opus-5-5` | 14 | 0 | 155,540 | 14,557 | $0.9225 |
| vision_qa_v3 | `claude-haiku-5-5` | 2 | 0 | 21,024 | 7,868 | $0.0059 |
| vision_qa_v3 | `claude-opus-5-5` | 13 | 1 | 141,672 | 77,104 | $1.9942 |

## Nhật ký

| Thời điểm | Nhãn | Tác vụ | Model | Cache | Chi phí |
|---|---|---|---|---|---|
| 2026-12-17 08:02 UTC | connectivity_test | simple | `claude-haiku-5-5` | không | $0.0000 |
| 2026-12-17 08:58 UTC | EP001 | commentary | `claude-opus-5-5` | không | $0.0857 |
| 2026-12-17 08:59 UTC | EP001:repair | fact_check | `claude-haiku-5-5` | không | $0.0009 |
| 2026-12-17 09:07 UTC | EP001 | commentary | `claude-opus-5-5` | không | $0.0883 |
| 2026-12-17 09:07 UTC | EP001:repair | fact_check | `claude-haiku-5-5` | không | $0.0008 |
| 2026-12-17 09:13 UTC | EP001 | commentary | `claude-opus-5-5` | không | $0.1271 |
| 2026-12-17 09:13 UTC | EP001:repair | fact_check | `claude-haiku-5-5` | không | $0.0012 |
| 2026-12-17 09:17 UTC | EP001 | commentary | `claude-opus-5-5` | có | $0.0000 |
| 2026-12-17 09:32 UTC | SH001 | commentary | `claude-opus-5-5` | không | $0.0334 |
| 2026-12-17 09:38 UTC | SH002 | commentary | `claude-opus-5-5` | không | $0.0473 |
| 2026-12-17 09:38 UTC | SH002:repair | fact_check | `claude-haiku-5-5` | không | $0.0005 |
| 2026-12-17 09:46 UTC | SH007 | commentary | `claude-opus-5-5` | không | $0.0407 |
| 2026-12-17 09:46 UTC | SH007:repair | fact_check | `claude-haiku-5-5` | không | $0.0003 |
| 2026-12-17 09:56 UTC | TRAILER01 | commentary | `claude-opus-5-5` | không | $0.0495 |
| 2026-12-17 09:59 UTC | vision_qa:EP001 | vision_qa | `claude-opus-5-5` | không | $0.0465 |
| 2026-12-17 10:00 UTC | seo:EP001 | seo | `claude-haiku-5-5` | không | $0.0014 |
| 2026-12-17 10:15 UTC | vision_qa:SH001 | vision_qa | `claude-opus-5-5` | không | $0.0772 |
| 2026-12-17 10:16 UTC | seo:SH001 | seo | `claude-haiku-5-5` | không | $0.0014 |
| 2026-12-17 10:21 UTC | EP026 | commentary | `claude-opus-5-5` | không | $0.2289 |
| 2026-12-17 10:21 UTC | EP026:repair | fact_check | `claude-haiku-5-5` | không | $0.0024 |
| 2026-12-17 10:30 UTC | vision_qa:SH001 | vision_qa | `claude-opus-5-5` | không | $0.0733 |
| 2026-12-17 10:31 UTC | seo:SH001 | seo | `claude-haiku-5-5` | không | $0.0014 |
| 2026-12-17 10:55 UTC | vision_qa:SH001 | vision_qa | `claude-opus-5-5` | không | $0.0781 |
| 2026-12-17 11:10 UTC | vision_qa:SH001 | vision_qa | `claude-opus-5-5` | không | $0.0783 |
| 2026-12-17 11:17 UTC | vision_qa:SH002 | vision_qa | `claude-opus-5-5` | không | $0.0780 |
| 2026-12-17 11:18 UTC | seo:SH002 | seo | `claude-haiku-5-5` | không | $0.0014 |
| 2026-12-17 11:25 UTC | vision_qa:SH007 | vision_qa | `claude-opus-5-5` | không | $0.0776 |
| 2026-12-17 11:25 UTC | seo:SH007 | seo | `claude-haiku-5-5` | không | $0.0014 |
| 2026-12-17 11:41 UTC | vision_qa:SH001 | vision_qa | `claude-opus-5-5` | không | $0.0723 |
| 2026-12-17 11:51 UTC | vision_qa:SH001 | vision_qa | `claude-opus-5-5` | không | $0.0737 |
| 2026-12-17 11:59 UTC | vision_qa:SH002 | vision_qa | `claude-opus-5-5` | không | $0.0753 |
| 2026-12-17 12:06 UTC | vision_qa:SH007 | vision_qa | `claude-opus-5-5` | không | $0.0740 |
| 2026-12-17 12:14 UTC | vision_qa:TRAILER01 | vision_qa | `claude-opus-5-5` | không | $0.0426 |
| 2026-12-17 12:14 UTC | seo:TRAILER01 | seo | `claude-haiku-5-5` | không | $0.0014 |
| 2026-12-17 12:24 UTC | seo:SH007 | seo | `claude-haiku-5-5` | không | $0.0016 |
| 2026-12-17 12:49 UTC | vision_qa:EP001 | vision_qa | `claude-opus-5-5` | không | $0.0401 |
| 2026-12-17 12:49 UTC | seo:EP001 | seo | `claude-haiku-5-5` | không | $0.0017 |
| 2026-12-17 13:55 UTC | vision_qa:EP026 | vision_qa | `claude-opus-5-5` | không | $0.0356 |
| 2026-12-17 13:55 UTC | seo:EP026 | seo | `claude-haiku-5-5` | không | $0.0015 |
| 2026-12-17 14:03 UTC | V3S01 | commentary | `claude-opus-5-5` | không | $0.0378 |
| 2026-12-17 14:12 UTC | vision_qa_v3:V3S01 | vision_qa_v3 | `claude-haiku-5-5` | không | $0.0031 |
| 2026-12-17 14:13 UTC | vision_qa_v3:V3S01 | vision_qa_v3 | `claude-haiku-5-5` | không | $0.0028 |
| 2026-12-17 14:26 UTC | vision_qa_v3:V3S01 | vision_qa_v3 | `claude-opus-5-5` | không | $0.1719 |
| 2026-12-17 14:33 UTC | V3S01 | commentary | `claude-opus-5-5` | không | $0.0743 |
| 2026-12-17 14:42 UTC | vision_qa_v3:V3S01 | vision_qa_v3 | `claude-opus-5-5` | không | $0.1571 |
| 2026-12-17 14:50 UTC | vision_qa_v3:V3S01 | vision_qa_v3 | `claude-opus-5-5` | không | $0.1711 |
| 2026-12-17 14:59 UTC | vision_qa_v3:V3S01 | vision_qa_v3 | `claude-opus-5-5` | không | $0.1523 |
| 2026-12-17 15:22 UTC | vision_qa_v3:V3S01 | vision_qa_v3 | `claude-opus-5-5` | không | $0.1576 |
| 2026-12-17 16:02 UTC | vision_qa_v3:V3S01 | vision_qa_v3 | `claude-opus-5-5` | không | $0.1469 |
| 2026-12-17 16:13 UTC | vision_qa_v3:V3S01 | vision_qa_v3 | `claude-opus-5-5` | không | $0.1405 |
| 2026-12-17 16:13 UTC | vision_qa_v3:V3S01 | vision_qa_v3 | `claude-opus-5-5` | có | $0.0000 |
| 2026-12-17 16:19 UTC | vision_qa_v3:V3S01 | vision_qa_v3 | `claude-opus-5-5` | không | $0.1799 |
| 2026-12-17 16:51 UTC | vision_qa_v3:V3S01 | vision_qa_v3 | `claude-opus-5-5` | không | $0.1871 |
| 2026-12-17 16:59 UTC | vision_qa_v3:V3S01 | vision_qa_v3 | `claude-opus-5-5` | không | $0.1830 |
| 2026-12-17 17:01 UTC | V3EP001 | commentary | `claude-opus-5-5` | không | $0.0823 |
| 2026-12-17 17:03 UTC | V3EP002 | commentary | `claude-opus-5-5` | không | $0.0815 |
| 2026-12-17 17:05 UTC | V3EP003 | commentary | `claude-opus-5-5` | không | $0.1612 |
| 2026-12-17 17:05 UTC | V3EP003:repair | fact_check | `claude-haiku-5-5` | không | $0.0026 |
| 2026-12-17 18:18 UTC | V31EP001 | commentary | `claude-opus-5-5` | không | $0.2252 |
| 2026-12-17 18:18 UTC | V31EP001:repair | fact_check | `claude-haiku-5-5` | không | $0.0010 |
| 2026-12-17 20:12 UTC | vision_qa_v3:V31EP001 | vision_qa_v3 | `claude-opus-5-5` | không | $0.2132 |
| 2026-12-17 21:05 UTC | V31EP002 | commentary | `claude-opus-5-5` | không | $0.2377 |
| 2026-12-17 21:05 UTC | V31EP002:repair | fact_check | `claude-haiku-5-5` | không | $0.0011 |
| 2026-12-17 21:22 UTC | vision_qa_v3:V31EP002:w185 | vision_qa_v3 | `claude-opus-5-5` | không | $0.1336 |

## Ước tính (từ số đo ở trên, không phải cam kết)

- Một kịch bản bình luận dài (Opus) trung bình $0.107; kiểm tra sự thật (Haiku) dưới $0,002.
- 100 video dài + 60 Shorts ≈ 160 kịch bản ≈ $17.08 cho lời bình, chưa tính kiểm tra hình ảnh.

