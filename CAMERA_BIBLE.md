# CAMERA BIBLE

Mã nguồn:
- `web/arena/js/camera.js`: `CameraDirector` và 13 `SHOT_TYPES`.
- `cinematic_engine/episode.py`: `auto_shots`, lập lịch shot theo nước đi.

## 13 loại shot

| Shot | Mô tả | Thấy bàn cờ |
|---|---|---|
| establishing | Toàn cảnh đấu trường, cẩu máy hạ dần (mở đầu) | không |
| broadcast_white | Góc cao 3/4 phía Trắng (shot chủ đạo) | có |
| broadcast_black | Góc cao 3/4 phía Đen | có |
| top_down | Nhìn thẳng từ trên, đọc chiến thuật | có |
| side_a / side_h | Góc cao bên cánh Hậu / cánh Vua | có |
| follow | Bám theo quân đang đi | có |
| capture_close | Cận trung cảnh ô ăn quân | có |
| dolly_in | Đẩy máy vào ô then chốt | có |
| orbit | Quỹ đạo chậm quanh bàn (kết thúc, chờ lời bình) | có |
| low_hero | Góc thấp anh hùng (khoảnh khắc quyết định) | không |
| king_close | Cận cảnh Vua khi chiếu / chiếu hết | không |
| crowd_sweep | Lia khán đài | không |

## Quy tắc lập lịch

- Mỗi nước có một shot chính có bàn cờ. Nước bắt quân dùng `capture_close` hoặc `follow`. Nước quyết định thêm `low_hero` hoặc `king_close` ngắn rồi trở lại shot có bàn cờ.
- Ô đi và ô đến luôn được tô màu phe. Mũi tên nước đi xuất hiện 0.6 s trước khi quân di chuyển. Khi phân tích, mũi tên PV có màu cyan/cam.
- Portrait 9:16 (Shorts) dùng fov gốc 64° để bàn cờ lấp đầy chiều ngang; landscape dùng 36°.
- Rung máy tất định (hash theo t), chỉ dùng ở impact của khoảnh khắc quyết định.
- `establishing` dài tối đa 6 s ở video dài; phần còn lại của intro dùng `broadcast_white`. Ở EP001 bản đầu, establishing kéo dài 18 s và kéo độ phủ bàn cờ xuống 84,8%.

### Luật cho video ngắn (Shorts 9:16 và trailer dưới 75 s)

Lần QA đầu của SH001 đo được độ phủ bàn cờ 64,5% và Vision chấm 7,2. Sau ba vòng sửa theo nhận xét của QA Vision, luật hiện tại (`episode.auto_shots`) như sau.

**Dọc 9:16 (Shorts):** dùng một máy quay cố định `broadcast_white`, phía Trắng ở dưới.
- Mở đầu bằng `establishing` 2,5 s.
- Khi chiếu hết: giữ `broadcast_white` trong lúc đi nước, rồi `king_close` 1,8 s, rồi trở về `broadcast_white` cho thẻ kết quả.
- Không dùng `side_a`/`side_h`/`orbit`: QA bắt lỗi "bàn xoay 90°, nhãn hàng/cột bị đổi chỗ".
- Không dùng `dolly_in`: QA bắt lỗi "bàn bị đẩy xuống dưới thẻ nước đi".
- Không dùng `capture_close`/`follow`/`crowd_sweep`.
- Ở 9:16, `broadcast_white` không trôi ngang (trôi ngang làm bàn lệch khỏi khung), chỉ nhấp nhô dọc rất nhẹ.

**Trailer 16:9 dưới 75 s:**
- `establishing` tối đa 2,5 s.
- Bắt quân quyết định: `dolly_in` nhẹ (`depth` 0,38, hằng `SHORT_PUSH`).
  - QA vision chấm khung `dolly_in` đầy đủ 7/10 vì mất cột a và nhãn tọa độ.
  - Với `depth` 0,38, ảnh tĩnh ở ply 38 cho thấy trọn bàn 8×8 và quân to hơn `broadcast`.
  - Video dài vẫn đẩy máy hết cỡ (`depth` mặc định 1).
- Chiếu hết: `dolly_in` nhẹ → `king_close` 1,8 s → `broadcast_white`.
- Không dùng `crowd_sweep`.

**Mọi video:**
- Không có shot ngắn hơn 0,8 s; shot ngắn hơn được gộp vào shot trước (`MIN_SHOT_S`).
- Hai shot tĩnh giống nhau liền kề được gộp thành một shot liền mạch để không giật cắt.

