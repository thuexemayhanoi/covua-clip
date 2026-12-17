# V3_QA_REPORT — kiểm định Cinematic Chess Broadcast

Sinh tự động bởi `python studio.py report` lúc 2026-12-17 14:27 UTC từ `evidence/qa/*_v3.json` (do `python -m quality_control.qa_v3` ghi). Không sửa tay. Một hạng mục chỉ đạt khi điểm ≥ ngưỡng **và** mọi phép đo đi kèm đều đạt; hạng mục chưa đo được ghi `null`, không tính là đạt.

| Sản phẩm | Kết luận | Ngưỡng | Hạng mục trượt | Chưa đo | Giám khảo hình ảnh |
|---|---|---|---|---|---|
| V3S01 | **FAIL** | 8.5 | 12 | 2 | claude-opus-5-5 |

## V3S01 — `out/V3S01.mp4`

Giám khảo: `claude-opus-5-5`, 10 khung chọn theo quy tắc cố định (0,15 s sau tối đa 4 cú va chạm + 4 khung chia đều ở 960 px + 2 khung 854×480), chi phí $0.1719.

Nhận xét chung: Bàn 2D và bảng thông tin đạt mức gần phát hành: vị trí cờ đúng ván Opera, có ô Vua bị chiếu và nhãn nước. Vẫn còn lỗi màu highlight không thống nhất và danh sách nước thiếu. Phần 3D là điểm yếu nặng: nhân vật thô, chiến đấu gần như không có va chạm, máy quay cắt mất nhân vật, đế tiền cảnh che khuất, ánh sáng phẳng. Lời bình quá thưa, sai thuật ngữ 'xiên', và đọc số liệu khô. Panel engine không nhất quán giữa các khung. Ở 480p, chữ phụ bên phải khó đọc. Tổng thể chưa đủ chuẩn phát hành, cần làm lại phần 3D và lời bình.

