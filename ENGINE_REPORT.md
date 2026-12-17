# ENGINE_REPORT — engine, ván đấu và giải

Sinh tự động bởi `python studio.py report` lúc 2026-12-17 12:53 UTC từ `evidence/`. Không có số liệu nhập tay.

## 1. Engine

| Mục | Giá trị |
|---|---|
| Engine | Stockfish 19 (tag `sf_19`, commit `edb0d9db67`) |
| Kiến trúc build | `x86-64-vnni512` |
| SHA-256 binary | `1d75109e4bc99bdd…` (99,130,520 byte) |
| Mạng NNUE | nn-1a298aa575a0.nnue (nhúng trong binary, SHA khớp tên: True) |
| Giấy phép | GPL-3.0 (engine and default NNUE network distributed with it) |
| Thiết lập thi đấu | Skill Level 20, UCI_LimitStrength tắt, MultiPV 1, không ponder, Syzygy 3-4-5 |
| Ai quyết định nước đi | Chỉ Stockfish qua UCI. Claude không chọn, không sửa, không giả lập nước đi. |

Mỗi bên chạy một tiến trình Stockfish riêng (PID ghi trong trường `processes` của từng ván). Mỗi nước ghi FEN trước/sau, SAN/UCI, thời gian nghĩ; toàn bộ hội thoại UCI có SHA-256 trong bản ghi ván (file log thô không commit vì nặng). Ván dừng giữa chừng chạy tiếp được (`python studio.py resume`).

Số đo tốc độ và độ sâu theo ngân sách nút / thời gian: xem `BENCHMARK.md`.

## 2. Các ván đã chơi

- Tổng số ván đã ghi: **56**
- Kết quả: `1/2-1/2` × 49, `1-0` × 6, `0-1` × 1
- Cách kết thúc: threefold repetition (claimed by arbiter) × 38; checkmate × 7; dead position (insufficient material) × 5; 50-move rule (claimed by arbiter) × 4; stalemate × 2
- Số nửa nước: nhỏ nhất 40, lớn nhất 277, trung bình 125

**Theo cặp hạng (Trắng – Đen, ngân sách nút mỗi nước):**

| Cặp | Trắng thắng | Hòa | Đen thắng |
|---|---|---|---|
| A (800k) – A (800k) | 0 | 2 | 0 |
| A (800k) – B (300k) | 0 | 5 | 0 |
| A (800k) – C (100k) | 1 | 4 | 0 |
| A (800k) – S (2000k) | 0 | 3 | 1 |
| B (300k) – A (800k) | 0 | 5 | 0 |
| B (300k) – B (300k) | 0 | 2 | 0 |
| B (300k) – C (100k) | 0 | 2 | 0 |
| B (300k) – S (2000k) | 0 | 5 | 0 |
| C (100k) – A (800k) | 0 | 1 | 0 |
| C (100k) – B (300k) | 0 | 3 | 0 |
| C (100k) – C (100k) | 2 | 4 | 0 |
| C (100k) – S (2000k) | 0 | 2 | 0 |
| S (2000k) – A (800k) | 0 | 4 | 0 |
| S (2000k) – B (300k) | 0 | 4 | 0 |
| S (2000k) – C (100k) | 3 | 0 | 0 |
| S (2000k) – S (2000k) | 0 | 3 | 0 |

**Diễn giải (trung thực):**

- 7/56 ván có thắng thua. Tỉ lệ thắng thua theo hạng ở bảng trên là số đo thật; mẫu còn nhỏ nên không suy ra Elo.
- Đề xuất cho mùa sau (chưa thực hiện): dùng thế khai cuộc lệch cân bằng có kiểm chứng (cách các giải engine dùng để giảm hòa) và nới khoảng cách ngân sách nút giữa các hạng, rồi đo lại.

## 3. Giải đấu

### S1 — Swiss 7 rounds (chế độ `fast`)

Đã chơi 7 vòng, 56 ván.

