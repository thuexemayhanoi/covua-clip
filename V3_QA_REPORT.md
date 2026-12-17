# V3_QA_REPORT — kiểm định Cinematic Chess Broadcast

Sinh tự động bởi `python studio.py report` lúc 2026-12-17 16:02 UTC từ `evidence/qa/*_v3.json` (do `python -m quality_control.qa_v3` ghi). Không sửa tay. Một hạng mục chỉ đạt khi điểm ≥ ngưỡng **và** mọi phép đo đi kèm đều đạt; hạng mục chưa đo được ghi `null`, không tính là đạt.

| Sản phẩm | Kết luận | Ngưỡng | Hạng mục trượt | Chưa đo | Giám khảo hình ảnh |
|---|---|---|---|---|---|
| V3S01 | **FAIL** | 8.5 | 9 | 2 | claude-opus-5-5 |

## V3S01 — `out/V3S01.mp4`

Giám khảo: `claude-opus-5-5`, 10 khung chọn theo quy tắc cố định (0,15 s sau tối đa 4 cú va chạm + 4 khung chia đều ở 960 px + 2 khung 854×480), chi phí $0.1469.

Nhận xét chung: The 2D board, match info panel, and subtitles are solid and near release quality. The commentary is accurate but dry and too brief. The weakest part is the 3D panel: toy-like characters, unclear combat with no victim reactions, frequent occlusion by foreground objects, and poor shot selection at key moments, especially the checkmate seen from behind. Small text on mobile and poor 3D–2D sync drag the overall result below release standard.

| # | Hạng mục | Điểm | Nguồn điểm | Phép đo | Đạt | Vấn đề chính |
|---|---|---|---|---|---|---|
| 1 | 2D Board Readability | 8.5 | claude_vision | moves✅, contrast✅, layout✅ | ✅ | White pieces (cream) on light squares have lower contrast than Black pieces, e.g., Ra1, Rh1, and the a2/b2 pawns in Frame 0.; The square of the last move uses a dashed yellow outline, while the destination square is filled yellow. On light squares, such as c3 in Frame 0 and d1 in Frames 3 and 7, the dashed outline is faint and easy to miss. |
| 2 | 3D Character Quality | 6.5 | claude_vision | — | ❌ | Characters look like wooden mannequins with visible ball joints at the knees and elbows. The low-poly style reads as toys rather than soldiers.; Faces are simplified with no expression. Pawns' faces are nearly blank (Frames 2 and 6). |
| 3 | Combat Animation | 5 | claude_vision | sync✅ | ❌ | Frame 0 (Nxb5): the white knight stands still in the background with no strike pose, and the victim pawn does not appear clearly.; Frame 1 (cxb5): the pawn thrusts a sword, but the white knight shows no clear reaction such as recoiling or falling. Only sparks are visible. |
| 4 | Cinematic Camera | 5.5 | claude_vision | camera✅ | ❌ | Frame 0: a purple figure in the foreground fills the lower right corner and is cropped. The main subject (the knight) occupies only about 40% of the frame height and is partly hidden.; Frame 2: a foreground figure on the right covers about 30% of the frame, and the bishop is set back in the distance. |
| 5 | Lighting / Materials | 6.5 | claude_vision | — | ❌ | Warm opera-house lighting with gold rim light gives the scene atmosphere, but the subjects are lit flatly and lack separation from the background.; Frames 1 and 3 have strong glare and sparks that burn out detail around the impact point. |
| 6 | Match Info UI | 8.5 | claude_vision | spoilers✅ | ✅ | The Black players' line 'Công tước Karl & Bá tước Isouard' is very small, about 9px, noticeably smaller than 'Paul Morphy'.; The heading 'Ván đấu tại nhà hát opera Paris' is a description, not a tournament or match name, and no round or game type (casual/consultation) is shown. |
| 7 | Visual Composition | 8 | claude_vision | layout✅ | ❌ | The left 3D panel is a narrow portrait shape, so the 3D scene looks cramped and is often filled with foreground objects.; The gold borders on all three columns plus the top and bottom bars make the frame cluttered, with no clear visual focus. |
| 8 | Mobile Readability | 7 | claude_vision | layout✅ | ❌ | At 854x480, the move list, 'độ sâu', 'Trắng thắng %', and chart labels (+5/0/−5, 'nước') are about 7–9px and hard to read.; The Black players' name line and the top bar are nearly unreadable. |
| 9 | Chess Commentary | 7.5 | claude_vision | commentary✅ | ❌ | The chess content is accurate, including Qb4+ as the engine alternative, the pin on d7, and the queen sacrifice on b8. However, lines are very short and terse, with little sense of story or emotion.; Several lines just describe the move: 'Hậu lên e6, chưa tối ưu.' and 'Xe thứ hai vào cột d.' do not explain why. |
| 10 | Sound Design | null | None | audio✅ | ⏭️ | — |
| 11 | Vietnamese Voice | null | None | audio✅ | ⏭️ | — |
| 12 | Subtitle Quality | 8.5 | claude_vision | subtitles✅ | ✅ | Frame 4 mixes formats: notation in gold ('10. Nxb5') sits next to plain text, inconsistent with other frames.; Subtitles fit on one line with good contrast, but the background pill is narrow and the text is relatively small for the 12% band. |
| 13 | Historical Accuracy | 10.0 | rubric | history✅ | ✅ | — |
| 14 | Engine Analysis | 8 | claude_vision | engine✅ | ❌ | 'độ sâu 19' is squeezed against the large evaluation number on the same line and is misaligned.; Search depth varies a lot (15–29) between moves with no explanation, and depth 15 in Frame 1 looks unreliable. |
| 15 | Video Editing | 6.5 | claude_vision | sync✅, camera✅ | ❌ | The shot list cuts every 2.2–3.8s with 22 shots in 60s, which is fast and uneven. The 'bt_track' and 'bt_duel' shots repeat with no clear variety.; Frame 7 (52.35s, bt_track) shows the 2D checkmate while the 3D panel shows a figure from behind. The mate shot (bt_king) only starts at 52.9s, so the 3D view lags the 2D board. |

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
| camera | ✅ | shots=22; longest_s=3.85; longest_idle_s=2.26; mean_s=2.72 |
| engine | ✅ | engine=Stockfish 19; min_nodes=1470; panel_matches_analysis=True |
| history | ✅ | level=two_sources_identical; facts_verified=7/7; record=historical_archive/verification/HIST_OPERA.json |
| audio | ✅ | tts_words_per_s=None; voice=VieNeu-TTS v3 Turbo (Apache-2.0), preset 'Thiện Minh' |
| tech.container | ✅ | codec=h264; profile=High; pix_fmt=yuv420p; width=1920; height=1080; fps=30.0 |
| tech.black_freeze | ✅ |  |
