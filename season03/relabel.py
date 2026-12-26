"""Bản sửa nhãn cho phim Mùa 3 đã giao: khối "biến phân tích, không phải ván thật" hiện trên đúng các nước đã đi thật.

Chỉ vẽ lại lớp bảng thông tin (web/broadcast) rồi ghép với lớp bàn 3D, tiếng và phụ đề đã có. Phim cũ giữ nguyên; bản mới là
<TẬP>_FILM_1080p_v2.mp4. Ảnh bìa làm lại theo kiểu mới, gói seo/season03/<TẬP>/ trỏ sang phim mới. Không gọi API.

    COVUA_SEASON=S03 python -m season03.relabel --ep WCL051 [--workers 4]
"""
import argparse
import json
import math
import subprocess
from pathlib import Path

from cinematic_engine import intro, v3_render as R
from season01 import run as S


def real_moves(ui: dict) -> list[dict]:
    """Blocks whose whole line is what was then played."""
    ev, out = ui["events"], []
    for b in ui.get("pv_blocks") or []:
        i = max((k for k, e in enumerate(ev) if e["impact_time"] <= b["t0"] + 1e-6), default=-1)
        line = b["text"].split()
        if [e["san"] for e in ev[i + 1:i + 1 + len(line)]] == line:
            out.append(b)
    return out


def panel_diff(a: Path, b: Path, t: float, box: list[int]) -> float:
    """Mean grey difference (0-255) of one region of two films at time t."""
    import numpy as np
    x, y, w, h = box
    f = [np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(p), "-frames:v", "1", "-vf", f"crop={w}:{h}:{x}:{y}",
                                       "-f", "rawvideo", "-pix_fmt", "gray", "-"], check=True, capture_output=True).stdout, np.uint8).astype(float) for p in (a, b)]
    return float(np.abs(f[0] - f[1]).mean())


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True)
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    ep, d, v3 = a.ep, S.DELIV / a.ep, S.WORK / "episodes" / a.ep / "v3"
    ui = json.loads((v3 / "ui.json").read_text())
    bad = real_moves(ui)
    print(ep, "khối nhầm:", [(round(b["t0"], 1), round(b["t1"], 1), b["text"]) for b in bad])
    if not bad:
        return
    old, new, film = S.master_path(ep), d / f"{ep}_MASTER_1080p_v2.mp4", d / f"{ep}_FILM_1080p_v2.mp4"
    battle = S.WORK / "render" / f"{ep}_v3_battle" / "layer.mp4"
    for p in (old, battle):
        if not p.exists():
            raise SystemExit(f"thiếu {p}")
    for p in (new, film):
        if p.exists():
            raise SystemExit(f"{p} đã có: không ghi đè")
    t0s = {b["t0"] for b in bad}
    ui["pv_blocks"] = [b for b in ui["pv_blocks"] if b["t0"] not in t0s]
    ui["arrows"] = [x for x in ui["arrows"] if not (x.get("kind") == "line" and x["t0"] in t0s)]
    plan = v3 / "ui_v2.json"
    plan.write_text(json.dumps(ui, ensure_ascii=False))
    lay = R.render_layer(plan, "broadcast", S.WORK / "render" / f"{ep}_v3_ui_v2", a.workers, 240, crf=14)
    srt = S.WORK / "episodes" / ep / "subtitles.srt"
    R.composite(Path(lay["video"]), battle, ui["layout"]["hole"], S.WORK / "audio" / f"{ep}.wav", srt, new, ui["duration"],
                preset="faster", draft=True, can=ui.get("can_canh"))
    # the 3D board and the 2D board outside the corrected windows must be the film that passed QA
    hole = ui["layout"]["hole"]
    ts = [ui["duration"] * k / 13 for k in range(1, 13)]
    board = max(panel_diff(old, new, t, hole) for t in ts)
    if board > 1.5:
        raise SystemExit(f"bàn 3D lệch {board:.2f}: dừng, chưa giao")
    tmp = d / f"{ep}_FILM_v2.tmp.mp4"
    for x in (tmp, tmp.with_suffix(".srt")):
        x.unlink(missing_ok=True)
    intro.attach(S.opening_file(), new, tmp, srt)
    tmp.with_suffix(".srt").unlink(missing_ok=True)
    tmp.replace(film)
    dur = float(S.ffprobe(film)["format"]["duration"])
    if abs(dur - float(S.ffprobe(d / f"{ep}_FILM_1080p.mp4")["format"]["duration"])) > 0.1:
        raise SystemExit("thời lượng phim mới khác phim cũ")
    s = json.loads((d / f"{ep}_SEO.json").read_text())
    thumb = d / f"{ep}_THUMBNAIL_v2.jpg"
    S.thumbnail(ep, new, s["thumbnail_text"], thumb)
    S.publish_pack(ep, {"file": film.name, "sha256": S.sha256(film)}, d / f"{ep}_SUBTITLE.srt", thumb, s,
                   S.shift_chapters(S.chapters(ep), intro.SECONDS), dur)
    print(json.dumps({"film": str(film), "seconds": round(dur, 2), "MiB": math.ceil(film.stat().st_size / 2**20), "board_diff_max": round(board, 3),
                      "removed": len(bad)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
