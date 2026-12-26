"""Dựng lại chỉ những đoạn có quân ăn quân sau khi mã cảnh đánh đổi; giữ nguyên các đoạn khác của lớp bàn 3D.

    python -m cinematic_engine.reuse_segments --ep WCL060 --from-commit <commit đã dựng bản cũ>

Chỉ dùng khi thay đổi mã chỉ ảnh hưởng tới lúc ăn quân. Đoạn cũ được nhận lại khi đúng là dựng từ cùng battle.json với mã ở
commit đó (so khóa băm) và không chạm cửa sổ ăn quân nào; mọi đoạn khác bị render_layer dựng lại như thường.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from cinematic_engine.v3_render import ROOT, WORK, _render_key

PAGE, CRF, PRESET = "arena", 16, "faster"          # như render_layer gọi cho lớp battle
TRUOC, SAU = 0.6, 0.9                               # giây: quân quay mặt trước nước đi và trở về tư thế sau đó


def key_at(commit: str, plan: Path, seg: int) -> str:
    """_render_key, nhưng đọc web/arena ở một commit cũ."""
    h = hashlib.sha256(plan.read_bytes())
    ten = subprocess.run(["git", "ls-tree", "-r", "--name-only", commit, "web/arena"], cwd=ROOT, check=True, capture_output=True, text=True).stdout.split("\n")
    for f in sorted(ROOT / t for t in ten if t):
        if f.suffix in (".js", ".html", ".css", ".json"):
            h.update(f.name.encode()); h.update(subprocess.run(["git", "show", f"{commit}:{f.relative_to(ROOT)}"], cwd=ROOT, check=True, capture_output=True).stdout)
    h.update(f"{PAGE}|{seg}|{CRF}|{PRESET}".encode())
    return h.hexdigest()[:16]


def capture_windows(plan: dict) -> list[tuple[float, float]]:
    return [(p["t0"] - TRUOC, p["t1"] + SAU) for p in plan["plies"] if p.get("capture")]


def keep(plan: dict, i: int, seg: int) -> bool:
    fps = plan.get("fps", 30); a, b = i * seg / fps, (i + 1) * seg / fps
    return not any(a < t1 and b > t0 for t0, t1 in capture_windows(plan))


def restamp(ep: str, commit: str, seg: int = 240) -> dict:
    p = WORK / "episodes" / ep / "v3" / "battle.json"; plan = json.loads(p.read_text()); d = WORK / "render" / f"{ep}_v3_battle"
    cu, moi = key_at(commit, p, seg), _render_key(p, PAGE, seg, CRF, PRESET)
    giu = dung_lai = la = 0
    for f in sorted(d.glob("seg_*.done")):
        x = json.loads(f.read_text())
        if x.get("key") != cu: la += x.get("key") != moi; continue
        if keep(plan, int(f.stem.split("_")[1]), seg): f.write_text(json.dumps(dict(x, key=moi, reused_from=cu))); giu += 1
        else: dung_lai += 1
    return {"ep": ep, "kept": giu, "rerender": dung_lai, "other_plan": la, "old_key": cu, "new_key": moi}


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--ep", required=True); a.add_argument("--from-commit", required=True); a = a.parse_args()
    print(json.dumps(restamp(a.ep, a.from_commit)))
