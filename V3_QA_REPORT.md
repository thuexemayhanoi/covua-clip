# V3_QA_REPORT — kiểm định Cinematic Chess Broadcast

Sinh tự động bởi `python studio.py report` lúc 2026-12-17 21:27 UTC từ `evidence/qa/*_v3.json` (do `python -m quality_control.qa_v3` ghi). Không sửa tay. Một hạng mục chỉ đạt khi điểm ≥ mức tối thiểu của chuẩn nghiệm thu **và** mọi phép đo đi kèm đều đạt; hạng mục chưa đo được ghi `null`, không tính là đạt.

Chuẩn nghiệm thu đang dùng là **V3 BASIC PRODUCTION** (chủ repo duyệt 2026-12-17, `config/default.json` → `qa_v3`): điểm trung bình 15 hạng mục ≥ 7,5; nhân vật 3D, chiến đấu, máy quay ≥ 6; ánh sáng ≥ 6,5; bàn 2D và phụ đề ≥ 8; các hạng mục còn lại ≥ 7. Mọi phép đo (luật cờ, biên bản, đồng bộ 3D/2D 1 khung, đồng bộ tiếng/hình EBU R37, âm lượng, bố cục, tương phản, kỹ thuật) phải đạt, không nới. Cột "Chuẩn 8,5" ghi kết luận theo mục tiêu phát sóng cũ, giữ để theo dõi cho V4.

| Sản phẩm | Ván | Kết luận | Chuẩn | Điểm TB | Hạng mục trượt | Chưa đo | Chuẩn 8,5 | Giám khảo hình ảnh |
|---|---|---|---|---|---|---|---|---|
| V31EP001_r2 | HIST_OPERA | **FAIL** | basic | None | sound | board_2d, characters_3d, combat, camera, lighting, match_info, composition, mobile, commentary, subtitles, engine, editing, mean | FAIL | — |
| V31EP001 | HIST_OPERA | **FAIL** | basic | 7.37 | characters_3d, combat, camera, lighting, mobile, sound, subtitles, editing, mean | — | FAIL | claude-opus-5-5 |
| V31EP002_s30 | WCH1886_G20 | **FAIL** | basic | 7.85 | combat, lighting | subtitles | FAIL | claude-opus-5-5 |
| V3S01 | HIST_OPERA | **PASS** | basic | 7.99 | — | — | FAIL | claude-opus-5-5 |

## V31EP001_r2 — `out/drafts/V31EP001_r2.mp4`

Giám khảo: `—`, 0 khung chọn theo quy tắc cố định (0,15 s sau tối đa 4 cú va chạm + 4 khung chia đều ở 960 px + 2 khung 854×480; tập có nhịp nghĩ thêm 2 khung giữa lúc im lặng), chi phí $0.0000.

Nhận xét chung: —

| # | Hạng mục | Điểm | Tối thiểu | Nguồn điểm | Phép đo | Đạt | Vấn đề chính |
|---|---|---|---|---|---|---|---|
| 1 | 2D Board Readability | null | 8.0 | None | moves✅, contrast✅, layout✅ | ⏭️ | — |
| 2 | 3D Character Quality | null | 6.0 | None | — | ⏭️ | — |
| 3 | Combat Animation | null | 6.0 | None | sync✅ | ⏭️ | — |
| 4 | Cinematic Camera | null | 6.0 | None | camera✅ | ⏭️ | — |
| 5 | Lighting / Materials | null | 6.5 | None | — | ⏭️ | — |
| 6 | Match Info UI | null | 7.0 | None | spoilers✅ | ⏭️ | — |
| 7 | Visual Composition | null | 7.0 | None | layout✅ | ⏭️ | — |
| 8 | Mobile Readability | null | 7.0 | None | layout✅ | ⏭️ | — |
| 9 | Chess Commentary | null | 7.0 | None | commentary✅, pacing✅ | ⏭️ | — |
| 10 | Sound Design | 10.0 | 7.0 | rubric_measured_audio | loudness✅, av_sync❌, no_clipping✅ | ❌ | — |
| 11 | Vietnamese Voice | 9.5 | 7.0 | rubric_measured_audio | voice_lines✅ | ✅ | 1 line(s) under 0.5 accuracy: -0.5 |
| 12 | Subtitle Quality | null | 8.0 | None | subtitles✅ | ⏭️ | — |
| 13 | Historical Accuracy | 10.0 | 7.0 | rubric | record✅, history✅ | ✅ | — |
| 14 | Engine Analysis | null | 7.0 | None | engine✅ | ⏭️ | — |
| 15 | Video Editing | null | 7.0 | None | sync✅, camera✅, pacing✅ | ⏭️ | — |

### Phép đo (gate)