| rank | id | name | tier | points | buchholz | sb |
|---|---|---|---|---|---|---|
| 1 | P05 | Chiến Thần La Mã | S | 5.0 | 22.5 | 16.0 |
| 2 | P16 | Nhà Tiên Tri Sao | C | 4.0 | 23.5 | 11.5 |
| 3 | P11 | Thợ Săn Vua | S | 4.0 | 23.0 | 12.5 |
| 4 | P01 | Hoàng Đế Bất Bại | S | 3.5 | 26.5 | 13.25 |
| 5 | P02 | Nữ Vương Bóng Tối | S | 3.5 | 26.5 | 13.25 |
| 6 | P13 | Thủ Lĩnh Quân Đoàn | B | 3.5 | 26.5 | 13.25 |
| 7 | P03 | Kỵ Sĩ Bão Táp | A | 3.5 | 25.5 | 11.5 |
| 8 | P08 | Nữ Kiếm Sĩ Sa Mạc | B | 3.5 | 25.0 | 12.5 |
| 9 | P10 | Hiệp Sĩ Hoàng Hôn | B | 3.5 | 25.0 | 12.5 |
| 10 | P09 | Lão Tướng Băng Giá | A | 3.5 | 24.5 | 12.25 |
| 11 | P04 | Đại Tướng Thiết Giáp | A | 3.5 | 24.0 | 12.0 |
| 12 | P06 | Pháp Sư Hắc Ám | A | 3.5 | 23.5 | 11.75 |
| 13 | P07 | Tể Tướng Trầm Mặc | B | 3.5 | 22.5 | 11.25 |
| 14 | P15 | Đấu Sĩ Tân Binh | C | 3.5 | 22.5 | 11.25 |
| 15 | P12 | Pháo Đài Đá | C | 2.5 | 25.0 | 8.75 |
| 16 | P14 | Bóng Ma Hành Lang | C | 2.0 | 26.0 | 6.5 |

## 4. Phân tích sau ván (MultiPV)

