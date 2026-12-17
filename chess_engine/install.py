"""Build / locate Stockfish and verify the NNUE network.

Source: official GitHub repo (GPL-3.0), pinned tag. The NNUE file name embeds the first
12 hex chars of its SHA-256 (nn-<sha12>.nnue); we verify that and record the full hash.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

from . import hardware

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache"
SRC = CACHE / "stockfish-src"
BIN_DIR = CACHE / "bin"
TAG = "sf_19"
REPO = "https://github.com/official-stockfish/Stockfish"
MANIFEST = ROOT / "evidence" / "engine_manifest.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def binary_path() -> Path:
    return BIN_DIR / "stockfish"


def build(arch: str | None = None, force: bool = False) -> Path:
    arch = arch or hardware.best_arch()[0]
    out = binary_path()
    if out.exists() and not force:
        return out
    if not (SRC / "src").exists():
        subprocess.run(["git", "clone", "--depth", "1", "--branch", TAG, REPO, str(SRC)], check=True)
    subprocess.run(["make", "-j", str(hardware.physical_cores()), "profile-build", f"ARCH={arch}", "COMP=gcc"],
                   cwd=SRC / "src", check=True)
    BIN_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC / "src" / "stockfish", out)
    for net in (SRC / "src").glob("nn-*.nnue"):
        shutil.copy2(net, BIN_DIR / net.name)
    return out


def default_net_names() -> list[str]:
    names = []
    for header in ("evaluate.h",):
        p = SRC / "src" / header
        if p.exists():
            names += re.findall(r'"(nn-[0-9a-f]{12}\.nnue)"', p.read_text())
    return names


def verify() -> dict:
    """Check binary + network(s); write evidence/engine_manifest.json."""
    b = binary_path()
    if not b.exists():
        raise FileNotFoundError("Stockfish not built. Run: python studio.py doctor --build")
    p = subprocess.run([str(b)], input="uci\nquit\n", capture_output=True, text=True, timeout=30)
    idname = next((l[8:] for l in p.stdout.splitlines() if l.startswith("id name ")), "?")
    p2 = subprocess.run([str(b), "compiler"], capture_output=True, text=True, timeout=30)
    nets = []
    for name in default_net_names():
        f = BIN_DIR / name
        rec = {"file": name, "present": f.exists()}
        if f.exists():
            digest = sha256(f)
            rec.update(sha256=digest, bytes=f.stat().st_size,
                       name_matches_sha=name[3:15] == digest[:12])
        nets.append(rec)
    git_rev = ""
    if (SRC / ".git").exists():
        git_rev = subprocess.run(["git", "-C", str(SRC), "rev-parse", "HEAD"], capture_output=True,
                                 text=True).stdout.strip()
    manifest = {
        "engine": idname,
        "tag": TAG,
        "source": REPO,
        "source_commit": git_rev,
        "license": "GPL-3.0 (engine and default NNUE network distributed with it)",
        "binary_sha256": sha256(b),
        "binary_bytes": b.stat().st_size,
        "compiler_info": p2.stdout.strip().splitlines()[:12],
        "arch": hardware.best_arch()[0],
        "nets": nets,
        "nets_embedded_in_binary": True,
        "ok": idname.startswith("Stockfish") and all(n.get("name_matches_sha") for n in nets if n["present"]),
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=1))
    return manifest


if __name__ == "__main__":
    build()
    print(json.dumps(verify(), indent=1))