| Phép đo | Đạt | Chi tiết |
|---|---|---|
| moves | ✅ | plies=33 |
| record | ✅ | full_game=True; contiguous=True |
| sync | ✅ | worst_3d_ms=0.5; worst_2d_ms=0.0; tolerance_ms=33.3 |
| subtitles | ✅ | frames_with_caption=13635; max_lines=2; captions=180; max_chars_per_s=20.9; limits=2 lines, 42-54 px, <= 21 chars/s |
| commentary | ✅ | lines=99; words=1597 |
| layout | ✅ | subtitle_bar_pct=12.0; board_px=840; square_px=105.0; white_at_bottom=True |
| contrast | ✅ | theme=v31_sage; min_required=3.0 |
| spoilers | ✅ | pv_label=BIẾN PHÂN TÍCH (chưa xảy ra); eval_graph=only plies already played (axis grows with the game) |
| camera | ✅ | shots=190; longest_s=4.0; longest_idle_s=4.0; mean_s=3.08 |
| engine | ✅ | engine=Stockfish 19; min_nodes=1470; panel_matches_analysis=True |
| history | ✅ | level=two_sources_identical; facts_verified=7/7; record=historical_archive/verification/HIST_OPERA.json |
| pacing | ✅ | profile=broadcast; duration_s=584.737; plies=33; think_moments=3; seconds_per_ply=16.02; voice_wps_mean=3.81 |
| loudness | ✅ | integrated_lufs=-14.2; lra_lu=2.8; true_peak_dbtp=-4.1; lra=2.8 |
| av_sync | ❌ | lead_ms_max=40; lag_ms_max=60; rule=EBU R37 |
| no_clipping | ✅ | clipped_samples=0 |
| voice_lines | ✅ | no_overlap=True; every_line_heard=True |
| tech.container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1920; height=1080; fps=30.0 |
| tech.black_freeze | ✅ |  |

### Âm thanh và giọng đọc (đo trên âm thanh thật của video)

- Âm lượng: -14.2 LUFS, đỉnh -4.1 dBTP, dải 2.8 LU; mẫu chạm trần: 0.
- Nhạc nghe được 100.0 % thời lượng; nền giảm 10.9 dB khi có lời; giọng cao hơn nền (trung vị) 13.7 dB. Khoảng lặng > 3 s: không.
- Điểm âm thanh 10.0 (trừ: không).
- Giọng đọc: nhận dạng lại bằng `faster-whisper large-v3-turbo` trên bản trộn cuối, độ khớp trung vị 0.938, trung bình 0.915; câu dưới 0,5: ['L092']; tốc độ ngoài 2,5–6 âm tiết/s: không; chồng câu: không.
- Điểm giọng đọc 9.5 (trừ: 1 line(s) under 0.5 accuracy: -0.5).

| Nước | Va chạm (s) | Tiếng va chạm | Lệch (ms) | Trong chuẩn EBU R37 |
|---|---|---|---|---|
| 7 | 98.558 | có (26.4 dB) | -3.0 | ✅ |
| 8 | 111.186 | có (26.8 dB) | -1.0 | ✅ |
| 9 | 143.951 | có (21.2 dB) | -6.0 | ✅ |
| 10 | 154.26 | có (26.8 dB) | -5.0 | ✅ |
| 19 | 287.029 | có (22.9 dB) | -129.0 | ❌ |
| 20 | 318.628 | có (26.7 dB) | -3.0 | ✅ |
| 21 | 332.077 | có (26.1 dB) | -2.0 | ✅ |
| 25 | 405.247 | có (32.9 dB) | -97.0 | ❌ |
| 26 | 435.658 | có (28.1 dB) | -3.0 | ✅ |
| 29 | 469.609 | có (25.9 dB) | 1.0 | ✅ |
| 30 | 479.668 | có (22.4 dB) | -3.0 | ✅ |
| 32 | 527.517 | có (21.4 dB) | -2.0 | ✅ |

Năm câu nhận dạng kém nhất (kịch bản → máy nghe được):

| Câu | Độ khớp | Kịch bản | Nghe được |
|---|---|---|---|
| L092 | 0.444 | Xe từ d1 lên d8, chiếu hết! | Xe từ đêm một linh đề tảng, chú hết |
| L059 | 0.688 | Cơ hội thắng của Trắng đã lên 96 phần trăm. Cả khán phòng như nín thở. | Từ hội thắng của Trắng đã lên 96%, cả khán phòng như miếng thợ. |
| L003 | 0.714 | Cầm quân Trắng là Paul Morphy. Bên Đen là Công tước Karl xứ Brunswick và Bá tước Isouard cùng bàn bạc. | Cẩm quân trắng là Paul Murphy, bên đen là công tước cao xứ Brunswick và ba tước ASO-US cùng bàn bạc. |
| L001 | 0.75 | Paris, năm 1858. Đèn chùm rực sáng, rèm đỏ buông nặng trên sân khấu Salle Ventadour. | Paris, năm 1858, đèn trùm rực sáng, dèm đỏ buông nặng trên sân khấu Savinade. |
| L020 | 0.75 | Tượng ở f3 giờ ghim Tốt g2, phía sau là Xe h1. Nhưng đòn ghim ấy chẳng kéo dài được lâu. | Tượng ở F3G ghim tốt G2, phía sau là CH1, nhưng đòn ghim ấy chẳng kéo dài được lâu. |

## V31EP001 — `out/V31EP001.mp4`

Giám khảo: `claude-opus-5-5`, 12 khung chọn theo quy tắc cố định (0,15 s sau tối đa 4 cú va chạm + 4 khung chia đều ở 960 px + 2 khung 854×480; tập có nhịp nghĩ thêm 2 khung giữa lúc im lặng), chi phí $0.2132.

Nhận xét chung: Gói đồ họa 2D và bảng thông tin/engine gần đạt chuẩn phát hành. Highlight nước đi rõ, ô Vua bị chiếu tô đỏ, M1/M2 đúng, các khung câu hỏi không lộ nước đi. Phần 3D là điểm yếu lớn: nhân vật kiểu búp bê gỗ, vật liệu nhựa, va chạm không có phản ứng nạn nhân thật, máy quay thường cắt nhân vật trong cột dọc hẹp. Dựng cảnh lặp bt_idle đơn điệu. Lời bình đúng cờ ở phần lớn chỗ nhưng nặng số liệu, lặp khuôn và đọc biến dài. Có lỗi nhỏ về thuật ngữ 'ghim' và số phần trăm lệch. Chữ phụ trên bản 480p quá nhỏ.

