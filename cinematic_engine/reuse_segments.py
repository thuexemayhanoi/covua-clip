"""Dựng lại chỉ những đoạn có quân ăn quân sau khi mã cảnh đánh đổi; giữ nguyên các đoạn khác của lớp bàn 3D.

    python -m cinematic_engine.reuse_segments --ep WCL060 --from-commit <commit đã dựng bản cũ>

Chỉ dùng khi thay đổi mã chỉ ảnh hưởng tới lúc ăn quân. Đoạn cũ được nhận lại khi đúng là dựng từ cùng battle.json với mã ở
commit đó (so khóa băm) và không chạm cửa sổ ăn quân nào; mọi đoạn khác bị render_layer dựng lại như thường.

--vua: bật máy cận cảnh tự canh khung (canCanh.vua trong battle.json, web/arena/js/main.js) cho riêng tập này rồi dựng lại các
đoạn có ăn quân. Bản battle.json trước đó được giữ ở battle_truoc_vua.json để tính khóa của các đoạn cũ.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import time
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


def bat_vua(p: Path) -> Path:
    """Đặt canCanh.vua trong battle.json; trả về tệp kế hoạch cũ (chưa có cờ). Chạy lại nhiều lần vẫn đúng."""
    cu = p.with_name("battle_truoc_vua.json"); plan = json.loads(p.read_text())
    if plan.get("canCanh", {}).get("vua") is True:
        if not cu.exists(): raise SystemExit(f"{p}: cờ vua đã bật nhưng thiếu {cu.name}")
        return cu
    if not plan.get("canCanh"): raise SystemExit(f"{p}: tập này không có ô cận cảnh")
    shutil.copy2(p, cu); plan["canCanh"]["vua"] = True; p.write_text(json.dumps(plan, ensure_ascii=False))
    return cu


def restamp(ep: str, commit: str, seg: int = 240, vua: bool = False) -> dict:
    p = WORK / "episodes" / ep / "v3" / "battle.json"; d = WORK / "render" / f"{ep}_v3_battle"
    cu_plan = bat_vua(p) if vua else p; plan = json.loads(p.read_text())
    cu, moi = key_at(commit, cu_plan, seg), _render_key(p, PAGE, seg, CRF, PRESET)
    giu = dung_lai = la = 0
    for f in sorted(d.glob("seg_*.done")):
        x = json.loads(f.read_text())
        if x.get("key") != cu: la += x.get("key") != moi; continue
        if keep(plan, int(f.stem.split("_")[1]), seg): f.write_text(json.dumps(dict(x, key=moi, reused_from=cu))); giu += 1
        else: dung_lai += 1
    return {"ep": ep, "kept": giu, "rerender": dung_lai, "other_plan": la, "old_key": cu, "new_key": moi}


def set_aside(ep: str, master: Path, state: Path, qa: Path) -> dict:
    """Cất bản phim cũ (không xóa) và mở lại bước render, qa: season01.run chỉ so ván và kịch bản nên nếu không sẽ dùng lại
    đúng phim cũ (nhóm C, WCL059). Phim đã giao thì từ chối. Báo cáo QA cũ được chép thành <EP>_r<n>_v3.json."""
    st = json.loads(state.read_text()) if state.exists() else {"stages": {}}
    if st["stages"].get("deliver", {}).get("done"):
        raise SystemExit(f"{ep} đã giao: không dựng lại, không ghi đè")
    ra = {}
    if qa.exists() and master.exists():
        n = 1
        while (cu := qa.with_name(f"{ep}_r{n}_v3.json")).exists(): n += 1
        shutil.copy2(qa, cu); ra["qa"] = cu.name
    tag = f"cu_{int(time.time())}"
    for f in (master, master.with_suffix(".stamp.json")):
        if f.exists(): moi = f.with_name(f"{tag}_{f.name}"); f.rename(moi); ra[f.name] = moi.name
    mo = [k for k in ("render", "qa") if st["stages"].pop(k, None)]
    if mo: state.write_text(json.dumps(st, ensure_ascii=False, indent=1))
    return {"set_aside": ra, "reopened": mo}


if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--ep", required=True); a.add_argument("--from-commit", required=True); a.add_argument("--vua", action="store_true"); a = a.parse_args()
    from season01 import run as S
    st = json.loads(S.state_path(a.ep).read_text()) if S.state_path(a.ep).exists() else {"stages": {}}
    if st["stages"].get("deliver", {}).get("done"): raise SystemExit(f"{a.ep} đã giao: không dựng lại, không ghi đè")
    r = restamp(a.ep, a.from_commit, vua=a.vua)
    if r["kept"]: r |= set_aside(a.ep, S.master_path(a.ep), S.state_path(a.ep), ROOT / "evidence" / "qa" / f"{a.ep}_v3.json")
    print(json.dumps(r, ensure_ascii=False))
