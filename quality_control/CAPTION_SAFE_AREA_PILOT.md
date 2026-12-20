# QA vùng an toàn phụ đề Cờ Vua 3D

Điểm xuất phát: `claude/affectionate-turing-kvsaek` commit `b38c7cc`. Mượn ý kiểm nhãn hai tỷ lệ từ Explainer Video, hiện thực riêng không lấy tài sản/footage. Canvas đo chữ và nét viền tại thời điểm vẽ. Đưa vào báo cáo riêng `caption_safe_area_diagnostic` (arena) hoặc `safe_area_diagnostic` (broadcast V3). Không thay layout, phụ đề, Stockfish, mũi tên bàn cờ, thời điểm hiện đáp án hay cổng release.

```sh
node --test web/shared/text-safe.test.mjs
python -m py_compile quality_control/qa.py quality_control/qa_v3.py quality_control/text_safe.py
```

Đã chạy fixture ngang/dọc: nhận ra chữ cắt, nhãn ngoài vùng và dòng bị bỏ. Không có dữ liệu render thật tại lúc tích hợp; vẫn cần kiểm video pilot. Ngưỡng là quy ước của repo, không phải bảo đảm giao diện từng thiết bị.