| # | Hạng mục | Điểm | Tối thiểu | Nguồn điểm | Phép đo | Đạt | Vấn đề chính |
|---|---|---|---|---|---|---|---|
| 1 | 2D Board Readability | 8.2 | 8.0 | claude_vision | moves✅, contrast✅, layout✅ | ✅ | Tọa độ a–h và 1–8 nằm sát góc ô, cỡ rất nhỏ và tương phản thấp, gần như không đọc được kể cả ở 960px.; Ô xuất phát dùng viền đứt nét màu vàng nhạt trên nền ô sáng (ví dụ b1 ở Khung 5, d1 ở Khung 2), khó thấy hơn hẳn ô đích. |
| 2 | 3D Character Quality | 5.8 | 6.0 | claude_vision | — | ❌ | Nhân vật có hình khối kiểu búp bê gỗ hoặc ma-nơ-canh. Khớp tay chân lộ rõ, mặt gần như không có chi tiết.; Giáp và khiên làm đơn giản, kim loại phản xạ giống nhựa bóng, không có độ mòn hay vân bề mặt. |
| 3 | Combat Animation | 5 | 6.0 | claude_vision | sync✅ | ❌ | Khung 0 (dxe5): nạn nhân nghiêng người ra sau có chút phản ứng, nhưng tư thế đòn của Tốt Trắng không rõ, kiếm không chạm mục tiêu.; Khung 2 (Qxf3): kẻ tấn công bị cắt ở mép phải khung. Tượng Đen bị ăn vẫn đứng thẳng, không có phản ứng trúng đòn. Ngọn giáo chỉ chĩa ngang qua. |
| 4 | Cinematic Camera | 5.3 | 6.0 | claude_vision | camera✅ | ❌ | Khung 0 và 2: nhân vật chính bị cắt ở mép khung, kẻ tấn công chỉ lộ nửa thân.; Khung 3: góc rộng lộn xộn, nhân vật tiền cảnh bên phải che cảnh đấu. |
| 5 | Lighting / Materials | 6.2 | 6.5 | claude_vision | — | ❌ | Không khí nhà hát với rèm đỏ và đèn vàng có thiện ý, nhưng đèn chùm chỉ là các chấm sáng phẳng, không có quầng hay tia sáng.; Bóng đổ của nhân vật lên sàn rất mờ, nhân vật trông như lơ lửng trên đế. |
| 6 | Match Info UI | 8 | 7.0 | claude_vision | spoilers✅ | ✅ | Tên kỳ thủ chỉ có ở thanh trên/dưới bàn cờ, bảng phải không có. Không có Elo hay quốc tịch, không ghi thời điểm của ván.; Danh sách nước chỉ hiện 3 nước gần nhất, không có cách xem lại diễn biến dài hơn. |
| 7 | Visual Composition | 7.6 | 7.0 | claude_vision | layout✅ | ✅ | Bảng phải ở Khung 7 có khoảng trống lớn giữa nhãn và 'Biến phân tích', mất cân đối.; Cột 3D có viền và nền khác tông với bàn cờ và bảng phải. Cột dọc hẹp khiến cảnh 3D chật chội. |
| 8 | Mobile Readability | 6.3 | 7.0 | claude_vision | layout✅ | ❌ | Ở 854x480, tọa độ bàn cờ, nhãn 'TRẮNG/ĐEN' trên thanh đánh giá, nhãn trục biểu đồ và chữ 'nước' đều không đọc được.; Dòng 'Chiến thuật: đòn ghim' và 'Engine thích hơn' cao khoảng 8–9px, khó đọc. |
| 9 | Chess Commentary | 7 | 7.0 | claude_vision | commentary✅, pacing✅ | ✅ | Lặp khuôn rất nhiều: 'Engine chấm đây là nước tốt nhất', 'Trắng hơn khoảng X tốt', 'cơ hội thắng Y phần trăm' gần như ở mỗi nước, đọc như bảng số liệu.; Các biến phân tích được đọc nguyên chuỗi dài (ply 8, 18, 21, 25), khô, khó theo dõi bằng tai. |
| 10 | Sound Design | 10.0 | 7.0 | rubric_measured_audio | loudness✅, av_sync❌, no_clipping✅ | ❌ | — |
| 11 | Vietnamese Voice | 9.5 | 7.0 | rubric_measured_audio | voice_lines✅ | ✅ | 1 line(s) under 0.5 accuracy: -0.5 |
| 12 | Subtitle Quality | 7.4 | 8.0 | claude_vision | subtitles❌ | ❌ | Khung 6: dòng phụ đề bị cắt giữa câu ('Nhưng Mã d7 lập tức bị'), ngắt dòng không theo cụm nghĩa.; Ở các khung va chạm (0–3), phụ đề chỉ hiện ký hiệu và mô tả nước khô, không phải lời bình. Kiểu hiển thị không nhất quán (hộp viền vàng so với nền tối). |
| 13 | Historical Accuracy | 10.0 | 7.0 | rubric | record✅, history✅ | ✅ | — |
| 14 | Engine Analysis | 8 | 7.0 | claude_vision | engine✅ | ✅ | Thanh đánh giá nằm ngang và mảnh. Vạch giữa khó phân biệt với vạch giá trị, khó đọc nhanh mức lợi thế.; Khung 1: biểu đồ mất nhãn trục +5/−5, chỉ còn 0. Thang đo không nhất quán. |
| 15 | Video Editing | 6.3 | 7.0 | claude_vision | sync✅, camera✅, pacing✅ | ❌ | Theo danh sách cảnh, hàng chục đoạn bt_idle 4s liên tiếp, nhịp cắt đều đặn máy móc, không theo nhịp lời bình.; Cặp duel→hero dùng cho mọi nước ăn quân, cùng độ dài khoảng 2.4s + 1.6s, nên các đòn then chốt (Nxb5, Rxd7, Qb8+) không được nhấn mạnh hơn nước ăn Tốt thường. |

