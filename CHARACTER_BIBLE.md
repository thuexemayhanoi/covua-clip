# CHARACTER BIBLE — Đấu Trường Cờ Vua 3D

Bộ nhân vật gồm 12 mẫu, mỗi phe 6 mẫu. Tất cả được dựng thủ tục bằng mã trong `web/arena/js/characters.js` trên rig ở `web/arena/js/rig.js`. Không dùng mô hình, texture hay âm thanh lấy từ game hoặc thương hiệu nào; chất liệu là các khối hình học tham số do repo này tự tạo (xem LICENSE_REGISTER.md).

> Ô 3D bên trái của phim dài và mở màn 10 giây dùng đạo quân trung cổ riêng trong `web/arena/js/medieval.js` (cùng bộ xương, có vũ khí và đòn đánh riêng). Bảng dưới đây là bộ nhân vật của Shorts và các góc quay cận cũ.

## Phe và bảng màu

| Phe | Tên bảng màu | primary | secondary | cloth | cape | glow |
|---|---|---|---|---|---|---|
| Trắng | Imperial Gold | vàng `#c9952e` (kim loại) | bạc `#c9ced6` | ngà `#e6d8b4` | áo choàng đỏ `#a3191c` | `#ffc860` |
| Đen | Obsidian Bronze | thép đen `#34373e` | đồng `#9a6232` | tím thẫm `#4a1a68` | áo choàng tối `#1d0f2a` | `#b46cff` |

Nhận diện phe có ba lớp, nên vẫn phân biệt được khi thu nhỏ thành Shorts 9:16:
1. Màu kim loại khác nhau: vàng/bạc với thép đen/đồng.
2. Màu áo choàng khác nhau.
3. Đế tròn dưới chân mỗi quân có vòng phát sáng theo màu phe.

## 12 mẫu nhân vật

| Loại | Tên (vi) | Tên (en) | Chiều cao trên bàn (ô = 1.0) | Silhouette chính | Vũ khí / đạo cụ |
|---|---|---|---|---|---|
| Tốt (p) | Lính Lê Dương | Legionary | 0.86 | mũ galea có chỏm, lorica | gladius, khiên scutum |
| Mã (n) | Kỵ Binh | Equestrian | 1.18 | ngựa phủ áo giáp vải + kỵ sĩ ngồi | thương kỵ binh, khiên tròn |
| Tượng (b) | Tư Tế Chiêm Tinh | Augur | 1.12 | áo choàng dài, mũ mitre cao | gậy phép có quả cầu |
| Xe (r) | Hộ Vệ Tháp Thành | Tower Guardian | 1.08 | mũ trụ lớn có răng cưa, tháp trên lưng | búa chiến |
| Hậu (q) | Nữ Hoàng Chiến Binh | War Empress | 1.22 | vương miện gai, áo choàng | giáo dài |
| Vua (k) | Hoàng Đế | Emperor | 1.32 | vương miện chữ thập, áo choàng | kiếm, khiên tròn |

Mỗi loại quân có một silhouette riêng, nên người xem nhận ra loại quân mà không cần màu: Xe có tháp, Tượng có mitre, Hậu có vương miện gai, Vua có chữ thập, Mã có ngựa. Thứ tự chiều cao trên bàn giữ tương quan của bộ cờ Staunton (Vua cao nhất), để góc top-down vẫn đọc được thế cờ.

## Kỹ thuật

- **Rig người `HUMANOID`:** 22 xương: root, hips, spine, chest, neck, head, shoulder/upperarm/forearm/hand trái và phải, thigh/shin/foot trái và phải, cape.1, cape.2.
- **Rig Mã `HORSE_RIDER`:**
  - Ngựa: horse.body, neck, head, tail, 4 chân × 2 đốt.
  - Kỵ sĩ: gắn vào saddle, dùng hệ xương người.
- **Skinning:** mỗi đỉnh mang skinIndex/skinWeight. Chi tay chân dùng trọng số pha giữa hai xương (`addWeighted`).
  - Lưới được gộp theo slot vật liệu thành một `SkinnedMesh` có groups, khoảng 6 draw call mỗi nhân vật.
- **LOD:** 3 mức chi tiết, 1.0 / 0.55 / 0.32 theo khoảng cách 0 / 11 / 22 m (`LOD_LEVELS`). Số tam giác từng mức ghi trong manifest.
- **Asset ID và checksum:** `node renderer/capture.mjs library --out character_library/build/` xuất 12 GLB kèm `character_library/manifest.json`.
  - Manifest gồm asset_id dạng `CHR-W-LEGIONARY-001`, sha256, số byte, tam giác từng LOD, danh sách clip và giấy phép.
  - GLB không commit vì là sản phẩm build; manifest được commit để đối chiếu checksum.
- **Hiệu ứng tan biến khi bị ăn:** vật liệu dùng `alphaHash`, không cần sắp xếp trong suốt. Quân tan dần, phát sáng màu phe rồi bụi rơi. Không có máu me.

## Quy tắc nội dung

- Không bạo lực máu me. Đòn đánh trúng tạo tia lửa và bụi; quân thua quỳ gục rồi tan biến thành ánh sáng.
- Không mô phỏng nhân vật có bản quyền như Assassin's Creed, Battle Chess hay Total War, và không dùng logo thật.
- Tên 16 kỳ thủ ảo nằm ở `tournament/players.py`. Họ cùng là một engine, chỉ khác repertoire và ngân sách nút. Không gán tính cách AI khác nhau.
