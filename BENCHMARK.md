# BENCHMARK — Stockfish 19 trên máy dựng hiện tại

Nguồn số liệu: `evidence/benchmarks/engine_bench.json`, được ghi bởi `python -m benchmarks.engine_bench`. UCI log nằm ở `work/bench.uci.log` (không commit vì nặng). Chạy từ 2026-12-17 08:06 đến 08:47 UTC.

## Phần cứng và engine

| Mục | Giá trị |
|---|---|
| CPU | Intel Xeon @ 2.30 GHz, 4 nhân logic / 4 nhân vật lý |
| RAM | 16 GB |
| Cờ lệnh CPU | avx2, bmi2, avx512f/bw, avx512_vnni, avx_vnni; **không có** avx512_vbmi |
| ARCH đã chọn | `x86-64-vnni512` (avx512icl bị loại vì thiếu vbmi) |
| Engine | Stockfish 19 (tag sf_19, commit edb0d9db), build profile-build gcc |
| Mạng NNUE | mặc định của SF19, nhúng trong binary |
| Tuỳ chọn bench | Threads 4, Hash 1024 MB, Syzygy 3-4-5, Skill 20, LimitStrength tắt |
| `bench` 1 luồng | khoảng 0,99 triệu nps (đo lúc build) |

## 1. Ngân sách nút: 9 thế cờ × 8 mức

Ngân sách từ 100k đến 300M nút. Mỗi ô ghi nước tốt nhất, độ sâu và điểm phía Trắng (đơn vị tốt). ★ đánh dấu ô mà nước tốt nhất đổi so với mức ngân sách liền trước. `+200.00` là điểm thắng tablebase mà Stockfish báo (TB win); `M21` là chiếu hết trong 21 nước.

| Thế cờ | Giai đoạn | 0.1M | 1M | 5M | 10M | 30M | 50M | 100M | 300M |
|---|---|---|---|---|---|---|---|---|---|
| Sicilian Najdorf 6.Bg5 | khai cuộc | e6 d12 +0.26 | e6 d18 +0.25 | e6 d20 +0.19 | e6 d25 +0.24 | e6 d30 +0.13 | e6 d31 +0.11 | e6 d34 +0.15 | e6 d40 +0.12 |
| Ruy Lopez Closed 9.h3 | khai cuộc | Be6 d13 +0.56 | Bb7 d18 +0.40 ★ | Re8 d24 +0.35 ★ | Bb7 d26 +0.43 ★ | Bb7 d30 +0.24 | Bb7 d33 +0.23 | Bb7 d38 +0.24 | Bb7 d43 +0.25 |
| QGD Orthodox | khai cuộc | Nbd7 d13 +0.28 | b6 d19 +0.17 ★ | h6 d25 +0.13 ★ | Nbd7 d27 +0.19 ★ | h6 d33 +0.06 ★ | h6 d36 +0.05 | h6 d39 +0.04 | h6 d44 +0.01 |
| Kiwipete-like (chiến thuật) | trung cuộc | Bxa6 d13 −2.00 | dxe6 d17 −2.57 ★ | dxe6 d20 −3.05 | dxe6 d22 −2.58 | dxe6 d25 −3.17 | dxe6 d29 −3.13 | Bxa6 d29 −3.34 ★ | Bxa6 d33 −3.51 |
| Tấn công nhập thành khác cánh | trung cuộc | Bxh7+ d15 +8.82 | Bxh7+ d19 +7.70 | cxd5 d22 +7.46 ★ | Bxh7+ d26 +7.54 ★ | Bxh7+ d27 +7.58 | Bxh7+ d31 +7.51 | Bxh7+ d34 +7.73 | Bxh7+ d38 +8.06 |
| Tốt cô lập (IQP) | trung cuộc | a3 d13 −0.97 | a3 d17 −0.96 | Be3 d24 −0.87 ★ | Re1 d26 −0.99 ★ | Re1 d29 −0.92 | Re1 d32 −0.91 | Be3 d35 −0.96 ★ | Re1 d40 −0.95 ★ |
| Tàn cuộc Xe (kiểu Lucena) | tàn cuộc | Rh1 d14 TB | Rd1+ d16 TB ★ | Rd1+ d30 TB | Rd1+ d33 TB | Rc4 d35 TB ★ | Rd1+ d39 TB ★ | Rd1+ d55 M21 | Rd1+ d67 M21 |
| Tượng đấu Mã | tàn cuộc | Bf4 d14 −1.06 | Bg5 d17 −1.88 ★ | Bg5 d25 −2.48 | Bf4 d28 −2.80 ★ | Bg5 d35 −3.96 ★ | Bg5 d31 −4.53 | Bg5 d29 −5.11 | Bf4 d33 −5.65 ★ |
| Đua tốt | tàn cuộc | g4 d10 TB | g4 d21 TB | g4 d27 TB | g4 d79 M20 | g4 d104 M20 | g4 d110 M20 | g4 d115 M20 | g4 d138 M20 |