### Phép đo (gate)

| Phép đo | Đạt | Chi tiết |
|---|---|---|
| moves | ✅ | plies=33 |
| record | ✅ | full_game=True; contiguous=True |
| sync | ✅ | worst_3d_ms=0.5; worst_2d_ms=0.0; tolerance_ms=33.3 |
| subtitles | ❌ | frames_with_caption=13583; max_lines=2; captions=180; max_chars_per_s=22.4; limits=2 lines, 42-54 px, <= 21 chars/s |
| commentary | ✅ | lines=99; words=1597 |
| layout | ✅ | subtitle_bar_pct=12.0; board_px=840; square_px=105.0; white_at_bottom=True |
| contrast | ✅ | theme=v31_sage; min_required=3.0 |
| spoilers | ✅ | pv_label=BIẾN PHÂN TÍCH (chưa xảy ra); eval_graph=only plies already played (axis grows with the game) |
| camera | ✅ | shots=190; longest_s=4.0; longest_idle_s=4.0; mean_s=3.07 |
| engine | ✅ | engine=Stockfish 19; min_nodes=1470; panel_matches_analysis=True |
| history | ✅ | level=two_sources_identical; facts_verified=7/7; record=historical_archive/verification/HIST_OPERA.json |
| pacing | ✅ | profile=broadcast; duration_s=583.237; plies=33; think_moments=3; seconds_per_ply=15.98; voice_wps_mean=3.81 |
| loudness | ✅ | integrated_lufs=-14.2; lra_lu=2.8; true_peak_dbtp=-3.0; lra=2.8 |
| av_sync | ❌ | lead_ms_max=40; lag_ms_max=60; rule=EBU R37 |
| no_clipping | ✅ | clipped_samples=0 |
| voice_lines | ✅ | no_overlap=True; every_line_heard=True |
| tech.container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1920; height=1080; fps=30.0 |
| tech.black_freeze | ✅ |  |

### Âm thanh và giọng đọc (đo trên âm thanh thật của video)

- Âm lượng: -14.2 LUFS, đỉnh -3.0 dBTP, dải 2.8 LU; mẫu chạm trần: 0.
- Nhạc nghe được 100.0 % thời lượng; nền giảm 10.9 dB khi có lời; giọng cao hơn nền (trung vị) 13.8 dB. Khoảng lặng > 3 s: không.
- Điểm âm thanh 10.0 (trừ: không).
- Giọng đọc: nhận dạng lại bằng `faster-whisper large-v3-turbo` trên bản trộn cuối, độ khớp trung vị 0.938, trung bình 0.914; câu dưới 0,5: ['L092']; tốc độ ngoài 2,5–6 âm tiết/s: không; chồng câu: không.
- Điểm giọng đọc 9.5 (trừ: 1 line(s) under 0.5 accuracy: -0.5).

| Nước | Va chạm (s) | Tiếng va chạm | Lệch (ms) | Trong chuẩn EBU R37 |
|---|---|---|---|---|
| 7 | 98.558 | có (26.4 dB) | -3.0 | ✅ |
| 8 | 111.186 | có (26.9 dB) | -1.0 | ✅ |
| 9 | 143.951 | có (21.4 dB) | -6.0 | ✅ |
| 10 | 154.26 | có (27.3 dB) | -5.0 | ✅ |
| 19 | 286.445 | có (20.9 dB) | -130.0 | ❌ |
| 20 | 318.128 | có (24.1 dB) | -3.0 | ✅ |
| 21 | 331.577 | có (25.9 dB) | -2.0 | ✅ |
| 25 | 403.964 | có (20.5 dB) | -4.0 | ✅ |
| 26 | 434.658 | có (28.1 dB) | -3.0 | ✅ |
| 29 | 468.609 | có (26.8 dB) | 1.0 | ✅ |
| 30 | 478.668 | có (23.4 dB) | -3.0 | ✅ |
| 32 | 526.017 | có (23.6 dB) | -2.0 | ✅ |

Năm câu nhận dạng kém nhất (kịch bản → máy nghe được):

| Câu | Độ khớp | Kịch bản | Nghe được |
|---|---|---|---|
| L092 | 0.444 | Xe từ d1 lên d8, chiếu hết! | Xe từ D10D8 chiếu hết |
| L084 | 0.714 | Nữ hoàng của quân đoàn tiến lên! | Ngươi hoàng của Quân đoạn tiến lên |
| L091 | 0.727 | Cột d đã trống. Chiếu hết chỉ còn cách một nước. | Hột đề đã trống, chiêu hết chỉ còn cách một nước. |
| L001 | 0.75 | Paris, năm 1858. Đèn chùm rực sáng, rèm đỏ buông nặng trên sân khấu Salle Ventadour. | Paris, năm 1858, đèn trùm rực sáng, dèm đỏ buông nặng trên sân khấu Savenade. |
| L020 | 0.75 | Tượng ở f3 giờ ghim Tốt g2, phía sau là Xe h1. Nhưng đòn ghim ấy chẳng kéo dài được lâu. | Tượng ở F3G ghim tốt G2, phía sau là CH1, nhưng đòn ghim ấy chẳng kéo dài được lâu. |