Ước tính độ phủ tính từ lịch shot (chưa phải số đo khi render) ở vòng sửa thứ hai: SH001 89,1%, SH002 90,8%, SH007 86,7%, TRAILER01 88,4%. Số đo khi render nằm trong `evidence/qa/<EP>.json` và `QA_REPORT.md`.

### HUD dọc

- Thanh eval nằm dưới plate tên, không che chữ cột a–h. Nhãn eval là chip riêng. Mx là số nước còn lại của bên chiếu hết sau nước vừa đi. Khi chiếu hết đã xảy ra, chip ghi 1-0 hoặc 0-1.
- Khay quân bị bắt nằm cạnh plate tên và tự co theo bề ngang.
- Phụ đề lớn (56 px) đặt ở một phần ba dưới (y = 0,79H).
  - Mỗi đoạn tối đa 7 từ, ưu tiên cắt ở dấu phẩy.
  - Hai dòng được cân độ dài, không để một chữ đứng lẻ ở dòng sau.
- Bảng phân tích engine ở y = 0,855H.
- Thẻ tiêu đề và thẻ kết quả ở y = 0,885H, có dải nền tối.
  - Thẻ kết quả thay chỗ bảng phân tích cuối, không vẽ đè lên nó.
- Ký hiệu tọa độ: xem mục "Tọa độ" bên dưới (áp dụng cho mọi khung hình).

### Thẻ tiêu đề 16:9

- Thẻ hook, thẻ tiêu đề và thẻ kết quả là một hộp gọn ở giữa mép trên (`pill`), nằm giữa hai plate tên.
  - Chữ tự co cho vừa khoảng trống giữa hai plate.
  - Trước đây là dải tối ngang cả khung ở y = 0,4H / 0,3H. QA vision trailer ghi "che hàng 4–6" và "che hàng 6–7 ở thế cờ cuối".
- Dòng sự kiện (giải, vòng) nhường chỗ khi hộp tiêu đề đang hiện, hai thứ mờ chéo sang nhau, không chồng lên nhau.
- Thứ tự mở đầu: hook (0,2–3,1 s) rồi mới đến tiêu đề.
  - Trước đây hook nằm dưới tiêu đề nên không bao giờ hiện, vì HUD chỉ vẽ một thẻ mỗi lúc.
  - `tests/test_episode.py` kiểm tra các thẻ không trùng thời gian.

### Tọa độ

- 32 sprite chữ đứng, luôn quay về máy quay, được vẽ đè lên quân.
- Từ bản kế hoạch có `coords: "near"` (mọi bản kế hoạch mới), mỗi khung chỉ hiện hàng chữ cột và cột số hàng ở mép gần máy quay. Đây là quy ước của biểu đồ cờ.
  - Một mép chỉ bị ẩn khi máy quay nhìn rõ từ phía đối diện. Hình chiếu trục kia phải nhỏ hơn một nửa thì mới ẩn mép đó.
  - Vì vậy góc `broadcast` giữ cả hai cột số hàng. Góc nhìn ngang giữ cả hai hàng chữ cột.
- Lý do: QA vision EP001 ghi ở 3/6 khung "nhãn tọa độ hàng 8 đè lên chân quân Đen".
  - Vẽ dưới quân thì nhân vật hàng 8 che chữ (lỗi cũ ở 9:16).
  - Vẽ đè lên quân thì chữ dính vào chân quân.
  - Bỏ mép xa giải quyết được cả hai.
- Đã kiểm tra bằng ảnh tĩnh ở bốn góc: `broadcast`, `side_h`, `orbit` và 9:16.

## Ô 3D bên trái của video dài: góc bàn cờ (`bt_board`)

Mã: `web/arena/js/boardView.js`, kế hoạch: `broadcast.battle_plan`. Đây là góc mặc định, cùng kiểu với `cotuong-clip`.

