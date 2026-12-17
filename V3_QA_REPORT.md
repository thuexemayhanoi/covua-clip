# V3_QA_REPORT — kiểm định Cinematic Chess Broadcast

Sinh tự động bởi `python studio.py report` lúc 2026-12-17 15:24 UTC từ `evidence/qa/*_v3.json` (do `python -m quality_control.qa_v3` ghi). Không sửa tay. Một hạng mục chỉ đạt khi điểm ≥ ngưỡng **và** mọi phép đo đi kèm đều đạt; hạng mục chưa đo được ghi `null`, không tính là đạt.

| Sản phẩm | Kết luận | Ngưỡng | Hạng mục trượt | Chưa đo | Giám khảo hình ảnh |
|---|---|---|---|---|---|
| V3S01 | **FAIL** | 8.5 | 12 | 2 | claude-opus-5-5 |

## V3S01 — `out/V3S01.mp4`

Giám khảo: `claude-opus-5-5`, 10 khung chọn theo quy tắc cố định (0,15 s sau tối đa 4 cú va chạm + 4 khung chia đều ở 960 px + 2 khung 854×480), chi phí $0.1576.

Nhận xét chung: Phần 2D và bảng thông tin đạt gần chuẩn phát hành: bàn cờ rõ, highlight và chiếu tốt, có Stockfish, nhãn nước đi và biểu đồ. Phần 3D là điểm yếu lớn nhất: nhân vật khối thô không có mặt, ánh sáng phẳng, va chạm khó đọc, máy quay hay quay lưng, cảnh xa và che khuất. Lời bình đúng cờ nhưng khô, có chỗ phóng đại hoặc sai bản chất (Rxd7 'mở cột'). Trên điện thoại 480p, cột phải gần như không đọc được ngoài số đánh giá. Cần đầu tư lại mô hình và ánh sáng 3D, cận cảnh va chạm và giảm mật độ chữ ở cột phải trước khi phát hành.