**Trung bình theo ngân sách (9 thế cờ, 4 luồng):**

| Ngân sách nút | Độ sâu TB | seldepth TB | Thời gian TB (s) | NPS TB |
|---|---|---|---|---|
| 100.000 | 13,0 | 22,3 | 0,03 | 3,11M |
| 1.000.000 | 18,0 | 31,6 | 0,30 | 3,58M |
| 5.000.000 | 24,1 | 44,6 | 1,45 | 3,78M |
| 10.000.000 | 32,4 | 44,4 | 2,85 | 3,92M |
| 30.000.000 | 38,7 | 49,1 | 8,33 | 4,10M |
| 50.000.000 | 41,3 | 53,8 | 14,16 | 4,28M |
| 100.000.000 | 45,3 | 54,9 | 28,40 | 4,35M |
| 300.000.000 | 52,9 | 59,8 | 83,95 | 4,44M |

**Nhận xét (chỉ từ số đo):**
- Nước tốt nhất đổi 22/72 lần giữa hai mức ngân sách liền nhau.
- Các thế yên tĩnh như Najdorf, hay thế có nước bắt buộc như Bxh7+, ổn định từ ngân sách thấp.
- Các thế tinh tế như QGD, IQP hay tàn cuộc Tượng–Mã vẫn đổi lựa chọn ở mức 30M–300M. Vì vậy bộ phân tích sau ván dùng 1,5M nút/nước cộng 8M nút cho thế then chốt, và luôn ghi rõ ngân sách bên cạnh nhận định.
- Syzygy được dùng thật: tàn cuộc Xe và đua tốt trả về điểm TB win ngay ở 100k nút.

## 2. Kiểm soát thời gian (máy tự quản lý thời gian, nước đầu của thế "Tấn công nhập thành khác cánh")

| TC | Thời gian nghĩ | Độ sâu | Số nút | NPS | Nước |
|---|---|---|---|---|---|
| 10+5 | 36,5 s | 35 | 96,3M | 2,64M | Bxh7+ |
| 15+10 | 70,6 s | 37 | 195,8M | 2,77M | Bxh7+ |
| 30+15 | 145,8 s | 40 | 391,1M | 2,68M | Bxh7+ |
| 60+30 | 616,8 s | 44 | 1.472,0M | 2,39M | Bxh7+ |
| 90+30 | 362,5 s | 40 | 832,9M | 2,30M | Bxh7+ |

Lưu ý trung thực:
- Thời gian nghĩ do bộ quản lý thời gian của Stockfish quyết định. Mốc 90+30 nghĩ ít hơn 60+30 vì nước tốt nhất ổn định sớm.
- Đây là 1 nước, không phải thời lượng cả ván.
- Ước tính thô: một ván 90+30 có thể kéo dài 3–4 giờ đồng hồ trên máy 4 nhân này, vì hai engine luân phiên dùng chung 4 nhân.
- NPS ở phần này thấp hơn phần 1 vì trong lúc đo có vài quãng ngắn máy không hoàn toàn rảnh: thử render ảnh tĩnh và thử TTS.

## 3. Render và TTS (CPU)

| Hạng mục | Kết quả đo |
|---|---|
| Render 1080p, 1 tiến trình Chromium/SwiftShader | 0,69 s/khung |
| Render 1080p, 2 tiến trình song song | 120 khung / 42,3 s → 0,35 s/khung hiệu dụng |
| Render 1080p, 4 tiến trình song song | 240 khung / 67,5 s → 0,28 s/khung hiệu dụng (≈3,6 khung/s) |
| Ước tính video dài 15 phút (27.000 khung) | ≈2,1 giờ với 4 tiến trình |
| VieNeu-TTS v3 Turbo (2–3 luồng) | RTF 1,4–3,3 (chậm hơn thời gian thực), 3–4,3 từ/giây |

Số đo render: thư mục `work/render/perf/`, cảnh 32 quân + đấu trường La Mã + HUD.