## V31EP002_s30 — `out/drafts/samples/V31EP002_31_v31_sage_5544_6443.mp4`

Giám khảo: `claude-opus-5-5`, 7 khung chọn theo quy tắc cố định (0,15 s sau tối đa 4 cú va chạm + 4 khung chia đều ở 960 px + 2 khung 854×480; tập có nhịp nghĩ thêm 2 khung giữa lúc im lặng), chi phí $0.1336.

Nhận xét chung: Bàn 2D, phụ đề và bảng thông tin đạt gần mức phát hành. Khung think không lộ nước đi, ô Vua bị chiếu và mũi tên rõ ràng. Điểm yếu lớn nằm ở cảnh 3D: nhân vật hình khối thô, mặt không có chi tiết, khó nhận ra vai trò quân; ánh sáng tối, đục; máy quay chủ yếu idle và có cảnh quay lưng ở nước chiếu then chốt Qh4+. Đoạn này không có combat. Lời bình đúng cờ nhưng phần biến phân tích còn đọc ký hiệu khô. Ở 480p, nhiều chữ phụ không đọc được.

| # | Hạng mục | Điểm | Tối thiểu | Nguồn điểm | Phép đo | Đạt | Vấn đề chính |
|---|---|---|---|---|---|---|---|
| 1 | 2D Board Readability | 8.6 | 8.0 | claude_vision | moves✅, contrast✅, layout✅ | ✅ | Tọa độ a–h và 1–8 nằm sát góc ô, chữ rất nhỏ; trên ô xanh đậm gần như không đọc được.; Highlight ô đi e2 dạng nét đứt vàng nhạt trên ô sáng có tương phản yếu; ô e7 vàng-olive (khung 2–3) trông hơi bẩn. |
| 2 | 3D Character Quality | 6.3 | 6.0 | claude_vision | — | ✅ | Nhân vật được dựng từ khối trụ/hộp đơn giản, thân như ống, tay mảnh như que. Hình khối kém, chưa đạt chuẩn phát sóng.; Mặt chỉ là khối màu da, không có nét mặt đọc được. Ở khung 2 nhân vật quay lưng nên không thấy mặt. |
| 3 | Combat Animation | 5 | 6.0 | claude_vision | sync✅ | ❌ | Đoạn này không có va chạm hay đòn đánh nào được thể hiện. Nước chiếu Qh4+ không có hành động uy hiếp nào trên cảnh 3D.; Không có khung nào cho thấy phản ứng của Vua Trắng khi bị chiếu; nhân vật chỉ đứng idle. |
| 4 | Cinematic Camera | 6.5 | 6.0 | claude_vision | camera✅ | ✅ | Khung 2 (Qh4+) quay lưng nhân vật, chủ thể chìm vào nền tối, không thấy rõ ai đang chiếu ai.; Khung 3 và 6 có nhân vật khác bị cắt ở mép phải, che một phần khung. Bệ quân ở khung 6 bị cắt ở góc dưới phải. |
| 5 | Lighting / Materials | 6.2 | 6.5 | claude_vision | — | ❌ | Cảnh tổng thể tối, nền gần như đen, cột và tường mờ đục.; Mặt và thân nhân vật thiếu đèn viền/đèn chính nên khối hình bị bẹt; khung 2 gần như chỉ còn bóng đen. |
| 6 | Match Info UI | 8.4 | 7.0 | claude_vision | spoilers✅ | ✅ | Năm 1886 bị lặp ở cả tiêu đề lẫn dòng địa điểm.; Câu "Nước tốt thứ hai kém 15 điểm % thắng" viết vụng và chữ quá nhỏ. |
| 7 | Visual Composition | 7.6 | 7.0 | claude_vision | layout✅ | ✅ | Cột 3D trái tối và đục, nặng nề so với bàn 2D sáng; ba cột không cân bằng về độ sáng.; Cột phải ở khung 2–3 bị trống ở nửa dưới, phần dưới trông lỏng. |
| 8 | Mobile Readability | 7.4 | 7.0 | claude_vision | layout✅ | ✅ | Ở 480p, tọa độ bàn cờ, dòng "Nước tốt thứ hai kém…", "BIẾN PHÂN TÍCH (chưa xảy ra)" và watermark không đọc được.; Chữ "TRẮNG/ĐEN" trên thanh đánh giá và "STOCKFISH 19 · SAU 7… Qh4+" quá nhỏ. |
| 9 | Chess Commentary | 7.9 | 7.0 | claude_vision | commentary✅, pacing✅ | ✅ | "Tốt h2 một lần nữa bị ghim vào Xe h1" đúng về mặt cờ nhưng là chi tiết phụ. Điều quan trọng hơn là Trắng buộc phải đi g3 vì không còn ô Vua an toàn, và câu này chưa nói tới.; Câu biến phân tích "Trắng đẩy Tốt g3, Tốt f4 ăn g3 chiếu, Vua lên g2" đang đọc ký hiệu khá khô, không giải thích ý nghĩa. |
| 10 | Sound Design | 10.0 | 7.0 | rubric_measured_audio | loudness✅, av_sync✅, no_clipping✅ | ✅ | — |
| 11 | Vietnamese Voice | 10.0 | 7.0 | rubric_measured_audio | voice_lines✅ | ✅ | — |
| 12 | Subtitle Quality | 8.5 | 8.0 | claude_vision | subtitles⏭️ | ⏭️ | Phụ đề có cỡ chữ tốt, tương phản tốt, tối đa 2 dòng.; Câu bị ngắt giữa chừng ở dấu phẩy ("Biến phân tích: Trắng đẩy Tốt g3,"), phần còn lại phải chờ khung sau. |
| 13 | Historical Accuracy | 10.0 | 7.0 | rubric | record✅, history✅ | ✅ | — |
| 14 | Engine Analysis | 8.2 | 7.0 | claude_vision | engine✅ | ✅ | Thanh đánh giá mảnh, vạch vàng nhỏ khó thấy; chữ TRẮNG/ĐEN đè trực tiếp lên thanh.; Độ sâu 15–18 thấp so với chuẩn phát sóng. |
| 15 | Video Editing | 7.2 | 7.0 | claude_vision | sync✅, camera✅, pacing✅ | ✅ | Bảy trên mười cảnh là bt_idle 4s liên tiếp, nhịp đơn điệu, không có biến hóa trong lúc chờ.; Nước Qh4+ chỉ có 1.8s bt_track và 1.8s bt_king, quá ngắn cho khoảnh khắc chiếu then chốt. |