| # | Hạng mục | Điểm | Nguồn điểm | Phép đo | Đạt | Vấn đề chính |
|---|---|---|---|---|---|---|
| 1 | 2D Board Readability | 8.4 | claude_vision | moves✅, contrast✅, layout✅ | ❌ | Ô Vua bị chiếu được tô đỏ, có mũi tên và highlight nước vừa đi rõ ràng (khung 2, 7). Tuy vậy, huy hiệu nhãn nước đi (ngôi sao, ?!) đặt đè lên góc quân ở b5 và d7 (khung 0, 1, 3), che một phần hình quân.; Quân Đen viền vàng trên ô xanh đậm có tương phản thấp hơn quân Trắng. Tượng và Tốt Đen ở cỡ nhỏ dễ lẫn nhau khi nhìn nhanh. |
| 2 | 3D Character Quality | 5.5 | claude_vision | — | ❌ | Nhân vật dạng hình khối thô, giống ma-nơ-canh ghép trụ và hộp. Khớp tay chân cứng, không có cơ bắp hay nếp vải.; Mặt chỉ là khối đen có vài chấm (khung 6, 9), không có biểu cảm. Đầu Mã là hộp gỗ thô (khung 0, 1). |
| 3 | Combat Animation | 5.0 | claude_vision | sync✅ | ❌ | Khung 0 (va chạm Nxb5): Mã cầm giáo đứng yên, nạn nhân là Tốt bị cắt ở mép trái khung, không thấy điểm chạm.; Khung 1 (cxb5): Tốt Đen giơ kiếm nhưng cách Mã khá xa, không có tiếp xúc hay phản ứng trúng đòn. |
| 4 | Cinematic Camera | 5.5 | claude_vision | camera✅ | ❌ | Khung 4: nhân vật chỉ chiếm khoảng 30–40% chiều cao khung, thấp hơn mức chuẩn 55–80%.; Khung 5 và 7 quay lưng nhân vật (Vua áo choàng, Xe), không thấy mặt hay hành động. |
| 5 | Lighting / Materials | 6.0 | claude_vision | — | ❌ | Ánh sáng phẳng, gần như không có key light hay rim light để tách nhân vật khỏi nền. Nhân vật Đen tím sẫm chìm vào nền (khung 6, 9).; Vật liệu đều bóng nhựa: vàng, gỗ và vải phản xạ giống nhau. |
| 6 | Match Info UI | 8.0 | claude_vision | spoilers✅ | ❌ | Có đủ tên ván, địa điểm, năm, hai kỳ thủ, nước đi lớn, mô tả và lịch sử nước. Tuy vậy, tiêu đề 'Ván đấu tại nhà hát opera Paris' dùng font serif nhỏ, lệch phong cách với phần còn lại.; Không ghi rõ màu quân bên cạnh tên kỳ thủ, chỉ có chấm tròn trắng/viền rất nhỏ. |
| 7 | Visual Composition | 7.8 | claude_vision | layout✅ | ❌ | Ba cột đúng tỉ lệ, nhưng cột phải dày đặc chữ, gần như không có khoảng thở giữa các khối thông tin, Stockfish và biểu đồ.; Thanh trên bàn cờ chứa quá nhiều thông tin nhỏ (tên, ĐẾN LƯỢT, quân bị bắt, +điểm) gây nhiễu. |
| 8 | Mobile Readability | 6.3 | claude_vision | layout✅ | ❌ | Ở 480p, lịch sử nước, dòng 'độ sâu', 'Trắng thắng %' và nhãn trục biểu đồ ('nước', 5, 10, +5, −5) chỉ cao khoảng 6–8px, không đọc được.; Chỉ báo quân bị bắt và 'ĐẾN LƯỢT' trên thanh bàn cờ quá nhỏ. |
| 9 | Chess Commentary | 7.4 | claude_vision | commentary✅ | ❌ | Nội dung cờ nhìn chung đúng: Qb4+ là phương án tốt hơn, Nd7 bị ghim, thí Hậu b8. Tuy nhiên ply 25 nói 'thí tiếp để mở cột' chưa chính xác: Rxd7 là thí đổi để duy trì ghim chứ không phải mở cột.; Ply 21 gọi Bxb5+ là 'Nước duy nhất giữ thế' là phóng đại khi Trắng đang +8. |
| 10 | Sound Design | null | None | audio✅ | ⏭️ | — |
| 11 | Vietnamese Voice | null | None | audio✅ | ⏭️ | — |
| 12 | Subtitle Quality | 8.2 | claude_vision | subtitles✅ | ❌ | Phụ đề một dòng, chữ trắng trên nền tối, tương phản tốt. Tuy vậy, khung 4 thay phụ đề bằng thẻ ký hiệu nước '10. Nxb5', không nhất quán với các khung khác.; Phụ đề căn giữa toàn khung nhưng bị nhãn kênh bên trái chen vào cùng dải. |
| 13 | Historical Accuracy | 10.0 | rubric | history✅ | ✅ | — |
| 14 | Engine Analysis | 7.5 | claude_vision | engine✅ | ❌ | Thanh đánh giá ngang mảnh, gần như kín màu trắng, nên chênh lệch +5.7 và +12.5 không phân biệt bằng mắt.; Độ sâu dao động 15–29 (khung 1 chỉ có độ sâu 15), làm giảm độ tin cậy. |
| 15 | Video Editing | 7.5 | claude_vision | sync✅, camera✅ | ❌ | 3D đồng bộ đúng với bàn 2D ở các mốc va chạm: Nxb5, cxb5, Bxb5+, Rxd7, Qe6.; Chuỗi bt_track liên tiếp (17.8–25.3s, 32.9–37.9s) làm nhịp đơn điệu. Các cảnh bt_duel thiếu cận cảnh khoảnh khắc va chạm. |

### Phép đo (gate)

| Phép đo | Đạt | Chi tiết |
|---|---|---|
| moves | ✅ | plies=15 |
| sync | ✅ | worst_3d_ms=0.5; worst_2d_ms=0.0; tolerance_ms=33.3 |
| subtitles | ✅ | frames_with_caption=1437; max_lines=2; captions=16; max_chars_per_s=16.2; limits=2 lines, 42-54 px, <= 21 chars/s |
| commentary | ✅ | lines=16; words=123 |
| layout | ✅ | subtitle_bar_pct=12.0; board_px=784; square_px=98.0; white_at_bottom=True |
| contrast | ✅ | theme=emerald; min_required=3.0 |
| spoilers | ✅ | pv_label=BIẾN PHÂN TÍCH (chưa xảy ra); eval_graph=only plies already played (axis grows with the game) |
| camera | ✅ | shots=22; longest_s=3.85; longest_idle_s=3.31; mean_s=2.72 |
| engine | ✅ | engine=Stockfish 19; min_nodes=1470; panel_matches_analysis=True |
| history | ✅ | level=two_sources_identical; facts_verified=7/7; record=historical_archive/verification/HIST_OPERA.json |
| audio | ✅ | tts_words_per_s=None; voice=VieNeu-TTS v3 Turbo (Apache-2.0), preset 'Thiện Minh' |
| tech.container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1920; height=1080; fps=30.0 |
| tech.black_freeze | ✅ |  |
