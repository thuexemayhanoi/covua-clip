"""YouTube metadata (title, description, tags, chapters, thumbnail text) for an episode.

Grounded on engine facts only: no Elo claims, no claim that the 16 fictional players are different
intelligences (they are the same engine with different opening repertoires / search budgets).
Uses the cheap model (Haiku) through the budgeted client; falls back to a deterministic template
when the API is unavailable. Never uploads anything (upload stays a manual owner step).

    python -m youtube_seo.seo --episode work/episodes/EP001 [--kind long|short]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SYSTEM = (
    "Bạn viết metadata YouTube tiếng Việt cho kênh 'Đấu Trường Cờ Vua 3D' (video cờ vua dựng 3D, lời bình tiếng Việt). "
    "Quy tắc: chỉ dùng dữ kiện trong FACTS; không bịa Elo, không nói kỳ thủ ảo là người thật hay là các AI khác nhau; "
    "nói rõ nước đi do engine Stockfish chơi/phân tích; không giật tít sai sự thật; không emoji quá 2; "
    "tiêu đề <= 90 ký tự, có từ khoá chính đầu câu; mô tả 900-1500 ký tự gồm tóm tắt, chương (chapters) đã cho, "
    "ghi chú phương pháp (engine, phân tích), lời mời bình luận; tags 15-25 cụm, không trùng lặp."
)
SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "alt_titles": {"type": "array", "items": {"type": "string"}},
        "description": {"type": "string"},
        "tags": {"type": "array", "items": {"type": "string"}},
        "hashtags": {"type": "array", "items": {"type": "string"}},
        "thumbnail_text": {"type": "string"},
        "pinned_comment": {"type": "string"},
    },
    "required": ["title", "alt_titles", "description", "tags", "hashtags", "thumbnail_text", "pinned_comment"],
    "additionalProperties": False,
}


def _fmt(t: float) -> str:
    t = int(round(t))
    return f"{t // 3600}:{t // 60 % 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def chapters(ep: dict, max_n: int = 12) -> list[tuple[float, str]]:
    """Chapters at narration anchors of decisive moments; first chapter must be 0:00 (YouTube rule)."""
    out = [(0.0, "Mở đầu")]
    dec = [p for p in ep["plies"] if p.get("t0", -1) >= 0 and p.get("decisive")]
    for p in dec[: max_n - 2]:
        if p["t0"] - out[-1][0] >= 15:
            out.append((p["t0"], f"Nước {(p['ply'] + 1) // 2}{'' if p['color'] == 'w' else '...'} {p['san']}"))
    end = ep["duration"] - 6
    if end - out[-1][0] >= 15:
        out.append((end, "Kết quả và tổng kết"))
    return out


def facts(ep_dir: Path) -> dict:
    ep = json.loads((ep_dir / "episode.json").read_text())
    info = json.loads((ep_dir / "plan_info.json").read_text()) if (ep_dir / "plan_info.json").exists() else {}
    script = json.loads((ep_dir / "script.json").read_text()) if (ep_dir / "script.json").exists() else {}
    hud = ep.get("hud", {})
    return {
        "event": ep.get("event") or hud.get("event"), "title_card": info.get("title"), "subtitle": info.get("subtitle"),
        "white": (hud.get("white") or {}).get("name"), "black": (hud.get("black") or {}).get("name"), "result": info.get("result") or ep.get("result"),
        "env": ep.get("env"), "duration_s": round(ep["duration"]), "plies": len([p for p in ep["plies"] if p.get("t0", -1) >= 0]),
        "key_moments": info.get("key_moments", [])[:8],
        "chapters": [f"{_fmt(t)} {n}" for t, n in chapters(ep)],
        "narration_excerpt": " ".join(l.get("text", "") for l in script.get("lines", [])[:6])[:1200],
        "engine": "Stockfish 19 (NNUE), phân tích MultiPV; lời bình viết từ dữ kiện engine",
    }


def template(f: dict, kind: str) -> dict:
    w, b = f.get("white") or "Trắng", f.get("black") or "Đen"
    title = f"Cờ Vua 3D: {w} vs {b} – {f.get('title_card') or 'Trận đấu kịch tính'}"[:90]
    desc = (f"{f.get('title_card') or ''}\n{f.get('subtitle') or ''}\n\n"
            f"Trận đấu được dựng 3D tại {f.get('env')}. Nước đi do engine Stockfish chơi và phân tích; "
            f"lời bình tiếng Việt dựa trên dữ kiện engine.\n\nChương:\n" + "\n".join(f["chapters"]) +
            "\n\nBạn thấy nước đi nào hay nhất? Bình luận bên dưới!")
    tags = ["cờ vua", "cờ vua 3D", "chess", "stockfish", "phân tích cờ vua", "đấu trường cờ vua", "chess 3d",
            "cờ vua hay", "chiếu hết", "khai cuộc", w, b]
    return {"title": title, "alt_titles": [], "description": desc, "tags": tags, "hashtags": ["#covua", "#chess", "#shorts"] if kind == "short" else ["#covua", "#chess"],
            "thumbnail_text": "NƯỚC ĐI ĐỊNH MỆNH", "pinned_comment": "Bạn sẽ đi nước nào ở thời điểm quyết định?", "source": "template"}


def generate(ep_dir: Path, kind: str = "long") -> dict:
    f = facts(ep_dir)
    try:
        from commentary import claude_client as cc
        data, r = cc.ask_json("seo", SYSTEM, "FACTS:\n" + json.dumps(f, ensure_ascii=False, indent=1) +
                              f"\n\nLoại video: {'YouTube Shorts dọc 9:16, dưới 60 giây' if kind == 'short' else 'video dài 16:9'}.",
                              SCHEMA, max_tokens=8000, effort="low", label=f"seo:{ep_dir.name}")
        data["source"] = r.model
        data["cost_usd"] = r.cost_usd
    except Exception as e:  # API unavailable / budget -> deterministic template
        data = template(f, kind)
        data["fallback_reason"] = type(e).__name__
    # enforce hard rules regardless of source
    if "Elo" in data["title"] or "Elo" in data["description"]:
        data = template(f, kind) | {"fallback_reason": "elo_claim_blocked"}
    if kind == "long" and "0:00" not in data["description"]:
        data["description"] += "\n\nChương:\n" + "\n".join(f["chapters"])
    data["title"] = data["title"][:100]
    data["tags"] = list(dict.fromkeys(t.strip() for t in data["tags"] if t.strip()))[:30]
    data["chapters"] = f["chapters"]
    (ep_dir / "youtube.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
    return data


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True, help="episode work dir")
    ap.add_argument("--kind", default="long", choices=["long", "short", "trailer"])
    a = ap.parse_args()
    d = generate(Path(a.episode), a.kind)
    print(json.dumps({"title": d["title"], "source": d.get("source"), "tags": len(d["tags"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
