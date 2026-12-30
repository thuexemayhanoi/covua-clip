"""WORLD_CHESS_LEGENDS_S01_MASTER_MATRIX.xlsx — built only from evidence (never edited by hand).

    python -m season01.matrix
"""
from __future__ import annotations

import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from season01 import run as R

ROOT = R.ROOT
OUT = ROOT / "WORLD_CHESS_LEGENDS_S01_MASTER_MATRIX.xlsx"
SHEETS = ["01_DASHBOARD", "02_EPISODES_20", "03_HISTORICAL_SOURCES", "04_PGN_VERIFICATION", "05_STOCKFISH_ANALYSIS",
          "06_COMMENTARY", "07_VOICE_TTS", "08_RENDER_QUEUE", "09_QA_RESULTS", "10_SEO_YOUTUBE", "11_COPYRIGHT",
          "12_API_COST", "13_ERROR_LOG", "14_DELIVERY", "15_CHECKPOINT"]


def _j(p: Path) -> dict:
    return json.loads(p.read_text()) if p.exists() else {}


def _res(st: dict, k: str) -> dict:
    return (st.get("stages", {}).get(k) or {}).get("result") or {}


def _wall(st: dict, k: str):
    return (st.get("stages", {}).get(k) or {}).get("wall_s")


def build() -> Path:
    wb = Workbook()
    wb.remove(wb.active)
    ws = {n: wb.create_sheet(n) for n in SHEETS}
    rows = {n: [] for n in SHEETS}
    eps = R.episodes()
    ledger = [json.loads(x) for x in (ROOT / "evidence" / "api_cost_ledger.jsonl").read_text().splitlines() if x.strip()]
    status_count: dict[str, int] = {}
    total_dur = 0.0
    for e in eps:
        ep, gid = e["ep"], e["game"]
        st = R.load_state(ep)
        g = R.LEGENDS[gid]
        c = R.config(ep)
        status_count[st["status"]] = status_count.get(st["status"], 0) + 1
        ver, sc, rd, q, dl = (_res(st, k) for k in ("verify", "script", "render", "qa", "deliver"))
        total_dur += dl.get("duration_s") or 0
        cost = round(sum(r.get("cost_usd", 0) for r in ledger if ep in (r.get("label") or "")), 4)
        rows["02_EPISODES_20"].append([ep, gid, c["white"], c["black"], g["event_vi"], c["round"], c["site"], g["year"],
                                       c["format"], g["result"], g["eco"], g["plies"], st["status"],
                                       st.get("created_utc"), st.get("updated_utc"), sc.get("duration_s"),
                                       dl.get("duration_s"), cost, dl.get("dir"), dl.get("master_sha256")])
        v = _j(ROOT / "historical_archive" / "verification" / f"{gid}.json")
        for f in v.get("facts", []):
            rows["03_HISTORICAL_SOURCES"].append([ep, gid, f.get("vi"), f.get("evidence"), f.get("source"), f.get("verified"),
                                                  v.get("wiki_revision", {}).get("revid")])
        cc = "; ".join(f"{x['source']}: {x['status']} ({x.get('common_plies')} ply)" for x in g.get("cross_checks", []))
        lx = _j(ROOT / "evidence" / "season01" / "cross_checks" / f"{gid}.json")
        if lx:
            cc += ("; " if cc else "") + (f"lichess_masters {lx['lichess_id']}: {lx['status']} ({lx.get('common_plies')}/{lx['ours_plies']} ply)"
                                          if lx.get("lichess_id") else f"lichess_masters: {lx['status']}")
        rows["04_PGN_VERIFICATION"].append([ep, gid, g["primary_source"], g["verification_level"], cc, g["pgn_sha256"],
                                            g["moves_sha256"], ver.get("legal"), ver.get("result_consistent"), g["result"],
                                            "nationality: không có nguồn trong hồ sơ, không dùng"])
        an = _j(ROOT / "evidence" / "analysis" / f"{gid}.json")
        if an:
            labels: dict[str, int] = {}
            deep = {"critical": 0, "decisive": 0}
            for p in an["plies"]:
                labels[p["label"]] = labels.get(p["label"], 0) + 1
                if p.get("deep"):
                    deep[p["deep"].get("tier", "critical")] += 1
            s = an["settings"]
            rows["05_STOCKFISH_ANALYSIS"].append([ep, gid, an["engine"].get("version") if isinstance(an.get("engine"), dict) else an.get("engine"),
                                                  s.get("nodes"), s.get("critical_nodes"), s.get("decisive_nodes"), s.get("multipv"),
                                                  s.get("syzygy"), len(an["plies"]), deep["critical"], deep["decisive"],
                                                  labels.get("brilliant", 0), labels.get("great", 0), labels.get("mistake", 0),
                                                  labels.get("blunder", 0), an.get("seconds")])
        pi = sc.get("pacing") or {}
        rows["06_COMMENTARY"].append([ep, sc.get("script_source", {}).get("model") if isinstance(sc.get("script_source"), dict) else sc.get("script_source"),
                                      sc.get("words"), sc.get("lines"), sc.get("issues_final"), ",".join(map(str, pi.get("think", []))),
                                      pi.get("target_s"), pi.get("target_words"), _wall(st, "script")])
        man = _j(R.WORK / "episodes" / ep / "tts" / "manifest.json")
        if man:
            secs = sum(x["seconds"] for x in man.values())
            synth = sum(x.get("synth_s", 0) for x in man.values())
            rows["07_VOICE_TTS"].append([ep, "VieNeu-TTS v3 Turbo", next(iter(man.values())).get("voice"), len(man), round(secs, 1), round(synth, 1),
                                         round(synth / secs, 2) if secs else None, "tts/pronunciation_vi.json"])
        rows["08_RENDER_QUEUE"].append([ep, st["status"], rd.get("battle_wall_s"), rd.get("ui_wall_s"), rd.get("composite_wall_s"),
                                        rd.get("bytes"), rd.get("out"), "calm_stride=2 (3D giản lược ở cảnh tĩnh)"])
        qr = _j(ROOT / "evidence" / "qa" / f"{ep}_v3.json")
        if qr:
            cats = qr.get("categories", {})
            prof = qr.get("profiles", {}).get("production_season_01", {})
            rows["09_QA_RESULTS"].append([ep, prof.get("verdict"), prof.get("mean"), ", ".join(prof.get("failed", [])),
                                          ", ".join(prof.get("unchecked", []))] +
                                         [cats.get(k, {}).get("score") for k in ("board_2d", "match_info", "commentary", "voice",
                                                                                 "subtitles", "characters_3d", "camera", "lighting",
                                                                                 "combat", "sound", "engine", "editing", "mobile",
                                                                                 "composition", "history")])
        seo = _j(R.DELIV / ep / f"{ep}_SEO.json")
        if seo:
            rows["10_SEO_YOUTUBE"].append([ep, seo.get("main_title"), " | ".join(seo.get("titles", [])), seo.get("primary_keyword"),
                                           ", ".join(seo.get("related_keywords", [])), " ".join(seo.get("hashtags", [])),
                                           seo.get("thumbnail_text"), len(seo.get("chapters", [])), seo.get("pinned_comment")])
        cp = _j(R.DELIV / ep / f"{ep}_COPYRIGHT.json")
        rows["11_COPYRIGHT"].append([ep, cp.get("watermark", "CVW1"), cp.get("status", "chưa giao"), cp.get("copyright_video_id"),
                                     cp.get("draft_sha256"), cp.get("reason")])
        for er in st.get("errors", []):
            rows["13_ERROR_LOG"].append([ep, er["utc"], er["error"]])
        rows["14_DELIVERY"].append([ep, dl.get("dir"), dl.get("files"), dl.get("duration_s"), dl.get("master_sha256"),
                                    "không tự đăng YouTube"])
        rows["15_CHECKPOINT"].append([ep, st["status"]] + [("✔ " + str(_wall(st, k)) + " s") if (st.get("stages", {}).get(k) or {}).get("done") else ""
                                                           for k in ("verify", "script", "render", "qa", "deliver")])
    by_model: dict[str, list] = {}
    for r in ledger:
        m = by_model.setdefault(r["model"], [0, 0, 0.0])
        m[0] += 1
        m[1] += 1 if r.get("cached") else 0
        m[2] += r.get("cost_usd", 0)
    total = round(sum(r.get("cost_usd", 0) for r in ledger), 4)
    s01 = round(sum(r.get("cost_usd", 0) for r in ledger if "WCL" in (r.get("label") or "")), 4)
    for m, (n, ch, usd) in by_model.items():
        rows["12_API_COST"].append([m, n, ch, round(usd, 4)])
    rows["12_API_COST"].append(["TỔNG (cả dự án)", len(ledger), None, total])
    rows["12_API_COST"].append(["Season 01 (nhãn WCL*)", None, None, s01])
    rows["12_API_COST"].append(["Trần API_BUDGET_USD phiên này", None, None, 44.55])
    rows["01_DASHBOARD"] = [["Series", R.SERIES], ["Số tập", len(eps)], ["Tổng thời lượng đã giao (phút)", round(total_dur / 60, 1)],
                            ["Chi phí API Season 01 (USD)", s01], ["Chi phí API cả dự án (USD)", total]] + \
                           [[f"Trạng thái {k}", v] for k, v in sorted(status_count.items())]
    heads = {
        "01_DASHBOARD": ["Chỉ số", "Giá trị"],
        "02_EPISODES_20": ["Tập", "Game ID", "Trắng", "Đen", "Giải", "Ván/vòng", "Địa điểm", "Năm", "Thể thức", "KQ", "ECO",
                           "Ply", "Trạng thái", "Bắt đầu (UTC)", "Cập nhật (UTC)", "Kế hoạch (s)", "MP4 (s)", "Chi phí API (USD)",
                           "Thư mục", "SHA256 master"],
        "03_HISTORICAL_SOURCES": ["Tập", "Game ID", "Dữ kiện (vi)", "Trích nguyên văn", "Nguồn", "Đã xác minh", "Wiki revid"],
        "04_PGN_VERIFICATION": ["Tập", "Game ID", "Nguồn chính", "Mức xác minh", "Đối chiếu", "PGN SHA256", "Nước SHA256", "Hợp lệ",
                                "KQ khớp thế cuối", "KQ", "Ghi chú"],
        "05_STOCKFISH_ANALYSIS": ["Tập", "Game ID", "Engine", "Nút/nước", "Nút nước quan trọng", "Nút nước quyết định", "MultiPV",
                                  "Syzygy", "Ply", "Số thế quan trọng", "Số thế quyết định", "brilliant", "great", "mistake",
                                  "blunder", "Thời gian (s)"],
        "06_COMMENTARY": ["Tập", "Model", "Chữ", "Dòng", "Lỗi còn lại", "Khoảnh khắc suy nghĩ (ply)", "Độ dài mục tiêu (s)",
                          "Chữ mục tiêu", "Wall kịch bản+TTS+kế hoạch (s)"],
        "07_VOICE_TTS": ["Tập", "Engine", "Giọng", "Dòng", "Giây giọng", "Giây tổng hợp", "RTF", "Từ điển phát âm"],
        "08_RENDER_QUEUE": ["Tập", "Trạng thái", "3D wall (s)", "UI wall (s)", "Ghép (s)", "Bytes", "MP4", "Ghi chú"],
        "09_QA_RESULTS": ["Tập", "Kết luận S01", "Điểm TB", "Trượt", "Chưa kiểm", "Bàn 2D", "Thông tin", "Lời bình", "Giọng",
                          "Phụ đề", "Nhân vật 3D", "Máy quay", "Ánh sáng", "Chiến đấu", "Âm thanh", "Engine", "Dựng", "Điện thoại",
                          "Bố cục", "Lịch sử"],
        "10_SEO_YOUTUBE": ["Tập", "Tiêu đề chính", "3 tiêu đề", "Từ khóa chính", "Từ khóa liên quan", "Hashtag", "Chữ thumbnail",
                           "Số chương", "Bình luận ghim"],
        "11_COPYRIGHT": ["Tập", "Watermark", "Trạng thái", "Mã video", "SHA256 bản nháp", "Ghi chú"],
        "12_API_COST": ["Model / mục", "Lần gọi", "Lấy từ cache", "USD"],
        "13_ERROR_LOG": ["Tập", "UTC", "Lỗi"],
        "14_DELIVERY": ["Tập", "Thư mục", "Số tệp", "Thời lượng (s)", "SHA256 master", "Đăng YouTube"],
        "15_CHECKPOINT": ["Tập", "Trạng thái", "verify", "script", "render", "qa", "deliver"],
    }
    hdr = PatternFill("solid", fgColor="1F2A3A")
    for n in SHEETS:
        w = ws[n]
        w.append(heads[n])
        for cell in w[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = hdr
            cell.alignment = Alignment(wrap_text=True, vertical="top")
        for r in rows[n]:
            w.append([json.dumps(x, ensure_ascii=False) if isinstance(x, (list, dict)) else x for x in r])
        w.freeze_panes = "A2"
        for col in w.columns:
            w.column_dimensions[col[0].column_letter].width = min(48, max(10, max(len(str(c.value or "")) for c in col[:30]) + 2))
    wb.save(OUT)
    return OUT


if __name__ == "__main__":
    print(build())
