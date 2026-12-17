# V3_QA_REPORT — kiểm định Cinematic Chess Broadcast

Sinh tự động bởi `python studio.py report` lúc 2026-12-17 16:20 UTC từ `evidence/qa/*_v3.json` (do `python -m quality_control.qa_v3` ghi). Không sửa tay. Một hạng mục chỉ đạt khi điểm ≥ ngưỡng **và** mọi phép đo đi kèm đều đạt; hạng mục chưa đo được ghi `null`, không tính là đạt.

| Sản phẩm | Kết luận | Ngưỡng | Hạng mục trượt | Chưa đo | Giám khảo hình ảnh |
|---|---|---|---|---|---|
| V3S01 | **FAIL** | 8.5 | 10 | 2 | claude-opus-5-5 |

## V3S01 — `out/V3S01.mp4`

Giám khảo: `claude-opus-5-5`, 10 khung chọn theo quy tắc cố định (0,15 s sau tối đa 4 cú va chạm + 4 khung chia đều ở 960 px + 2 khung 854×480), chi phí $0.1799.

Nhận xét chung: Bàn 2D, phụ đề và thông tin trận làm tốt. Nước đi và highlight chính xác theo ván Opera 1858, có mũi tên chiếu và ô Vua đỏ. Điểm yếu lớn nằm ở cảnh 3D: nhân vật ma-nơ-canh đơn giản, quân Đen tối, máy quay cảnh duel cắt hoặc che chủ thể, va chạm thiếu rõ ràng. Cột phải dày chữ nhỏ, khó đọc trên di động. Trình bày engine thiếu nhất quán về nhãn và biểu đồ. Lời bình đúng cờ nhưng cụt và thiếu giải thích.

