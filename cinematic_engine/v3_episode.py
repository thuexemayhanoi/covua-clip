"""One V3 broadcast episode from a game: commentary (Claude, validated), Vietnamese TTS, episode timing and the V3
layer plans (timeline, UI, battle). Rendering and QA are separate steps (v3_render, qa_v3).

    python -m cinematic_engine.v3_episode --ep V3EP001            # entry from cinematic_engine/v3_episodes.json
    python -m cinematic_engine.v3_render --ep V3EP001 --workers 4
    python -m quality_control.qa_v3 --ep V3EP001 --game HIST_OPERA

Every stage writes to work/episodes/<EP>/ and is reused on a rerun (the script is kept once written, TTS takes are
cached by text hash), so an interrupted run continues where it stopped and costs no second API call.
Historical facts reach the writer only from historical_archive/verification/<GAME>.json (verified entries), and
the on-screen match card only from the entry's meta, whose every line cites that record.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from cinematic_engine import broadcast as B
from cinematic_engine import produce as P

ROOT = Path(__file__).resolve().parents[1]
CONF = ROOT / "cinematic_engine" / "v3_episodes.json"

STYLE = ("PHONG CÁCH V3: câu ngắn 6-16 chữ (TTS đọc), giải thích Ý ĐỒ của nước đi (vì sao mạnh, vì sao yếu, đe dọa gì), "
         "không đọc lại nước đi khô kiểu 'Xe vào cột d'; tiếng Việt tự nhiên như bình luận viên truyền hình; "
         "không viết ký hiệu cờ, không số thập phân, không ký hiệu phần trăm, không nhắc Elo.")


def verified_facts(game_id: str) -> list[str]:
    p = ROOT / "historical_archive" / "verification" / f"{game_id}.json"
    if not p.exists():
        return []
    v = json.loads(p.read_text())
    if v.get("verification_level") != "two_sources_identical":
        return []
    return [f.get("vi") or f.get("claim") for f in v.get("facts", []) if f.get("verified") and f.get("kind") != "site"]


def style_note(entry: dict) -> str:
    parts = [STYLE]
    facts = verified_facts(entry["game"])
    if facts:
        parts.append("DỮ KIỆN LỊCH SỬ ĐÃ XÁC MINH (hai nguồn khớp nhau) - chỉ được dùng các câu này, không thêm dữ kiện, "
                     "năm, địa danh hay giai thoại nào khác:\n" + "\n".join(f"- {f}" for f in facts))
    else:
        parts.append("Không có dữ kiện lịch sử nào được phép dùng ngoài biên bản ván và số liệu engine.")
    if entry.get("note"):
        parts.append(entry["note"])
    return "\n".join(parts)


def run(ep_id: str) -> dict:
    entry = json.loads(CONF.read_text())[ep_id]
    info = P.produce(entry["game"], ep_id=ep_id, plies=tuple(entry["plies"]) if entry.get("plies") else None,
                     target_words=entry["words"], env=entry["env"], event=entry.get("event", ""),
                     title=entry.get("title", ""), subtitle=entry.get("subtitle", ""), style_note=style_note(entry),
                     k_moments=entry.get("moments", 6), pacing=entry.get("pacing"), think=entry.get("think"))
    ep_dir = P.WORK / ep_id
    meta = dict(entry["meta"], env3d=entry["env3d"])
    (ep_dir / "v3").mkdir(parents=True, exist_ok=True)
    (ep_dir / "v3" / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    built = B.build(ep_dir, entry["game"], meta, theme=entry.get("theme", "emerald"), ui_version=entry.get("ui_version", "3"))
    return {"ep": ep_id, "game": entry["game"], "duration_s": info["duration_s"], "lines": info["lines"],
            "words": info["words"], "script_source": info["source"], "issues_final": info["issues_final"], **built}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True)
    a = ap.parse_args()
    print(json.dumps(run(a.ep), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
