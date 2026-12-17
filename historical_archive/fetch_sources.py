"""Download the raw sources listed in sources_manifest.json and check their SHA-256.

Raw files are not committed (TWIC zips alone are >100 MB). Run this on a fresh
checkout before `python -m chess_database.world_championship.legends`.
Wikipedia pages are fetched at the pinned revision (oldid) so quotes stay checkable.
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = Path(__file__).with_name("sources_manifest.json")
# TWIC's web firewall refuses non-browser user agents (HTTP 406).
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    files = json.loads(MANIFEST.read_text())["files"]
    bad = 0
    for f in files:
        p = ROOT / f["path"]
        if p.exists() and sha256(p) == f["sha256"]:
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(f["url"], headers={"User-Agent": UA, "Accept": "*/*"})
        for attempt in range(4):
            try:
                p.write_bytes(urllib.request.urlopen(req, timeout=60).read())
                break
            except Exception as e:  # network hiccup: back off and retry
                print(f"retry {attempt + 1} {f['url']}: {e}", file=sys.stderr)
                time.sleep(2 ** attempt * 3)
        ok = p.exists() and sha256(p) == f["sha256"]
        print(("OK   " if ok else "DIFF ") + f["path"])
        bad += not ok
    print(f"{len(files) - bad}/{len(files)} sources verified")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