### Phép đo (gate)

| Phép đo | Đạt | Chi tiết |
|---|---|---|
| moves | ✅ | plies=37 |
| record | ✅ | full_game=True; contiguous=True |
| sync | ✅ | worst_3d_ms=0.5; worst_2d_ms=0.0; tolerance_ms=33.3 |
| subtitles | ⏭️ | frames_with_caption=0; max_lines=0; captions=183; max_chars_per_s=20.9; limits=2 lines, 42-54 px, <= 21 chars/s |
| commentary | ✅ | lines=101; words=1664 |
| layout | ✅ | subtitle_bar_pct=12.0; board_px=840; square_px=105.0; white_at_bottom=True |
| contrast | ✅ | theme=v31_sage; min_required=3.0 |
| spoilers | ✅ | pv_label=BIẾN PHÂN TÍCH (chưa xảy ra); eval_graph=only plies already played (axis grows with the game) |
| camera | ✅ | shots=203; longest_s=4.0; longest_idle_s=4.0; mean_s=3.03 |
| engine | ✅ | engine=Stockfish 19; min_nodes=1500072; panel_matches_analysis=True |
| history | ✅ | level=two_sources_identical; facts_verified=4/4; record=historical_archive/verification/WCH1886_G20.json |
| pacing | ✅ | profile=broadcast; duration_s=615.692; plies=37; think_moments=2; seconds_per_ply=15.1; voice_wps_mean=3.79 |
| loudness | ✅ | integrated_lufs=-14.5; lra_lu=10.0; true_peak_dbtp=-4.5; lra=10.0 |
| av_sync | ✅ | lead_ms_max=40; lag_ms_max=60; rule=EBU R37 |
| no_clipping | ✅ | clipped_samples=0 |
| voice_lines | ✅ | no_overlap=True; every_line_heard=True |
| tech.container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1920; height=1080; fps=30.0 |
| tech.black_freeze | ✅ |  |

### Âm thanh và giọng đọc (đo trên âm thanh thật của video)

- Âm lượng: -14.5 LUFS, đỉnh -4.5 dBTP, dải 10.0 LU; mẫu chạm trần: 0.
- Nhạc nghe được 100.0 % thời lượng; nền giảm 10.9 dB khi có lời; giọng cao hơn nền (trung vị) 13.4 dB. Khoảng lặng > 3 s: không.
- Điểm âm thanh 10.0 (trừ: không).
- Giọng đọc: nhận dạng lại bằng `faster-whisper large-v3-turbo` trên bản trộn cuối, độ khớp trung vị 1.0, trung bình 0.98; câu dưới 0,5: không; tốc độ ngoài 2,5–6 âm tiết/s: không; chồng câu: không.
- Điểm giọng đọc 10.0 (trừ: không).

| Nước | Va chạm (s) | Tiếng va chạm | Lệch (ms) | Trong chuẩn EBU R37 |
|---|---|---|---|---|

Năm câu nhận dạng kém nhất (kịch bản → máy nghe được):

| Câu | Độ khớp | Kịch bản | Nghe được |
|---|---|---|---|
| L033 | 0.947 | Hậu quay lại đúng ô cũ. Nếu Trắng chỉ đi Vua qua lại, ván cờ có thể lặp nước. | Hậu quay lại đúng ô cũ, nếu trắng chỉ đi vua qua lại, ván cờ có thể lập nước. |
| L032 | 0.952 | Engine chấm đây là nước duy nhất giữ thế. Tốt h2 một lần nữa bị ghim vào Xe h1. | Engine chống đây là nước duy nhất giữ thế, tốt H2 một lần nữa bị ghim vào xe H1. |
| L030 | 1.0 | Đến lượt Đen. Nếu là các bạn, các bạn sẽ đi gì để không đánh mất thế cờ? Chỉ có một nước giữ được thăng bằng. | Đến lượt đen, nếu là các bạn, các bạn sẽ đi gì để không đánh mất thế cờ, chỉ có một nước giữ được thăng bằng. |
| L031 | 1.0 | Hậu Đen lại vọt trở về h4, chiếu! | Hậu đen lại vọt trở về H4 chiếu. |
| L034 | 1.0 | Biến phân tích: Trắng đẩy Tốt g3, Tốt f4 ăn g3 chiếu, Vua lên g2. | Biến phân tích, trắng đẩy tốt G3, tốt F4 ăn G3 chiếu, vua lên G2. |

