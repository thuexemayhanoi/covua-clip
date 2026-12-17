# character_library
Mã dựng nhân vật nằm ở `web/arena/js/characters.js` và `web/arena/js/rig.js`. Thông số nhân vật xem CHARACTER_BIBLE.md.

Xuất thư viện bằng lệnh `node renderer/capture.mjs library --out character_library/build/`. Lệnh tạo ra:
- 12 tệp GLB (skinned, kèm clip). Thư mục `build/` không commit vì là sản phẩm build.
- `manifest.json` gồm asset_id, sha256, số byte, tam giác theo LOD, clip và giấy phép. Tệp này được commit để đối chiếu.
