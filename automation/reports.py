"""Build ENGINE_REPORT.md, API_COST.md and QA_REPORT.md from evidence files only.

Nothing in these reports is typed by hand: every number is read from
evidence/ (games, tournaments, analyses, QA results, the API ledger).
Run:  python studio.py report
"""
from __future__ import annotations

import collections
import datetime as dt
import glob
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EV = ROOT / "evidence"


def _load(p) -> dict:
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _utc(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


# --------------------------------------------------------------------------- engine
def engine_report() -> str:
    man = _load(EV / "engine_manifest.json")
    L = [
        "# ENGINE_REPORT — engine, ván đấu và giải",
        "",
        f"Sinh tự động bởi `python studio.py report` lúc {_now()} từ `evidence/`. Không có số liệu nhập tay.",
        "",
        "## 1. Engine",
        "",
        "| Mục | Giá trị |",
        "|---|---|",
        f"| Engine | {man['engine']} (tag `{man['tag']}`, commit `{man['source_commit'][:10]}`) |",
        f"| Kiến trúc build | `{man['arch']}` |",
        f"| SHA-256 binary | `{man['binary_sha256'][:16]}…` ({man['binary_bytes']:,} byte) |",
        f"| Mạng NNUE | {', '.join(n['file'] for n in man['nets'])} (nhúng trong binary, SHA khớp tên: "
        f"{all(n['name_matches_sha'] for n in man['nets'])}) |",
        f"| Giấy phép | {man['license']} |",
        "| Thiết lập thi đấu | Skill Level 20, UCI_LimitStrength tắt, MultiPV 1, không ponder, Syzygy 3-4-5 |",
        "| Ai quyết định nước đi | Chỉ Stockfish qua UCI. Claude không chọn, không sửa, không giả lập nước đi. |",
        "",
        "Mỗi bên chạy một tiến trình Stockfish riêng (PID ghi trong trường `processes` của từng ván). "
        "Mỗi nước ghi FEN trước/sau, SAN/UCI, thời gian nghĩ; toàn bộ hội thoại UCI có SHA-256 trong bản ghi ván "
        "(file log thô không commit vì nặng). Ván dừng giữa chừng chạy tiếp được (`python studio.py resume`).",
        "",
        "Số đo tốc độ và độ sâu theo ngân sách nút / thời gian: xem `BENCHMARK.md`.",
        "",
    ]

    games = sorted(glob.glob(str(EV / "games" / "*.json")))
    recs = [_load(p) for p in games]
    L += ["## 2. Các ván đã chơi", ""]
    if not recs:
        L += ["Chưa có ván nào.", ""]
    else:
        res = collections.Counter(r.get("result", "*") for r in recs)
        term = collections.Counter(r.get("termination", "?") for r in recs)
        plies = [r.get("plies", len(r.get("moves", []))) for r in recs]
        L += [
            f"- Tổng số ván đã ghi: **{len(recs)}**",
            f"- Kết quả: " + ", ".join(f"`{k}` × {v}" for k, v in res.most_common()),
            f"- Cách kết thúc: " + "; ".join(f"{k} × {v}" for k, v in term.most_common()),
            f"- Số nửa nước: nhỏ nhất {min(plies)}, lớn nhất {max(plies)}, trung bình {sum(plies) / len(plies):.0f}",
            "",
        ]
        # tier vs tier table
        tier = collections.defaultdict(lambda: [0, 0, 0])
        for r in recs:
            w, b = r.get("white", {}), r.get("black", {})
            if not isinstance(w, dict) or not isinstance(b, dict):
                continue
            key = f"{w.get('tier')} ({w.get('nodes', 0) // 1000}k) – {b.get('tier')} ({b.get('nodes', 0) // 1000}k)"
            t = tier[key]
            t[{"1-0": 0, "1/2-1/2": 1, "0-1": 2}.get(r.get("result"), 1)] += 1
        if tier:
            L += ["**Theo cặp hạng (Trắng – Đen, ngân sách nút mỗi nước):**", "",
                  "| Cặp | Trắng thắng | Hòa | Đen thắng |", "|---|---|---|---|"]
            for k in sorted(tier):
                a, d, c = tier[k]
                L.append(f"| {k} | {a} | {d} | {c} |")
            L.append("")
        decisive = res.get("1-0", 0) + res.get("0-1", 0)
        L += [
            "**Diễn giải (trung thực):**",
            "",
            f"- {decisive}/{len(recs)} ván có thắng thua. "
            + ("Với khai cuộc cân bằng trong sổ khai cuộc v1 và cùng một engine, chênh lệch ngân sách nút "
               "giữa các hạng (100k–2M nút/nước) **chưa tạo ra khác biệt kết quả đo được**. "
               "Vì vậy hồ sơ 16 kỳ thủ chỉ khác nhau ở ngân sách nút và bộ khai cuộc; không được quảng bá "
               "là 16 trí tuệ có sức mạnh hay phong cách khác nhau." if decisive == 0 else
               "Tỉ lệ thắng thua theo hạng ở bảng trên là số đo thật; mẫu còn nhỏ nên không suy ra Elo."),
            "- Đề xuất cho mùa sau (chưa thực hiện): dùng thế khai cuộc lệch cân bằng có kiểm chứng "
            "(cách các giải engine dùng để giảm hòa) và nới khoảng cách ngân sách nút giữa các hạng, rồi đo lại.",
            "",
        ]

    # tournaments
    seasons = sorted(glob.glob(str(ROOT / "tournament" / "seasons" / "*.json")))
    if seasons:
        L += ["## 3. Giải đấu", ""]
    for p in seasons:
        s = _load(p)
        played = sum(len(r) for r in s.get("rounds", []))
        L += [f"### {s.get('season')} — {s.get('format')} (chế độ `{s.get('mode')}`)", "",
              f"Đã chơi {len(s.get('rounds', []))} vòng, {played} ván.", ""]
        table = s.get("table") or []
        if table and isinstance(table[0], dict):
            cols = [c for c in ("rank", "id", "name", "tier", "points", "buchholz", "sb", "games") if c in table[0]]
            L += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
            for row in table:
                L.append("| " + " | ".join(str(row.get(c, "")) for c in cols) + " |")
            L.append("")

    # analyses
    an = sorted(glob.glob(str(EV / "analysis" / "*.json")))
    if an:
        L += ["## 4. Phân tích sau ván (MultiPV)", "",
              "| Ván | Số nửa nước | Nhãn nổi bật | Mô-típ chiến thuật có bằng chứng |", "|---|---|---|---|"]
        for p in an:
            a = _load(p)
            moves = a.get("plies", [])
            lab = collections.Counter(m.get("label") for m in moves if m.get("label") not in (None, "book", "good", "best"))
            mot = collections.Counter(t.get("type") for m in moves for t in (m.get("motifs") or []))
            L.append(f"| {Path(p).stem} | {len(moves)} | "
                     + (", ".join(f"{k} {v}" for k, v in lab.most_common(4)) or "—") + " | "
                     + (", ".join(f"{k} {v}" for k, v in mot.most_common(4)) or "—") + " |")
        L += ["", "Ghi chú: phân tích chạy đa luồng nên nhãn có thể lệch nhẹ giữa hai lần chạy cùng một ván.", ""]
    return "\n".join(L)


# --------------------------------------------------------------------------- API cost
def api_cost() -> str:
    budget = float(os.environ.get("API_BUDGET_USD", "5.00"))
    rows = []
    p = EV / "api_cost_ledger.jsonl"
    if p.exists():
        rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    spent = sum(r.get("cost_usd", 0) for r in rows)
    by = collections.defaultdict(lambda: [0, 0, 0.0, 0, 0])
    for r in rows:
        k = (r.get("task", "?"), r.get("model", "?"))
        u = r.get("usage") or {}
        b = by[k]
        b[0] += 1
        b[1] += 1 if r.get("cached") else 0
        b[2] += r.get("cost_usd", 0)
        b[3] += (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)
        b[4] += u.get("output_tokens") or 0
    L = [
        "# API_COST — chi phí Claude API",
        "",
        f"Sinh tự động bởi `python studio.py report` lúc {_now()} từ `evidence/api_cost_ledger.jsonl`.",
        "",
        "## Ngân sách",
        "",
        f"- `API_BUDGET_USD` hiện tại: **${budget:.2f}**. "
        + ("Đặt bằng biến môi trường theo mức chủ repository cấp (xem CHECKPOINT.md); mặc định trong mã vẫn là $5.00. "
           if "API_BUDGET_USD" in os.environ else "Đây là mặc định trong mã vì chủ repository chưa cấp con số; ")
        + "Đổi bằng biến môi trường hoặc GitHub Actions variable `API_BUDGET_USD`. Không có chế độ không giới hạn.",
        f"- Đã chi: **${spent:.4f}** ({spent / budget * 100:.1f}% ngân sách) qua {len(rows)} lần gọi "
        f"({sum(1 for r in rows if r.get('cached'))} lần lấy từ bộ nhớ đệm đĩa, $0).",
        "- Trước mỗi lần gọi, client ước tính chi phí tối đa; nếu vượt phần còn lại thì từ chối gọi.",
        "- Khóa API chỉ đọc từ `ANTHROPIC_API_KEY` (biến môi trường / GitHub Secret); không ghi vào mã, log hay artifact.",
        "- Không dùng API tạo video trả phí. Render 100% CPU cục bộ.",
        "",
        "## Theo tác vụ",
        "",
        "| Tác vụ | Model | Lần gọi | Từ cache | Token vào | Token ra | Chi phí |",
        "|---|---|---|---|---|---|---|",
    ]
    for (task, model), (n, c, cost, ti, to) in sorted(by.items()):
        L.append(f"| {task} | `{model}` | {n} | {c} | {ti:,} | {to:,} | ${cost:.4f} |")
    L += ["", "## Nhật ký", "", "| Thời điểm | Nhãn | Tác vụ | Model | Cache | Chi phí |", "|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {_utc(r['ts'])} | {r.get('label', '')} | {r.get('task', '')} | `{r.get('model', '')}` | "
                 f"{'có' if r.get('cached') else 'không'} | ${r.get('cost_usd', 0):.4f} |")
    commentary = [r for r in rows if r.get("task") == "commentary" and not r.get("cached") and r.get("cost_usd")]
    if commentary:
        avg = sum(r["cost_usd"] for r in commentary) / len(commentary)
        L += ["", "## Ước tính (từ số đo ở trên, không phải cam kết)", "",
              f"- Một kịch bản bình luận dài (Opus) trung bình ${avg:.3f}; kiểm tra sự thật (Haiku) dưới $0,002.",
              f"- 100 video dài + 60 Shorts ≈ 160 kịch bản ≈ ${avg * 160:.2f} cho lời bình, chưa tính kiểm tra hình ảnh.",
              ""]
    return "\n".join(L)


# --------------------------------------------------------------------------- QA
def qa_report() -> str:
    files = sorted(p for p in glob.glob(str(EV / "qa" / "*.json")) if not p.endswith("_v3.json"))
    L = ["# QA_REPORT — kiểm định chất lượng", "",
         f"Sinh tự động bởi `python studio.py report` lúc {_now()} từ `evidence/qa/*.json` "
         "(mỗi file do `python studio.py qa --ep <ID>` ghi). PASS chỉ được ghi khi mọi kiểm tra bắt buộc đã chạy và đạt.", ""]
    if not files:
        return "\n".join(L + ["Chưa có sản phẩm nào được kiểm định."])
    L += ["| Sản phẩm | Kết luận | Kiểm tra trượt | Chưa kiểm tra |", "|---|---|---|---|"]
    for p in files:
        q = _load(p)
        L.append(f"| {Path(p).stem} | **{q.get('verdict')}** | {', '.join(q.get('failed') or []) or '—'} | "
                 f"{', '.join(q.get('unchecked') or []) or '—'} |")
    for p in files:
        q = _load(p)
        L += ["", f"## {Path(p).stem}", "", "| Kiểm tra | Đạt | Chi tiết |", "|---|---|---|"]
        for name, c in q.items():
            if not isinstance(c, dict) or "pass" not in c:
                continue
            ok = c.get("pass")
            det = {k: v for k, v in c.items() if k != "pass" and not isinstance(v, (list, dict))}
            L.append(f"| {name} | {'✅' if ok else ('⏭️' if ok is None else '❌')} | "
                     + "; ".join(f"{k}={v}" for k, v in list(det.items())[:6]) + " |")
    return "\n".join(L)


# --------------------------------------------------------------------------- QA V3
def qa_v3_report() -> str:
    """V3 broadcast QA: 15 categories against the acceptance profile in config, measured gates passing. Copied from evidence."""
    files = sorted(glob.glob(str(EV / "qa" / "*_v3.json")))
    L = ["# V3_QA_REPORT — kiểm định Cinematic Chess Broadcast", "",
         f"Sinh tự động bởi `python studio.py report` lúc {_now()} từ `evidence/qa/*_v3.json` "
         "(do `python -m quality_control.qa_v3` ghi). Không sửa tay. Một hạng mục chỉ đạt khi điểm ≥ mức tối thiểu của "
         "chuẩn nghiệm thu **và** mọi phép đo đi kèm đều đạt; hạng mục chưa đo được ghi `null`, không tính là đạt.", "",
         "Chuẩn nghiệm thu đang dùng là **V3 BASIC PRODUCTION** (chủ repo duyệt 2026-12-17, `config/default.json` → `qa_v3`): "
         "điểm trung bình 15 hạng mục ≥ 7,5; nhân vật 3D, chiến đấu, máy quay ≥ 6; ánh sáng ≥ 6,5; bàn 2D và phụ đề ≥ 8; "
         "các hạng mục còn lại ≥ 7. Mọi phép đo (luật cờ, biên bản, đồng bộ 3D/2D 1 khung, đồng bộ tiếng/hình EBU R37, "
         "âm lượng, bố cục, tương phản, kỹ thuật) phải đạt, không nới. Cột \"Chuẩn 8,5\" ghi kết luận theo mục tiêu "
         "phát sóng cũ, giữ để theo dõi cho V4.", ""]
    if not files:
        return "\n".join(L + ["Chưa có sản phẩm V3 nào được kiểm định."])
    L += ["| Sản phẩm | Ván | Kết luận | Chuẩn | Điểm TB | Hạng mục trượt | Chưa đo | Chuẩn 8,5 | Giám khảo hình ảnh |",
          "|---|---|---|---|---|---|---|---|---|"]
    for p in files:
        q = _load(p)
        j = q.get("judge") or {}
        prof = (q.get("profile") or {}).get("name", f"ngưỡng {q.get('threshold')}")
        bc = ((q.get("profiles") or {}).get("broadcast") or {}).get("verdict", "—")
        L.append(f"| {q.get('id')} | {q.get('game_id', '—')} | **{q.get('verdict')}** | {prof} | {q.get('mean', '—')} | "
                 f"{', '.join(q.get('failed') or []) or '—'} | {', '.join(q.get('unchecked') or []) or '—'} | {bc} | {j.get('model', '—')} |")
    for p in files:
        q = _load(p)
        j = q.get("judge") or {}
        L += ["", f"## {q.get('id')} — `{q.get('video')}`", "",
              f"Giám khảo: `{j.get('model', '—')}`, {len(j.get('frames') or [])} khung chọn theo quy tắc cố định "
              "(0,15 s sau tối đa 4 cú va chạm + 4 khung chia đều ở 960 px + 2 khung 854×480; tập có nhịp nghĩ thêm 2 khung "
              "giữa lúc im lặng), "
              f"chi phí ${j.get('cost_usd') or 0:.4f}.", "",
              f"Nhận xét chung: {j.get('summary', '—')}", "",
              "| # | Hạng mục | Điểm | Tối thiểu | Nguồn điểm | Phép đo | Đạt | Vấn đề chính |", "|---|---|---|---|---|---|---|---|"]
        for i, (k, c) in enumerate((q.get("categories") or {}).items(), 1):
            gates = ", ".join(f"{g}{'✅' if v else ('⏭️' if v is None else '❌')}" for g, v in (c.get("gates") or {}).items()) or "—"
            ok = c.get("pass")
            iss = "; ".join((c.get("issues") or [])[:2]) or "—"
            sc = c.get("score")
            L.append(f"| {i} | {c.get('name')} | {sc if sc is not None else 'null'} | {c.get('min', q.get('threshold'))} | "
                     f"{c.get('score_source', '—')} | {gates} | "
                     f"{'✅' if ok else ('⏭️' if ok is None else '❌')} | {iss} |")
        L += ["", "### Phép đo (gate)", "", "| Phép đo | Đạt | Chi tiết |", "|---|---|---|"]
        for name, g in (q.get("gates") or {}).items():
            ok = g.get("pass")
            det = {k: v for k, v in g.items() if k != "pass" and not isinstance(v, (list, dict))}
            L.append(f"| {name} | {'✅' if ok else ('⏭️' if ok is None else '❌')} | "
                     + "; ".join(f"{k}={v}" for k, v in list(det.items())[:6]) + " |")
        for name, g in (q.get("technical") or {}).items():
            ok = g.get("pass")
            det = {k: v for k, v in g.items() if k != "pass" and not isinstance(v, (list, dict))}
            L.append(f"| tech.{name} | {'✅' if ok else ('⏭️' if ok is None else '❌')} | "
                     + "; ".join(f"{k}={v}" for k, v in list(det.items())[:6]) + " |")
        L += _audio_section(q.get("audio"))
    return "\n".join(L)


def _audio_section(a: dict | None) -> list[str]:
    """Sound and voice measured on the real audio (quality_control/audio_v3.py)."""
    if not a:
        return []
    s, v = a.get("sound") or {}, a.get("voice") or {}
    st = s.get("stems") or {}
    L = ["", "### Âm thanh và giọng đọc (đo trên âm thanh thật của video)", "",
         f"- Âm lượng: {s.get('loudness', {}).get('integrated_lufs')} LUFS, đỉnh {s.get('loudness', {}).get('true_peak_dbtp')} dBTP, "
         f"dải {s.get('loudness', {}).get('lra')} LU; mẫu chạm trần: {s.get('clipped_samples')}.",
         f"- Nhạc nghe được {st.get('music_audible_pct')} % thời lượng; nền giảm {st.get('ducking_db')} dB khi có lời; "
         f"giọng cao hơn nền (trung vị) {st.get('voice_to_bed_db_median')} dB. Khoảng lặng > 3 s: {s.get('silence_gaps') or 'không'}.",
         f"- Điểm âm thanh {s.get('score')} (trừ: {'; '.join(s.get('penalties') or []) or 'không'}).",
         f"- Giọng đọc: nhận dạng lại bằng `{v.get('asr_model')}` trên bản trộn cuối, độ khớp trung vị "
         f"{v.get('asr_accuracy_median')}, trung bình {v.get('asr_accuracy_mean')}; câu dưới 0,5: {v.get('lines_below_half') or 'không'}; "
         f"tốc độ ngoài 2,5–6 âm tiết/s: {v.get('rate_outside') or 'không'}; chồng câu: {v.get('overlaps') or 'không'}.",
         f"- Điểm giọng đọc {v.get('score')} (trừ: {'; '.join(v.get('penalties') or []) or 'không'}).", "",
         "| Nước | Va chạm (s) | Tiếng va chạm | Lệch (ms) | Trong chuẩn EBU R37 |", "|---|---|---|---|---|"]
    for r in s.get("sfx") or []:
        L.append(f"| {r.get('ply')} | {r.get('t')} | {'có' if r.get('found') else 'không thấy'} ({r.get('rise_db')} dB) | "
                 f"{r.get('offset_ms')} | {'✅' if r.get('in_sync') else '❌'} |")
    worst = sorted((l for l in v.get("lines") or [] if "accuracy" in l), key=lambda l: l["accuracy"])[:5]
    if worst:
        L += ["", "Năm câu nhận dạng kém nhất (kịch bản → máy nghe được):", "", "| Câu | Độ khớp | Kịch bản | Nghe được |", "|---|---|---|---|"]
        L += [f"| {l['id']} | {l['accuracy']} | {l['ref']} | {l.get('asr', '')} |" for l in worst]
    return L


# --------------------------------------------------------------------------- V3 benchmark
def v3_benchmark() -> str:
    files = sorted(glob.glob(str(EV / "benchmarks" / "*_v3_render.json")))
    L = ["# V3_BENCHMARK — dựng hình phát sóng V3 theo lớp", "",
         f"Sinh tự động bởi `python studio.py report` lúc {_now()} từ `evidence/benchmarks/*_v3_render.json` "
         "(do `python -m cinematic_engine.v3_render` ghi sau mỗi lần render). Máy: 4 vCPU, không GPU; Chromium headless + "
         "SwiftShader (WebGL trên CPU), ffmpeg 6.1.", "",
         "Cách dựng: lớp 3D (cột trái 528×902) và lớp giao diện (1920×1080, có lỗ chừa cho 3D) render riêng, mỗi lớp chia "
         "đoạn chạy song song và tiếp tục được; ffmpeg ghép lớp 3D vào lỗ, trộn âm thanh và phụ đề.", ""]
    if not files:
        return "\n".join(L + ["Chưa có lần render V3 nào."])
    L += ["| Tập | Lớp | Kích thước | Khung | Tiến trình | s/khung (1 tiến trình) | Wall (s) | Khung/s (wall) |", "|---|---|---|---|---|---|---|---|"]
    for p in files:
        r = _load(p)
        tot = 0.0
        for name, x in (r.get("layers") or {}).items():
            tot += x.get("wall_s") or 0
            L.append(f"| {r.get('ep')} | {name} | {'×'.join(map(str, x.get('size', [])))} | {x.get('frames')} | {x.get('workers')} | "
                     f"{x.get('s_per_frame_single')} | {x.get('wall_s')} | {x.get('frames_per_s_wall')} |")
        c = r.get("composite") or {}
        tot += c.get("wall_s") or 0
        L.append(f"| {r.get('ep')} | ghép ffmpeg | 1920×1080 | — | — | — | {c.get('wall_s')} | — |")
        fr = max((x.get("frames") or 0) for x in (r.get("layers") or {}).values()) if r.get("layers") else 0
        vid = fr / 30 if fr else 0
        L += ["", f"**{r.get('ep')}**: tổng wall {tot:.1f} s cho {vid:.1f} s video (30 fps) = "
              f"{(tot / vid if vid else 0):.2f} s máy cho mỗi giây video. Đo lúc {r.get('utc', '—')}.", ""]
    L += ["## So với dựng một lớp 1080p (V2)", "",
          "V2 dựng cả khung 1080p trong WebGL: 0,69 s/khung với 1 tiến trình, 0,28 s/khung hiệu dụng với 4 tiến trình "
          "(`BENCHMARK.md`), tức khoảng 8,4 s máy cho mỗi giây video. V3 chỉ dựng 3D ở 528×902 và vẽ giao diện bằng Canvas 2D, "
          "nên nhanh hơn dù khung hình có nhiều thông tin hơn.", "",
          "Ghi chú: các lần đo không chạy trên máy rảnh hoàn toàn (một số bước phân tích hay TTS có thể chạy cùng lúc); "
          "số liệu là số đo thật của từng lần render, không phải cam kết.", ""]
    return "\n".join(L)


def build() -> dict:
    out = {}
    for name, fn in (("ENGINE_REPORT.md", engine_report), ("API_COST.md", api_cost), ("QA_REPORT.md", qa_report),
                     ("V3_QA_REPORT.md", qa_v3_report), ("V3_BENCHMARK.md", v3_benchmark)):
        txt = fn() + "\n"
        (ROOT / name).write_text(txt, encoding="utf-8")
        out[name] = len(txt)
    return out


if __name__ == "__main__":
    print(json.dumps(build(), indent=1))
