"""Giọng của kênh và chốt chặn tên giọng. Chỉ dùng thư viện chuẩn vì chạy cả trong venv của máy đọc.

GIONG_KENH (config/default.json, khóa "voice") là giọng của mọi phim, Short mới. Tên giọng chỉ là cấu hình: không được có
trong lời đọc, chữ trên hình, phụ đề hay SEO. `python tts/giong.py <tệp hoặc thư mục>...` kiểm tay, sai thì thoát mã 1."""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GIONG_KENH = json.loads((ROOT / "config" / "default.json").read_text(encoding="utf-8"))["voice"]
GIONG_CU = "Thiện Minh"                                         # phim đã giao trước 30/12/2026
DA_GIAO = re.compile(r"(?:QL\d\d|WCL0(?:[0-4]\d|50))(?!\d)")    # loạt Lê Quang Liêm, Mùa 1 và Mùa 2
KHOA_CAU_HINH = {"giong", "voice", "tts", "preset"}             # ô kỹ thuật, không ai nghe hay thấy
# "hai dang" không dấu phải đứng riêng, để không bắt nhầm "hai đang" hay "Thai dangerous"
TEN = re.compile(r"hải[\W_]*đăng|\bhai[\W_]*dang\b")


def giong_cho(code: str, manifest: Path | None = None) -> str:
    """Giọng của một tập: tập đã thu dở hay đã giao giữ giọng cũ để không lẫn hai giọng, còn lại dùng giọng kênh."""
    if manifest and manifest.exists():
        for x in json.loads(manifest.read_text(encoding="utf-8")).values():
            if x.get("voice"):
                return x["voice"]
    return GIONG_CU if DA_GIAO.match(code) else GIONG_KENH


def co_ten(text: str) -> bool:
    return bool(TEN.search(unicodedata.normalize("NFC", text).casefold()))


def lo_ten(x, cho: str = "") -> list[str]:
    """Mọi chỗ có tên giọng trong một kịch bản (chuỗi, danh sách, dict lồng nhau), trừ ô cấu hình giọng."""
    if isinstance(x, str):
        return [f"{cho}: {x}" if cho else x] if co_ten(x) else []
    if isinstance(x, dict):
        return [q for k, v in x.items() if not (k in KHOA_CAU_HINH and isinstance(v, str)) for q in lo_ten(v, f"{cho}.{k}" if cho else str(k))]
    if isinstance(x, (list, tuple)):
        return [q for i, v in enumerate(x) for q in lo_ten(v, f"{cho}[{i}]")]
    return []


def main() -> None:
    bad = []
    for a in map(Path, sys.argv[1:]):
        for p in sorted(a.rglob("*")) if a.is_dir() else [a]:
            if p.suffix in (".json", ".srt", ".vtt", ".txt"):
                t = p.read_text(encoding="utf-8")
                bad += [f"{p}: {q}" for q in lo_ten(json.loads(t) if p.suffix == ".json" else t.splitlines())]
    print("\n".join(bad) or "ổn: không có tên giọng"); raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
