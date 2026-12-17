# API_COST — chi phí Claude API

Sinh tự động bởi `python studio.py report` lúc 2026-12-17 10:05 UTC từ `evidence/api_cost_ledger.jsonl`.

## Ngân sách

- `API_BUDGET_USD` hiện tại: **$5.00**. Đây là mặc định trong mã vì chủ repository chưa cấp con số; đổi bằng biến môi trường hoặc GitHub Actions variable `API_BUDGET_USD`. Không có chế độ không giới hạn.
- Đã chi: **$0.5236** (10.5% ngân sách) qua 16 lần gọi (1 lần lấy từ bộ nhớ đệm đĩa, $0).
- Trước mỗi lần gọi, client ước tính chi phí tối đa; nếu vượt phần còn lại thì từ chối gọi.
- Khóa API chỉ đọc từ `ANTHROPIC_API_KEY` (biến môi trường / GitHub Secret); không ghi vào mã, log hay artifact.
- Không dùng API tạo video trả phí. Render 100% CPU cục bộ.

## Theo tác vụ

| Tác vụ | Model | Lần gọi | Từ cache | Token vào | Token ra | Chi phí |
|---|---|---|---|---|---|---|
| commentary | `claude-opus-5-5` | 8 | 1 | 47,990 | 19,704 | $0.4720 |
| fact_check | `claude-haiku-5-5` | 5 | 0 | 24,895 | 2,559 | $0.0038 |
| seo | `claude-haiku-5-5` | 1 | 0 | 1,610 | 2,500 | $0.0014 |
| simple | `claude-haiku-5-5` | 1 | 0 | 67 | 29 | $0.0000 |
| vision_qa | `claude-opus-5-5` | 1 | 0 | 4,960 | 1,298 | $0.0465 |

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

## Ước tính (từ số đo ở trên, không phải cam kết)

- Một kịch bản bình luận dài (Opus) trung bình $0.067; kiểm tra sự thật (Haiku) dưới $0,002.
- 100 video dài + 60 Shorts ≈ 160 kịch bản ≈ $10.79 cho lời bình, chưa tính kiểm tra hình ảnh.