| # | Hạng mục | Điểm | Nguồn điểm | Phép đo | Đạt | Vấn đề chính |
|---|---|---|---|---|---|---|
| 1 | 2D Board Readability | 8.6 | claude_vision | moves✅, contrast✅, layout✅ | ✅ | Quân Đen và Trắng đều có viền vàng giống nhau. Quân Đen trên ô xanh đậm (Rd8, Qe6 ở khung 7) có độ tách nền thấp hơn quân Trắng.; Ô đi và ô đến cùng tông vàng, chỉ khác nét đứt. Ở 480p khó phân biệt ô xuất phát với ô đích. |
| 2 | 3D Character Quality | 6.5 | claude_vision | — | ❌ | Nhân vật dạng ma-nơ-canh khối trụ, khớp gỗ lộ rõ. Giáp chỉ là vài khối cầu vai và váy phẳng, thiếu chi tiết vải, đinh tán, hoa văn.; Khuôn mặt đơn giản, mặt Vua Đen (khung 7) gần như tối đen, không đọc được biểu cảm. |
| 3 | Combat Animation | 6.3 | claude_vision | sync✅ | ❌ | Khung 0 (Nxb5): kẻ tấn công là Mã Trắng chỉ lộ một mảng ở mép trái. Nạn nhân ngã nghiêng nhưng bị nhòe và cắt khung, không thấy điểm va chạm.; Khung 2 (Bxb5+): nạn nhân chỉ là vệt tím nhòe ở tiền cảnh, không rõ đòn của Tượng. |
| 4 | Cinematic Camera | 6.5 | claude_vision | camera✅ | ❌ | Khung 3: một nhân vật tiền cảnh chiếm góc phải dưới, che cảnh ăn quân chính.; Khung 0 và khung 2: nạn nhân bị cắt ở mép khung. Nhân vật chính không nằm trong vùng 55-80% chiều cao. |
| 5 | Lighting / Materials | 7.0 | claude_vision | — | ❌ | Ánh sáng ấm tông nhà hát hợp chủ đề, nhưng quân Đen thiếu đèn viền (rim light), mặt và giáp gần như đen kịt (khung 7, khung 3).; Sàn bàn cờ phản chiếu mờ, vật liệu gỗ và kim loại khó phân biệt. |
| 6 | Match Info UI | 8.2 | claude_vision | spoilers✅ | ❌ | Địa điểm ghi 'Salle Ventadour'. Nguồn phổ biến ghi Opera Paris (Salle Le Peletier), cần kiểm chứng.; Danh sách nước đi chỉ hiển thị 4 nước gần nhất, chữ monospace nhỏ. |
| 7 | Visual Composition | 8.0 | claude_vision | layout✅ | ❌ | Cột phải dày đặc chữ nhiều cỡ (tiêu đề, nước đi, list, engine, biểu đồ), phân cấp thị giác bị loãng ở nửa dưới.; Cột 3D dạng dọc hẹp, cảnh nhiều nhân vật trông chật. |
| 8 | Mobile Readability | 7.3 | claude_vision | layout✅ | ❌ | Ở 854x480, danh sách nước, 'độ sâu', 'Trắng thắng %' và 'Engine thích hơn' chỉ khoảng 8-10px, khó đọc.; Biểu đồ diễn biến đánh giá gần như không đọc được nhãn trục. |
| 9 | Chess Commentary | 7.8 | claude_vision | commentary✅ | ❌ | Một số câu cụt, không giải thích lý do. Ví dụ 'Hậu lên e6, chưa tối ưu' không nói vì sao, cũng không nêu Qb4.; 'Đen ăn Mã, nhưng Hậu b4 chiếu mới hay hơn' hơi vụng. Nên nói 'lẽ ra Hậu b4 chiếu tốt hơn'. |
| 10 | Sound Design | null | None | audio✅ | ⏭️ | — |
| 11 | Vietnamese Voice | null | None | audio✅ | ⏭️ | — |
| 12 | Subtitle Quality | 8.7 | claude_vision | subtitles✅ | ✅ | Dòng dài nhất (khung 7) chiếm gần hết chiều ngang, sát giới hạn.; Khung 4 dùng định dạng ký hiệu kèm mô tả, không đồng nhất với phụ đề lời bình. |
| 13 | Historical Accuracy | 10.0 | rubric | history✅ | ✅ | — |
| 14 | Engine Analysis | 7.8 | claude_vision | engine✅ | ❌ | 'STOCKFISH 19' đặt gần 'độ sâu 19' gây nhầm phiên bản với độ sâu. Độ sâu nhảy thất thường (15-29) mà không giải thích.; Thanh đánh giá có vạch giữa dễ hiểu nhầm là vị trí đánh giá. Phần Đen gần như biến mất, khó đọc tỉ lệ. |
| 15 | Video Editing | 7.6 | claude_vision | sync✅, camera✅ | ❌ | Chuỗi cảnh bt_duel/bt_track xen kẽ đều 2-3.5s, nhịp đơn điệu, ít nhấn cho các nước then chốt (Rxd7, Qb8+).; Cảnh va chạm (khung 0, 2, 3) không đặt chủ thể vào giữa nên đồng bộ 3D với 2D khó cảm nhận. |

### Phép đo (gate)

| Phép đo | Đạt | Chi tiết |
|---|---|---|
| moves | ✅ | plies=15 |
| sync | ✅ | worst_3d_ms=0.5; worst_2d_ms=0.0; tolerance_ms=33.3 |
| subtitles | ✅ | frames_with_caption=1433; max_lines=1; captions=17; max_chars_per_s=16.2; limits=2 lines, 42-54 px, <= 21 chars/s |
| commentary | ✅ | lines=16; words=123 |
| layout | ✅ | subtitle_bar_pct=12.0; board_px=784; square_px=98.0; white_at_bottom=True |
| contrast | ✅ | theme=emerald; min_required=3.0 |
| spoilers | ✅ | pv_label=BIẾN PHÂN TÍCH (chưa xảy ra); eval_graph=only plies already played (axis grows with the game) |
| camera | ✅ | shots=23; longest_s=3.54; longest_idle_s=2.28; mean_s=2.6 |
| engine | ✅ | engine=Stockfish 19; min_nodes=1470; panel_matches_analysis=True |
| history | ✅ | level=two_sources_identical; facts_verified=7/7; record=historical_archive/verification/HIST_OPERA.json |
| audio | ✅ | tts_words_per_s=None; voice=VieNeu-TTS v3 Turbo (Apache-2.0), preset 'Thiện Minh' |
| tech.container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1920; height=1080; fps=30.0 |
| tech.black_freeze | ✅ |  |
