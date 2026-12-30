# LICENSE REGISTER

Mọi thành phần trong sản phẩm (video, âm thanh, mã) được liệt kê kèm nguồn, giấy phép, cách dùng và bằng chứng. Thành phần không có dòng ở đây thì không được dùng.

## Phần mềm và mô hình

| Thành phần | Phiên bản / ghim | Giấy phép | Dùng cho | Phân phối trong repo? | Bằng chứng |
|---|---|---|---|---|---|
| Stockfish | tag `sf_19`, commit `edb0d9db…` | GPL-3.0 | chơi và phân tích nước đi | Không. Build từ nguồn vào `.cache/bin` | `evidence/engine_manifest.json` (sha256 binary) |
| NNUE mặc định của Stockfish 19 | nn-1a298aa575a0 (nhúng trong binary) | GPL-3.0, đi kèm Stockfish | đánh giá thế cờ | Không | engine_manifest.json |
| Syzygy 3-4-5 (WDL+DTZ) | 290 tệp, mirror tablebase.lichess.ovh | tự do sử dụng (dữ liệu toán học) | tàn cuộc chính xác | Không. `chess_engine/syzygy.sh` tải và kiểm tra sha256 | `.cache/syzygy/verify.txt` |
| python-chess | ≥1.10 | GPL-3.0 | luật cờ, PGN, perft | Không (pip) | requirements.txt |
| three.js | 0.187.0 | MIT | dựng cảnh 3D | Không (npm, `web/package-lock.json`) | web/package.json |
| Playwright + Chromium (SwiftShader) | 1.63 | Apache-2.0 / BSD | render headless CPU | Không | — |
| FFmpeg (libx264, AAC) | hệ thống | LGPL/GPL | mã hoá, đo loudness | Không | — |
| VieNeu-TTS v3 Turbo | HF `pnnbao-ump/VieNeu-TTS-v3-Turbo` rev `b5daee79…` | Apache-2.0 | lời bình tiếng Việt offline | Không. `tts/setup_voice.sh` + `tts/model.sha256` | tts/model.sha256 |
| MOSS Audio Tokenizer Nano ONNX | HF `OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX` | Apache-2.0 | codec âm thanh cho TTS | Không | tts/model.sha256 |
| numpy / scipy / soundfile / openpyxl / anthropic SDK | xem requirements.txt | BSD / BSD / BSD / MIT / MIT | âm thanh, xuất Excel, gọi Claude | Không | requirements.txt |
| Font DejaVu Sans/Serif | hệ thống | Bitstream Vera / public domain | chữ trên màn hình (hỗ trợ tiếng Việt) | Không | — |
| Font Baloo 2 (`@fontsource/baloo-2`) | 5.3.1 | SIL OFL 1.1 | chữ trong loạt Phố Sáu Tư | Không (npm, `pho-sau-tu/xuong/package-lock.json`) | pho-sau-tu/xuong/package.json |

## Tài sản do repo tự tạo

Tác giả là repo này, không lấy từ nguồn ngoài.

| Tài sản | Cách tạo | Ghi chú |
|---|---|---|
| 12 nhân vật, rig, clip hoạt ảnh | thủ tục, `web/arena/js/{rig,characters,clips}.js` | không dựa trên nhân vật hay game có bản quyền |
| Loạt Phố Sáu Tư: nhân vật, đạo cụ, bối cảnh, hiệu ứng | thủ tục, `pho-sau-tu/xuong/*.js` | không dựa trên nhân vật có bản quyền |
| Loạt Phố Sáu Tư: 149 tiếng động, 13 bài nhạc | tổng hợp bằng numpy, `pho-sau-tu/xuong/am/` | không dùng mẫu thu hay giai điệu có sẵn |
| 5 môi trường (Đấu Trường La Mã…) | thủ tục, `web/arena/js/environment.js` | kiến trúc La Mã là phong cách lịch sử, không phải tài sản của bên nào |
| Texture đá, cẩm thạch, cát, khán giả | sinh bằng noise trong canvas (`util.noiseCanvas`) | không dùng ảnh ngoài |
| Nhạc nền | tổng hợp toán học, `audio/synth.py::music_bed` (Rê thứ, 84 BPM) | 100% nguyên bản, không có mẫu |
| SFX (bước chân, va kim loại, đám đông, đuốc…) | tổng hợp vật lý, `audio/synth.py` | không có bản ghi ngoài |
| Hiệu ứng hạt | shader tất định, `web/arena/js/fx.js` | — |

## Dữ liệu cờ

| Nguồn | Giấy phép / căn cứ | Ghi chú |
|---|---|---|
| Ván do engine tự chơi (`evidence/games/*.json`) | do repo tạo | có UCI log, sha256 biên bản |
| 7 ván lịch sử trong `chess_database/data/historical_games.pgn` | biên bản nước đi là dữ kiện, không được bảo hộ bản quyền; 6/7 ván diễn ra trước 1930 | chỉ dùng nước đi và tiêu đề sự kiện; **không** chép lời bình hay chú giải từ sách hay cơ sở dữ liệu thương mại |
| Opening book (`chess_database/openings.py`) | tên khai cuộc và mã ECO là kiến thức phổ thông; chuỗi nước do repo tự soạn | có phiên bản và rollback |

## Nhạc mở màn

- Nhạc 10 giây của mở màn kênh (`web/intro/`) do chủ kênh giao tệp ngày 23/12/2026, không nằm trong Git. Chủ kênh chịu trách nhiệm về quyền dùng tệp này.

## Giọng đọc

- Giọng của kênh từ 30/12/2026 là preset **"Hải Đăng"** của VieNeu-TTS (Apache-2.0), chủ repo chọn; số đo ở `tts/GIONG_TRE.md`.
- Phim đã giao trước đó dùng preset "Thiện Minh", chọn theo phép đo F0 ghi ở `evidence/voice_selection.json`.
- Preset "Phạm Tuyên" bị loại vì trùng tên một nhân vật công chúng có thật. Không nhân bản giọng người thật nào.

## Dịch vụ trả phí

- **Claude API** (Anthropic): chỉ dùng cho văn bản (lời bình, metadata) và QA hình ảnh. Có ngân sách `API_BUDGET_USD`, sổ chi phí ở `evidence/api_cost_ledger.jsonl`, chi tiết trong API_COST.md.
- Không dùng API tạo video trả phí.
- Không tự đăng lên YouTube.
