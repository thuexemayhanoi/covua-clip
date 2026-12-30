# Giọng của kênh: Hải Đăng

Chủ repo yêu cầu ngày 30/12/2026: chọn một giọng trẻ trung hơn trong kho giọng `xalo2097`. Cùng ngày, chủ repo chốt dùng giọng này cho cả kênh cờ vua.

- **Giọng chọn:** `Hải Đăng`, nam trẻ, giọng Bắc. Trong `xalo2097` là GIONG-016 (tài xế xe số 9) và GIONG-023.
- **Máy đọc:** cùng VieNeu-TTS v3 Turbo đang dùng ở repo này (Apache-2.0), nên không chép WAV hay tải thêm mô hình.
- **Bản dùng:** giọng gốc của máy đọc, không kéo cao độ hay nhịp như GIONG-016 (GIONG-016 nâng 1,1 bán cung và nhanh hơn 6%).
- **Dùng cho:** mọi phim dài và Short mới. Là giọng mặc định (`config/default.json`, khóa `voice`), kịch bản không cần ghi giọng.
- **Không đổi:** phim và Short đã giao (Mùa 1–3, QL01–QL30) vẫn là `Thiện Minh`, kể cả khi sửa lời.
- **Chặn tên:** tên giọng không được có trong lời đọc, chữ trên hình, phụ đề, SEO. Kiểm bằng `python tts/giong.py <tệp hoặc thư mục>`.

Đo trên cùng 6 câu của Short "Chiếu hết 4 nước", mỗi câu 3 bản thu (librosa pyin, trung vị):

| Giọng | Cao độ (Hz) | Từ mỗi giây | Nhận xét |
|---|---|---|---|
| Thiện Minh, nhiệt 0,65 (giọng cũ) | 112 | 4,1 | trầm |
| **Hải Đăng, nhiệt 0,65** | **167** | **4,2** | nam trẻ, sáng tiếng |
| Trúc Ly, nhiệt 0,9 | 267 | 4,5 | nữ trẻ, phương án thay thế |
| Xuân Vĩnh, nhiệt 0,65 | 112 | 4,1 | trầm bằng giọng cũ |
| Adam, nhiệt 0,9 | 94 | 4,1 | trầm hơn giọng cũ |

Máy nghe (Whisper large-v3-turbo) nghe đúng gần hết lời của Hải Đăng ở nhiệt 0,65; ở nhiệt 0,9 sai nhiều hơn nên giữ 0,65. Tên "Carlsen" máy nghe hay chép lệch ở cả ba giọng được kiểm.

Chưa có người nghe chấm: số đo chỉ cho biết giọng cao, nhanh và rõ tới đâu.
