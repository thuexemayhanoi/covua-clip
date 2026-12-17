"""A short sample of a finished V3 episode drawn with another UI version or theme, without rendering the episode:
the UI layer is rendered for the window only, and the episode's finished 3D layer and sound mix are cut to the same
frames. Used to show a V3.1 palette before the owner picks one (no batch render before that choice).

    python -m cinematic_engine.v3_sample --ep V3EP001 --ui-version 3.1 --theme v31_sage --start 143.17 --end 158.83

Refuses to cut a 3D layer that is older than its plan or the arena page (its segment key must match).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

from cinematic_engine import broadcast as B
from cinematic_engine import v3_render as R
from cinematic_engine.v3_compose import _node_env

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


def run(ep_id: str, version: str, theme: str, start: float, end: float, out: Path | None = None) -> dict:
    v3 = WORK / "episodes" / ep_id / "v3"
    ui = json.loads((v3 / "ui.json").read_text())
    fps = ui.get("fps", 30)
    a, b = round(start * fps), round(end * fps) - 1
    t0, dur = a / fps, (b - a + 1) / fps          # both layers and the sound cut on the same frame grid
    if not battle_layer_is_current(ep_id):
        raise SystemExit(f"{ep_id}: the 3D layer is missing or older than its plan; render the episode first")
    name = f"{ep_id}_{version.replace('.', '')}_{theme}_{a}_{b}"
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
    # seek half a frame early: "-ss" at the frame's own time, once rounded, can land on the next frame (3D one
    # frame ahead of the board); -frames:v then takes exactly the window
    subprocess.run(ff + ["-ss", f"{max(0.0, t0 - 0.5 / fps):.4f}", "-i", str(WORK / "render" / f"{ep_id}_v3_battle" / "layer.mp4"),
                         "-frames:v", str(b - a + 1), "-c:v", "libx264", "-crf", "14", "-preset", "fast", "-an",
                         str(battle_mp4)], check=True)
    wav = wd / "mix.wav"
    subprocess.run(ff + ["-ss", f"{t0:.4f}", "-t", f"{dur:.4f}", "-i", str(WORK / "audio" / f"{ep_id}.wav"),
                         "-af", f"afade=t=in:d=0.25,afade=t=out:st={dur - 0.6:.3f}:d=0.6", str(wav)], check=True)
    out = out or (ROOT / "out" / "samples" / f"{name}.mp4")
    comp = R.composite(ui_mp4, battle_mp4, plan["layout"]["hole"], wav, None, out, dur)
    report = {"ep": ep_id, "ui_version": version, "theme": theme, "frames": [a, b], "start_s": round(t0, 3),
              "duration_s": round(dur, 3), "ui_layer": ui_info, "composite": comp, "wall_s": round(time.time() - clock, 1)}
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
    a = ap.parse_args()
    print(json.dumps(run(a.ep, a.ui_version, a.theme, a.start, a.end, a.out), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
