"""V3 broadcast compositing: the 3D battle layer (portrait, 528x902) is rendered by the arena page, the 2D board,
match info and subtitle layers by the broadcast page; both are deterministic in t and are put together here.

Stills (layout proofs) are composited with Pillow; video layers are joined with one ffmpeg overlay pass in
`cinematic_engine.v3_render`.
"""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "renderer" / "capture.mjs"


def _node_env() -> dict:
    env = dict(os.environ)
    extra = [p for p in ("/opt/node-tools/node_modules", str(ROOT / "web" / "node_modules")) if Path(p).exists()]
    env["NODE_PATH"] = os.pathsep.join(extra + ([env["NODE_PATH"]] if env.get("NODE_PATH") else []))
    return env


def capture_stills(plan: Path, times: list[float], out_stem: Path, page: str = "arena") -> list[dict]:
    """Render stills of a plan at the given times; returns the page stats per still (one JSON line each)."""
    cmd = ["node", str(CAPTURE), "still", "--episode", str(plan), "--t", ",".join(f"{t:g}" for t in times),
           "--out", str(out_stem)]
    if page != "arena":
        cmd += ["--page", page]
    res = subprocess.run(cmd, capture_output=True, text=True, env=_node_env(), cwd=ROOT)
    if res.returncode != 0:
        raise RuntimeError(f"capture failed: {res.stderr[-800:]}")
    stats = []
    for line in res.stdout.splitlines():
        line = line.strip()
        if line.startswith("{") and '"still"' in line:
            stats.append(json.loads(line))
    return stats


def composite(ui_img: Path, battle_img: Path, hole: list[int], out: Path) -> Path:
    x, y, w, h = hole
    base = Image.open(ui_img).convert("RGB")
    b = Image.open(battle_img).convert("RGB")
    if b.size != (w, h):
        b = b.resize((w, h), Image.LANCZOS)
    base.paste(b, (x, y))
    out.parent.mkdir(parents=True, exist_ok=True)
    base.save(out, optimize=True)
    return out


def layout_stills(ui_plans: dict[str, Path], battle_plan: Path, t: float, out_paths: dict[str, Path]) -> dict:
    """One 3D still shared by every theme (same position, same instant), one UI still per theme."""
    hole = json.loads(Path(next(iter(ui_plans.values()))).read_text())["layout"]["hole"]
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        bstats = capture_stills(battle_plan, [t], td / "battle.jpg")
        bimg = Path(bstats[0]["still"])
        report = {"t": t, "battle": {k: bstats[0].get(k) for k in ("shot", "triangles", "cam")}, "themes": {}}
        for theme, plan in ui_plans.items():
            st = capture_stills(plan, [t], td / f"ui_{theme}.jpg", page="broadcast")
            composite(Path(st[0]["still"]), bimg, hole, out_paths[theme])
            report["themes"][theme] = {"out": str(out_paths[theme]), "board": st[0].get("board")}
    return report