| Ván | Số nửa nước | Nhãn nổi bật | Mô-típ chiến thuật có bằng chứng |
|---|---|---|---|
| HIST_CENTURY | 82 | great 6, inaccuracy 4, brilliant 2, blunder 1 | pin 2, sacrifice 2, fork 2, discovered_check 2 |
| HIST_EVERGREEN | 47 | great 8, blunder 3, mistake 2, inaccuracy 1 | pin 4, sacrifice 2, castling 1, skewer 1 |
| HIST_IMMORTAL | 45 | inaccuracy 8, great 7, mistake 3, blunder 3 | pin 6, fork 1, sacrifice 1, checkmate 1 |
| HIST_LASKER_THOMAS | 35 | great 4, mistake 2, blunder 1, mate 1 | discovered_check 2, castling 1, sacrifice 1, double_check 1 |
| HIST_LEGALL | 13 | inaccuracy 1, mistake 1, brilliant 1, blunder 1 | sacrifice 1, checkmate 1 |
| HIST_OPERA | 33 | inaccuracy 5, great 3, brilliant 2, mistake 1 | pin 5, sacrifice 3, castling 1, skewer 1 |
| HIST_RETI_TARTAKOWER | 21 | great 4, inaccuracy 2, blunder 1, mate 1 | discovered_attack 1, pin 1, castling 1, skewer 1 |
| S1R01G01 | 152 | great 2, brilliant 1 | pin 6, castling 2, sacrifice 2, fork 1 |
| S1R01G02 | 161 | great 17 | pin 11, castling 2, discovered_attack 2, skewer 2 |
| S1R01G03 | 94 | great 7 | pin 6, castling 2, discovered_attack 2, skewer 1 |
| S1R01G04 | 276 | great 5, brilliant 1 | pin 8, discovered_attack 3, castling 2, en_passant 1 |
| S1R01G05 | 114 | great 6, brilliant 1 | pin 10, castling 2, fork 2, sacrifice 1 |
| S1R01G06 | 160 | great 18, brilliant 1 | pin 5, castling 2, skewer 1, sacrifice 1 |
| S1R01G07 | 80 | great 6 | pin 6, castling 1, skewer 1 |
| S1R01G08 | 104 | great 6 | pin 18, castling 2, discovered_attack 1 |
| S1R02G01 | 181 | great 4, brilliant 1 | pin 8, castling 2, discovered_attack 2, skewer 2 |
| S1R02G02 | 277 | great 4 | pin 14, castling 2, discovered_attack 2, skewer 1 |
| S1R02G03 | 164 | great 11 | pin 5, castling 2, fork 2, sacrifice 1 |
| S1R02G04 | 132 | great 8, brilliant 1 | pin 4, castling 2, discovered_attack 2, sacrifice 1 |
| S1R02G05 | 105 | great 8 | pin 5, castling 2 |
| S1R02G06 | 99 | great 8 | pin 10, castling 2, fork 1 |
| S1R02G07 | 69 | great 9 | pin 8, castling 2 |
| S1R02G08 | 128 | great 3 | pin 4, castling 2, skewer 1, discovered_attack 1 |
| S1R03G01 | 54 | great 2 | castling 2, pin 2, discovered_attack 1 |
| S1R03G02 | 129 | great 7, brilliant 1 | pin 5, castling 2, discovered_attack 2, skewer 1 |
| S1R03G03 | 103 | great 7, brilliant 4, inaccuracy 1, mate 1 | pin 15, sacrifice 7, castling 2, fork 1 |
| S1R03G04 | 120 | great 6 | pin 7, skewer 3, castling 2, fork 2 |
| S1R03G05 | 125 | great 13, brilliant 1, inaccuracy 1, mate 1 | pin 9, sacrifice 2, promotion 2, skewer 2 |
| S1R03G06 | 82 | great 6 | pin 7, castling 2, fork 1 |
| S1R03G07 | 40 | — | pin 3, castling 2 |
| S1R03G08 | 208 | great 6, brilliant 1 | pin 12, castling 2, skewer 2, underpromotion 1 |
| S1R04G01 | 176 | great 9, inaccuracy 1, mate 1 | pin 7, castling 2, discovered_attack 1, discovered_check 1 |
| S1R04G02 | 168 | great 20 | pin 3, castling 2, skewer 1, discovered_attack 1 |
| S1R04G03 | 82 | great 5, brilliant 1 | pin 5, castling 1, sacrifice 1 |
| S1R04G04 | 120 | great 7 | pin 7, skewer 3, castling 2, fork 2 |
| S1R04G05 | 132 | great 8, brilliant 1 | pin 4, castling 2, discovered_attack 2, sacrifice 1 |
| S1R04G06 | 85 | great 3 | pin 5, castling 2, skewer 1, discovered_attack 1 |
| S1R04G07 | 128 | great 3 | pin 4, castling 2, skewer 1, discovered_attack 1 |
| S1R04G08 | 131 | great 10, mate 1 | pin 5, sacrifice 3, fork 1, discovered_attack 1 |
| S1R05G01 | 125 | great 12, inaccuracy 1, brilliant 1, mate 1 | pin 9, sacrifice 2, promotion 2, skewer 2 |
| S1R05G02 | 152 | great 2, brilliant 1 | pin 6, castling 2, sacrifice 2, fork 1 |
| S1R05G03 | 168 | great 20 | pin 3, castling 2, skewer 1, discovered_attack 1 |
| S1R05G04 | 93 | great 5 | pin 8, castling 2, discovered_attack 1 |
| S1R05G05 | 83 | great 7 | castling 2, pin 2, fork 1 |
| S1R05G06 | 140 | great 8, brilliant 1 | pin 9, castling 2, en_passant 1, sacrifice 1 |
| S1R05G07 | 58 | great 4 | castling 2, pin 1 |
| S1R05G08 | 78 | great 10, brilliant 1 | pin 6, castling 2, en_passant 1, sacrifice 1 |
| S1R06G01 | 154 | great 3 | pin 14, castling 2, sacrifice 1 |
| S1R06G02 | 76 | great 12, brilliant 1 | pin 4, castling 2, sacrifice 1, discovered_attack 1 |
| S1R06G03 | 88 | great 4 | pin 7, castling 2, skewer 1 |
| S1R06G04 | 97 | great 7 | pin 5, castling 2, skewer 2, discovered_attack 1 |
| S1R06G05 | 123 | great 6, brilliant 1 | pin 3, castling 2, discovered_attack 1, sacrifice 1 |
| S1R06G06 | 54 | great 2 | castling 2, pin 2, discovered_attack 1 |
| S1R06G07 | 85 | great 7, inaccuracy 1, brilliant 1 | pin 8, castling 2, discovered_attack 2, skewer 1 |
| S1R06G08 | 131 | great 13, inaccuracy 2, mate 1 | pin 5, sacrifice 3, fork 1, discovered_attack 1 |
| S1R07G01 | 184 | great 8, brilliant 1 | pin 10, discovered_attack 3, castling 2, skewer 2 |
| S1R07G02 | 45 | great 2, brilliant 1 | castling 2, sacrifice 1, pin 1 |
| S1R07G03 | 99 | great 7 | pin 10, castling 2, fork 1 |
| S1R07G04 | 164 | great 11, brilliant 1 | pin 5, castling 2, fork 2, sacrifice 1 |
| S1R07G05 | 58 | inaccuracy 1, great 1 | castling 2, pin 2 |
| S1R07G06 | 167 | great 2 | pin 3, castling 2, skewer 1, discovered_attack 1 |
| S1R07G07 | 276 | great 5, brilliant 1 | pin 8, discovered_attack 3, castling 2, en_passant 1 |
| S1R07G08 | 137 | great 11, mate 1 | pin 8, castling 2, sacrifice 2, promotion 2 |

