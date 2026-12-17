"""A short sample of a finished V3 episode drawn with another UI version or theme, without rendering the episode:
the UI layer is rendered for the window only, and the episode's finished 3D layer and sound mix are cut to the same
frames. Used to show a V3.1 palette before the owner picks one (no batch render before that choice).

    python -m cinematic_engine.v3_sample --ep V3EP001 --ui-version 3.1 --theme v31_sage --start 143.17 --end 158.83

Refuses to cut a 3D layer that is older than its plan or the arena page (its segment key must match).
With --render-3d 1 an episode that has no finished 3D layer (a new V3.1 paced plan) gets the 3D frames of the window
rendered (in parallel chunks) and its sound mix built from its own narration, still without rendering the episode.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from cinematic_engine import broadcast as B
from cinematic_engine import v3_render as R
from cinematic_engine.v3_compose import _node_env
from copyright_guard import preflight

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"


def battle_layer_is_current(ep_id: str) -> bool:
    """The finished 3D layer was rendered from today's battle plan and arena code (same key as v3_render)."""
    seg_dir = WORK / "render" / f"{ep_id}_v3_battle"
    done = sorted(seg_dir.glob("seg_*.done"))
    if not (seg_dir / "layer.mp4").exists() or not done:
        return False
    plan = WORK / "episodes" / ep_id / "v3" / "battle.json"
    seg = json.loads(done[0].read_text())
    first = seg.get("frames") or 0
    # v3_render renders the battle layer with crf 16, preset "faster"; the segment length is the first segment's frames
    key = R._render_key(plan, "arena", first, 16, "faster")
    return all(json.loads(d.read_text()).get("key") == key for d in done)


def ensure_mix(ep_id: str) -> Path:
    """The episode's sound mix, built by the V1/V2/V3 mixer from its narration and timeline when missing or older."""
    ep_dir = WORK / "episodes" / ep_id
    audio = WORK / "audio" / f"{ep_id}.wav"
    tl_p = ep_dir / "v3" / "timeline.json"
    deps = [ep_dir / "narration.json", ep_dir / "episode.json", tl_p]
    if not audio.exists() or max(p.stat().st_mtime for p in deps if p.exists()) > audio.stat().st_mtime:
        from audio import mixer
        ep = json.loads((ep_dir / "episode.json").read_text())
        narr = json.loads((ep_dir / "narration.json").read_text())
        mixer.build(ep, narr, audio, impact_at=R.impact_times(tl_p))
    return audio


def render_battle_window(ep_id: str, a: int, b: int, wd: Path, workers: int = 4) -> tuple[Path, dict]:
    """The 3D frames a..b of the episode's battle plan, in `workers` chunks rendered at once, joined in order."""
    plan = WORK / "episodes" / ep_id / "v3" / "battle.json"
    n = b - a + 1
    step = -(-n // workers)
    chunks = [(i, a + i * step, min(b, a + (i + 1) * step - 1)) for i in range(workers) if a + i * step <= b]

    def one(c):
        i, x, y = c
        f = wd / f"battle_{i:02d}.mp4"
        r = subprocess.run(["node", str(ROOT / "renderer" / "capture.mjs"), "frames", "--page", "arena", "--episode",
                            str(plan), "--start", str(x), "--end", str(y), "--out", str(f), "--crf", "16",
                            "--preset", "faster"], capture_output=True, text=True, env=_node_env(), cwd=ROOT)
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-1500:])
        return f
    clock = time.time()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        files = list(ex.map(one, chunks))
    lst = wd / "battle_concat.txt"
    lst.write_text("".join(f"file '{f}'\n" for f in files))
    out = wd / "battle.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", str(out)], check=True)
    return out, {"frames": n, "chunks": len(chunks), "wall_s": round(time.time() - clock, 1)}


