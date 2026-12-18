"""All Season 01 SEO packs in one workbook (one row per episode), for the channel owner's Drive.

    python -m season01.seo_sheet          # writes WORLD_CHESS_LEGENDS_S01_SEO.xlsx

Rows are built from out/WORLD_CHESS_LEGENDS_S01/<EP>/<EP>_SEO.json (or the exported copy in
evidence/season01/delivered/<EP>/ for episodes built in a parallel session); an episode without a SEO pack yet gets a row with
its production status so the sheet always lists WCL001-WCL020.
"""
from __future__ import annotations

import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out" / "WORLD_CHESS_LEGENDS_S01"
DEST = ROOT / "WORLD_CHESS_LEGENDS_S01_SEO.xlsx"

COLS = ["Mã tập", "Trạng thái", "Ván đấu", "Thời lượng", "Tiêu đề chính", "Tiêu đề 2", "Tiêu đề 3", "Chữ thumbnail",
        "Mô tả (kèm chương)", "Chương", "Từ khóa chính", "Từ khóa liên quan", "Hashtag", "Bình luận ghim",
        "Câu hỏi tương tác"]


def rows() -> list[list]:
    sel = json.loads((ROOT / "season01" / "selection.json").read_text())
    eps = sel["episodes"] if isinstance(sel, dict) else sel
    out = []
    for e in eps:
        ep = e["ep"]
        stp = ROOT / "evidence" / "season01" / f"{ep}.json"
        st = json.loads(stp.read_text()) if stp.exists() else {}
        # episodes built in a parallel session reach this machine as their exported small files only
        src = OUT / ep if (OUT / ep / f"{ep}_SEO.json").exists() else ROOT / "evidence" / "season01" / "delivered" / ep
        seo_p = src / f"{ep}_SEO.json"
        man_p = src / f"{ep}_MANIFEST.json"
        dur = ""
        if man_p.exists():
            s = json.loads(man_p.read_text()).get("duration_s") or 0
            dur = f"{int(s // 60)}:{int(s % 60):02d}"
        game = e["game"]
        if man_p.exists():
            m = json.loads(man_p.read_text())
            game = f"{m.get('white')} – {m.get('black')} ({e['game']})"
        if not seo_p.exists():
            out.append([ep, st.get("status", "RESEARCH"), game, dur] + ["(chưa có)"] + [""] * (len(COLS) - 5))
            continue
        s = json.loads(seo_p.read_text())
        t = (s.get("titles") or []) + ["", "", ""]
        others = [x for x in t if x and x != s["main_title"]][:2] + ["", ""]
        out.append([ep, st.get("status", ""), game, dur, s["main_title"], others[0], others[1], s.get("thumbnail_text", ""),
                    s["description"], "\n".join(s.get("chapters") or []), s.get("primary_keyword", ""),
                    ", ".join(s.get("related_keywords") or []), " ".join(s.get("hashtags") or []),
                    s.get("pinned_comment", ""), s.get("engagement_question", "")])
    return out


def build() -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "SEO_YOUTUBE_S01"
    ws.append(COLS)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="1F3A2E")
    for r in rows():
        ws.append(r)
    widths = [8, 13, 34, 9, 48, 40, 40, 18, 80, 34, 22, 50, 30, 45, 45]
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "B2"
    wb.save(DEST)
    return DEST


if __name__ == "__main__":
    print(build())