Ghi chú: phân tích chạy đa luồng nên nhãn có thể lệch nhẹ giữa hai lần chạy cùng một ván.


## Hybrid Endgame System (V3)

`chess_analysis/endgame.py`, lệnh `python studio.py endgame --analysis evidence/analysis/<id>.json`.

| Số quân | Nguồn | Nhãn trên màn hình | Độ tin cậy |
|---|---|---|---|
| 3–5 | Syzygy offline (`.cache/syzygy/tb`, 290 tệp, 940 MB) | "Syzygy 3-5 quân … (chính xác tuyệt đối)" | Chính xác tuyệt đối |
| 6–7 | API tablebase lichess (`tablebase.lichess.ovh`, đã kiểm tra truy cập được qua proxy), cache theo FEN trong `.cache/tablebase/` | "Tablebase 6-7 quân (lichess) … (chính xác tuyệt đối)" | Chính xác tuyệt đối (API trả `maybe-win`/`maybe-loss` thì ghi `exact=false`) |
| Không có tablebase | Stockfish 19 tìm kiếm 100–300 triệu nút (mặc định 150 triệu), chế độ DEEP_ANALYSIS | "Stockfish ước tính (không phải tablebase)" | Kết quả tính toán, không phải chứng minh |

- Luật 50 nước: thắng theo tablebase mà `halfmove + |DTZ| > 100` được ghi `cursed_win` (thực tế là hòa).
- Thế cờ còn quyền nhập thành không tra tablebase (tablebase không bao quát).
- Không tải bộ Syzygy 6 quân (~150 GB) vì đĩa còn ~56 GB và phải giữ tối thiểu 15 GB trống.
- Đo thật: KQRvKR+p (6 quân) 0,98 s lần đầu, đọc cache lần sau; 7 quân 0,53 s; 5 quân offline 0,05 s;
  Stockfish 100 triệu nút trên thế cờ 8 quân: 58,5 s, độ sâu 82.
