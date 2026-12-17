# V3_QA_REPORT — kiểm định Cinematic Chess Broadcast

Sinh tự động bởi `python studio.py report` lúc 2026-12-17 15:01 UTC từ `evidence/qa/*_v3.json` (do `python -m quality_control.qa_v3` ghi). Không sửa tay. Một hạng mục chỉ đạt khi điểm ≥ ngưỡng **và** mọi phép đo đi kèm đều đạt; hạng mục chưa đo được ghi `null`, không tính là đạt.

| Sản phẩm | Kết luận | Ngưỡng | Hạng mục trượt | Chưa đo | Giám khảo hình ảnh |
|---|---|---|---|---|---|
| V3S01 | **FAIL** | 8.5 | 10 | 2 | claude-opus-5-5 |

## V3S01 — `out/V3S01.mp4`

Giám khảo: `claude-opus-5-5`, 10 khung chọn theo quy tắc cố định (0,15 s sau tối đa 4 cú va chạm + 4 khung chia đều ở 960 px + 2 khung 854×480), chi phí $0.1523.

Nhận xét chung: Phần đồ họa 2D (bàn cờ, bảng thông tin, phân tích engine) đạt gần mức phát hành. Tuy vậy, chữ nhỏ ở 480p và thanh đánh giá kém biểu cảm. Điểm yếu lớn nằm ở cảnh 3D: nhân vật thô, khó nhận vai trò quân, chiến đấu không đọc được, máy quay thường bị tiền cảnh che hoặc quá rộng, ánh sáng phẳng. Lời bình đúng cờ nhưng khô, bỏ sót các nước then chốt của Ván cờ Opera. Dựng có cảnh quá ngắn và lệch đồng bộ giữa 3D và 2D. Tổng thể chưa đạt chuẩn 8.5 để phát hành.