- Một máy cao (52°), đứng yên cả ván, luôn thấy trọn bàn 8×8, Trắng ở dưới. Không cắt cảnh, không quay sát mặt, không tiến lùi, kể cả lúc ăn quân và chiếu hết (chủ repo chọn 23/12/2026).
- Khung hình được kéo dọc đúng phần bị góc nghiêng ép dẹt nên ô cờ hiện vuông như bàn 2D, bàn chiếm nhiều chỗ hơn.
- Quân là đạo quân trung cổ (`medieval.js`, chủ repo chọn 23/12/2026): Tốt lính mũ vành cầm giáo và khiên, Xe tháp thành có lính gác cầm búa, Mã kỵ sĩ cầm thương, Tượng giám mục cầm gậy móc, Hậu nữ hoàng cầm kiếm, Vua râu dài cầm đại kiếm. Trắng ngà điểm vàng, Đen than điểm bạc, có nét viền ngược màu. Đứng yên thì cả hai phe quay mặt về người xem, Mã đứng nghiêng; khi đi và đánh thì quay về hướng đi. Mỗi loại phải giữ một dấu nhận ra khi nhìn từ trên cao ở cỡ 60 px: mũ vành, răng thành, đầu ngựa, mũ nhọn, vương miện tám ngọc, chữ thập trên mũ.
- Thời điểm va chạm vẫn của `choreo.js`: mỗi loại quân đánh bằng vũ khí của mình, `impact` của đòn phải bằng thư viện gốc để tiếng và hình khớp nhau; quân bị ăn đổ ngửa ra sau, Vua bị chiếu hết đổ về phía ô trống.
- Vệt lam chỉ đường đi, ô đi và ô đến tô lam (ô đến từ lúc va chạm), ô Vua bị chiếu tô đỏ. Không dùng vệt vàng: chìm vào bàn vàng.
- Bàn gỗ vàng mật ong (chủ repo chọn 23/12/2026), cả hai màu ô đậm hơn quân Trắng và sáng hơn quân Đen. Không dùng ô màu kem nhạt vì quân Trắng chìm vào bàn. Ánh sáng từng sân chỉnh ở `BOARD_ENV_TUNE` để bàn giữ màu vàng. Có chữ a–h và số 1–8. Phía sau bàn: màn nhung (nhà hát), thảm đỏ và lửa (đấu trường, đại sảnh đêm).
- Khung lặp (`calmStride`) chỉ dùng lúc không có gì di chuyển: `broadcast.board_calm`.
- Góc cận cũ (`bt_track`, `bt_duel`, `bt_hero`, `bt_king`, `bt_idle`) chỉ để dựng lại video đã giao: `COVUA_LEFT3D=can`.
- Kiểm: `node --test web/tests/*.test.mjs` và `tests/test_v3.py`.

## Mở màn 10 giây của kênh (`web/intro/`)

Cùng kiểu với mở màn kênh cờ tướng: hai đạo quân dàn trận, xông trận, đấu tay đôi, thành bàn cờ rồi hiện tên kênh **CỜ VUA 3D**.
- Quân thép (`steel.js`) và bàn gỗ óc chó như ô 3D ở giữa khung hình, thay quân trung cổ cũ từ 26/12/2026. Trong mở màn quân luôn cầm vũ khí; hàng quân phía xa dùng `khoiThep`.
- Mốc cắt cảnh và nhát đánh nằm ở `NHAC` trong `web/intro/intro.js`, trùng `MARKS` trong `cinematic_engine/intro.py` (có bài kiểm tra). Đổi nhạc thì đo lại các mốc này.
- Dựng cả hình lẫn tiếng: `python -m cinematic_engine.intro --out intro.mp4`. Mặc định nhạc sinh bằng mã; `--music <tệp>` dùng nhạc 10 giây của chủ kênh, tiếng thép nằm dưới. Nhạc và MP4 không nằm trong Git.
- Mẫu 20 giây (mở màn rồi 10 giây vào trận): `python -m cinematic_engine.steel_sample --short <thư mục giọng> --intro --out <draft.mp4>`.
- Chủ repo duyệt làm intro chính thức ngày 26/12/2026: chỉ âm thanh, không giọng đọc. Gắn vào đầu tập đã qua QA bằng `python -m cinematic_engine.intro --attach` (xem `AGENTS.md`).

## Đo độ phủ bàn cờ (mục tiêu 85–90% thời lượng)

Mỗi khung, `boardCoverage()` chiếu lưới 9×9 điểm của bàn cờ lên màn hình và trả về:
- **inside:** tỉ lệ điểm nằm trong khung hình.
- **area:** diện tích bàn trên màn hình.

Một khung được tính là *đọc được* khi `inside ≥ 0.5` và `area ≥ 0.08`. Renderer ghi chỉ số này cho mọi khung vào `work/render/<EP>/seg_*.jsonl`. QA (`quality_control/qa.py::check_board`) tính tỉ lệ trên toàn video và FAIL nếu dưới 85%. Kết quả đo thật của từng video nằm trong QA_REPORT.md.

## Bàn thép ở giữa khung hình (giao diện 3.2, chủ repo duyệt bố cục 25/12/2026)

