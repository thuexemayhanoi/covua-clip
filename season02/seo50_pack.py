"""Build the publish-ready SEO pack for all 50 episodes (S01 WCL001-020 + S02 WCL021-050).

Each episode = one complete video of one historical game (S01 videos were only *sent* in 2-3 cut
pieces because of the chat upload limit; the SEO, chapters and subtitles cover the full video).
Output: work/seo50/{SRT,THUMBNAIL,SEO_JSON}/ + index.json. Internal episode codes are removed
from titles, descriptions and hashtags (kept only as metadata.episode_code).
"""
import json, os, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work" / "seo50"
SERIES = "HUYỀN THOẠI KỲ ĐÀI THẾ GIỚI"


def src_dir(n: int) -> Path:
    e = f"WCL{n:03d}"
    if n <= 20:
        return ROOT / f"evidence/season01/delivered/{e}"
    for d in (ROOT / f"out/WORLD_CHESS_LEGENDS_S02/{e}", ROOT / f"evidence/season02/delivered/{e}"):
        if (d / f"{e}_SEO.json").exists():
            return d
    raise FileNotFoundError(e)


def legends() -> dict:
    g = {}
    for p in ("chess_database/world_championship/legends.json", "chess_database/season02/legends.json"):
        d = json.load(open(ROOT / p))
        for x in (d["games"] if isinstance(d, dict) else d):
            g[x["id"]] = x
    return g


def clean(s: str, n: int) -> str:
    s = re.sub(r"\bTập\s+WCL\d{3}\b", f"Tập {n}", s)
    s = re.sub(r"\s*\|\s*WCL\d{3}\b", "", s)
    s = re.sub(r"^\s*WCL\d{3}\s*[|:\-–]?\s*", "", s)
    s = re.sub(r"\s*#?WCL\d{3}\b", "", s)
    return s.strip()


def mmss(sec: float) -> str:
    sec = int(round(sec)); h, r = divmod(sec, 3600); m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def main() -> None:
    sel = {x["ep"]: x["game"] for p in ("season01/selection.json", "season02/selection.json")
           for x in json.load(open(ROOT / p))["episodes"]}
    G = legends()
    for sub in ("SRT", "THUMBNAIL", "SEO_JSON"):
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    index = []
    for n in range(1, 51):
        e = f"WCL{n:03d}"; d = src_dir(n)
        seo = json.load(open(d / f"{e}_SEO.json"))
        man = json.load(open(d / f"{e}_MANIFEST.json"))
        gid = sel[e]; g = G[gid]
        assert man.get("game") in (None, gid), (e, man.get("game"), gid)
        dur = float(man.get("duration_s") or 0)
        titles = [clean(t, n) for t in seo["titles"]]
        main_title = clean(seo["main_title"], n)
        if len(main_title) > 100:
            print("WARN title >100", e, len(main_title), file=sys.stderr)
        hashtags = [h for h in seo["hashtags"] if not re.search(r"WCL\d{3}", h)]
        if not any(h.startswith("#HuyenThoaiKyDai") for h in hashtags):
            hashtags.append("#HuyenThoaiKyDai")
        out = {
            "episode_no": n,
            "season": 1 if n <= 20 else 2,
            "series": SERIES,
            "main_title": main_title,
            "titles": titles,
            "description": clean(seo["description"], n),
            "primary_keyword": seo["primary_keyword"],
            "related_keywords": seo["related_keywords"],
            "hashtags": hashtags,
            "youtube_tags": list(dict.fromkeys([seo["primary_keyword"], *seo["related_keywords"]])),
            "chapters": seo["chapters"],
            "pinned_comment": clean(seo.get("pinned_comment", ""), n),
            "engagement_question": seo.get("engagement_question", ""),
            "thumbnail_text": seo.get("thumbnail_text", ""),
            "metadata": {
                "episode_code": e,
                "game_id": gid,
                "white": g.get("white"), "black": g.get("black"),
                "result": g.get("result"), "eco": g.get("eco"),
                "event": g.get("event"), "event_vi": g.get("event_vi"),
                "year": g.get("year"), "site": g.get("site"),
                "round_or_game": g.get("game_no") or g.get("round"),
                "plies": g.get("plies"),
                "full_video": True,
                "one_video_per_game": True,
                "duration_s": round(dur, 2), "duration": mmss(dur),
                "resolution": "1920x1080", "fps": 30, "language": "vi",
                "youtube_category": "Thể thao (17)",
                "made_for_kids": False,
                "subtitle_file": f"{e}_SUBTITLE.srt",
                "thumbnail_file": f"{e}_THUMBNAIL.jpg",
                "seo_written_by": seo.get("model"),
                "status": "REVIEW",
                "copyright_cvw1": "PENDING_MARK",
            },
        }
        json.dump(out, open(OUT / "SEO_JSON" / f"{e}_SEO.json", "w"), ensure_ascii=False, indent=2)
        shutil.copyfile(d / f"{e}_SUBTITLE.srt", OUT / "SRT" / f"{e}_SUBTITLE.srt")
        shutil.copyfile(d / f"{e}_THUMBNAIL.jpg", OUT / "THUMBNAIL" / f"{e}_THUMBNAIL.jpg")
        index.append({"n": n, "ep": e, "title": main_title, "duration": mmss(dur),
                      "white": g.get("white"), "black": g.get("black"), "year": g.get("year"),
                      "event_vi": g.get("event_vi"), "result": g.get("result"),
                      "primary_keyword": seo["primary_keyword"], "hashtags": " ".join(hashtags)})
    json.dump(index, open(OUT / "index.json", "w"), ensure_ascii=False, indent=1)
    leak = [p.name for p in (OUT / "SEO_JSON").glob("*.json")
            if re.search(r"WCL\d{3}", json.dumps({k: v for k, v in json.load(open(p)).items() if k != "metadata"}, ensure_ascii=False))]
    print("built", len(index), "episodes; code leaks:", leak)


if __name__ == "__main__":
    main()
