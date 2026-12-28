"""V3 broadcast render: layers rendered separately, then composited and muxed with ffmpeg.

    python -m cinematic_engine.v3_render --ep V3S01 [--workers 3] [--seg 240]

Layers (work/episodes/<EP>/v3/):
  battle.json  -> 3D battle panel, 528x902 portrait (arena page, Chromium + SwiftShader WebGL)
  ui.json      -> 2D board + match info + subtitle bar, 1920x1080 (broadcast page, canvas 2D)
  audio        -> work/audio/<EP>.wav (same mixer as V1/V2: narration, impact SFX, ambience, music, -14 LUFS)
Composite: one ffmpeg pass overlays the 3D layer into the left frame's hole, then muxes audio and Vietnamese
subtitles. Segments are resumable (a finished part is never rendered again).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cinematic_engine.v3_compose import CAPTURE, ROOT, _node_env
from copyright_guard import preflight, finalize_mux

WORK = ROOT / "work"


def _segment(plan: Path, page: str, seg_dir: Path, i: int, a: int, b: int, crf: int, preset: str, key: str = "") -> dict:
    out = seg_dir / f"seg_{i:05d}.mp4"
    done = seg_dir / f"seg_{i:05d}.done"
    # a finished segment is reused only when it was rendered from the same plan and page code (key)
    if out.exists() and done.exists() and json.loads(done.read_text()).get("key") == key:
        return dict(json.loads(done.read_text()), skipped=True)
    t0 = time.time()
    cmd = ["node", str(CAPTURE), "frames", "--episode", str(plan), "--start", str(a), "--end", str(b), "--out", str(out),
           "--stats", str(seg_dir / f"seg_{i:05d}.jsonl"), "--crf", str(crf), "--preset", preset, "--page", page]
    r = subprocess.run(cmd, capture_output=True, text=True, env=_node_env(), cwd=ROOT)
    if r.returncode != 0:
        raise RuntimeError(f"{page} segment {i} failed: {r.stderr[-1500:]}")
    info = json.loads(r.stdout.strip().splitlines()[-1])
    info.update(seg=i, wall_s=round(time.time() - t0, 2), key=key)
    done.write_text(json.dumps(info))
    return info


def _render_key(plan: Path, page: str, seg: int, crf: int, preset: str) -> str:
    """Hash of everything a segment's pixels depend on: the plan, the page's JS/HTML/CSS/JSON and the encoder settings."""
    h = hashlib.sha256(plan.read_bytes())
    dirs = {"arena": ["arena"], "intro": ["intro", "arena"]}.get(page, ["broadcast"])      # the opening uses the arena's pieces
    for f in (f for d in dirs for f in sorted((ROOT / "web" / d).rglob("*"))):
        if f.is_file() and f.suffix in (".js", ".html", ".css", ".json"):   # themes*.json set colours and sizes
            h.update(f.name.encode()); h.update(f.read_bytes())
    h.update(f"{page}|{seg}|{crf}|{preset}".encode())
    return h.hexdigest()[:16]


def render_layer(plan: Path, page: str, seg_dir: Path, workers: int, seg: int, crf: int, preset: str = "faster") -> dict:
    ep = json.loads(plan.read_text())
    fps = ep.get("fps", 30)
    total = int(math.ceil(ep["duration"] * fps))
    seg_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(i, a, min(a + seg - 1, total - 1)) for i, a in enumerate(range(0, total, seg))]
    key = _render_key(plan, page, seg, crf, preset)
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(lambda j: _segment(plan, page, seg_dir, j[0], j[1], j[2], crf, preset, key), jobs))
    wall = time.time() - t0
    lst = seg_dir / "concat.txt"
    lst.write_text("".join(f"file '{seg_dir / f'seg_{i:05d}.mp4'}'\n" for i, _, _ in jobs))
    video = seg_dir / "layer.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(video)], check=True)
    fresh = [r for r in results if not r.get("skipped")]
    spf = [r["s_per_frame"] for r in results if r.get("s_per_frame")]
    return {"layer": page, "video": str(video), "frames": total, "size": [ep["width"], ep["height"]], "segments": len(jobs),
            "workers": workers, "wall_s": round(wall, 1) if fresh else None,
            "s_per_frame_single": round(sum(spf) / len(spf), 4) if spf else None,
            "frames_per_s_wall": round(total / wall, 2) if fresh and wall else None}


def layer_slices(plan: Path, page: str, seg_dir: Path, first: int, end: int, workers: int) -> Path:
    """Frames first..end-1 of one page, rendered in parallel slices of the same plan (the pages are pure functions of t)."""
    seg_dir.mkdir(parents=True, exist_ok=True)
    edges = [first + round((end - first) * i / workers) for i in range(workers + 1)]
    key = f"{_render_key(plan, page, end - first, 14, 'faster')}_{first}_{end}_{workers}"     # same plan, other frames: other pictures
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(lambda i: _segment(plan, page, seg_dir, i, edges[i], edges[i + 1] - 1, 14, "faster", key), range(workers)))
    lst, video = seg_dir / "concat.txt", seg_dir / "layer.mp4"
    lst.write_text("".join(f"file '{seg_dir / f'seg_{i:05d}.mp4'}'\n" for i in range(workers)))
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(video)], check=True)
    return video


def composite(ui: Path, battle: Path, hole: list[int], audio: Path | None, srt: Path | None, out: Path, duration: float,
              crf: int = 17, preset: str = "medium", draft: bool = False, can: dict | None = None) -> dict:
    """draft: an unmarked review copy for QA (owner's choice: QA the draft now, CVW1-mark it later with
    `python -m copyright_guard mark <draft> <new.mp4>` on the machine that holds the private config and registry)."""
    if draft:
        if out.exists():
            raise FileExistsError(f"{out} exists: a draft is never overwritten, pass a new --out")
    else:
        preflight(out)
    x, y, w, h = hole
    t0 = time.time()
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(ui), "-i", str(battle)]
    if audio:
        cmd += ["-i", str(audio)]
    if srt:
        cmd += ["-i", str(srt)]
    graph = f"[1:v]scale={w}:{h}:flags=lanczos,setsar=1[b];[0:v][b]overlay={x}:{y}:eof_action=repeat,format=yuv420p[v]"
    if can and can["cua"]:      # the close-up strip under the 3D panel goes into the right column while a capture plays
        cx, cy, cw, ch = can["rect"]
        on = "+".join(f"between(t,{a - 0.002:.3f},{b + 0.002:.3f})" for a, b, *_ in can["cua"])
        graph = (f"[1:v]setsar=1,split[s1][s2];[s1]crop={w}:{h}:0:0[b];[s2]crop={cw}:{ch}:0:{h}[c];[0:v][b]overlay={x}:{y}:eof_action=repeat[m];"
                 f"[m][c]overlay={cx}:{cy}:eof_action=repeat:enable='{on}',format=yuv420p[v]")
    cmd += ["-filter_complex", graph, "-map", "[v]"]
    if audio:
        cmd += ["-map", "2:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    if srt:
        cmd += ["-map", f"{3 if audio else 2}:0", "-c:s", "mov_text", "-metadata:s:s:0", "language=vie"]
    cmd += ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-profile:v", "high", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-r", "30",
            "-t", f"{duration:.3f}", "-movflags", "+faststart"]
    out.parent.mkdir(parents=True, exist_ok=True)
    if draft:
        subprocess.run([*cmd, str(out)], check=True)
        return {"out": str(out), "wall_s": round(time.time() - t0, 1), "bytes": out.stat().st_size,
                "copyright_video_id": None, "draft_unmarked": True}
    copyright_id = finalize_mux(cmd, out)
    return {"out": str(out), "wall_s": round(time.time() - t0, 1), "bytes": out.stat().st_size,
            "copyright_video_id": copyright_id}


def impact_times(tl_p: Path) -> dict[int, float]:
    """Capture SFX land on the visual impact of the master timeline (the 3D hit, measured by gate_sync)."""
    if not tl_p.exists():
        return {}
    return {e["ply"]: e["impact_time"] for e in json.loads(tl_p.read_text())["events"] if e.get("captured_piece_id")}


def run(ep_id: str, workers: int = 3, seg: int = 240, out: Path | None = None, draft: bool = False,
        composite_preset: str = "medium") -> dict:
    if draft:
        out = out or (ROOT / "out" / "drafts" / f"{ep_id}.mp4")
        if out.exists():
            raise FileExistsError(f"{out} exists: a draft is never overwritten, pass a new --out")
    else:
        out = out or (ROOT / "out" / f"{ep_id}.mp4")
        preflight(out)
    ep_dir = WORK / "episodes" / ep_id
    v3 = ep_dir / "v3"
    ui_plan, battle_plan = v3 / "ui.json", v3 / "battle.json"
    ui = json.loads(ui_plan.read_text())
    audio = WORK / "audio" / f"{ep_id}.wav"
    narr_p = ep_dir / "narration.json"
    report = {"ep": ep_id, "layers": {}}
    report["layers"]["battle"] = render_layer(battle_plan, "arena", WORK / "render" / f"{ep_id}_v3_battle", workers, seg, crf=16)
    report["layers"]["ui"] = render_layer(ui_plan, "broadcast", WORK / "render" / f"{ep_id}_v3_ui", workers, seg, crf=14)
    # mixed after the pictures: a sound fix made during those hours is in the film (WCL097 carried a mix older than the fix).
    # The mix is rebuilt when the narration, the episode timing or the master timeline is newer than it
    tl_p = v3 / "timeline.json"
    # ... or when the sound code is newer (WCL066: the king's clash was fixed, the film still carried the old mix)
    deps = [narr_p, ep_dir / "episode.json", tl_p, *sorted((ROOT / "audio").glob("*.py"))]
    stale = audio.exists() and max(p.stat().st_mtime for p in deps if p.exists()) > audio.stat().st_mtime
    if not audio.exists() or stale:
        from audio import mixer
        ep = json.loads((ep_dir / "episode.json").read_text())
        narr = json.loads((ep_dir / "narration.json").read_text())
        mixer.build(ep, narr, audio, impact_at=impact_times(tl_p))
    srt = ep_dir / "subtitles.srt"
    report["composite"] = composite(Path(report["layers"]["ui"]["video"]), Path(report["layers"]["battle"]["video"]),
                                    ui["layout"]["hole"], audio, srt if srt.exists() else None, out, ui["duration"],
                                    preset=composite_preset, draft=draft, can=ui.get("can_canh"))
    (v3 / "render_report.json").write_text(json.dumps(report, indent=1))
    # committed copy (paths made repo-relative): the benchmark tables are built from this file
    rel = json.loads(json.dumps(report).replace(str(ROOT) + "/", ""))
    rel["utc"] = __import__("datetime").datetime.now(__import__("datetime").timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    bench = ROOT / "evidence" / "benchmarks" / f"{ep_id}_v3_render.json"
    prev = json.loads(bench.read_text()) if bench.exists() else {}
    for name, lay in rel["layers"].items():
        # a layer reused from finished segments was not timed now: keep its last measured run, marked as such
        old = prev.get("layers", {}).get(name)
        if lay.get("wall_s") is None and old and old.get("wall_s") is not None:
            rel["layers"][name] = dict(old, reused_segments=True, measured_utc=old.get("measured_utc") or prev.get("utc"))
        elif lay.get("wall_s") is not None:
            lay["measured_utc"] = rel["utc"]
    bench.write_text(json.dumps(rel, indent=1))
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--seg", type=int, default=240)
    ap.add_argument("--out")
    ap.add_argument("--draft", type=int, default=0, help="1: unmarked review copy under out/drafts/ (mark it later)")
    a = ap.parse_args()
    print(json.dumps(run(a.ep, a.workers, a.seg, Path(a.out) if a.out else None, bool(a.draft)), indent=1))


if __name__ == "__main__":
    main()