- Bố cục `LAYOUT32` (`cinematic_engine/broadcast.py`): bàn 3D thay chỗ bàn xanh ở giữa, nằm thẳng, Trắng ở dưới; bàn xanh 2D nằm giữa cột trái vẫn đi từng nước, trên và dưới nó chỉ có tên hai đối thủ; bên phải là tên trận, nước đi, Stockfish, biểu đồ đánh giá (chủ repo chọn 25/12/2026).
- Quân `web/arena/js/steel.js` (dựng bằng mã theo ảnh mẫu của chủ repo), đèn `steelStage.js`, bàn `buildBoard('steel')`; bật bằng `boardView: {set: 'steel', elev: 60, fov: 2.5, day: 0.965, vien: 0.28}`. Không khai `set` thì quân và bàn cũ giữ nguyên.
- Tiếng riêng từng quân ở `audio/steel.py`, chỉ theo bàn 3D; bàn 2D không có tiếng.
- Dựng lại đoạn mẫu: `python -m cinematic_engine.steel_sample --out <nháp.mp4>` (bản nháp, chưa có dấu CVW1, không phải bản phát hành).
- Đòn đánh (`theDanh` trong `choreo.js`, chỉ bộ thép): quân đánh vòng sang bên thoáng nhất để hai quân đứng cạnh nhau trước máy, không che nhau và không chạm quân đứng gần; quân bị ăn ngã nguyên khối thép rồi mới biến mất. Vệt chém ở `boardView.js`; Xe húc nên không có vệt.
- Ô cận cảnh (26/12/2026, chủ repo đã đồng ý): lúc ăn quân, góc dưới cột phải hiện máy quay thứ hai chiếu gần hai quân đang đánh, thay chỗ biểu đồ; hết pha thì biểu đồ và nhãn đánh giá trở lại. Máy chính ở giữa vẫn đứng yên, thấy trọn 8×8. `broadcast.add_close_ups` ghi mốc giờ, `main.js canCanh()` vẽ dải phụ dưới khung 3D, `v3_render.composite(can=…)` đặt vào ô.
- Mở màn 10 giây giữ quân và thế đánh cũ (`buildSteel(…, moi=false)`); chỉ bàn đấu dùng bản mới.
- Dây chuyền: `ui_version="3.2"` trong `broadcast.build` bật cả bố cục, bàn thép và tiếng thép (`piece_set: "steel"` trong `episode.json`). `season01/run.py`: Mùa 1 và 2 giữ `"ui": "3.1"`, mùa mới mặc định 3.2.
- Góc máy 60° từ 26/12/2026 (trước đó 57°): WCL053 trượt mục máy quay 6,5 vì quân hàng 1 che Tốt hàng 2. Đã thử 62–66°: đỡ che hơn nhưng quân dẹt, khó nhận mặt. Quân trên bàn phóng to ở `CO_BAN` (`boardView.js`), Tốt nhiều nhất; mở màn giữ cỡ cũ.
- Mỗi loại một đòn (`steel.js`, chỉ khi `moi`): Tốt đứng xa đâm thẳng, Tượng bổ chùy và Vua bổ kiếm hai tay với vệt dựng đứng, Mã chém ngang, Hậu hai nhát, Xe húc. Nhịp va chạm không đổi.
- Chưa làm: bản dọc 9:16.

**Ô cận cảnh tự canh khung (`canCanh.vua`, 27/12/2026).** Bật riêng từng tập. Máy đo thân và vũ khí của cả hai quân quanh lúc trúng đòn, chọn hướng nhìn phía trước bàn mà hai quân ít đè nhau nhất, đứng vừa đủ xa để thấy trọn cả hai. Mỗi pha tính một lần. Máy chính không đổi.

**Cảnh đánh và bộ quân bản 2 (`boardView.chien: 2`, từ QL03, 28/12/2026).** Quân lúc giao đấu phóng to vừa phải vì đã có ô cận cảnh; nạn nhân bật người rồi ngã, mảnh giáp mang màu của nó văng ra và nằm lại. Bộ quân thêm dáng người thấy rõ từ trên cao (`dangNguoi` trong `steel.js`). Không khai `chien` thì hình giữ như cũ.

**Góc máy 71° cho loạt QL (`boardView.elev`).** Ở 66° bản thử QL04 bị 6,98 mục máy quay vì quân cùng cột che nhau. 71° dùng được là nhờ dáng người mới; bộ quân trước đó nhìn từ góc này bị dẹt.

**Ô chân dung (`plan.chan_dung`, `broadcast.add_portraits`).** Ở nước đi không ăn quân, ô góc phải chiếu gần quân vừa đi vài giây rồi trả lại biểu đồ. Ô tự nhường khi có thẻ, biến phân tích, câu đố hoặc pha ăn quân.

Các lựa chọn trên bật theo mùa ở `_S["QL"]["plan"]` trong `season01/run.py`; `plan_ep` đổi riêng từng tập.