## V3S01 — `out/V3S01.mp4`

Giám khảo: `claude-opus-5-5`, 10 khung chọn theo quy tắc cố định (0,15 s sau tối đa 4 cú va chạm + 4 khung chia đều ở 960 px + 2 khung 854×480; tập có nhịp nghĩ thêm 2 khung giữa lúc im lặng), chi phí $0.1830.

Nhận xét chung: Bàn cờ 2D, bảng thông tin và lời bình đều đúng cờ, ở mức gần phát hành (8–8.5). Điểm yếu chính nằm ở phần 3D: nhân vật kiểu ma-nơ-canh, khung hình thường bị cắt hoặc che, đòn đánh cứng và khó đọc (khung 0, 2, 3). Ngoài ra, chữ phụ ở cột phải quá nhỏ trên 480p và lời bình còn khô, ít giải thích ý đồ. Cần cải thiện bố cục máy quay, tư thế va chạm và tăng cỡ chữ phụ trước khi đạt chuẩn chuyên nghiệp.

| # | Hạng mục | Điểm | Tối thiểu | Nguồn điểm | Phép đo | Đạt | Vấn đề chính |
|---|---|---|---|---|---|---|---|
| 1 | 2D Board Readability | 8.5 | 8.0 | claude_vision | moves✅, contrast✅, layout✅ | ✅ | Ô xuất phát dùng nền vàng nét đứt (c3 ở khung 0, d1 ở khung 3) trông gần giống ô đích, nên chiều đi của nước kém rõ khi không có mũi tên.; Huy hiệu đánh giá trên quân (!!, ?!, !) chỉ khoảng 12px và đè lên góc ô, khó đọc. |
| 2 | 3D Character Quality | 6.8 | 6.0 | claude_vision | — | ✅ | Thân nhân vật kiểu ma-nơ-canh gỗ, khớp tay chân tách rời; trông như đồ chơi, không ra chiến binh.; Mặt chỉ đọc được ở cận cảnh Vua (khung 5, 7). Tốt và Xe ở khung 0, 3 gần như không có mặt. |
| 3 | Combat Animation | 6.3 | 6.0 | claude_vision | sync✅ | ✅ | Khung 0 (Nxb5): Mã Trắng ở xa phía sau. Nạn nhân ngã ngửa ở tiền cảnh bị cắt mép phải, không thấy điểm va chạm.; Khung 1: Tốt đâm vào Mã có tia lửa, nhưng tư thế cứng, tay thẳng như khúc gỗ, không có phản lực hay biến dạng. |
| 4 | Cinematic Camera | 6.2 | 6.0 | claude_vision | camera✅ | ✅ | Khung 0: nhân vật chính chỉ chiếm khoảng 35–45% chiều cao, quân đứng xem che hậu cảnh, nạn nhân bị cắt mép.; Khung 2: nạn nhân bị cắt khoảng một nửa ở mép phải. |
| 5 | Lighting / Materials | 7 | 6.5 | claude_vision | — | ✅ | Ánh sáng ấm kiểu nhà hát có không khí, nhưng thiếu ánh sáng viền tách nhân vật khỏi nền, nhất là quân Đen tối màu trên nền gỗ tối (khung 3, 6).; Mặt sàn bàn cờ 3D phẳng, phản xạ đơn điệu, không có độ nhám hay vân. |
| 6 | Match Info UI | 8.5 | 7.0 | claude_vision | spoilers✅ | ✅ | Chỉ hiển thị 3 nước gần nhất, không có ngữ cảnh khai cuộc (Phòng thủ Philidor) để người xem mới theo dõi.; Tên Đen xuống 2 dòng làm lệch nhãn ĐEN so với tên. |
| 7 | Visual Composition | 7.8 | 7.0 | claude_vision | layout✅ | ✅ | Cột 3D hẹp mà cảnh đông quân, nên đây là vùng rối nhất màn hình và cạnh tranh sự chú ý với bàn cờ.; Dải phụ đề cao 12% nhưng chữ chỉ chiếm phần giữa, hai bên trống và tối. |
| 8 | Mobile Readability | 7.2 | 7.0 | claude_vision | layout✅ | ✅ | Ở 854x480, dòng 'Nước tốt thứ hai kém 29 điểm % thắng' (khung 2) và trục đồ thị diễn biến khoảng 7–8px, không đọc được.; Biểu tượng quân bị bắt và chữ 'ĐẾN LƯỢT' ở thanh bàn cờ quá nhỏ. |
| 9 | Chess Commentary | 7.8 | 7.0 | claude_vision | commentary✅ | ✅ | Đúng cờ toàn bộ (khớp ván Opera 1858), nhưng câu quá ngắn và khô, thiên về tường thuật kiểu 'Xe thứ hai vào cột d', 'Xe Đen về d8 giữ Mã'.; Thiếu giải thích ý đồ: không nói vì sao 10.Nxb5 mạnh (phát triển vượt trội, Vua Đen kẹt ở trung tâm). |
| 10 | Sound Design | 10.0 | 7.0 | rubric_measured_audio | loudness✅, av_sync✅, no_clipping✅ | ✅ | — |
| 11 | Vietnamese Voice | 9.5 | 7.0 | rubric_measured_audio | voice_lines✅ | ✅ | 1 line(s) under 0.5 accuracy: -0.5 |
| 12 | Subtitle Quality | 8.4 | 8.0 | claude_vision | subtitles✅ | ✅ | Một dòng, tương phản tốt, nhưng cỡ chữ khoảng 22px ở 540p, hơi nhỏ so với chiều cao dải 12%.; Khung 4 thay phụ đề bằng thẻ ký hiệu '10. Nxb5 Mã c3 ăn Tốt b5', không nhất quán kiểu. |
| 13 | Historical Accuracy | 10.0 | 7.0 | rubric | record✅, history✅ | ✅ | — |
| 14 | Engine Analysis | 8 | 7.0 | claude_vision | engine✅ | ✅ | Độ sâu dao động mạnh giữa các nước (15 ở khung 1, 29 ở khung 6), gây nghi ngờ độ tin cậy; depth 15 quá thấp cho phát sóng.; Vạch dọc giữa thanh đánh giá không có chú thích (mốc 0?), dễ gây hiểu nhầm. |
| 15 | Video Editing | 7.8 | 7.0 | claude_vision | sync✅, camera✅ | ✅ | Nhịp cắt khoảng 2–3.5s mỗi nước, đều đặn đến đơn điệu: lặp luân phiên bt_track/bt_duel, ít biến hóa.; Chỉ có 1 cảnh establishing (0–2.4s); không có cảnh toàn trước cao trào 16.Qb8+. |

