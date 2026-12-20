"""Quality control for rendered episodes. Every check is measured; nothing is marked PASS by default.

    python -m quality_control.qa --video out/EP001.mp4 --episode work/episodes/EP001/episode.json \
        [--record evidence/games/X.json] [--vision 6] [--kind long|short|trailer]

Checks
  container   ffprobe: codec h264, yuv420p, bt709, size, 30 fps, AAC 48 kHz, duration vs episode
  loudness    ebur128: integrated -14 +/-1 LUFS, true peak <= -1.0 dBTP
  black/freeze ffmpeg blackdetect / freezedetect (long stretches only)
  board       per-frame board coverage from render stats (>= 85% of frames with the board readable)
  moves       episode plies == engine record moves, all legal (python-chess replay)
  commentary  narration lines validated against engine facts (commentary.writer.validate)
  vision      Claude Vision scores sampled frames 0-10 (optional, budgeted); pass >= 8
Output: evidence/qa/<id>.json + appended row in QA_REPORT.md table (written by studio.py).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QA_DIR = ROOT / "evidence" / "qa"


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(video: Path) -> dict:
    r = _run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)])
    return json.loads(r.stdout)


def check_container(video: Path, kind: str, expected_s: float | None) -> dict:
    p = probe(video)
    v = next((s for s in p["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in p["streams"] if s["codec_type"] == "audio"), {})
    num, den = (v.get("r_frame_rate", "0/1").split("/") + ["1"])[:2]
    fps = float(num) / float(den or 1)
    want_wh = (1080, 1920) if kind == "short" else (1920, 1080)
    dur = float(p["format"].get("duration", 0))
    res = {
        "codec": v.get("codec_name"), "profile": v.get("profile"), "pix_fmt": v.get("pix_fmt"),
        "width": v.get("width"), "height": v.get("height"), "fps": round(fps, 3),
        "color_primaries": v.get("color_primaries"), "color_transfer": v.get("color_transfer"),
        "color_space": v.get("color_space"),
        "audio_codec": a.get("codec_name"), "audio_rate": int(a.get("sample_rate", 0) or 0), "audio_channels": a.get("channels"),
        "duration_s": round(dur, 2), "size_mb": round(int(p["format"].get("size", 0)) / 1e6, 1),
        "faststart": None,
    }
    # moov before mdat => faststart
    with open(video, "rb") as f:
        head = f.read(1 << 16)
    m, d = head.find(b"moov"), head.find(b"mdat")
    res["faststart"] = m != -1 and (d == -1 or m < d)
    problems = []
    if res["codec"] != "h264": problems.append("codec")
    if res["pix_fmt"] != "yuv420p": problems.append("pix_fmt")
    if (res["width"], res["height"]) != want_wh: problems.append("resolution")
    if abs(fps - 30) > 0.01: problems.append("fps")
    if res["color_primaries"] != "bt709" or res["color_space"] != "bt709": problems.append("bt709")
    if res["audio_codec"] != "aac" or res["audio_rate"] != 48000: problems.append("audio_format")
    if not res["faststart"]: problems.append("faststart")
    if expected_s and abs(dur - expected_s) > 1.0: problems.append("duration")
    if kind == "short" and not (40 <= dur <= 60.5): problems.append("short_length")
    if kind == "trailer" and not (45 <= dur <= 60.5): problems.append("trailer_length")
    res["problems"] = problems
    res["pass"] = not problems
    return res


def check_loudness(video: Path, target: float = -14.0, tol: float = 1.0, tp_max: float = -1.0) -> dict:
    r = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-map", "0:a:0",
              "-af", "ebur128=peak=true", "-f", "null", "-"])
    txt = r.stderr
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", txt)
    lra = re.findall(r"LRA:\s+(-?[\d.]+) LU", txt)
    tp = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", txt)
    res = {"integrated_lufs": float(i[-1]) if i else None, "lra_lu": float(lra[-1]) if lra else None,
           "true_peak_dbtp": float(tp[-1]) if tp and tp[-1] != "-inf" else None}
    res["pass"] = (res["integrated_lufs"] is not None and abs(res["integrated_lufs"] - target) <= tol
                   and res["true_peak_dbtp"] is not None and res["true_peak_dbtp"] <= tp_max)
    return res


def check_black_freeze(video: Path) -> dict:
    r = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-map", "0:v:0",
              "-vf", "blackdetect=d=1.0:pic_th=0.98,freezedetect=n=0.001:d=6", "-f", "null", "-"])
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)
    freezes = re.findall(r"freeze_duration: ([\d.]+)", r.stderr)
    dur = float(probe(video)["format"].get("duration", 0))
    # fades at the very start/end are intentional
    bad_black = [(float(a), float(b)) for a, b in blacks if float(a) > 1.0 and float(b) < dur - 1.5]
    res = {"black_segments": bad_black, "freeze_segments_s": [float(x) for x in freezes]}
    res["pass"] = not bad_black and not any(float(x) > 12 for x in freezes)
    return res


def check_board(stats_files: list[Path], min_pct: float = 85.0) -> dict:
    tot = vis = readable = 0
    per_shot: dict[str, list[int]] = {}
    for f in stats_files:
        for line in f.read_text().splitlines():
            d = json.loads(line)
            tot += 1
            inside, area = d.get("boardInside", 0), d.get("boardArea", 0)
            ok = inside >= 0.5 and area >= 0.08
            vis += inside >= 0.5
            readable += ok
            per_shot.setdefault(d.get("shot", "?"), [0, 0])
            per_shot[d.get("shot", "?")][0] += 1
            per_shot[d.get("shot", "?")][1] += ok
    pct = 100 * readable / tot if tot else 0.0
    return {"frames": tot, "board_visible_pct": round(100 * vis / tot, 1) if tot else None,
            "board_readable_pct": round(pct, 1), "per_shot": per_shot, "target_pct": min_pct, "pass": tot > 0 and pct >= min_pct}


def check_moves(episode: dict, record: dict | None) -> dict:
    import chess
    plies = episode.get("plies", [])
    b = chess.Board(episode.get("start_fen") or chess.STARTING_FEN)
    illegal = []
    ucis = []
    for p in plies:
        mv = chess.Move.from_uci(p["uci"])
        if mv not in b.legal_moves:
            illegal.append(p["uci"])
            break
        b.push(mv)
        ucis.append(p["uci"])
    res = {"plies": len(ucis), "illegal": illegal}
    if record:
        rec = [m["uci"] for m in record.get("moves", [])]
        start = episode.get("ply_offset", 0)
        res["record_sha256"] = record.get("record_sha256")
        res["episode_record_sha256"] = episode.get("record_sha256")
        res["matches_record"] = rec[: len(ucis)] == ucis or rec[start:start + len(ucis)] == ucis
    else:
        res["matches_record"] = None
    res["pass"] = not illegal and res["matches_record"] in (True, None)
    return res


def check_commentary(narration_json: Path | None, analysis: dict | None) -> dict:
    if not narration_json or not narration_json.exists():
        return {"pass": None, "note": "no narration"}
    lines = json.loads(narration_json.read_text())
    lines = lines.get("lines", lines) if isinstance(lines, dict) else lines
    res = {"lines": len(lines)}
    if analysis is not None:
        from commentary.writer import validate
        errs = validate([l for l in lines if "text" in l and "anchor" in l], analysis)
        res["validation_errors"] = errs[:20]
        res["pass"] = not errs
    else:
        res["pass"] = None
    res["words"] = sum(len(l.get("text", "").split()) for l in lines)
    return res


VISION_SYSTEM = (
    "Bạn là kiểm định viên chất lượng hình ảnh cho video YouTube cờ vua 3D. Chấm từng khung hình 0-10 theo: "
    "bàn cờ 8x8 rõ ràng và đọc được, quân cờ phân biệt được phe (vàng/ngà = Trắng, thép đen/tím = Đen), "
    "bố cục điện ảnh, ánh sáng không cháy/không quá tối, chữ trên màn hình đọc được và không đè lên nhau, "
    "không lỗi hình (méo, nhấp nháy, vật thể xuyên nhau, mảng đen). Không bạo lực máu me. "
    "Chỉ nhận xét những gì nhìn thấy; không đoán nội dung ngoài khung hình."
)
VISION_SCHEMA = {
    "type": "object",
    "properties": {
        "frames": {"type": "array", "items": {"type": "object", "properties": {
            "index": {"type": "integer"}, "score": {"type": "number"},
            "board_readable": {"type": "boolean"}, "issues": {"type": "array", "items": {"type": "string"}}},
            "required": ["index", "score", "board_readable", "issues"], "additionalProperties": False}},
        "overall": {"type": "number"}, "summary": {"type": "string"}},
    "required": ["frames", "overall", "summary"], "additionalProperties": False,
}


def sample_frames(video: Path, n: int, out_dir: Path, width: int = 960) -> list[Path]:
    dur = float(probe(video)["format"].get("duration", 0))
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i in range(n):
        t = dur * (i + 0.5) / n
        p = out_dir / f"qa_{i:02d}.jpg"
        _run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(video),
              "-frames:v", "1", "-vf", f"scale={width}:-2", "-q:v", "3", str(p)])
        if p.exists():
            paths.append(p)
    return paths


def check_vision(video: Path, n: int, label: str) -> dict:
    from commentary import claude_client as cc
    frames = sample_frames(video, n, ROOT / "work" / "qa" / label)
    content: list = []
    for i, f in enumerate(frames):
        content.append({"type": "text", "text": f"Khung {i}:"})
        content.append(cc.image_block(f))
    content.append({"type": "text", "text": "Chấm điểm từng khung và tổng thể (0-10), liệt kê lỗi cụ thể."})
    try:
        data, r = cc.ask_json("vision_qa", VISION_SYSTEM, content, VISION_SCHEMA, max_tokens=3000, effort="low",
                              label=f"vision_qa:{label}")
    except (cc.ApiUnavailable, cc.BudgetExceeded) as e:
        return {"pass": None, "skipped": str(e)[:200]}
    data["cost_usd"] = r.cost_usd
    data["model"] = r.model
    data["pass"] = data.get("overall", 0) >= 8
    return data


def pgn_record(pgn: Path, index: int) -> dict:
    """Mainline of game `index` (0-based) in a PGN file, in the record shape check_moves reads."""
    import chess.pgn
    with open(pgn, encoding="utf-8") as fh:
        for _ in range(index):
            chess.pgn.skip_game(fh)
        g = chess.pgn.read_game(fh)
    return {"start_fen": g.board().fen(), "moves": [{"uci": m.uci()} for m in g.mainline_moves()],
            "source": f"{pgn.name}#{index}"}


def run_qa(video: Path, episode_path: Path | None, kind: str = "long", record_path: Path | None = None,
           analysis_path: Path | None = None, narration_path: Path | None = None, vision: int = 0,
           record: dict | None = None) -> dict:
    ep = json.loads(episode_path.read_text()) if episode_path else None
    label = (ep or {}).get("id") or video.stem
    rep = {"video": str(video.relative_to(ROOT) if video.is_absolute() and ROOT in video.parents else video), "kind": kind, "id": label}
    rep["container"] = check_container(video, kind, (ep or {}).get("duration"))
    rep["loudness"] = check_loudness(video)
    rep["black_freeze"] = check_black_freeze(video)
    seg_dir = ROOT / "work" / "render" / label
    stats = sorted(seg_dir.glob("seg_*.jsonl")) if seg_dir.exists() else []
    rep["board"] = check_board(stats) if stats else {"pass": None, "note": "no render stats"}
    from quality_control.text_safe import summarize_caption_frames
    def caption_rows():
        for path in stats:
            with path.open() as fh:
                for line in fh:
                    if line.strip():
                        yield json.loads(line)
    rep["caption_safe_area_diagnostic"] = summarize_caption_frames(caption_rows())
    if ep:
        rec = record or (json.loads(record_path.read_text()) if record_path and record_path.exists() else None)
        rep["moves"] = check_moves(ep, rec)
    an = json.loads(analysis_path.read_text()) if analysis_path and analysis_path.exists() else None
    rep["commentary"] = check_commentary(narration_path, an)
    if vision:
        rep["vision"] = check_vision(video, vision, label)
    hard = [k for k in ("container", "loudness", "black_freeze", "board", "moves") if rep.get(k, {}).get("pass") is False]
    soft = [k for k in ("commentary", "vision") if rep.get(k, {}).get("pass") is False]
    unchecked = [k for k in ("board", "moves", "commentary", "vision") if k in rep and rep[k].get("pass") is None]
    rep["failed"] = hard + soft
    rep["unchecked"] = unchecked
    rep["verdict"] = "PASS" if not hard and not soft else "FAIL"
    QA_DIR.mkdir(parents=True, exist_ok=True)
    (QA_DIR / f"{label}.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    return rep


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--episode")
    ap.add_argument("--kind", default="long", choices=["long", "short", "trailer"])
    ap.add_argument("--record")
    ap.add_argument("--analysis")
    ap.add_argument("--narration")
    ap.add_argument("--vision", type=int, default=0, help="number of frames for Claude Vision (0 = skip)")
    a = ap.parse_args()
    rep = run_qa(Path(a.video), Path(a.episode) if a.episode else None, a.kind,
                 Path(a.record) if a.record else None, Path(a.analysis) if a.analysis else None,
                 Path(a.narration) if a.narration else None, a.vision)
    print(json.dumps({k: (v if k in ("verdict", "failed", "unchecked", "id") else v.get("pass") if isinstance(v, dict) else v)
                      for k, v in rep.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
