"""Segmented, resumable, parallel CPU render of an episode timeline + final mux.

    python -m renderer.render --episode work/episodes/EP001/episode.json --audio work/audio/EP001.wav \
        --out out/EP001.mp4 [--workers 2] [--seg 240] [--frames a:b]

Each segment is an independent capture process (Chromium/SwiftShader) writing an H.264
part; finished parts are kept, so an interrupted render resumes where it stopped.
Output: 1920x1080 (or 1080x1920) 30 fps, H.264 High yuv420p BT.709, AAC 48 kHz, +faststart.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from copyright_guard import preflight, finalize_mux

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "renderer" / "capture.mjs"


def render_segment(ep_path: Path, seg_dir: Path, i: int, a: int, b: int, crf: int, preset: str) -> dict:
    out = seg_dir / f"seg_{i:05d}.mp4"
    stats = seg_dir / f"seg_{i:05d}.jsonl"
    if out.exists() and (seg_dir / f"seg_{i:05d}.done").exists():
        return {"seg": i, "skipped": True}
    t0 = time.time()
    r = subprocess.run(["node", str(CAPTURE), "frames", "--episode", str(ep_path), "--start", str(a), "--end", str(b),
                        "--out", str(out), "--stats", str(stats), "--crf", str(crf), "--preset", preset],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"segment {i} failed: {r.stderr[-2000:]}")
    info = json.loads(r.stdout.strip().splitlines()[-1])
    info.update(seg=i, wall_s=round(time.time() - t0, 2))
    (seg_dir / f"seg_{i:05d}.done").write_text(json.dumps(info))
    return info


def render(ep_path: Path, out: Path, audio: Path | None, workers: int = 2, seg: int = 240, frames: tuple[int, int] | None = None,
           crf: int = 18, preset: str = "faster", srt: Path | None = None) -> dict:
    preflight(out)  # Fail before using CPU or replacing any older video.
    ep = json.loads(ep_path.read_text())
    fps = ep.get("fps", 30)
    total = int(math.ceil(ep["duration"] * fps))
    a0, b0 = frames or (0, total - 1)
    seg_dir = ROOT / "work" / "render" / ep.get("id", ep_path.parent.name)
    seg_dir.mkdir(parents=True, exist_ok=True)
    jobs = []
    i = a0 // seg
    for a in range(a0 - a0 % seg, b0 + 1, seg):
        jobs.append((i, max(a, a0), min(a + seg - 1, b0)))
        i += 1
    t0 = time.time()
    results = []
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(render_segment, ep_path, seg_dir, i, a, b, crf, preset) for i, a, b in jobs]
        for f in futs:
            results.append(f.result())
            done = sum(1 for r in results)
            print(f"[render] {done}/{len(jobs)} segments", flush=True)
    wall = time.time() - t0
    # concat (stream copy: all parts share encoder settings)
    lst = seg_dir / "concat.txt"
    lst.write_text("".join(f"file '{seg_dir / f'seg_{i:05d}.mp4'}'\n" for i, _, _ in jobs))
    video = seg_dir / "video.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(video)], check=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(video)]
    if audio:
        a_start = a0 / fps
        cmd += ["-ss", f"{a_start:.3f}", "-i", str(audio)] if a0 else ["-i", str(audio)]
    if srt:
        cmd += ["-i", str(srt)]
    cmd += ["-map", "0:v:0"]
    if audio:
        cmd += ["-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    if srt:
        cmd += ["-map", f"{2 if audio else 1}:0", "-c:s", "mov_text", "-metadata:s:s:0", "language=vie"]
    # explicit length = the rendered frames; never -shortest (a subtitle stream ends at the last caption and would cut the video)
    cmd += ["-c:v", "copy", "-t", f"{(b0 - a0 + 1) / fps:.3f}", "-movflags", "+faststart"]
    protected_start = time.monotonic()
    copyright_id = finalize_mux(cmd, out, episode=ep.get("id") or out.stem)
    copyright_s = time.monotonic() - protected_start
    # aggregate stats
    sp = []
    cov = []
    for i, _, _ in jobs:
        f = seg_dir / f"seg_{i:05d}.jsonl"
        if f.exists():
            for line in f.read_text().splitlines():
                d = json.loads(line)
                sp.append(d["ms"] / 1000)
                cov.append((d.get("shot"), d.get("boardInside", 0), d.get("boardArea", 0)))
    rendered = [r for r in results if not r.get("skipped")]
    report = {"episode": ep.get("id"), "out": str(out), "frames": b0 - a0 + 1, "segments": len(jobs), "workers": workers,
              "wall_s": round(wall, 1), "frames_per_s_wall": round((b0 - a0 + 1) / wall, 3) if wall and rendered else None,
              "s_per_frame_single": round(sum(sp) / len(sp), 3) if sp else None,
              "board_visible_pct": round(100 * sum(1 for c in cov if c[1] >= 0.5) / len(cov), 1) if cov else None,
              "board_readable_pct": round(100 * sum(1 for c in cov if c[1] >= 0.5 and c[2] >= 0.08) / len(cov), 1) if cov else None,
              "resumed_segments": sum(1 for r in results if r.get("skipped")),
              "copyright_video_id": copyright_id, "copyright_mux_s": round(copyright_s, 1)}
    (seg_dir / "render_report.json").write_text(json.dumps(report, indent=1))
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--episode", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--audio")
    ap.add_argument("--srt")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--seg", type=int, default=240)
    ap.add_argument("--frames")
    ap.add_argument("--crf", type=int, default=18)
    ap.add_argument("--preset", default="faster")
    a = ap.parse_args()
    fr = tuple(int(x) for x in a.frames.split(":")) if a.frames else None
    rep = render(Path(a.episode), Path(a.out), Path(a.audio) if a.audio else None, a.workers, a.seg, fr, a.crf, a.preset,
                 Path(a.srt) if a.srt else None)
    print(json.dumps(rep))


if __name__ == "__main__":
    main()
