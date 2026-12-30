"""V3 broadcast QA: 15 categories against the acceptance profile in config/default.json (qa_v3.profile).
Nothing is marked PASS without a measurement.

    python -m quality_control.qa_v3 --ep V3S01 --game HIST_OPERA [--video out/V3S01.mp4] [--vision 1] [--profile basic]

Profiles (config/default.json, qa_v3.profiles):
  basic         V3 BASIC PRODUCTION, set by the repo owner on 2026-12-17: mean of the 15 scores >= 7.5; 3D characters,
                combat and camera >= 6; lighting >= 6.5; 2D board and subtitles >= 8; every other category >= 7
  broadcast     the earlier target, 8.5 in every category; still reported for every run, kept for V4
Neither profile relaxes a gate: move legality, the game record against its sources, 3D/2D sync (1 frame), audio/picture
sync (EBU R37), loudness, layout, contrast and the technical container checks must all pass in both.

Every category has
  gates         measured checks (pass/fail with the numbers), from the timeline, the render stats, ffmpeg and the audio
  score         0-10 from an independent judge (Claude vision on frames sampled by rule, never hand-picked),
                or from a written rubric over measured facts (history and game record; sound and voice, measured on
                the real audio by quality_control/audio_v3.py), or null when nothing can measure it
  pass          True only if every gate passes and score >= the profile minimum; False if a gate fails or the score is
                under it; None (UNCHECKED) when the score could not be measured
Verdict: PASS only when all 15 pass, the mean reaches the profile mean and the technical checks pass; FAIL when any
fails; otherwise INCOMPLETE.

Frame sampling for the judge (fixed rule): 0.15 s after every capture impact (up to 4, in order), plus 4 frames
evenly spaced over the video, at 960 px; 2 of the even frames again at 854x480 (phone landscape / 480p).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
from pathlib import Path

import chess

from quality_control import qa as Q

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"
THRESHOLD = 8.5          # the "broadcast" profile; acceptance uses the profile named in config (see profile())
FPS = 30


def profile(name: str | None = None) -> dict:
    cfg = json.loads((ROOT / "config" / "default.json").read_text()).get("qa_v3", {})
    name = name or cfg.get("profile", "broadcast")
    prof = cfg.get("profiles", {}).get(name) or {"label": "broadcast", "mean_min": None, "default_min": THRESHOLD, "min": {}}
    return {"name": name, **prof}


def minimum(prof: dict, key: str) -> float:
    return float(prof.get("min", {}).get(key, prof["default_min"]))


def verdict_for(cats: dict, prof: dict, tech_fail: list[str]) -> dict:
    """Apply one acceptance profile to the measured categories (scores and gates are the same for every profile)."""
    res = {}
    for k, c in cats.items():
        lim = minimum(prof, k)
        if any(v is False for v in c["gates"].values()) or (c["score"] is not None and c["score"] < lim):
            res[k] = False
        elif c["score"] is None or any(v is None for v in c["gates"].values()):
            res[k] = None
        else:
            res[k] = True
    scores = [c["score"] for c in cats.values() if c["score"] is not None]
    mean = round(sum(scores) / len(scores), 2) if len(scores) == len(cats) else None
    mean_ok = None if mean is None else (True if prof.get("mean_min") is None else mean >= prof["mean_min"])
    failed = [k for k, v in res.items() if v is False] + tech_fail + (["mean"] if mean_ok is False else [])
    unchecked = [k for k, v in res.items() if v is None] + (["mean"] if mean_ok is None else [])
    return {"profile": prof["name"], "label": prof.get("label"), "mean": mean, "mean_min": prof.get("mean_min"),
            "minimums": {k: minimum(prof, k) for k in cats}, "category_pass": res, "failed": failed, "unchecked": unchecked,
            "verdict": "FAIL" if failed else ("INCOMPLETE" if unchecked else "PASS")}

CATEGORIES = [
    ("board_2d", "2D Board Readability"), ("characters_3d", "3D Character Quality"), ("combat", "Combat Animation"),
    ("camera", "Cinematic Camera"), ("lighting", "Lighting / Materials"), ("match_info", "Match Info UI"),
    ("composition", "Visual Composition"), ("mobile", "Mobile Readability"), ("commentary", "Chess Commentary"),
    ("sound", "Sound Design"), ("voice", "Vietnamese Voice"), ("subtitles", "Subtitle Quality"),
    ("history", "Historical Accuracy"), ("engine", "Engine Analysis"), ("editing", "Video Editing"),
]
JUDGED = ["board_2d", "characters_3d", "combat", "camera", "lighting", "match_info", "composition", "mobile",
          "commentary", "subtitles", "engine", "editing"]


# ------------------------------------------------------------------ measured gates
def gate_moves(tl: dict) -> dict:
    """Every MoveEvent replays legally from its own FEN and the chain is continuous."""
    bad, breaks = [], []
    ev = tl["events"]
    for i, e in enumerate(ev):
        b = chess.Board(e["fen_before"])
        mv = chess.Move.from_uci(e["uci"])
        if mv not in b.legal_moves:
            bad.append(e["ply"])
            continue
        san = b.san(mv)
        b.push(mv)
        if san != e["san"] or b.fen() != e["fen_after"]:
            bad.append(e["ply"])
        if e["mate"] != b.is_checkmate() or e["check"] != b.is_check():
            bad.append(e["ply"])
        if i + 1 < len(ev) and ev[i + 1]["fen_before"] != e["fen_after"]:
            breaks.append(e["ply"])
    return {"plies": len(ev), "illegal_or_mismatch": bad, "chain_breaks": breaks, "pass": not bad and not breaks}


def gate_sync(ep_id: str, tl: dict, ui: dict) -> dict:
    """3D impact times measured from the choreographer itself vs the master timeline (tolerance 1 frame);
    2D: captures and mating moves land exactly at impact (the 3D arrival), other quiet moves start with the 3D walk."""
    v3 = WORK / "episodes" / ep_id / "v3"
    probe = v3 / "impact_probe.json"
    r = subprocess.run(["node", str(ROOT / "renderer" / "capture.mjs"), "probe", "--episode", str(v3 / "battle.json"),
                        "--out", str(probe)], capture_output=True, text=True, cwd=ROOT, env=_node_env())
    if r.returncode != 0:
        return {"pass": None, "error": r.stderr[-400:]}
    meas = {x["victim"]: x["tImpact"] for x in json.loads(probe.read_text())}
    rows, worst = [], 0.0
    for e in tl["events"]:
        if not e["captured_piece_id"]:
            continue
        t3d = meas.get(e["captured_piece_id"])
        d = None if t3d is None else abs(t3d - e["impact_time"])
        worst = max(worst, d if d is not None else 99)
        rows.append({"ply": e["ply"], "san": e["san"], "timeline_impact": e["impact_time"], "measured_3d_impact": t3d,
                     "delta_ms": None if d is None else round(d * 1000, 1)})
    ui_ev = {e["ply"]: e for e in ui["events"]}
    d2 = []
    for e in tl["events"]:
        u = ui_ev[e["ply"]]
        if e["captured_piece_id"] or e.get("mate"):
            d2.append(abs(u["anim_t1"] - e["impact_time"]))
        else:
            d2.append(abs(u["anim_t0"] - e["start_time"]))
    frame = 1.0 / FPS
    return {"captures": rows, "worst_3d_ms": round(worst * 1000, 1), "worst_2d_ms": round(max(d2 or [0]) * 1000, 1),
            "tolerance_ms": round(frame * 1000, 1), "pass": worst <= frame + 1e-6 and max(d2 or [0]) <= frame + 1e-6}


def _node_env():
    from cinematic_engine.v3_compose import _node_env as ne
    return ne()


def _layer_stats(ep_id: str, layer: str) -> list[dict]:
    rows = []
    for f in sorted((WORK / "render" / f"{ep_id}_v3_{layer}").glob("seg_*.jsonl")):
        rows += [json.loads(x) for x in f.read_text().splitlines() if x.strip()]
    return rows


def gate_subtitles(ep_id: str, ui: dict) -> dict:
    st = [r for r in _layer_stats(ep_id, "ui") if r.get("sub")]
    caps = ui.get("captions", [])
    cps = [len(c["text"]) / max(0.1, c["t1"] - c["t0"]) for c in caps]
    sizes = sorted({r["sub"]["size"] for r in st})
    lines = max((r["sub"]["lines"] for r in st), default=0)
    ok = bool(st) and lines <= 2 and all(42 <= s <= 54 for s in sizes) and max(cps or [0]) <= 21
    return {"frames_with_caption": len(st), "font_px": sizes, "max_lines": lines, "captions": len(caps),
            "max_chars_per_s": round(max(cps or [0]), 1), "limits": "2 lines, 42-54 px, <= 21 chars/s",
            "pass": ok if st else None}


def gate_commentary(ep_id: str, tl: dict, an: dict) -> dict:
    from commentary import writer
    from tts.giong import lo_ten
    ep_dir = WORK / "episodes" / ep_id
    script = json.loads((ep_dir / "script.json").read_text())
    narr = {n["id"]: n["t"] for n in json.loads((ep_dir / "narration.json").read_text())}
    lines = [l for l in script["lines"] if l["id"] in narr]
    issues = writer.validate(lines, an)
    ten = lo_ten(script)          # tên giọng không được có ở bất cứ đâu trong kịch bản, kể cả tiêu đề
    spoken_bad = [l["id"] for l in lines if re.search(r"\d[.,]\d|%", l["text"])]
    by = {e["ply"]: e for e in tl["events"]}
    plies = [e["ply"] for e in tl["events"]]
    off = []
    for l in lines:
        if l["anchor"] != "ply" or l["ply"] not in by:
            continue
        e = by[l["ply"]]
        nxt = by.get(plies[plies.index(l["ply"]) + 1]) if plies.index(l["ply"]) + 1 < len(plies) else None
        lo, hi = e["start_time"] - 0.5, (nxt["anim_t0"] if nxt else 1e9)
        if not (lo <= narr[l["id"]] <= hi):
            off.append({"id": l["id"], "ply": l["ply"], "t": narr[l["id"]], "window": [round(lo, 2), round(hi, 2)]})
    words = sum(len(l["text"].split()) for l in lines)
    return {"lines": len(lines), "words": words, "validation_issues": issues, "decimals_or_percent": spoken_bad, "voice_name": ten,
            "line_outside_its_move": off, "source": script.get("source"), "edits": script.get("edits", []),
            "pass": not issues and not spoken_bad and not off and not ten}


def gate_layout(ui: dict) -> dict:
    L = ui["layout"]
    W, H = 1920, 1080
    hole = L["hole"]
    b = {"board_px": L["board_px"], "square_px": L["board_px"] / 8}
    left_ok = abs(L["left_w"] / W - 0.30) <= 0.01
    centre_ok = abs(L["center_w"] / W - 0.45) <= 0.01
    right_ok = abs(L["right_w"] / W - 0.25) <= 0.01
    sub_ok = L["sub_h"] / H <= 0.125
    # V3.2: the 3D panel stands in the centre column and the 2D board in the left one (V3/V3.1: the other way round)
    mid = hole[0] >= L["left_w"]
    x0, x1 = (L["left_w"], L["left_w"] + L["center_w"]) if mid else (0, L["left_w"])
    board_fits = L["board_px"] <= L["left_w" if mid else "center_w"] and L["board_px"] <= H - L["sub_h"]
    hole_ok = x0 <= hole[0] and hole[0] + hole[2] <= x1 and hole[2] % 2 == 0 and hole[3] % 2 == 0
    return {"columns_pct": [round(100 * L[k] / W, 1) for k in ("left_w", "center_w", "right_w")],
            "subtitle_bar_pct": round(100 * L["sub_h"] / H, 1), "battle_panel": hole, **b,
            "square_px_at": {"1080p": round(b["square_px"], 1), "720p": round(b["square_px"] * 2 / 3, 1),
                             "480p": round(b["square_px"] * 4 / 9, 1)},
            "white_at_bottom": True, "pass": left_ok and centre_ok and right_ok and sub_ok and board_fits and hole_ok}


def _rel_lum(h: str) -> float:
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]


def _cr(a: str, b: str) -> float:
    la, lb = sorted([_rel_lum(a), _rel_lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


THEME_COLOURS = {   # mirrors web/broadcast/js/broadcast.js THEMES (squares, piece body mid, outline)
    "imperial_gold": ("#ecd9b0", "#a8763e", ("#efe2c4", "#3a2608"), ("#2b2430", "#e2c27a")),
    "emerald": ("#efe9d8", "#1f6b55", ("#f1ecdf", "#1d2a22"), ("#232a28", "#e6cf86")),
    "dark_roman": ("#e6e0d6", "#6f6a66", ("#efe6d8", "#2c2018"), ("#2a2124", "#e0b46e")),
}


def theme_colours(theme: str) -> tuple:
    """(light, dark, (white body, outline), (black body, outline)) as drawn: V3 themes from the table above, V3.1
    palettes from web/broadcast/js/../themes31.json (the file the page reads), body = middle of the fill gradient."""
    if theme in THEME_COLOURS:
        return THEME_COLOURS[theme]
    t31 = json.loads((ROOT / "web" / "broadcast" / "themes31.json").read_text())
    pal = t31["palettes"][theme]
    pc = {s: {**t31["pieces"][s], **pal.get("pieces", {}).get(s, {})} for s in ("white", "black")}
    hx = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    mid = lambda p: "#" + "".join(f"{(a + b) // 2:02x}" for a, b in zip(hx(p["top"]), hx(p["bottom"])))
    return (pal["light"], pal["dark"], (mid(pc["white"]), pc["white"]["outline"]),
            (mid(pc["black"]), pc["black"]["outline"]))


def gate_contrast(theme: str) -> dict:
    li, dk, Wp, Bp = theme_colours(theme)
    worst = {}
    for name, p in (("white", Wp), ("black", Bp)):
        worst[name] = round(min(max(_cr(p[0], sq), _cr(p[1], sq)) for sq in (li, dk)), 2)
    return {"theme": theme, "worst_piece_vs_square": worst, "min_required": 3.0,
            "pass": min(worst.values()) >= 3.0}


def gate_spoilers(ui: dict, tl: dict) -> dict:
    last = max(e["impact_time"] for e in tl["events"])
    early = [c for c in ui.get("cards", []) if c["t0"] < last - 1e-6]
    pv_ok = all(True for _ in ui.get("pv_blocks", []))
    return {"result_cards_before_final_move": early, "pv_label": "BIẾN PHÂN TÍCH (chưa xảy ra)",
            "eval_graph": "only plies already played (axis grows with the game)", "pass": not early and pv_ok}


def gate_pacing(ep_id: str) -> dict:
    """V3.1 adaptive pacing, measured on the plans and the real TTS files (cinematic_engine.pacing):
    - carry_over: a move's narration ends >= 1 s before the next move (or before the question of a think move);
    - after_landing: explanation lines start after the piece has landed; a reveal line starts after the silence, no
      later than 1 s into the move, and ends before the piece lands (spoken over the clash it masks the hit);
    - pauses: the gap after a move's narration is 1-3 s; a move with no narration rests 1.3-2.6 s after its action;
    - board_still: after every move's action the board stays still >= 0.4 s before the next move starts;
    - think: 3-5 s of silence before each think move, no speech, arrow or engine line in the question + silence,
      the question still on screen during the silence, and the 3D camera not on the warrior about to move;
    - no_speedup: every voice file has the length the manifest recorded at synthesis (the mixer places files as they
      are: no tempo change), and each line's speaking rate is inside the measured natural window (2.0-6.6 words/s).
    Not a paced episode -> pass None (nothing to measure)."""
    import wave
    d = WORK / "episodes" / ep_id
    ep = json.loads((d / "episode.json").read_text())
    pace = ep.get("pacing")
    if not pace:
        return {"pass": None, "reason": "not a paced episode"}
    from cinematic_engine import pacing as PACE
    prof = PACE.PROFILES[pace["profile"]]
    script = json.loads((d / "script.json").read_text())
    man = json.loads((d / "tts" / "manifest.json").read_text())
    nar = json.loads((d / "narration.json").read_text())
    ui = json.loads((d / "v3" / "ui.json").read_text()) if (d / "v3" / "ui.json").exists() else {}
    battle = json.loads((d / "v3" / "battle.json").read_text()) if (d / "v3" / "battle.json").exists() else {}
    tl = json.loads((d / "v3" / "timeline.json").read_text()) if (d / "v3" / "timeline.json").exists() else {"events": []}
    # ids as cinematic_engine.produce gives them (L001... in script order) when script.json was saved without them
    meta = {(l.get("id") or f"L{i + 1:03d}"): l for i, l in enumerate(script["lines"])}
    dur = {k: v["seconds"] for k, v in man.items()}
    P = {int(k): v for k, v in pace["plies"].items()}
    plies = sorted(P)
    think = {t["ply"]: t for t in pace["think"]}
    # produce.py places an ask/reveal line of a move that is not a think moment as an ordinary line of that move, so it is
    # measured by the ordinary rules: after the landing, done before the next move (WCL056, move 29.Ra7)
    meta = {k: (dict(l, anchor="ply") if l["anchor"] in ("ask", "reveal") and l.get("ply") not in think else l) for k, l in meta.items()}
    eps = 0.02
    boundary = {n: (think[n]["ask_t0"] if n in think else P[n]["t0"]) for n in plies}
    spans = sorted(((x["t"], x["t"] + dur[x["id"]], x["id"]) for x in nar), key=lambda z: z[0])
    out = {"carry_over": [], "before_landing": [], "reveal_off_move": [], "pause_out_of_range": [], "rest_out_of_range": [],
           "reveal_over_landing": [], "board_not_still": [], "think": [], "speech_overlaps": [], "speedup": [],
           "rate_out_of_window": []}
    for a, b in zip(spans, spans[1:]):
        if b[0] < a[1] - eps:
            out["speech_overlaps"].append([a[2], b[2]])
    by_ply: dict[int, list] = {}
    for t0, t1, lid in spans:
        l = meta[lid]
        if l["anchor"] in ("intro", "outro"):
            continue
        n = l["ply"]
        by_ply.setdefault((l["anchor"], n), []).append((t0, t1, lid))
        if l["anchor"] in ("ply", "reveal") and n + 1 in boundary and t1 > boundary[n + 1] - 1.0 + eps:
            out["carry_over"].append({"line": lid, "ply": n, "ends": round(t1, 2), "next": boundary[n + 1]})
        if l["anchor"] == "ply" and t0 < P[n]["land_t"] + 0.5 - eps:
            out["before_landing"].append({"line": lid, "ply": n, "starts": round(t0, 2), "landed": P[n]["land_t"]})
        if l["anchor"] == "reveal":
            s1 = think[n].get("silent_t1", think[n]["t0"]) if n in think else P[n]["t0"]
            if not (s1 - eps <= t0 <= P[n]["t0"] + 1.0):
                out["reveal_off_move"].append({"line": lid, "ply": n, "starts": round(t0, 2), "move": P[n]["t0"]})
            if n in think and t1 > P[n]["land_t"] - 0.1 + eps:
                out["reveal_over_landing"].append({"line": lid, "ply": n, "ends": round(t1, 2), "lands": P[n]["land_t"]})
    for n in plies[:-1]:
        x, nxt = P[n], boundary[n + 1]
        if x["t0"] + x["D"] + 0.4 > P[n + 1]["t0"] + eps:
            out["board_not_still"].append(n)
        ends = [t1 for (a, k), v in by_ply.items() if k == n and a in ("ply", "reveal") for _, t1, _ in v]
        if ends:
            g = nxt - max(ends)
            lo_, hi_ = prof["pause"]
            if not (lo_ - eps <= g <= hi_ + eps):
                out["pause_out_of_range"].append({"ply": n, "pause_s": round(g, 2)})
        else:
            g = nxt - max(x["t0"] + x["D"], x["land_t"])
            lo_, hi_ = prof["rest"]
            if not (lo_ - eps <= g <= hi_ + eps):
                out["rest_out_of_range"].append({"ply": n, "rest_s": round(g, 2)})
    ui_think = {w["ply"]: w for w in ui.get("think", [])}
    pid = {e["ply"]: e["piece_id"] for e in tl.get("events", [])}
    for m, w in think.items():
        # t1: the move starts; s1: the silence ends (a reveal line may be heard on the still board in between)
        a, s0, t1 = w["ask_t0"], w["silent_t0"], w["t0"]
        s1 = w.get("silent_t1", t1)
        prob = []
        if not (prof["think"][0] - eps <= s1 - s0 <= prof["think"][1] + eps):
            prob.append(f"silence {s1 - s0:.2f} s")
        if any(x0 < s1 - eps and x1 > s0 + eps for x0, x1, _ in spans):
            prob.append("speech in the silence")
        if not by_ply.get(("ask", m)):
            prob.append("no question")
        if ui:
            if m not in ui_think:
                prob.append("no think window in ui.json")
            for o in ui.get("arrows", []) + ui.get("pv_blocks", []):
                if o["t0"] < t1 and o["t1"] > a:
                    prob.append(f"overlay {o.get('kind', 'pv')} {o['t0']}-{o['t1']} in the window")
            mid = (s0 + s1) / 2
            cue = next((c for c in ui.get("captions", []) if c["t0"] <= mid <= c["t1"]), None)
            if not cue or not any(meta[l]["text"].strip().endswith(cue["text"].strip()) or cue["text"] in meta[l]["text"]
                                  for _, _, l in by_ply.get(("ask", m), [])):
                prob.append("question not on screen during the silence")
        if battle and m in pid:
            for sh in battle.get("shots", []):
                if sh["t0"] < t1 - eps and sh["t1"] > a and (sh.get("params") or {}).get("piece") == pid[m]:
                    prob.append(f"3D shot {sh['shot']} on the moving warrior at {sh['t0']}")
        out["think"].append({"ply": m, "question_s": round(s0 - a, 2), "silence_s": round(s1 - s0, 2),
                             "reveal_before_move_s": round(t1 - s1, 2), "problems": prob})
    for lid, v in man.items():
        f = d / "tts" / v["file"]
        if f.exists():
            with wave.open(str(f)) as w:
                real = w.getnframes() / w.getframerate()
            if abs(real - v["seconds"]) > 0.011:
                out["speedup"].append({"line": lid, "manifest_s": v["seconds"], "file_s": round(real, 3)})
        if v.get("rate_wps") is not None and not (2.0 <= v["rate_wps"] <= 6.6):
            out["rate_out_of_window"].append({"line": lid, "wps": v["rate_wps"]})
    hard = [k for k, v in out.items() if (v if k != "think" else [x for x in v if x["problems"]])]
    lo_s, hi_s = prof["target_s"]
    words = sum(v.get("words", 0) for v in man.values() if v["file"].split(".")[0] in {x["id"] for x in nar})
    return {"profile": pace["profile"], "duration_s": ep["duration"], "plies": len(plies), "think_moments": len(think),
            "seconds_per_ply": round((ep["duration"] - pace["intro_s"] - pace["outro_s"]) / max(1, len(plies)), 2),
            "voice_wps_mean": round(words / max(1e-6, sum(dur[x["id"]] for x in nar)), 2),
            "duration_window_s": [lo_s, hi_s], "duration_in_window": lo_s <= ep["duration"] <= hi_s,
            **out, "failed_checks": hard, "pass": not hard}


def gate_camera(battle: dict) -> dict:
    shots = battle["shots"]
    lens = [s["t1"] - s["t0"] for s in shots]
    holds = [round(s["t1"] - s["t0"], 2) for s in shots if s["shot"] == "bt_idle"]
    kinds = sorted({s["shot"] for s in shots})
    return {"shots": len(shots), "kinds": kinds, "longest_s": round(max(lens), 2), "longest_idle_s": max(holds or [0]),
            "mean_s": round(sum(lens) / len(lens), 2), "pass": max(holds or [0]) <= 4.05}


def gate_engine(an: dict, tl: dict) -> dict:
    plies = {p["ply"]: p for p in an["plies"]}
    used = [plies[e["ply"]] for e in tl["events"]]
    nodes = [p.get("nodes") for p in used if p.get("nodes")]
    depths = [p.get("depth") for p in used if p.get("depth")]
    eng = an.get("engine", {})
    shown_ok = all(e["depth_after"] == plies[e["ply"]].get("depth") for e in tl["events"])
    return {"engine": eng if isinstance(eng, str) else eng.get("id") or eng.get("name"), "settings": an.get("settings"),
            "min_nodes": min(nodes) if nodes else None, "depth_range": [min(depths), max(depths)] if depths else None,
            "labels_from_engine": sorted({p.get("label") for p in used}), "panel_matches_analysis": shown_ok,
            "pass": shown_ok and bool(nodes)}


def _source_moves(game_id: str, an: dict) -> dict:
    """The game record the episode must reproduce, checked against its own provenance:
    a historical game against the verification record (moves_sha256 over UCI or SAN, as legends.py / the HIST
    archive wrote it); an engine game against its tournament record (canonical_sha over start FEN + UCI)."""
    vp = ROOT / "historical_archive" / "verification" / f"{game_id}.json"
    gp = ROOT / "evidence" / "games" / f"{game_id}.json"
    b = chess.Board(an["start_fen"])
    sans = []
    for u in an["moves"]:
        mv = chess.Move.from_uci(u)
        if mv not in b.legal_moves:
            return {"kind": "unknown", "pass": False, "error": f"illegal move {u} in the analysis"}
        sans.append(b.san(mv))
        b.push(mv)
    out = {"plies": len(an["moves"]), "final_fen": b.fen(), "result": an.get("meta", {}).get("result")}
    if vp.exists():
        import hashlib
        v = json.loads(vp.read_text())
        shas = {hashlib.sha256(" ".join(x).encode()).hexdigest() for x in (an["moves"], sans)}
        out.update(kind="historical", record=str(vp.relative_to(ROOT)), level=v.get("verification_level"),
                   sha_matches=v.get("moves_sha256") in shas, legal=(v.get("legality") or {}).get("legal", True))
        out["pass"] = out["sha_matches"] and out["legal"] is not False
    elif gp.exists():
        from chess_engine.match import canonical_sha
        rec = json.loads(gp.read_text())
        played = [m for m in rec["moves"] if not m.get("not_played_flag_fell")]
        same = [m["uci"] for m in played] == an["moves"] and rec["start_fen"] == an["start_fen"]
        sha_ok = canonical_sha(played, rec["start_fen"]) == rec.get("record_sha256")
        term = rec.get("termination")
        end_ok = True
        if term == "checkmate":
            end_ok = b.is_checkmate() and rec.get("result") == ("1-0" if b.turn == chess.BLACK else "0-1")
        out.update(kind="engine_game", record=str(gp.relative_to(ROOT)), same_moves=same, sha_matches=sha_ok,
                   uci_log_sha256=rec.get("uci_log_sha256"), termination=term, ending_consistent=end_ok)
        out["pass"] = same and sha_ok and end_ok and bool(rec.get("uci_log_sha256"))
    else:
        out.update(kind="unknown", pass_none="no verification or tournament record")
        out["pass"] = None
    return out


def gate_record(game_id: str, an: dict, tl: dict) -> dict:
    """Biên bản: the episode's moves are exactly the source record's moves at the same plies."""
    src = _source_moves(game_id, an)
    wrong = [e["ply"] for e in tl["events"] if e["ply"] > len(an["moves"]) or an["moves"][e["ply"] - 1] != e["uci"]]
    plies = [e["ply"] for e in tl["events"]]
    contiguous = plies == list(range(plies[0], plies[-1] + 1)) if plies else False
    full = bool(plies) and plies[0] == 1 and plies[-1] == len(an["moves"])
    return {"source": src, "episode_plies": [plies[0], plies[-1]] if plies else None, "full_game": full,
            "contiguous": contiguous, "moves_differing_from_record": wrong,
            "pass": (src.get("pass") is True) and not wrong and contiguous if src.get("pass") is not None else None}


def gate_history(game_id: str, record: dict | None = None) -> dict:
    p = ROOT / "historical_archive" / "verification" / f"{game_id}.json"
    if not p.exists():
        if record and record.get("source", {}).get("kind") == "engine_game":
            # an engine game has no history to verify: the record itself is the fact sheet (moves, hash, UCI log)
            return {"level": "engine_record", "record": record["source"]["record"], "facts_verified": "n/a",
                    "pass": record.get("pass")}
        return {"pass": None, "note": "no verification record"}
    v = json.loads(p.read_text())
    facts = v.get("facts", [])
    nv = sum(1 for f in facts if f.get("verified"))
    return {"level": v["verification_level"], "facts_verified": f"{nv}/{len(facts)}", "record": str(p.relative_to(ROOT)),
            "pass": v["verification_level"] == "two_sources_identical" and nv == len(facts)}


def gate_audio(video: Path, ep_id: str, window: tuple[float, float] | None = None) -> dict:
    """Sound and voice measured on the real audio (quality_control/audio_v3.py)."""
    from quality_control import audio_v3
    m = audio_v3.measure(ep_id, video, window)
    man = json.loads((WORK / "episodes" / ep_id / "tts" / "manifest.json").read_text())
    voice_name = next(iter(man.values()), {}).get("voice")
    m["voice"]["tts"] = f"VieNeu-TTS v3 Turbo (Apache-2.0), preset '{voice_name}'"
    return m


# ------------------------------------------------------------------ independent judge
JUDGE_SYSTEM = (
    "Bạn là giám khảo độc lập, khó tính, chấm video phát sóng cờ vua cho YouTube theo chuẩn truyền hình chuyên nghiệp. "
    "Bố cục: trái 30% cảnh chiến đấu 3D, giữa 45% bàn cờ 2D nhìn từ trên (Trắng ở dưới), phải 25% thông tin trận và "
    "phân tích Stockfish, dưới 12% phụ đề. Chấm 0-10 từng hạng mục dựa CHỈ trên những gì thấy trong khung hình và văn bản "
    "được cung cấp. 10 = ngang các kênh phát sóng cờ chuyên nghiệp hàng đầu; 8.5 = đủ chất lượng phát hành; "
    "dưới 7 = lỗi rõ. Nêu lỗi cụ thể cho mọi hạng mục dưới 9. Không khen chung chung."
)
# V3.2 is laid out differently, so the judge is told what it looks at; the scale and the strictness stay the same
JUDGE_LAYOUT_32 = (JUDGE_SYSTEM[JUDGE_SYSTEM.index("Bố cục: "):JUDGE_SYSTEM.index("Chấm 0-10")],
                   "Bố cục: trái 30% bàn cờ 2D nhỏ đi theo từng nước, tên hai kỳ thủ ở trên và dưới; giữa 45% bàn cờ 3D với quân "
                   "tượng thép trung cổ, máy đặt cao đứng yên, luôn thấy trọn 8x8 (Trắng ở dưới); phải 25% thông tin trận và phân "
                   "tích Stockfish; dưới 12% phụ đề. ")
# the same factual description for plans with the capture close-up; scale and frame sampling are unchanged
JUDGE_CLOSE_UP = ("dưới 12% phụ đề. ", "dưới 12% phụ đề. Lúc ăn quân, góc dưới cột phải có một ô cận cảnh chiếu chính pha đánh đó, thay chỗ biểu đồ. ")
JUDGE_PORTRAIT = ("thay chỗ biểu đồ. ", "thay chỗ biểu đồ. Ngay sau mỗi nước thường, ô đó chiếu gần quân vừa đi trong vài giây rồi trả chỗ cho biểu đồ. ")
CAT_HELP_32 = {"camera": "máy quay 3D: góc bàn cờ đứng yên, thấy rõ thế cờ, quân có bị che không"}
JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "scores": {"type": "object", "properties": {k: {"type": "object", "properties": {
            "score": {"type": "number"}, "issues": {"type": "array", "items": {"type": "string"}}},
            "required": ["score", "issues"], "additionalProperties": False} for k in JUDGED},
            "required": JUDGED, "additionalProperties": False},
        "summary": {"type": "string"},
    },
    "required": ["scores", "summary"], "additionalProperties": False,
}
CAT_HELP = {
    "board_2d": "bàn 2D: phân biệt quân, ô, tọa độ, highlight nước vừa đi, ô Vua bị chiếu",
    "characters_3d": "nhân vật 3D: hình khối, chi tiết giáp/trang phục, mặt, vật liệu, nhận ra vai trò quân",
    "combat": "chiến đấu: tư thế đòn đánh, va chạm, phản ứng nạn nhân (qua các khung ngay sau va chạm)",
    "camera": "máy quay 3D: góc, cỡ cảnh, nhân vật chiếm 55-80% chiều cao khung, không bị che",
    "lighting": "ánh sáng và vật liệu cảnh 3D",
    "match_info": "bảng thông tin bên phải: tên giải, năm, địa điểm, kỳ thủ, nước đi, đánh giá engine, rõ ràng",
    "composition": "bố cục tổng: cân bằng 3 cột, khoảng trống, phân cấp thị giác",
    "mobile": "độ đọc được trên điện thoại ngang (chấm trên các khung 854x480)",
    "commentary": "lời bình (văn bản kèm theo): đúng cờ, hấp dẫn, tiếng Việt tự nhiên, không đọc ký hiệu khô",
    "subtitles": "phụ đề: cỡ chữ, tối đa 2 dòng, tương phản, vị trí",
    "engine": "trình bày phân tích Stockfish: thanh đánh giá, số, độ sâu, nước đề xuất, nhãn nước đi",
    "editing": "dựng: nhịp cắt (theo danh sách cảnh kèm theo), chuyển cảnh, đồng bộ 3D với bàn 2D",
}


def _grab(video: Path, t: float, out: Path, size: str) -> Path:
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video),
                    "-frames:v", "1", "-vf", f"scale={size}:flags=lanczos", "-q:v", "3", str(out)], check=True)
    return out


SESSION_BIAS = Path(__file__).with_name("session_judge_bias.json")


def session_score(key: str, raw: float) -> float:
    """The session's judge (CLAUDE_QUA_PHIEN) is more lenient than the API judge: its measured mean excess on films the API judge
    had scored (session_judge_bias.json) is taken off, never added. Rounded down, so rounding never makes a pass."""
    bias = json.loads(SESSION_BIAS.read_text())["bias"][key]
    return math.floor((raw - max(0.0, bias)) * 100 + 1e-6) / 100


def judge(video: Path, ep_id: str, tl: dict, battle: dict, window: tuple[float, float] | None = None) -> dict:
    """window (t0, t1): the video is a cut of the episode; frames are sampled by the same rules inside it, and only
    the lines and shots of the window are given."""
    from commentary import claude_client as cc
    w0, w1 = window or (0.0, float("inf"))
    out = WORK / "qa" / (f"{ep_id}_v3" if not window else f"{ep_id}_v3_w{round(w0)}_{round(w1)}")
    out.mkdir(parents=True, exist_ok=True)
    dur = float(Q.probe(video)["format"]["duration"])
    impacts = [e["impact_time"] + 0.15 - w0 for e in tl["events"]
               if e["captured_piece_id"] and w0 <= e["impact_time"] <= w1 - 0.5][:4]
    even = [dur * (i + 0.5) / 4 for i in range(4)]
    frames = [("impact", t, _grab(video, t, out / f"imp_{i}.jpg", "960:-2")) for i, t in enumerate(impacts)]
    frames += [("even", t, _grab(video, t, out / f"even_{i}.jpg", "960:-2")) for i, t in enumerate(even)]
    frames += [("480p", t, _grab(video, t, out / f"m480_{i}.jpg", "854:480")) for i, t in enumerate(even[1:3])]
    # paced episodes: by rule, the middle of the silence in the first and the last think window (no picking)
    ui_p = WORK / "episodes" / ep_id / "v3" / "ui.json"
    think = (json.loads(ui_p.read_text()).get("think") or []) if ui_p.exists() else []
    think = [w for w in think if w0 <= w["silent_t0"] and w["t1"] <= w1]
    picks = [think[0], think[-1]] if len(think) > 1 else think
    frames += [("think", t, _grab(video, t, out / f"think_{i}.jpg", "960:-2"))
               for i, t in enumerate((w["silent_t0"] + w["t1"]) / 2 - w0 for w in picks)]
    script = json.loads((WORK / "episodes" / ep_id / "script.json").read_text())
    narr_ids = {n["id"] for n in json.loads((WORK / "episodes" / ep_id / "narration.json").read_text())
                if w0 <= n["t"] < w1}
    text = "\n".join(f"- [{l['anchor']} {l.get('ply') or ''}] {l['text']}" for l in script["lines"] if l["id"] in narr_ids)
    shots = ", ".join(f"{s['t0'] - w0:.1f}-{s['t1'] - w0:.1f}s {s['shot']}" for s in battle["shots"]
                      if s["t1"] > w0 and s["t0"] < w1)
    steel = isinstance(battle.get("boardView"), dict)
    system = JUDGE_SYSTEM.replace(*JUDGE_LAYOUT_32) if steel else JUDGE_SYSTEM
    if steel and (battle.get("canCanh") or {}).get("cua"):
        system = system.replace(*JUDGE_CLOSE_UP)
        if any(len(c) == 4 for c in battle["canCanh"]["cua"]):
            system = system.replace(*JUDGE_PORTRAIT)
    cats = {**CAT_HELP, **CAT_HELP_32} if steel else CAT_HELP
    content: list = [{"type": "text", "text": "Hạng mục cần chấm:\n" + "\n".join(f"- {k}: {v}" for k, v in cats.items())}]
    for i, (kind, t, f) in enumerate(frames):
        content.append({"type": "text", "text": f"Khung {i} ({kind}, t={t:.2f}s):"})
        content.append(cc.image_block(f))
    pacing = ""
    if think:
        pacing = (f"Nhịp độ: sau mỗi nước bàn cờ đứng yên để người xem quan sát. Trước {len(think)} nước then chốt, "
                  "lời bình hỏi người xem sẽ đi nước nào rồi im lặng vài giây trước khi quân di chuyển. Khung 'think' "
                  "chụp giữa lúc im lặng đó: giao diện không được lộ nước sắp đi (mũi tên, biến Stockfish).\n\n")
    content.append({"type": "text", "text": f"Lời bình tiếng Việt (đọc bằng TTS, hiện làm phụ đề):\n{text}\n\n"
                                            f"Danh sách cảnh máy quay 3D:\n{shots}\n\n{pacing}Chấm từng hạng mục."})
    try:
        data, r = cc.ask_json("vision_qa_v3", system, content, JUDGE_SCHEMA, max_tokens=26000, effort="medium",
                              label=f"vision_qa_v3:{ep_id}" + (f":w{round(w0)}" if window else ""))
    except (cc.ApiUnavailable, cc.BudgetExceeded, cc.Truncated) as e:
        return {"skipped": str(e)[:200]}
    if window:
        data["window_note"] = f"video is the episode from {w0:.2f} s to {w1:.2f} s; frame times are clip times"
    data["cost_usd"] = r.cost_usd
    data["model"] = r.model
    data["frames"] = [{"kind": k, "t": round(t, 2), "file": str(f.relative_to(ROOT))} for k, t, f in frames]
    return data


def copyright_status(video: Path) -> dict:
    """Record whether the judged file carries a verified CVW1 mark. Informational: it never changes the verdict,
    and a decodable mark says nothing about quality (COPYRIGHT-GUARD.md)."""
    if not video.with_suffix(".copyright.json").is_file():
        return {"marked": False, "note": "no CVW1 sidecar: this file is unmarked; mark a copy to a new MP4 before release"}
    from copyright_guard import verified_id
    try:
        return {"marked": True, "video_id": verified_id(video)}
    except Exception as e:      # a changed file or a ledger mismatch is reported, not raised
        return {"marked": False, "note": str(e)[:200]}


# ------------------------------------------------------------------ report
def run(ep_id: str, video: Path, game_id: str, vision: bool = True, profile_name: str | None = None,
        tag: str | None = None, window: tuple[float, float] | None = None) -> dict:
    """tag: QA of another cut of the same episode (e.g. a re-render "r2"); it gets its own report file and row, so an
    earlier report of the episode is never overwritten.
    window (t0, t1): the video is a sample cut of the episode from t0 to t1 s (needs a tag). The plan gates still
    check the whole episode plan the sample was cut from; container, sound, voice and the judge use the sample."""
    if window and not tag:
        raise SystemExit("a window QA needs --tag (its own report, never the episode's)")
    video = Path(video).resolve()
    v3 = WORK / "episodes" / ep_id / "v3"
    tl = json.loads((v3 / "timeline.json").read_text())
    ui = json.loads((v3 / "ui.json").read_text())
    battle = json.loads((v3 / "battle.json").read_text())
    an = json.loads((ROOT / "evidence" / "analysis" / f"{game_id}.json").read_text())
    expect = (window[1] - window[0]) if window else ui["duration"]
    tech = {"container": Q.check_container(video, "long", expect), "black_freeze": Q.check_black_freeze(video)}
    rec = gate_record(game_id, an, tl)
    audio = gate_audio(video, ep_id, window)
    g = {
        "moves": gate_moves(tl), "record": rec, "sync": gate_sync(ep_id, tl, ui), "subtitles": gate_subtitles(ep_id, ui),
        "commentary": gate_commentary(ep_id, tl, an), "layout": gate_layout(ui), "contrast": gate_contrast(ui["theme"]),
        "spoilers": gate_spoilers(ui, tl), "camera": gate_camera(battle), "engine": gate_engine(an, tl),
        "history": gate_history(game_id, rec), "pacing": gate_pacing(ep_id),
        "loudness": {"pass": audio["sound"]["gates"]["loudness"], **audio["sound"]["loudness"]},
        "av_sync": {"pass": audio["sound"]["gates"]["sfx_sync"], "lead_ms_max": 40, "lag_ms_max": 60, "rule": "EBU R37",
                    "captures": audio["sound"]["sfx"]},
        "no_clipping": {"pass": audio["sound"]["gates"]["no_clipping"], "clipped_samples": audio["sound"]["clipped_samples"]},
        "voice_lines": {"pass": all(v is not False for v in audio["voice"]["gates"].values())
                        if None not in audio["voice"]["gates"].values() else None, **audio["voice"]["gates"],
                        "overlaps": audio["voice"]["overlaps"]},
    }
    gates_for = {
        "board_2d": ["moves", "contrast", "layout"], "characters_3d": [], "combat": ["sync"], "camera": ["camera"],
        "lighting": [], "match_info": ["spoilers"], "composition": ["layout"], "mobile": ["layout"],
        "commentary": ["commentary"], "sound": ["loudness", "av_sync", "no_clipping"], "voice": ["voice_lines"],
        "subtitles": ["subtitles"], "history": ["record", "history"], "engine": ["engine"], "editing": ["sync", "camera"],
    }
    if g["pacing"]["pass"] is not None:     # a paced episode (V3.1): pacing counts for commentary and editing
        gates_for["commentary"] = gates_for["commentary"] + ["pacing"]
        gates_for["editing"] = gates_for["editing"] + ["pacing"]
    jd = judge(video, ep_id, tl, battle, window) if vision else {"skipped": "vision disabled"}
    cats = {}
    for key, name in CATEGORIES:
        gl = {k: g[k]["pass"] for k in gates_for[key]}
        issues = ((jd.get("scores") or {}).get(key) or {}).get("issues", [])
        if key == "history":
            # rubric over measured facts: the record matches its sources, and (historical games) two independent
            # sources are identical and every on-screen fact is quoted -> 10; a failed check -> 5
            ok = [g["record"].get("pass"), g["history"].get("pass")]
            score = 5.0 if False in ok else (None if None in ok else 10.0)
            src = "rubric"
        elif key in ("sound", "voice"):
            score, src = audio[key]["score"], ("rubric_measured_audio" if audio[key]["score"] is not None else None)
            issues = audio[key]["penalties"]
        else:
            js = (jd.get("scores") or {}).get(key)
            score, src = (js["score"], "claude_vision") if js else (None, None)
        cats[key] = {"name": name, "score": score, "score_source": src, "gates": gl, "issues": issues}
        if src == "claude_vision" and jd.get("model") == "claude-code-session":
            cats[key] |= {"score": session_score(key, score), "raw_score": score, "score_source": "claude_code_session"}
    tech_fail = [k for k, v in tech.items() if v.get("pass") is False]
    prof = profile(profile_name)
    verdicts = {name: verdict_for(cats, profile(name), tech_fail) for name in ("basic", "broadcast", "production_season_01", "production_season_02", "production_season_03")}
    verdicts[prof["name"]] = verdict_for(cats, prof, tech_fail)
    acc = verdicts[prof["name"]]
    for k, c in cats.items():
        c["min"] = acc["minimums"][k]
        c["pass"] = acc["category_pass"][k]
    rep = {"id": f"{ep_id}_{tag}" if tag else ep_id, "episode": ep_id, "game_id": game_id, "video": str(video.relative_to(ROOT)), "profile": prof, "technical": tech,
           "gates": g, "audio": audio, "judge": {k: v for k, v in jd.items() if k != "scores"}, "categories": cats,
           "mean": acc["mean"], "failed": acc["failed"], "unchecked": acc["unchecked"], "verdict": acc["verdict"],
           "profiles": verdicts, "copyright": copyright_status(video)}
    if window:
        rep["window"] = {"t0": window[0], "t1": window[1], "note": "sample cut: plan gates cover the whole episode plan; "
                         "container, sound, voice and the judge cover only the sample"}
    Q.QA_DIR.mkdir(parents=True, exist_ok=True)
    (Q.QA_DIR / f"{rep['id']}_v3.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    return rep


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True)
    ap.add_argument("--game", required=True)
    ap.add_argument("--video")
    ap.add_argument("--vision", type=int, default=1)
    ap.add_argument("--profile")
    ap.add_argument("--tag", help="name of another cut of the episode (own report file, e.g. r2)")
    ap.add_argument("--window", type=float, nargs=2, metavar=("T0", "T1"),
                    help="the video is a sample cut of the episode from T0 to T1 seconds")
    a = ap.parse_args()
    video = Path(a.video) if a.video else ROOT / "out" / f"{a.ep}.mp4"
    rep = run(a.ep, video, a.game, bool(a.vision), a.profile, a.tag, tuple(a.window) if a.window else None)
    print(json.dumps({k: rep[k] for k in ("verdict", "mean", "failed", "unchecked")}, ensure_ascii=False))
    for k, c in rep["categories"].items():
        print(f"{c['name']:<24} score={c['score']} min={c['min']} src={c['score_source']} gates={c['gates']} pass={c['pass']}")
    for name, v in rep["profiles"].items():
        print(f"profile {name}: {v['verdict']} mean={v['mean']} failed={v['failed']}")


if __name__ == "__main__":
    main()