def run(ep_id: str, version: str, theme: str, start: float, end: float, out: Path | None = None,
        render_3d: bool = False, draft: bool = False) -> dict:
    """draft: an unmarked review copy under out/drafts/samples/ for QA, never overwritten (the owner marks a copy
    later with `python -m copyright_guard mark`)."""
    v3 = WORK / "episodes" / ep_id / "v3"
    ui = json.loads((v3 / "ui.json").read_text())
    fps = ui.get("fps", 30)
    a, b = round(start * fps), round(end * fps) - 1
    t0, dur = a / fps, (b - a + 1) / fps          # both layers and the sound cut on the same frame grid
    own_3d = not battle_layer_is_current(ep_id)
    if own_3d and not render_3d:
        raise SystemExit(f"{ep_id}: the 3D layer is missing or older than its plan; render the episode first "
                         "(or pass --render-3d 1 to render the window's 3D frames)")
    name = f"{ep_id}_{version.replace('.', '')}_{theme}_{a}_{b}"
    out = out or (ROOT / "out" / ("drafts/samples" if draft else "samples") / f"{name}.mp4")
    if draft:
        if out.exists():
            raise FileExistsError(f"{out} exists: a draft is never overwritten, pass a new --out")
    else:
        preflight(out)
    wd = WORK / "samples" / name
    wd.mkdir(parents=True, exist_ok=True)
    plan = B.with_ui_version(ui, version, theme) if version != "3" else dict(ui, theme=theme)
    plan_p = wd / "ui.json"
    plan_p.write_text(json.dumps(plan, ensure_ascii=False))
    clock = time.time()
    ui_mp4 = wd / "ui.mp4"
    r = subprocess.run(["node", str(ROOT / "renderer" / "capture.mjs"), "frames", "--page", "broadcast", "--episode",
                        str(plan_p), "--start", str(a), "--end", str(b), "--out", str(ui_mp4), "--crf", "14",
                        "--preset", "faster"], capture_output=True, text=True, env=_node_env(), cwd=ROOT)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-1500:])
    ui_info = json.loads(r.stdout.strip().splitlines()[-1])
    ff = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    battle_mp4 = wd / "battle.mp4"
    battle_info = None
    if own_3d:
        battle_mp4, battle_info = render_battle_window(ep_id, a, b, wd)
    else:
        # seek half a frame early: "-ss" at the frame's own time, once rounded, can land on the next frame (3D one
        # frame ahead of the board); -frames:v then takes exactly the window
        subprocess.run(ff + ["-ss", f"{max(0.0, t0 - 0.5 / fps):.4f}", "-i", str(WORK / "render" / f"{ep_id}_v3_battle" / "layer.mp4"),
                             "-frames:v", str(b - a + 1), "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-an",
                             str(battle_mp4)], check=True)
    wav = wd / "mix.wav"
    mix = ensure_mix(ep_id) if own_3d else WORK / "audio" / f"{ep_id}.wav"
    subprocess.run(ff + ["-ss", f"{t0:.4f}", "-t", f"{dur:.4f}", "-i", str(mix),
                         "-af", f"afade=t=in:d=0.25,afade=t=out:st={dur - 0.6:.3f}:d=0.6", str(wav)], check=True)
    comp = R.composite(ui_mp4, battle_mp4, plan["layout"]["hole"], wav, None, out, dur, draft=draft)
    report = {"ep": ep_id, "ui_version": version, "theme": theme, "frames": [a, b], "start_s": round(t0, 3),
              "duration_s": round(dur, 3), "ui_layer": ui_info, "battle_window": battle_info, "composite": comp,
              "wall_s": round(time.time() - clock, 1)}
    (wd / "sample_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
    return report


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True)
    ap.add_argument("--ui-version", default="3.1", choices=sorted(B.UI_VERSIONS))
    ap.add_argument("--theme", default="v31_sage")
    ap.add_argument("--start", type=float, required=True)
    ap.add_argument("--end", type=float, required=True)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--render-3d", type=int, default=0)
    ap.add_argument("--draft", type=int, default=0, help="1: unmarked review copy under out/drafts/samples/ (mark it later)")
    a = ap.parse_args()
    print(json.dumps(run(a.ep, a.ui_version, a.theme, a.start, a.end, a.out, bool(a.render_3d), bool(a.draft)),
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