### Phép đo (gate)

| Phép đo | Đạt | Chi tiết |
|---|---|---|
| moves | ✅ | plies=15 |
| record | ✅ | full_game=False; contiguous=True |
| sync | ✅ | worst_3d_ms=0.5; worst_2d_ms=0.0; tolerance_ms=33.3 |
| subtitles | ✅ | frames_with_caption=1433; max_lines=1; captions=17; max_chars_per_s=16.2; limits=2 lines, 42-54 px, <= 21 chars/s |
| commentary | ✅ | lines=16; words=123 |
| layout | ✅ | subtitle_bar_pct=12.0; board_px=784; square_px=98.0; white_at_bottom=True |
| contrast | ✅ | theme=emerald; min_required=3.0 |
| spoilers | ✅ | pv_label=BIẾN PHÂN TÍCH (chưa xảy ra); eval_graph=only plies already played (axis grows with the game) |
| camera | ✅ | shots=23; longest_s=3.54; longest_idle_s=2.28; mean_s=2.6 |
| engine | ✅ | engine=Stockfish 19; min_nodes=1470; panel_matches_analysis=True |
| history | ✅ | level=two_sources_identical; facts_verified=7/7; record=historical_archive/verification/HIST_OPERA.json |
| loudness | ✅ | integrated_lufs=-14.1; lra_lu=3.3; true_peak_dbtp=-3.5; lra=3.3 |
| av_sync | ✅ | lead_ms_max=40; lag_ms_max=60; rule=EBU R37 |
| no_clipping | ✅ | clipped_samples=0 |
| voice_lines | ✅ | no_overlap=True; every_line_heard=True |
| tech.container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1920; height=1080; fps=30.0 |
| tech.black_freeze | ✅ |  |

### Âm thanh và giọng đọc (đo trên âm thanh thật của video)

- Âm lượng: -14.1 LUFS, đỉnh -3.5 dBTP, dải 3.3 LU; mẫu chạm trần: 0.
- Nhạc nghe được 100.0 % thời lượng; nền giảm 10.9 dB khi có lời; giọng cao hơn nền (trung vị) 10.5 dB. Khoảng lặng > 3 s: không.
- Điểm âm thanh 10.0 (trừ: không).
- Giọng đọc: nhận dạng lại bằng `faster-whisper large-v3-turbo` trên bản trộn cuối, độ khớp trung vị 0.857, trung bình 0.806; câu dưới 0,5: ['P704']; tốc độ ngoài 2,5–6 âm tiết/s: không; chồng câu: không.
- Điểm giọng đọc 9.5 (trừ: 1 line(s) under 0.5 accuracy: -0.5).

| Nước | Va chạm (s) | Tiếng va chạm | Lệch (ms) | Trong chuẩn EBU R37 |
|---|---|---|---|---|
| 19 | 9.346 | có (24.1 dB) | -1.0 | ✅ |
| 20 | 13.12 | có (18.0 dB) | 0.0 | ✅ |
| 21 | 16.564 | có (20.9 dB) | -4.0 | ✅ |
| 25 | 27.879 | có (23.5 dB) | -4.0 | ✅ |
| 26 | 31.703 | có (27.3 dB) | -13.0 | ✅ |
| 29 | 38.995 | có (24.3 dB) | -5.0 | ✅ |
| 30 | 41.349 | có (15.1 dB) | -4.0 | ✅ |
| 32 | 46.929 | có (17.4 dB) | -4.0 | ✅ |

Năm câu nhận dạng kém nhất (kịch bản → máy nghe được):

| Câu | Độ khớp | Kịch bản | Nghe được |
|---|---|---|---|
| P704 | 0.4 | Tượng ăn lại, chiếu Vua. | được ảnh lạc chiếu vua. |
| P708 | 0.6 | Xe ăn Mã d7, thí đổi để giữ ghim! | Sẽ ăn má B7 thí đổi để giữ kim |
| P716 | 0.636 | Xe d8 chiếu hết! Morphy thắng nhờ thí cả Hậu. | Xe đi tám chiếu hết, bỏ phi thắng nhờ phi cả thầu |
| P714 | 0.667 | Hậu thí xuống b8, chiếu! | Ông thí xuống bên 8 chiếu. |
| P703 | 0.818 | Đen ăn Mã, nhưng Hậu b4 chiếu mới hay hơn. | đèn anh mã nhưng hậu B4 chiếu mới hay hơn. |
