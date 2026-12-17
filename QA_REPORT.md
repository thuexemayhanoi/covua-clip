# QA_REPORT — kiểm định chất lượng

Sinh tự động bởi `python studio.py report` lúc 2026-12-17 21:27 UTC từ `evidence/qa/*.json` (mỗi file do `python studio.py qa --ep <ID>` ghi). PASS chỉ được ghi khi mọi kiểm tra bắt buộc đã chạy và đạt.

| Sản phẩm | Kết luận | Kiểm tra trượt | Chưa kiểm tra |
|---|---|---|---|
| EP001 | **FAIL** | vision | — |
| EP026 | **FAIL** | vision | — |
| SH001 | **FAIL** | vision | — |
| SH002 | **FAIL** | vision | — |
| SH007 | **FAIL** | vision | — |
| V31EP001_avsync_limiter | **None** | — | — |
| V31EP002_sample_30s | **None** | — | — |
| V31_board_readability | **None** | — | — |
| V31_pacing_sample | **None** | — | — |
| V31_sample_B | **None** | — | — |

## EP001

| Kiểm tra | Đạt | Chi tiết |
|---|---|---|
| container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1920; height=1080; fps=30.0 |
| loudness | ✅ | integrated_lufs=-14.2; lra_lu=2.6; true_peak_dbtp=-3.4 |
| black_freeze | ✅ |  |
| board | ✅ | frames=6900; board_visible_pct=90.8; board_readable_pct=88.1; target_pct=85.0 |
| moves | ✅ | plies=33; matches_record=None |
| commentary | ✅ | lines=31; words=559 |
| vision | ❌ | overall=7.2; summary=Phân biệt phe tốt (vàng/trắng vs tím/đen), ánh sáng ổn, không có máu me. Lỗi chính: nhãn tọa độ đè lên quân cờ, góc chéo/xoay ở khung 1-2 khó đọc, mũi tên xuyên quân, hộp nước đi khung 4 quá mờ, khung 5 cận cảnh mất khả năng đọc bàn cờ và chữ tọa độ đè lên quân.; cost_usd=0.040117; model=claude-opus-5-5 |

## EP026

| Kiểm tra | Đạt | Chi tiết |
|---|---|---|
| container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1920; height=1080; fps=30.0 |
| loudness | ✅ | integrated_lufs=-14.2; lra_lu=2.6; true_peak_dbtp=-3.5 |
| black_freeze | ✅ |  |
| board | ✅ | frames=17020; board_visible_pct=93.2; board_readable_pct=92.1; target_pct=85.0 |
| moves | ✅ | plies=103; record_sha256=d7541177aea787ab680c641e2c250d44bbf2e3385c5fbe9f9cf4ec6687dce9aa; episode_record_sha256=d7541177aea787ab680c641e2c250d44bbf2e3385c5fbe9f9cf4ec6687dce9aa; matches_record=True |
| commentary | ✅ | lines=65; words=1399 |
| vision | ❌ | overall=7.8; summary=Bàn cờ 8x8 nhìn chung rõ, nhãn tọa độ và chữ trên màn hình đọc được, không đè nhau. Quân Trắng vàng/đỏ nổi bật, nhưng quân Đen thép tối thường hòa vào ô tối và hàng sau. Các khung góc nghiêng (0, 2) gây che khuất quân. Ánh sáng hơi tối nhưng không cháy; không thấy lỗi hình nghiêm trọng hay nội dung bạo lực.; cost_usd=0.035617; model=claude-opus-5-5 |

## SH001

| Kiểm tra | Đạt | Chi tiết |
|---|---|---|
| container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1080; height=1920; fps=30.0 |
| loudness | ✅ | integrated_lufs=-14.1; lra_lu=2.4; true_peak_dbtp=-4.5 |
| black_freeze | ✅ |  |
| board | ✅ | frames=1626; board_visible_pct=96.7; board_readable_pct=92.1; target_pct=85.0 |
| moves | ✅ | plies=33; matches_record=None |
| commentary | ✅ | lines=11; words=139 |
| vision | ❌ | overall=7.7; summary=Bàn cờ 8x8 rõ, phân biệt phe tốt (vàng vs tím đen), ánh sáng ổn, chữ đọc được và không đè nhau. Lỗi lặp lại: quân hàng 8 che nhãn tọa độ, quân lớn tràn ô (đặc biệt Mã ở khung 4), mũi tên phân tích hơi rối, nửa dưới khung hình thường bỏ trống làm bố cục kém cân đối.; cost_usd=0.073717; model=claude-opus-5-5 |

## SH002

| Kiểm tra | Đạt | Chi tiết |
|---|---|---|
| container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1080; height=1920; fps=30.0 |
| loudness | ✅ | integrated_lufs=-14.1; lra_lu=2.4; true_peak_dbtp=-1.1 |
| black_freeze | ✅ |  |
| board | ✅ | frames=1635; board_visible_pct=96.7; board_readable_pct=92.1; target_pct=85.0 |
| moves | ✅ | plies=45; matches_record=None |
| commentary | ✅ | lines=8; words=147 |
| vision | ❌ | overall=7.3; summary=Bàn cờ 8x8 rõ, tọa độ đọc được, hai phe phân biệt tốt (đế vàng vs đế đen viền tím), ánh sáng ổn, không cháy sáng hay quá tối, không có máu me. Điểm yếu: góc camera gần top-down nên thiếu tính điện ảnh, quân cờ nhỏ khó nhận loại, quân hàng 8 và hàng 7 chồng lên nhau và đè nhãn tọa độ, có khoảng trống lớn ở nửa dưới màn hình, phụ đề đôi khi bị cắt câu, và thẻ nước đi ở khung 4 bị mờ.; cost_usd=0.075297; model=claude-opus-5-5 |

## SH007

| Kiểm tra | Đạt | Chi tiết |
|---|---|---|
| container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1080; height=1920; fps=30.0 |
| loudness | ✅ | integrated_lufs=-14.1; lra_lu=4.2; true_peak_dbtp=-3.9 |
| black_freeze | ✅ |  |
| board | ✅ | frames=1572; board_visible_pct=96.6; board_readable_pct=91.8; target_pct=85.0 |
| moves | ✅ | plies=13; matches_record=None |
| commentary | ✅ | lines=8; words=94 |
| vision | ❌ | overall=7.5; summary=Bàn cờ 8x8 rõ ràng, tọa độ đọc được, hai phe phân biệt tốt (vàng/ngà vs thép đen/tím), ánh sáng ổn, không có nội dung bạo lực. Điểm yếu chính: bố cục dọc để trống nhiều nửa dưới màn hình ở các khung giữa, thẻ nước đi ở khung 1 bị mờ và không khớp với highlight, biểu tượng quân bị bắt quá nhỏ, bóng đổ dài gây rối và một chút chồng lấn giữa quân ở khung cuối.; cost_usd=0.073977; model=claude-opus-5-5 |

## V31EP001_avsync_limiter

| Kiểm tra | Đạt | Chi tiết |
|---|---|---|

## V31EP002_sample_30s

| Kiểm tra | Đạt | Chi tiết |
|---|---|---|
| eye_review | ✅ |  |

## V31_board_readability

| Kiểm tra | Đạt | Chi tiết |
|---|---|---|

## V31_pacing_sample

| Kiểm tra | Đạt | Chi tiết |
|---|---|---|
| pacing_gate | ✅ | profile=broadcast; duration_s=583.237; plies=33; think_moments=3; seconds_per_ply=15.98; voice_wps_mean=3.81 |

## V31_sample_B

| Kiểm tra | Đạt | Chi tiết |
|---|---|---|