| # | Hạng mục | Điểm | Nguồn điểm | Phép đo | Đạt | Vấn đề chính |
|---|---|---|---|---|---|---|
| 1 | 2D Board Readability | 8 | claude_vision | moves✅, contrast✅, layout✅ | ❌ | Highlight màu ô đi không thống nhất: khung 0, 5, 6, 7 dùng ô xuất phát xanh ô-liu (c3, e1, e7, d1), còn khung 1, 2, 3 dùng vàng nhạt (c6, c4, d1). Người xem khó biết đâu là ô đi, đâu là ô đến.; Huy hiệu nhãn nước đi (!, ?!, ★) đè lên góc trên phải quân vừa đi và che một phần hình quân (b5 ở khung 0–2, c1 ở khung 5). |
| 2 | 3D Character Quality | 4.5 | claude_vision | — | ❌ | Nhân vật là hình nhân lắp ghép từ khối trụ/hộp thô, tay chân là que tròn (quân Đen khung 0, 7), không có khớp hay chi tiết giải phẫu.; Mặt là mặt nạ trơn hoặc khối màu (khung 4, 5, 6), không có nét mặt nên không truyền tải được cảm xúc. |
| 3 | Combat Animation | 3.5 | claude_vision | sync✅ | ❌ | Khung 0 (va chạm Nxb5): kẻ tấn công quay lưng, vung que vào khoảng trống; Tốt đen nạn nhân không thấy rõ trong khung.; Khung 1 (cxb5): Mã trắng nghiêng đổ bị cắt ở mép phải; Tốt đen đứng thẳng cầm que, không có tư thế đánh hay điểm tiếp xúc. |
| 4 | Cinematic Camera | 4.5 | claude_vision | camera✅ | ❌ | Nạn nhân hoặc kẻ tấn công thường bị cắt ở mép khung: khung 1 (Mã trắng, mép phải), khung 3 (Mã tím, mép trái), khung 4 (đỉnh đầu bị cắt).; Đế tròn tiền cảnh che khung hình: đĩa vàng lớn khung 1, đĩa đen khung 2 và 3, đế tím khung 0. |
| 5 | Lighting / Materials | 5 | claude_vision | — | ❌ | Ánh sáng phẳng, gần như không có bóng đổ định hướng, nhân vật thiếu khối.; Áo trắng bị cháy sáng, mất chi tiết (khung 2, 4). |
| 6 | Match Info UI | 8 | claude_vision | spoilers✅ | ❌ | Danh sách nước khung 6 kết thúc ở '14. Rd1', thiếu chính nước tiêu đề 14...Qe6.; Khung 5 tiêu đề là 12. O-O-O nhưng danh sách chỉ đến 11...Nbd7, không nhất quán với các khung khác vốn có nước hiện tại. |
| 7 | Visual Composition | 6.5 | claude_vision | layout✅ | ❌ | Dải phụ đề 12% trống trơn ở phần lớn khung (1, 2, 5, 6), chỉ có logo nhỏ ở góc trái: lãng phí diện tích.; Panel phải trống lớn giữa phần phân tích và biểu đồ (khung 5, 6), nhìn nặng trên, rỗng dưới. |
| 8 | Mobile Readability | 6 | claude_vision | layout✅ | ❌ | Ở 480p, danh sách nước, 'Trích đoạn', 'độ sâu', 'Cơ hội thắng' chỉ khoảng 7–9px, gần như không đọc được trên điện thoại.; Biểu tượng quân bị bắt và nhãn 'ĐẾN LƯỢT' ở thanh tên kỳ thủ quá nhỏ. |
| 9 | Chess Commentary | 5.5 | claude_vision | commentary✅ | ❌ | Sai thuật ngữ: 16.Qb8+ là thí Hậu để lôi kéo/chệch hướng Mã khỏi d7, không phải 'đòn xiên'.; Quá thưa: khoảng 58 giây chỉ có 7 câu, bỏ qua 11.Bxb5+, 12.O-O-O, 14.Rd1, 15.Bxd7+ là các nước then chốt của ván Opera. |
| 10 | Sound Design | null | None | audio✅ | ⏭️ | — |
| 11 | Vietnamese Voice | null | None | audio✅ | ⏭️ | — |
| 12 | Subtitle Quality | 7 | claude_vision | subtitles✅ | ❌ | Phụ đề vắng ở nhiều khung có hành động quan trọng (1, 2, 5, 6), do lời bình thưa.; Không có viền hoặc bóng chữ; chữ dựa hoàn toàn vào nền tối. |
| 13 | Historical Accuracy | 10.0 | rubric | history✅ | ✅ | — |
| 14 | Engine Analysis | 6.5 | claude_vision | engine✅ | ❌ | Khung 5 và 6 chỉ hiện '+8.8', mất độ sâu, % thắng, nước đề xuất và nhãn nước: trình bày không nhất quán.; Thanh đánh giá nằm ngang, có vạch giữa nhưng không có thang hay ký hiệu bên Trắng/Đen; ít trực quan hơn thanh dọc chuẩn. |
| 15 | Video Editing | 5.5 | claude_vision | sync✅, camera✅ | ❌ | Lạm dụng bt_idle (6 đoạn), có hai đoạn idle liền nhau (23.2–24.8 và 24.8–25.8s) tạo một cú cắt thừa.; Nhiều đoạn bt_duel nối tiếp nhau (12.6–16.4s, 37.2–40.9s) gây lặp nhịp. |

### Phép đo (gate)

| Phép đo | Đạt | Chi tiết |
|---|---|---|
| moves | ✅ | plies=15 |
| sync | ✅ | worst_3d_ms=0.5; worst_2d_ms=0.0; tolerance_ms=33.3 |
| subtitles | ✅ | frames_with_caption=768; max_lines=1; captions=12; max_chars_per_s=18.5; limits=2 lines, 42-54 px, <= 21 chars/s |
| commentary | ✅ | lines=7; words=91 |
| layout | ✅ | subtitle_bar_pct=12.0; board_px=784; square_px=98.0; white_at_bottom=True |
| contrast | ✅ | theme=emerald; min_required=3.0 |
| spoilers | ✅ | pv_label=BIẾN PHÂN TÍCH (chưa xảy ra); eval_graph=only plies already played (axis grows with the game) |
| camera | ✅ | shots=27; longest_s=4.45; longest_idle_s=2.11; mean_s=2.16 |
| engine | ✅ | engine=Stockfish 19; min_nodes=1470; panel_matches_analysis=True |
| history | ✅ | level=two_sources_identical; facts_verified=4/4; record=historical_archive/verification/HIST_OPERA.json |
| audio | ✅ | tts_words_per_s=None; voice=VieNeu-TTS v3 Turbo (Apache-2.0), preset 'Thiện Minh' |
| tech.container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1920; height=1080; fps=30.0 |
| tech.black_freeze | ✅ |  |
