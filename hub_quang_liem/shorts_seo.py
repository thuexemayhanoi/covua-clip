"""Bộ SEO cho 30 Short trailer: SRT, JPG và JSON của từng Short, chỉ xuất khi Short đã đạt QA.

    COVUA_SEASON=QL python -m hub_quang_liem.shorts_seo QL01 QL02 ...   (bỏ trống: mọi Short đã đạt)
    python -m hub_quang_liem.shorts_seo --drive <thư mục>               gom tệp đặt tên theo số thứ tự để đưa lên Drive

Luật của chủ repo (30/12/2026): tiêu đề nào cũng mở đầu bằng "Lê Quang Liêm".
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPECS, BUILT, OUT, QA = ROOT / "hub_quang_liem/shorts", ROOT / "work/shorts_ql", ROOT / "seo/hub_quang_liem_shorts", ROOT / "evidence/hub_quang_liem/shorts"
VN = "Lê Quang Liêm"
CHUNG = ["lê quang liêm", "lê quang liêm vs carlsen", "quang liêm", "magnus carlsen", "cờ vua", "cờ vua việt nam", "đại kiện tướng việt nam", "vua cờ magnus carlsen", "cờ vua 3d", "câu đố cờ vua", "ván cờ hay", "cờ vua shorts"]
load = lambda p: json.loads(Path(p).read_text())


def title_errors(titles: dict[str, str]) -> list[str]:
    bad = [f"{c}: không mở đầu bằng {VN}: {t}" for c, t in titles.items() if not t.startswith(VN + " ")]
    bad += [f"{c}: dài {len(t)} ký tự" for c, t in titles.items() if len(t) > 70]
    return bad + [f"trùng tiêu đề: {t}" for t in set(titles.values()) if list(titles.values()).count(t) > 1]


def package(code: str) -> dict:
    sp, long, qa = load(SPECS / f"{code}.json"), load(ROOT / f"seo/hub_quang_liem/{code}/{code}.json"), load(QA / f"{code}.json")
    g = next(e for e in load(ROOT / "hub_quang_liem/games.json")["episodes"] if e["code"] == code); s = sp["seo"]
    hash_ = ["#LêQuangLiêm", "#MagnusCarlsen", "#CờVua", "#Shorts"]
    tags, n = [], 0
    for t in dict.fromkeys([*CHUNG[:2], *s["tags"], *CHUNG[2:]]):
        if (n := n + len(t) + 3) <= 480:
            tags.append(t)
    return {
        "title": s["title"],
        "description": f"{s['desc']}\n\n▶ Xem trọn ván trong phim dài trên kênh: {long['title']}\n\nTrắng: {g['white']} · Đen: {g['black']}\n{g['event_vi']}, {g['date'][:4]} · {g['format_vi']} · Kết quả {g['result']}\n\n"
                       f"Nước đi giữ đúng theo biên bản ván đấu. Đấu trường 3D là hình minh họa.\n\n{' '.join(hash_)}",
        "primary_keyword": "lê quang liêm", "keywords": tags, "tags": tags, "hashtags": hash_, "pinned_comment": f"{s['comment']} Xem trọn ván: {long['title']}",
        "thumbnail_text": f"LÊ QUANG LIÊM · {sp['titles']['hook']}",
        "metadata": {"short_code": code, "kind": "short_trailer", "related_long_video": {"code": code, "title": long["title"]}, "category": "Gaming", "category_id": "20", "language": "vi", "audio_language": "vi",
                     "caption_file": f"{code}.srt", "caption_language": "vi", "thumbnail_file": f"{code}.jpg", "video_file": f"{base(code, s['title'])}.mp4", "video_sha256": qa["sha256"],
                     "duration_seconds": round(qa["gates"]["container"]["seconds"], 2), "resolution": "1080x1920", "fps": 30, "made_for_kids": False,
                     "game": {"white": g["white"], "black": g["black"], "event": g["event_vi"], "year": int(g["date"][:4]), "format": g["format_vi"], "result": g["result"]}},
    }


def base(code: str, title: str) -> str:
    """Tên tệp trên Drive theo cách chủ repo đang đặt: số thứ tự, gạch ngang, tiêu đề."""
    return f"{code[2:]} - " + re.sub(r'[\\/:*?"<>|]+', " -", title.split(" | ")[0]).strip()


def main() -> None:
    a = sys.argv[1:]
    if bad := title_errors({p.stem: load(p)["seo"]["title"] for p in sorted(SPECS.glob("QL*.json"))}):
        raise SystemExit("\n".join(bad))
    if a[:1] == ["--drive"]:
        d = Path(a[1]); d.mkdir(parents=True, exist_ok=True)
        for p in sorted(OUT.glob("QL*/QL*.json")):
            j, c = load(p), p.stem; b = base(c, j["title"])
            if a[2:] and c not in a[2:]:
                continue
            for x, f in ((".mp4", BUILT / f"{c}.mp4"), *((q, p.with_suffix(q)) for q in (".srt", ".jpg", ".json"))):
                shutil.copy2(f, d / (b + x))
        return
    for c in a or [p.stem for p in sorted(QA.glob("QL*.json")) if load(p)["verdict"] == "PASS"]:
        if load(QA / f"{c}.json")["verdict"] != "PASS":
            raise SystemExit(f"{c}: chưa đạt QA")
        o = OUT / c; o.mkdir(parents=True, exist_ok=True)
        for x in (".srt", ".jpg"):
            shutil.copy2(BUILT / f"{c}{x}", o / f"{c}{x}")
        (o / f"{c}.json").write_text(json.dumps(package(c), ensure_ascii=False, indent=1) + "\n")
        print(c, "SEO xong")


if __name__ == "__main__":
    main()
