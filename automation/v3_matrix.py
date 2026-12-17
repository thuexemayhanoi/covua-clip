"""V3_MASTER_MATRIX.xlsx: V3 broadcast deliverables, QA scores, render benchmarks, API cost and blocked items.

Every cell comes from a file on disk (evidence/qa/*_v3.json, evidence/benchmarks/*_v3_render.json,
evidence/api_cost_ledger.jsonl, docs/v3/*.png). Nothing is typed in by hand except the BLOCKED list, which names the
reason and the evidence for each block.

    python -m automation.v3_matrix
"""
from __future__ import annotations

import datetime as dt
import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "V3_MASTER_MATRIX.xlsx"
EV = ROOT / "evidence"

DELIVERABLES = [
    ("V3_LAYOUT_A.png", "docs/v3/V3_LAYOUT_A.png", "Bố cục Imperial Gold, cùng thế cờ thật (Opera, sau 10.Nxb5)"),
    ("V3_LAYOUT_B.png", "docs/v3/V3_LAYOUT_B.png", "Bố cục Emerald Championship (được chọn theo tương phản đo được)"),
    ("V3_LAYOUT_C.png", "docs/v3/V3_LAYOUT_C.png", "Bố cục Dark Roman Cinematic"),
    ("V3_SAMPLE_60S.mp4", "out/V3_SAMPLE_60S.mp4", "Mẫu 30–60 giây ván Opera (không commit: MP4 nặng)"),
    ("V3_QA_REPORT.md", "V3_QA_REPORT.md", "Sinh từ evidence/qa/*_v3.json"),
    ("V3_BENCHMARK.md", "V3_BENCHMARK.md", "Số đo render theo lớp"),
    ("V3_MASTER_MATRIX.xlsx", "V3_MASTER_MATRIX.xlsx", "File này"),
    ("CHECKPOINT.md", "CHECKPOINT.md", "Trạng thái V3"),
]

BLOCKED = [
    ("lichess.org (API, tablebase 6–7 quân, PGN)", "Proxy mạng của môi trường chặn host", "evidence/endgame: lần gọi lỗi được ghi; dùng Syzygy 3–5 offline + Stockfish sâu"),
    ("chessgames.com", "Proxy chặn host", "Nguồn thay thế: Wikipedia (revid lưu trong historical_archive/verification)"),
    ("api.github.com (ngoài repo được cấp)", "Phiên chỉ được truy cập repo thuexemayhanoi/covua-clip", "—"),
    ("Syzygy 6 quân đầy đủ", "Chủ repo cấm tải toàn bộ", "Dùng 3–5 quân offline"),
    ("Chấm Sound Design / Vietnamese Voice bằng hình", "Giám khảo hình ảnh không nghe được âm thanh", "Điểm ghi null; chỉ có phép đo loudness và tốc độ đọc"),
]


def _load(p) -> dict:
    try:
        return json.loads(Path(p).read_text())
    except Exception:
        return {}


def build() -> dict:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    wb = Workbook()
    head = Font(bold=True, color="FFFFFF")
    fill = PatternFill("solid", fgColor="1F6B55")
    colour = {"PASS": "C6EFCE", "FAIL": "FFC7CE", "INCOMPLETE": "FFEB9C", "MISSING": "FFC7CE", "PRESENT": "C6EFCE"}

    def sheet(ws, header, rows, widths):
        ws.append(header)
        for c in ws[1]:
            c.font, c.fill = head, fill
        for r in rows:
            ws.append(r)
        for i, w in enumerate(widths):
            ws.column_dimensions[chr(65 + i)].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
                if isinstance(c.value, str) and c.value in colour:
                    c.fill = PatternFill("solid", fgColor=colour[c.value])

    qa_files = sorted(glob.glob(str(EV / "qa" / "*_v3.json")))
    qas = [_load(p) for p in qa_files]

    ws = wb.active
    ws.title = "Deliverables"
    rows = []
    for name, rel, note in DELIVERABLES:
        p = ROOT / rel
        rows.append([name, rel, "PRESENT" if p.exists() else "MISSING", round(p.stat().st_size / 1e6, 2) if p.exists() else None, note])
    sheet(ws, ["Sản phẩm", "Đường dẫn", "Trạng thái file", "MB", "Ghi chú"], rows, [24, 34, 14, 8, 70])

    ws = wb.create_sheet("QA V3")
    rows = []
    for q in qas:
        j = q.get("judge") or {}
        for k, c in (q.get("categories") or {}).items():
            rows.append([q.get("id"), q.get("verdict"), c.get("name"), c.get("score"), c.get("min", q.get("threshold")), c.get("score_source"),
                         ", ".join(f"{g}={v}" for g, v in (c.get("gates") or {}).items()),
                         "PASS" if c.get("pass") else ("—" if c.get("pass") is None else "FAIL"),
                         "; ".join((c.get("issues") or [])[:3]), j.get("model")])
    sheet(ws, ["Tập", "Kết luận", "Hạng mục", "Điểm", "Tối thiểu", "Nguồn điểm", "Phép đo", "Đạt", "Vấn đề chính", "Giám khảo"], rows,
          [8, 10, 24, 7, 9, 13, 30, 7, 90, 16])

    ws = wb.create_sheet("Benchmark")
    rows = []
    for p in sorted(glob.glob(str(EV / "benchmarks" / "*_v3_render.json"))):
        r = _load(p)
        for name, L in (r.get("layers") or {}).items():
            rows.append([r.get("ep"), name, "×".join(map(str, L.get("size", []))), L.get("frames"), L.get("workers"),
                         L.get("s_per_frame_single"), L.get("wall_s"), L.get("frames_per_s_wall")])
        c = r.get("composite") or {}
        rows.append([r.get("ep"), "composite (ffmpeg)", "1920×1080", None, None, None, c.get("wall_s"), None])
    sheet(ws, ["Tập", "Lớp", "Kích thước", "Khung", "Tiến trình", "s/khung (1 tiến trình)", "Wall s", "Khung/s wall"], rows,
          [8, 20, 12, 8, 10, 20, 10, 12])

    ws = wb.create_sheet("API cost")
    led = [json.loads(x) for x in (EV / "api_cost_ledger.jsonl").read_text().splitlines() if x.strip()]
    v3 = [e for e in led if "V3" in (e.get("label") or "")]
    rows = [[dt.datetime.fromtimestamp(e["ts"], dt.timezone.utc).strftime("%Y-%m-%d %H:%M"), e.get("label"), e.get("task"),
             e.get("model"), round(e.get("cost_usd") or 0, 6), e.get("stop_reason")] for e in v3]
    rows.append(["", "TỔNG V3", "", "", round(sum(e.get("cost_usd") or 0 for e in v3), 6), ""])
    rows.append(["", "TỔNG toàn repo (sổ chi phí)", "", "", round(sum(e.get("cost_usd") or 0 for e in led), 6), ""])
    sheet(ws, ["UTC", "Nhãn", "Việc", "Model", "USD", "stop_reason"], rows, [17, 26, 16, 18, 10, 12])

    ws = wb.create_sheet("Blocked")
    sheet(ws, ["Hạng mục", "Lý do", "Thay thế / bằng chứng"], [list(b) for b in BLOCKED], [40, 50, 70])

    wb.save(OUT)
    return {"out": str(OUT), "qa": len(qas), "v3_cost_usd": rows[-2][4]}


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False))
