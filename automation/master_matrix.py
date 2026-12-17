"""MASTER_MATRIX.xlsx — production plan + live status for >= 100 long videos and >= 60 Shorts.

Rows are a PLAN until evidence exists. Status is derived only from files on disk:
  TODO          nothing produced
  IN_PROGRESS   engine record and/or analysis/script exist
  OWNER_REVIEW  rendered video passed automated QA (needs owner's visual review + manual upload)
  BLOCKED       QA failed or a dependency is missing (reason in Notes)
  PUBLISHED     only if the owner records a YouTube URL in matrix_overrides.json (never set by automation)

    python -m automation.master_matrix            # rebuild MASTER_MATRIX.xlsx at repo root
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "MASTER_MATRIX.xlsx"
OVERRIDES = ROOT / "automation" / "matrix_overrides.json"

HIST = [  # production order (EP001/SH001 = Opera); games live in chess_database/data/historical_games.pgn (public domain, pre-1930 or uncopyrightable game scores)
    ("HIST_OPERA", "Ván cờ Nhà Hát (Morphy–Công tước & Bá tước, 1858)"),
    ("HIST_IMMORTAL", "Ván cờ Bất Tử (Anderssen–Kieseritzky, 1851)"),
    ("HIST_EVERGREEN", "Ván cờ Thường Xanh (Anderssen–Dufresne, 1852)"),
    ("HIST_CENTURY", "Ván cờ Thế Kỷ (D. Byrne–Fischer, 1956)"),
    ("HIST_RETI_TARTAKOWER", "Réti–Tartakower, Vienna 1910"),
    ("HIST_LASKER_THOMAS", "Ed. Lasker–Thomas, London 1912 (vua đi bộ)"),
    ("HIST_LEGALL", "Bẫy Légal (Légal–Saint Brie, 1750)"),
]
ENVS = ["colosseum", "sunset_temple", "mountain_fortress", "desert_ruins", "night_hall"]
THEMES = [
    "Top 10 nước hy sinh của Mùa 1", "Top 10 đòn chiếu hết đẹp nhất", "Những lần thoát hiểm khó tin",
    "Tàn cuộc: khi bảng Syzygy lên tiếng", "Khai cuộc mạo hiểm: Gambit Vua", "Sicilian Najdorf dưới kính lúp engine",
    "Phong cấp và phong cấp dưới", "Ghim, xiên và đòn đôi – có bằng chứng engine", "Khi ngân sách nút thay đổi kết quả",
    "Hành trình vô địch Mùa 1", "Bảng xếp hạng & thống kê Mùa 1", "Những ván hòa căng thẳng nhất",
]


def plan_rows() -> list[dict]:
    rows = []
    n = 0

    def add(**k):
        nonlocal n
        n += 1
        k.setdefault("id", f"EP{n:03d}")
        k.setdefault("kind", "long")
        k.setdefault("format", "1920x1080 30fps")
        k.setdefault("target_min", "12-18")
        k["env"] = k.get("env") or ENVS[(n - 1) % len(ENVS)]
        rows.append(k)

    for gid, title in HIST:
        add(series="Kinh điển lịch sử", source=gid, source_type="PGN lịch sử (phạm vi công cộng)", theme=title, mode="historical")
    for r in range(1, 8):
        for board in range(1, 9):
            add(series="Mùa 1 – Swiss", source=f"S1R{r:02d}G{board:02d}", source_type="Engine record (tự tạo)",
                theme=f"Vòng {r}, bàn {board}", mode="fast", selection="chọn bởi Game Selection Engine nếu điểm ≥ ngưỡng")
    for stage, k in (("Tứ kết", 4), ("Bán kết", 2), ("Tranh hạng ba", 1), ("Chung kết", 1)):
        for i in range(1, k + 1):
            add(series="Mùa 1 – Knockout", source=f"S1-KO-{stage}-{i}", source_type="Engine record (tự tạo)",
                theme=f"{stage} {i}", mode="titan" if stage == "Chung kết" else "master")
    for t in THEMES:
        add(series="Chuyên đề", source="tổng hợp Mùa 1", source_type="Engine records + phân tích", theme=t, mode="analysis")
    r = 1
    while n < 100:
        add(series="Mùa 2 – Round robin (đề xuất)", source=f"S2-RR-{r:02d}", source_type="Engine record (tự tạo)",
            theme=f"Mùa 2 lượt {r}", mode="rapid")
        r += 1
    for i in range(1, 61):
        rows.append({"id": f"SH{i:03d}", "kind": "short", "format": "1080x1920 30fps", "target_min": "0:40-0:60",
                     "series": "Shorts – khoảnh khắc", "source": "Mùa 1 (key moment #%d)" % i if i > 7 else HIST[i - 1][0],
                     "source_type": "Key moment từ selection.py", "theme": "Khoảnh khắc quyết định" if i > 7 else HIST[i - 1][1],
                     "mode": "clip", "env": ENVS[(i - 1) % len(ENVS)]})
    rows.append({"id": "TRAILER01", "kind": "trailer", "format": "1920x1080 30fps", "target_min": "0:45-1:00",
                 "series": "Kênh", "source": "đa nguồn", "source_type": "Engine records", "theme": "Trailer kênh Đấu Trường Cờ Vua 3D",
                 "mode": "trailer", "env": "colosseum"})
    return rows


def evidence(row: dict) -> dict:
    """Derive status strictly from artifacts on disk."""
    ep_dir = ROOT / "work" / "episodes" / row["id"]
    qa = ROOT / "evidence" / "qa" / f"{row['id']}.json"
    ev = {"record": None, "analysis": None, "script": None, "tts": None, "render": None, "qa": None, "notes": ""}
    meta = {}
    if (ep_dir / "plan_info.json").exists():
        meta = json.loads((ep_dir / "plan_info.json").read_text())
    src = meta.get("game_id") or row.get("source")
    if src and (ROOT / "evidence" / "games" / f"{src}.json").exists():
        ev["record"] = "yes"
    elif src and src.startswith("HIST_"):
        ev["record"] = "PGN"
    if src and (ROOT / "evidence" / "analysis" / f"{src}.json").exists():
        ev["analysis"] = "yes"
    if (ep_dir / "script.json").exists():
        sc = json.loads((ep_dir / "script.json").read_text())
        ev["script"] = f"{len(sc.get('lines', []))} câu ({sc.get('source', '?')})"
    if (ep_dir / "tts").exists():
        ev["tts"] = f"{len(list((ep_dir / 'tts').glob('*.wav')))} wav"
    for cand in (ROOT / "out" / f"{row['id']}.mp4",):
        if cand.exists():
            ev["render"] = cand.relative_to(ROOT).as_posix()
    if qa.exists():
        q = json.loads(qa.read_text())
        ev["qa"] = q.get("verdict")
        if q.get("failed"):
            ev["notes"] = "QA fail: " + ", ".join(q["failed"])
    if (ep_dir / "youtube.json").exists():
        ev["yt_title"] = json.loads((ep_dir / "youtube.json").read_text()).get("title")
    if ev["qa"] == "PASS":
        status = "OWNER_REVIEW"
    elif ev["qa"] == "FAIL":
        status = "BLOCKED"
    elif any(ev[k] for k in ("script", "tts", "render")):
        status = "IN_PROGRESS"
    else:
        # a game record or analysis is source material, not video work: the row stays TODO
        status = "TODO"
        if ev["analysis"] or ev["record"] == "yes":
            ev["notes"] = (ev["notes"] + "; " if ev["notes"] else "") + "nguồn sẵn sàng"
    ev["status"] = status
    return ev


def build() -> dict:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    overrides = json.loads(OVERRIDES.read_text()) if OVERRIDES.exists() else {}
    rows = plan_rows()
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    wb = Workbook()
    ws = wb.active
    ws.title = "Matrix"
    cols = ["ID", "Loại", "Định dạng", "Thời lượng mục tiêu", "Series", "Nguồn ván", "Loại nguồn / giấy phép", "Chủ đề / Hook",
            "Chế độ engine", "Môi trường 3D", "Record", "Phân tích", "Kịch bản", "TTS", "Render", "QA", "Tiêu đề YouTube",
            "Trạng thái", "Owner Gate", "YouTube URL (chủ kênh nhập)", "Ghi chú", "Cập nhật"]
    ws.append(cols)
    fills = {"TODO": "FFEFEFEF", "IN_PROGRESS": "FFFFF2CC", "OWNER_REVIEW": "FFD9EAD3", "BLOCKED": "FFF4CCCC", "PUBLISHED": "FFB6D7A8"}
    counts: dict[str, int] = {}
    for r in rows:
        ev = evidence(r)
        ov = overrides.get(r["id"], {})
        status = "PUBLISHED" if ov.get("youtube_url") else ev["status"]
        gate = "Duyệt hình + đăng thủ công" if status == "OWNER_REVIEW" else ("Cần quyết định" if status == "BLOCKED" else "")
        counts[status] = counts.get(status, 0) + 1
        ws.append([r["id"], r["kind"], r["format"], r["target_min"], r["series"], r["source"], r["source_type"], r["theme"],
                   r["mode"], r["env"], ev["record"], ev["analysis"], ev["script"], ev["tts"], ev["render"], ev["qa"],
                   ev.get("yt_title"), status, gate, ov.get("youtube_url", ""), (ev["notes"] + " " + r.get("selection", "")).strip(), now])
        ws.cell(ws.max_row, cols.index("Trạng thái") + 1).fill = PatternFill("solid", fgColor=fills[status])
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFFFF")
        c.fill = PatternFill("solid", fgColor="FF4B2E83")
        c.alignment = Alignment(wrap_text=True, vertical="center")
    widths = [10, 8, 15, 12, 24, 22, 28, 40, 12, 18, 9, 9, 18, 9, 22, 8, 40, 14, 22, 28, 30, 18]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions

    s = wb.create_sheet("Tổng quan")
    s.append(["Chỉ số", "Giá trị"])
    s.append(["Video dài (kế hoạch)", sum(1 for r in rows if r["kind"] == "long")])
    s.append(["Shorts (kế hoạch)", sum(1 for r in rows if r["kind"] == "short")])
    s.append(["Trailer", sum(1 for r in rows if r["kind"] == "trailer")])
    for k in ("TODO", "IN_PROGRESS", "OWNER_REVIEW", "BLOCKED", "PUBLISHED"):
        s.append([f"Trạng thái {k}", counts.get(k, 0)])
    s.append(["Cập nhật", now])
    s.append(["Quy tắc", "Trạng thái suy ra từ file bằng chứng; PUBLISHED chỉ khi chủ kênh nhập URL. Tự động hoá không đăng YouTube."])
    for c in s[1]:
        c.font = Font(bold=True)
    s.column_dimensions["A"].width = 26
    s.column_dimensions["B"].width = 90

    leg = wb.create_sheet("Chú thích")
    for line in [
        ["Trạng thái", "Ý nghĩa"],
        ["TODO", "Chưa có sản phẩm"],
        ["IN_PROGRESS", "Đã có record/phân tích/kịch bản/TTS nhưng chưa có video QA"],
        ["OWNER_REVIEW", "Video đã qua QA tự động — chờ chủ kênh xem và tự đăng"],
        ["BLOCKED", "QA thất bại hoặc thiếu phụ thuộc (xem Ghi chú)"],
        ["PUBLISHED", "Chủ kênh đã nhập URL YouTube vào automation/matrix_overrides.json"],
        ["Nguồn lịch sử", "Ván đấu trước 1930 / biên bản nước đi không thuộc đối tượng bản quyền; không chép bình luận sách"],
        ["Kỳ thủ ảo", "16 kỳ thủ cùng một engine Stockfish 19; chỉ khác repertoire khai cuộc và ngân sách nút"],
    ]:
        leg.append(line)
    leg.column_dimensions["A"].width = 18
    leg.column_dimensions["B"].width = 100
    wb.save(OUT)
    return {"out": str(OUT.relative_to(ROOT)), "rows": len(rows), "long": sum(1 for r in rows if r["kind"] == "long"),
            "short": sum(1 for r in rows if r["kind"] == "short"), "status": counts}


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False))