| # | Hạng mục | Điểm | Nguồn điểm | Phép đo | Đạt | Vấn đề chính |
|---|---|---|---|---|---|---|
| 1 | 2D Board Readability | 8.5 | claude_vision | moves✅, contrast✅, layout✅ | ✅ | Ký hiệu nhãn nước đi (★, !, ?!) đặt sát góc ô, ví dụ góc trên phải ô b5 ở khung 0 và ô d7 ở khung 3, chạm vào hình quân.; Khung 4 (t=7.46s) tiêu đề đã ghi 10. Nxb5 nhưng bàn vẫn để Mã ở c3, chỉ có mũi tên mờ. Người xem dễ hiểu nhầm là bàn chưa cập nhật. |
| 2 | 3D Character Quality | 5.5 | claude_vision | — | ❌ | Nhân vật dựng từ khối trụ và hộp thô. Mặt trống hoặc chỉ là mặt nạ phẳng, không có nét mặt.; Khó nhận ra vai trò quân. Tượng ở khung 2 và khung 6 chỉ là hình nón trắng cao. Mã ở khung 0 là khối ngựa trừu tượng lẫn với khiên đỏ. |
| 3 | Combat Animation | 4.5 | claude_vision | sync✅ | ❌ | Khung 0 (va chạm Nxb5): giáo, khiên đỏ và Mã chồng lên nhau, không đọc được đòn đánh hay nạn nhân.; Khung 1 (cxb5): đĩa khiên đỏ và chân ngựa chiếm tiền cảnh, nhòe. Không thấy rõ quân Tốt tấn công. |
| 4 | Cinematic Camera | 5.5 | claude_vision | camera✅ | ❌ | Khung 0, 2, 3: vật thể tròn đen ở góc dưới che tiền cảnh.; Khung 1: khiên đỏ và đĩa vàng chiếm khoảng 40% khung, che chủ thể. |
| 5 | Lighting / Materials | 6 | claude_vision | — | ❌ | Ánh sáng phẳng, bóng đổ yếu. Nhân vật thiếu tách nền.; Vật liệu kim loại vàng chỉ là màu vàng bóng, thiếu phản xạ môi trường. |
| 6 | Match Info UI | 8.5 | claude_vision | spoilers✅ | ✅ | Danh sách nước đi chỉ hiện 3 nước gần nhất, chữ nhỏ.; Màu chấm đánh dấu tên hai kỳ thủ nhỏ, khó phân biệt bên Trắng và bên Đen. |
| 7 | Visual Composition | 7.5 | claude_vision | layout✅ | ❌ | Cột 3D trái hẹp, nội dung rối, nặng thị giác hơn mức cần so với bàn cờ.; Dải dưới cùng: logo 'CỜ VUA ĐẤU TRƯỜNG' nhỏ, phần lớn dải trống khi không có phụ đề (khung 4, khung 6). |
| 8 | Mobile Readability | 6.5 | claude_vision | layout✅ | ❌ | Ở 480p, danh sách nước đi, 'độ sâu 24' và 'Trắng thắng 96%' chỉ còn khoảng 7–8px, khó đọc.; Nhãn đồ thị (▲Trắng ▼Đen) và số vật chất trên thanh tên gần như không đọc được. |
| 9 | Chess Commentary | 6.5 | claude_vision | commentary✅ | ❌ | Câu ngắn, công thức 'X ăn Y', lặp lại nhiều, gần với đọc ký hiệu.; Bỏ qua các nước quan trọng: 12...Rd8, 14.Rd1 (dồn ghim), 14...Qe6, 15...Nxd7. Mạch ghim cột d bị đứt. |
| 10 | Sound Design | null | None | audio✅ | ⏭️ | — |
| 11 | Vietnamese Voice | null | None | audio✅ | ⏭️ | — |
| 12 | Subtitle Quality | 8 | claude_vision | subtitles✅ | ❌ | Khung 7: phụ đề đang mờ dần (xám), tương phản thấp ngay ở khoảnh khắc chiếu hết.; Câu bình ply 21 bị tách, khung 2 chỉ hiện nửa đầu. Nhịp đọc không trọn câu. |
| 13 | Historical Accuracy | 10.0 | rubric | history✅ | ✅ | — |
| 14 | Engine Analysis | 7.5 | claude_vision | engine✅ | ❌ | Thanh đánh giá ngang mảnh, dịch chuyển rất ít giữa +5.8 và +12.5, gần như không truyền tải thay đổi.; Khung 4 (TRƯỚC NƯỚC 10) thiếu độ sâu và tỷ lệ thắng. |
| 15 | Video Editing | 6.5 | claude_vision | sync✅, camera✅ | ❌ | Có cảnh rất ngắn: 19.8–21.1s (1.3s), 35.8–37.2s (1.4s), 10.7–12.2s (1.5s). Nhịp giật, không khớp nhịp lời bình.; Khung 4 (t=7.46s): 3D đã chạy hiệu ứng tan quân trong khi bàn 2D chưa đi Mã. Hai bên lệch đồng bộ. |

### Phép đo (gate)

| Phép đo | Đạt | Chi tiết |
|---|---|---|
| moves | ✅ | plies=15 |
| sync | ✅ | worst_3d_ms=0.5; worst_2d_ms=0.0; tolerance_ms=33.3 |
| subtitles | ✅ | frames_with_caption=936; max_lines=1; captions=16; max_chars_per_s=20.9; limits=2 lines, 42-54 px, <= 21 chars/s |
| commentary | ✅ | lines=12; words=108 |
| layout | ✅ | subtitle_bar_pct=12.0; board_px=784; square_px=98.0; white_at_bottom=True |
| contrast | ✅ | theme=emerald; min_required=3.0 |
| spoilers | ✅ | pv_label=BIẾN PHÂN TÍCH (chưa xảy ra); eval_graph=only plies already played (axis grows with the game) |
| camera | ✅ | shots=24; longest_s=3.85; longest_idle_s=2.38; mean_s=2.49 |
| engine | ✅ | engine=Stockfish 19; min_nodes=1470; panel_matches_analysis=True |
| history | ✅ | level=two_sources_identical; facts_verified=5/5; record=historical_archive/verification/HIST_OPERA.json |
| audio | ✅ | tts_words_per_s=None; voice=VieNeu-TTS v3 Turbo (Apache-2.0), preset 'Thiện Minh' |
| tech.container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1920; height=1080; fps=30.0 |
| tech.black_freeze | ✅ |  |
