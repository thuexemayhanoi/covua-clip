"""Game Selection Engine: editorial score for choosing which games become videos.

The score is a transparent sum of measured components (all from the analysis file);
draws are eligible. Nothing about the game itself is ever edited.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = {"decisive": 12, "mate_finish": 10, "motif": 3.0, "brilliant": 6, "great": 2.5, "swing": 0.25,
           "comeback": 10, "length_ok": 6, "tension": 0.08, "blunder_penalty": -1.5}
INTERESTING = {"fork", "pin", "skewer", "sacrifice", "deflection", "discovered_check", "discovered_attack", "double_check",
               "back_rank_mate", "smothered_mate", "underpromotion", "promotion", "en_passant"}


def score(an: dict) -> dict:
    plies = [p for p in an["plies"] if p["label"] != "book"]
    meta = an.get("meta", {})
    result = meta.get("result") or an["final"]["result_board"]
    comp = {}
    comp["decisive"] = WEIGHTS["decisive"] if result in ("1-0", "0-1") else 0
    comp["mate_finish"] = WEIGHTS["mate_finish"] if an["final"].get("is_checkmate") else 0
    motifs = [m for p in plies for m in p["motifs"] if m["type"] in INTERESTING]
    comp["motifs"] = round(WEIGHTS["motif"] * min(12, len(motifs)), 2)
    comp["brilliant"] = WEIGHTS["brilliant"] * sum(1 for p in plies if p["label"] == "brilliant")
    comp["great"] = WEIGHTS["great"] * sum(1 for p in plies if p["label"] == "great")
    swings = sorted((p["wp_loss"] for p in plies), reverse=True)[:3]
    comp["swing"] = round(WEIGHTS["swing"] * sum(swings), 2)
    # comeback: eventual winner was below 30% win chance at some point (from its own perspective)
    cb = 0
    if result in ("1-0", "0-1"):
        winner = "white" if result == "1-0" else "black"
        for p in plies:
            wp_white = p["wp_played"] if p["side"] == "white" else 100 - p["wp_played"]
            wp_w = wp_white if winner == "white" else 100 - wp_white
            if wp_w < 30:
                cb = WEIGHTS["comeback"]
                break
    comp["comeback"] = cb
    n = len(an["plies"])
    comp["length_ok"] = WEIGHTS["length_ok"] if 30 <= n <= 110 else (WEIGHTS["length_ok"] / 2 if n <= 150 else 0)
    # tension: how long the game stayed undecided (wp between 25 and 75 for white)
    und = sum(1 for p in plies if 25 <= (p["wp_played"] if p["side"] == "white" else 100 - p["wp_played"]) <= 75)
    comp["tension"] = round(WEIGHTS["tension"] * und, 2)
    blunders = sum(1 for p in plies if p["label"] == "blunder")
    comp["blunder_penalty"] = WEIGHTS["blunder_penalty"] * max(0, blunders - 2)
    total = round(sum(comp.values()), 2)
    return {"game_id": an["game_id"], "total": total, "components": comp, "result": result, "plies": n,
            "motifs": sorted({m["type"] for m in motifs})}


def key_moments(an: dict, k: int = 8) -> list[dict]:
    """Plies worth stopping for: biggest swings, tactical motifs, mate."""
    cands = []
    for p in an["plies"]:
        if p["label"] == "book":
            continue
        s = p["wp_loss"] * 1.0
        types = {m["type"] for m in p["motifs"]}
        s += 12 * len(types & INTERESTING) + (40 if "checkmate" in types else 0)
        s += {"brilliant": 30, "great": 12, "blunder": 18, "mistake": 8}.get(p["label"], 0)
        if s > 6:
            cands.append((s, p))
    cands.sort(key=lambda x: -x[0])
    chosen = sorted((p for _, p in cands[:k]), key=lambda p: p["ply"])
    return [{"ply": p["ply"], "san": p["san"], "label": p["label"], "motifs": p["motifs"], "best_san": p["best_san"],
             "best_pv_san": p["best_pv_san"], "wp_loss": p["wp_loss"], "wp_played": p["wp_played"]} for p in chosen]


def rank(ids: list[str]) -> list[dict]:
    out = []
    for gid in ids:
        f = ROOT / "evidence" / "analysis" / f"{gid}.json"
        if f.exists():
            out.append(score(json.loads(f.read_text())))
    return sorted(out, key=lambda r: -r["total"])


if __name__ == "__main__":
    import sys
    ids = sys.argv[1:] or [p.stem for p in (ROOT / "evidence" / "analysis").glob("*.json")]
    for r in rank(ids):
        print(json.dumps(r, ensure_ascii=False))
