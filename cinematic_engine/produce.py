"""Production planner: analysis -> key moments -> grounded commentary -> TTS -> timed episode.

Outputs (work/episodes/<EP>/):
  script.json      commentary lines (+ validation report)
  lines.json       TTS input
  tts/             wav per line + manifest (durations)
  episode.json     render timeline (16:9 or 9:16)
  narration.json   [{t, wav}] placements for the mixer
  subtitles.srt    captions
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
from pathlib import Path

from cinematic_engine import episode as E
from cinematic_engine import pacing as PACE
from chess_analysis import selection
from commentary import writer
from chess_analysis.analyze import mate_after
from tts.giong import giong_cho

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work" / "episodes"
TTS_PY = ROOT / ".cache" / "tts" / "venv" / "bin" / "python"
GOLD, PURPLE, CYAN = "#ffd24a", "#c08cff", "#5ee0ff"


PRON = ROOT / "tts" / "pronunciation_vi.json"


def spoken_form(text: str) -> str:
    """Foreign names read the Vietnamese way (tts/pronunciation_vi.json). Captions keep the written spelling."""
    import re
    if not PRON.exists():
        return text
    d = {k: v for k, v in json.loads(PRON.read_text()).items() if not k.startswith("_")}
    for k in sorted(d, key=len, reverse=True):
        text = re.sub(rf"(?<![\w]){re.escape(k)}(?![\w])", d[k], text)
    return text


def run_tts(lines: list[dict], out: Path, voice: str, threads: int = 3) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    lines = [dict(l, text=spoken_form(l["text"])) for l in lines]
    (out / "lines.json").write_text(json.dumps(lines, ensure_ascii=False))
    subprocess.run([str(TTS_PY), str(ROOT / "tts" / "vieneu_tts.py"), "--lines", str(out / "lines.json"), "--out", str(out),
                    "--voice", voice, "--threads", str(threads)], check=True)
    return json.loads((out / "manifest.json").read_text())


def card_pos(aspect: str) -> dict:
    """Where title and result cards go: lower third in 9:16, top-centre box between the plates in 16:9."""
    return {"full": False, "y": 0.885} if aspect == "9:16" else {"full": False, "y": 0.02, "pill": True}


def caption_chunks(text: str, t0: float, dur: float, max_words: int = 11) -> list[dict]:
    words = text.split()
    sentences = re.split(r"(?<=[.!?…])\s+", text.strip())
    chunks = []
    for s in sentences:
        w = s.split()
        while w:
            n = len(w) if len(w) <= max_words else min(max_words, math.ceil(len(w) / math.ceil(len(w) / max_words)))
            if n < len(w):   # prefer ending a chunk on a clause boundary near the balanced cut
                cuts = [i + 1 for i in range(max(1, n - 3), min(len(w) - 1, max_words)) if w[i][-1] in ",;:"]
                if cuts:
                    n = min(cuts, key=lambda c: abs(c - n))
            chunks.append(" ".join(w[:n]))
            w = w[n:]
    total = sum(len(c.split()) for c in chunks) or 1
    out, t = [], t0
    for c in chunks:
        d = dur * len(c.split()) / total
        out.append({"t0": round(t, 3), "t1": round(t + d - 0.04, 3), "text": c})
        t += d
    return out


def srt(captions: list[dict]) -> str:
    def ts(x):
        h, r = divmod(x, 3600); m, s = divmod(r, 60)
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"
    return "\n".join(f"{i}\n{ts(c['t0'])} --> {ts(c['t1'])}\n{c['text']}\n" for i, c in enumerate(captions, 1))


def plan_episode(record: dict, an: dict, script_lines: list[dict], durations: dict[str, float], *, aspect: str = "16:9",
                 env: str = "colosseum", plies: tuple[int, int] | None = None, ep_id: str = "EP", event: str = "",
                 title: str = "", subtitle: str = "", analysis_moments: list[dict] | None = None, default_hold: float = 0.5,
                 evalbar: bool = True, hook: str | None = None, tight: bool = False) -> tuple[dict, list[dict]]:
    """Compute holds from narration length, build the episode, then place lines/captions.

    tight=True (used only when a Short or trailer would run over its cap) shortens pauses: narration
    overlaps the move animation more, key-moment and mate holds are shorter. Moves are never skipped."""
    if tight:
        default_hold = min(default_hold, 0.3)
    pre_ev = E.replay(record["start_fen"], record["moves"])[1]
    by_ply = {ev["ply"]: ev for ev in pre_ev}
    lo, hi = plies or (1, len(pre_ev))
    decisive = set()
    for m in analysis_moments or []:
        ev = by_ply.get(m["ply"])
        if ev and ev["capture"] and (m["label"] in ("brilliant", "great", "mate", "blunder") or any(x["type"] in ("sacrifice", "fork", "skewer") for x in m.get("motifs", []))):
            decisive.add(m["ply"])
    for ev in pre_ev:
        if ev.get("mate"):
            decisive.add(ev["ply"])
    intro = [l for l in script_lines if l["anchor"] == "intro"]
    outro = [l for l in script_lines if l["anchor"] == "outro"]
    per_ply: dict[int, list[dict]] = {}
    for l in script_lines:
        if l["anchor"] == "ply" and lo <= l["ply"] <= hi:
            per_ply.setdefault(l["ply"], []).append(l)
    gap = 0.18 if tight else 0.25
    pad_in, pad_out, min_out = (0.9, 1.4, 3.5) if tight else (1.6, 2.5, 5.0)
    intro_s = max(3.0 if tight else 4.0, sum(durations[l["id"]] + gap for l in intro) + pad_in) if intro else 4.0
    outro_s = max(min_out, sum(durations[l["id"]] + gap for l in outro) + pad_out) if outro else min_out
    am = {m["ply"]: m for m in (analysis_moments or [])}
    holds = {}
    for n in range(lo, hi + 1):
        ev = by_ply[n]
        D = E.action_duration(ev, n in decisive)
        talk = sum(durations[l["id"]] + gap for l in per_ply.get(n, []))
        extra = (0.5 if tight else 1.2) if n in am else 0.0
        overlap, lead = (0.75, 0.15) if tight else (0.55, 0.35)
        holds[n] = round(max(default_hold, talk - D * overlap + lead) + extra, 3)
        if ev.get("mate"):
            holds[n] = max(holds[n], 4.0 if tight else 5.5)
    rec = dict(record)
    titles = []
    # 9:16: the board fills the upper half, so cards sit in the empty lower third. 16:9: a compact box at the top
    # centre between the player plates, so the board stays whole (QA vision flagged full-width bands over ranks 4-6).
    # The hook comes first (it used to sit under the title and never showed), then the title.
    t_title = 0.3
    if hook:
        h_end = min(intro_s, 3.2) - 0.1
        titles.append({"t0": 0.2, "t1": h_end, "title": hook, **card_pos(aspect)})
        t_title = h_end + 0.1
    if title and intro_s - 0.3 - t_title >= 1.0:
        titles.append({"t0": t_title, "t1": intro_s - 0.3, "title": title, "sub": subtitle, **card_pos(aspect)})
    plan = {"aspect": aspect, "env": env, "intro_s": intro_s, "outro_s": outro_s, "holds": holds, "decisive": sorted(decisive),
            "plies": [lo, hi], "id": ep_id, "event": event, "evalbar": evalbar, "titles": titles, "default_hold": default_hold}
    ep = E.build(rec, plan)
    ply_t = {p["ply"]: p for p in ep["plies"] if p["t0"] >= 0}
    placements, captions, overlays, panels = [], [], [], []
    t = 0.8
    for l in intro:
        placements.append({"t": round(t, 3), "wav": l["wav"], "id": l["id"]})
        captions += caption_chunks(l["text"], t, durations[l["id"]], max_words=7 if ep["aspect"] == "9:16" else 11)
        t += durations[l["id"]] + gap
    vertical = ep["aspect"] == "9:16"
    an_by_ply = {x["ply"]: x for x in an["plies"]}
    plies_with_panel = sorted(set(per_ply) | ({n for n in ply_t} if vertical else set()))
    for n in plies_with_panel:
        lines = per_ply.get(n, [])
        p = ply_t[n]
        t = p["t0"] + (p["t1"] - p["t0"]) * 0.45
        for l in lines:
            placements.append({"t": round(t, 3), "wav": l["wav"], "id": l["id"]})
            captions += caption_chunks(l["text"], t, durations[l["id"]], max_words=7 if ep["aspect"] == "9:16" else 11)
            t += durations[l["id"]] + gap
        if n in am:
            m = am[n]
            nxt = min([q["t0"] for q in ep["plies"] if q["t0"] > p["t1"]] or [ep["duration"] - 2])
            hs, he = p["t1"] + 0.3, nxt - 0.2
            pv = analysis_pv_arrows(an, n)
            for k, (fr, to) in enumerate(pv[:3]):
                overlays.append({"t0": round(hs + 0.4 * k, 3), "t1": round(he, 3), "type": "arrow", "from": fr, "to": to, "color": CYAN if k % 2 == 0 else "#ff9a3c"})
            pa = next(x for x in an["plies"] if x["ply"] == n)
            lines_p = panel_lines(an, pa, m.get("label", pa["label"]), m.get("motifs", []), rich=True)
            t_in = p["t0"] + 0.2 if vertical else hs     # 9:16 has a panel on every move, so no gap before this one
            panels.append({"t0": round(t_in, 3), "t1": round(he, 3), "title": "PHÂN TÍCH ENGINE", "lines": lines_p})
        elif vertical and n in an_by_ply:
            # 9:16: every move gets a short engine readout, filling the lower third with real data (QA vision: empty)
            pa = an_by_ply[n]
            nxt = min([q["t0"] for q in ep["plies"] if q["t0"] > p["t0"]] or [ep["duration"] - 2])
            panels.append({"t0": round(p["t0"] + 0.2, 3), "t1": round(nxt + 0.15, 3), "title": "PHÂN TÍCH ENGINE",
                           "lines": panel_lines(an, pa, pa["label"], pa.get("motifs", []), rich=False)})
    t = ep["duration"] - outro_s + 0.6
    for l in outro:
        placements.append({"t": round(t, 3), "wav": l["wav"], "id": l["id"]})
        captions += caption_chunks(l["text"], t, durations[l["id"]], max_words=7 if ep["aspect"] == "9:16" else 11)
        t += durations[l["id"]] + gap
    ep["overlays"] += overlays
    ep["hud"]["captions"] = captions
    ep["hud"]["panels"] = panels
    result = record.get("result") or ""
    ep["hud"]["titles"].append({"t0": ep["duration"] - outro_s + 0.3, "t1": ep["duration"] - 0.6,
                                "title": {"1-0": "TRẮNG THẮNG", "0-1": "ĐEN THẮNG", "1/2-1/2": "HÒA"}.get(result, "KẾT THÚC"),
                                "sub": f"{record['white']['name']} {result} {record['black']['name']}",
                                **card_pos(ep["aspect"])})
    # the result card replaces the last analysis panel instead of drawing over it
    t_res = ep["hud"]["titles"][-1]["t0"]
    pans = sorted((dict(pn, t1=min(pn["t1"], t_res - 0.2)) for pn in ep["hud"]["panels"] if pn["t0"] < t_res - 0.8),
                  key=lambda pn: pn["t0"])
    for a, b in zip(pans, pans[1:]):            # contiguous panels swap content without fading out and in
        if b["t0"] <= a["t1"] + 0.06:
            a["t1"] = b["t0"]
            a["fadeOut"] = False
            b["fadeIn"] = False
    ep["hud"]["panels"] = pans
    return ep, placements


def plan_episode_paced(record: dict, an: dict, script_lines: list[dict], durations: dict[str, float], *,
                       aspect: str = "16:9", env: str = "colosseum", plies: tuple[int, int] | None = None,
                       ep_id: str = "EP", event: str = "", title: str = "", subtitle: str = "",
                       analysis_moments: list[dict] | None = None, evalbar: bool = True, hook: str | None = None,
                       think: list[int] | None = None, profile: str = "broadcast") -> tuple[dict, list[dict]]:
    """V3.1 adaptive pacing (cinematic_engine.pacing): a move's commentary starts once the piece has landed, the next
    move waits until it has ended plus a natural pause, and before each think move the viewer is asked what they would
    play and the position is held in silence. The voice is never sped up; the timeline grows to fit it.
    plan_episode (V1/V2/V3) is unchanged."""
    pre_ev = E.replay(record["start_fen"], record["moves"])[1]
    by_ply = {ev["ply"]: ev for ev in pre_ev}
    lo, hi = plies or (1, len(pre_ev))
    think = sorted(n for n in (think or []) if lo < n <= hi)
    decisive = set()
    for m in analysis_moments or []:
        ev = by_ply.get(m["ply"])
        if ev and ev["capture"] and (m["label"] in ("brilliant", "great", "mate", "blunder") or any(x["type"] in ("sacrifice", "fork", "skewer") for x in m.get("motifs", []))):
            decisive.add(m["ply"])
    for n in think:     # a think move is a special move: its capture gets the full duel
        if by_ply[n]["capture"]:
            decisive.add(n)
    for ev in pre_ev:
        if ev.get("mate"):
            decisive.add(ev["ply"])
    groups: dict[str, list[dict]] = {}
    for l in script_lines:
        a = l["anchor"]
        if a in ("intro", "outro"):
            groups.setdefault(a, []).append(l)
        elif lo <= l.get("ply", 0) <= hi and not (a in ("ask", "reveal") and l["ply"] not in think):
            groups.setdefault(f"{a}:{l['ply']}", []).append(l)
        elif a in ("ask", "reveal") and lo <= l.get("ply", 0) <= hi:
            # an ask/reveal line for a move that is not a think move is told as ordinary commentary of that move
            groups.setdefault(f"ply:{l['ply']}", []).append(dict(l, anchor="ply"))
    sc = PACE.scores(an, lo, hi)
    lay = PACE.layout(by_ply, lo, hi, decisive, groups, durations, sc, think, profile)
    Pp = PACE.PROFILES[profile]
    intro_s, outro_s = lay["intro_s"], lay["outro_s"]
    titles = []
    t_title = 0.3
    if hook:
        h_end = min(intro_s, 3.2) - 0.1
        titles.append({"t0": 0.2, "t1": h_end, "title": hook, **card_pos(aspect)})
        t_title = h_end + 0.1
    if title and intro_s - 0.3 - t_title >= 1.0:
        titles.append({"t0": t_title, "t1": intro_s - 0.3, "title": title, "sub": subtitle, **card_pos(aspect)})
    plan = {"aspect": aspect, "env": env, "intro_s": intro_s, "outro_s": outro_s, "holds": lay["holds"],
            "decisive": sorted(decisive), "plies": [lo, hi], "id": ep_id, "event": event, "evalbar": evalbar,
            "titles": titles, "default_hold": 0.5}
    ep = E.build(dict(record), plan)
    ply_t = {p["ply"]: p for p in ep["plies"] if p["t0"] >= 0}
    vertical = ep["aspect"] == "9:16"
    mw = 7 if vertical else 11
    lid = {l["id"]: l for l in script_lines}
    placements, captions, panels = [], [], []

    def place(items, base, *, hold_to=None, ask=False):
        for k, it in enumerate(items):
            l = lid[it["id"]]
            t = base + it["t"]
            placements.append({"t": round(t, 3), "wav": l["wav"], "id": l["id"]})
            cs = caption_chunks(l["text"], t, durations[l["id"]], max_words=16 if ask else mw)
            if hold_to is not None and k == len(items) - 1 and cs:
                cs[-1]["t1"] = round(hold_to, 3)      # the question stays on screen through the silent think
            captions.extend(cs)

    place(lay["intro"], 0.0)
    think_info = []
    an_by = {x["ply"]: x for x in an["plies"]}
    for n in range(lo, hi + 1):
        L, p = lay["plies"][n], ply_t[n]
        if "think" in L:
            prev = ply_t[n - 1]["t0"]
            th = L["think"]
            ask_t0, silent_t0 = prev + th["ask_off"], prev + th["silent_off"]
            silent_t1 = silent_t0 + th["silent_s"]      # the reveal line may follow before the move (pacing.layout)
            place(L.get("ask", []), prev, hold_to=silent_t1 - 0.05, ask=True)
            think_info.append({"ply": n, "side": p["color"], "ask_t0": round(ask_t0, 3), "silent_t0": round(silent_t0, 3),
                               "silent_t1": round(silent_t1, 3), "t0": p["t0"], "silent_s": round(th["silent_s"], 3),
                               "reveal_lead_s": round(p["t0"] - silent_t1, 3),
                               "lines": [x["id"] for x in L.get("ask", [])]})
        place(L["reveal"], p["t0"])
        place(L["explain"], p["t0"])
        if vertical and n in an_by:
            # 9:16: a short engine readout on every move; nothing about the next move while the viewer thinks
            nxt_think = next((ti for ti in [lay["plies"].get(n + 1, {}).get("think")] if ti), None)
            t_end = (p["t0"] + L["after"]) if nxt_think else ((ply_t[n + 1]["t0"] + 0.15) if n + 1 in ply_t else ep["duration"] - 2)
            pa = an_by[n]
            panels.append({"t0": round(p["t0"] + 0.2, 3), "t1": round(t_end, 3), "title": "PHÂN TÍCH ENGINE",
                           "lines": panel_lines(an, pa, pa["label"], pa.get("motifs", []), rich=False)})
    for ti in think_info:
        if vertical:
            panels.append({"t0": ti["ask_t0"], "t1": round(ti["t0"] - 0.1, 3), "title": "BẠN SẼ ĐI NƯỚC NÀO?",
                           "lines": [{"text": ("Trắng" if ti["side"] == "w" else "Đen") + " đi"}]})
    t_out = ep["duration"] - outro_s + Pp["outro_lead"]
    for l in groups.get("outro", []):
        placements.append({"t": round(t_out, 3), "wav": l["wav"], "id": l["id"]})
        captions += caption_chunks(l["text"], t_out, durations[l["id"]], max_words=mw)
        t_out += durations[l["id"]] + Pp["line_gap"]
    ep["hud"]["captions"] = sorted(captions, key=lambda c: c["t0"])
    result = record.get("result") or ""
    ep["hud"]["titles"].append({"t0": ep["duration"] - outro_s + 0.3, "t1": ep["duration"] - 0.6,
                                "title": {"1-0": "TRẮNG THẮNG", "0-1": "ĐEN THẮNG", "1/2-1/2": "HÒA"}.get(result, "KẾT THÚC"),
                                "sub": f"{record['white']['name']} {result} {record['black']['name']}",
                                **card_pos(ep["aspect"])})
    t_res = ep["hud"]["titles"][-1]["t0"]
    ep["hud"]["panels"] = sorted((dict(pn, t1=min(pn["t1"], t_res - 0.2)) for pn in panels if pn["t0"] < t_res - 0.8),
                                 key=lambda pn: pn["t0"])
    ep["pacing"] = {
        "profile": profile, "think": think_info,
        "plies": {str(n): {"score": lay["plies"][n]["score"], "t0": ply_t[n]["t0"], "D": lay["plies"][n]["D"],
                           "land_t": round(ply_t[n]["t0"] + lay["plies"][n]["land"], 3),
                           "narr_t0": (round(ply_t[n]["t0"] + (lay["plies"][n]["reveal"] or lay["plies"][n]["explain"])[0]["t"], 3)
                                       if (lay["plies"][n]["reveal"] or lay["plies"][n]["explain"]) else None),
                           "narr_t1": (None if lay["plies"][n]["narr_end"] is None
                                       else round(ply_t[n]["t0"] + lay["plies"][n]["narr_end"], 3)),
                           "gap_kind": lay["plies"][n]["gap_kind"], "gap_s": lay["plies"][n]["gap_s"],
                           "reveal_lines": [x["id"] for x in lay["plies"][n]["reveal"]],
                           "lines": [x["id"] for x in lay["plies"][n]["explain"]]}
                  for n in range(lo, hi + 1)},
        "intro_s": intro_s, "outro_s": outro_s,
    }
    return ep, placements


def panel_lines(an: dict, pa: dict, label_key: str, motifs: list, rich: bool) -> list[dict]:
    """Engine readout for one ply: move + label, evaluation, then (rich) the line that follows or (short) the engine's
    choice when it differs, and the tactic names that carry evidence."""
    label = writer.LABEL_VI.get(label_key, label_key)
    out = [{"text": f"Nước {pa['san']}: {label}"}]
    ev = pa.get("white_cp_after")
    mt, mated = mate_after(pa.get("white_mate_after"), pa["side"] == "white")
    if mated:
        out.append({"text": "Đánh giá: chiếu hết"})
    elif mt:
        out.append({"text": f"Đánh giá: {'Trắng' if mt > 0 else 'Đen'} chiếu hết sau {abs(mt)} nước"})
    else:
        out.append({"text": f"Đánh giá engine: {ev / 100:+.2f} (Trắng)" if ev is not None else "Đánh giá: ?"})
    if rich:
        nxt_pv = pv_san(an, pa["ply"])[:5] if pa.get("played_pv") else []
        if nxt_pv:
            out.append({"text": "Biến tiếp theo: " + " ".join(nxt_pv), "color": "#9ee8ff"})
    elif pa.get("best_san") and pa["best_san"] != pa["san"] and label_key != "book":
        out.append({"text": f"Engine chọn: {pa['best_san']}", "color": "#9ee8ff"})
    for mo in motifs[: 2 if rich else 1]:
        out.append({"text": "Chiến thuật: " + writer.MOTIF_VI.get(mo["type"], mo["type"]), "color": "#ffd27a"})
    return out


def pv_san(an: dict, ply: int) -> list[str]:
    import chess
    pa = next(x for x in an["plies"] if x["ply"] == ply)
    b = chess.Board(pa["fen_before"])
    b.push_uci(pa["uci"])
    out = []
    for u in pa["played_pv"][1:8]:
        mv = chess.Move.from_uci(u)
        if mv not in b.legal_moves:
            break
        out.append(b.san(mv)); b.push(mv)
    return out


def analysis_pv_arrows(an: dict, ply: int) -> list[tuple[str, str]]:
    import chess
    pa = next(x for x in an["plies"] if x["ply"] == ply)
    b = chess.Board(pa["fen_before"])
    b.push_uci(pa["uci"])
    arrows = []
    for u in pa["played_pv"][1:4]:
        mv = chess.Move.from_uci(u)
        if mv not in b.legal_moves:
            break
        arrows.append((u[:2], u[2:4]))
        b.push(mv)
    return arrows


SHORTS_MAX_S = 58.0   # YouTube Shorts here must be 40-60 s; keep 2 s of margin


def fit_duration(lines: list[dict], durations: dict, max_s: float, duration_of) -> tuple[list[dict], list[dict]]:
    """Drop narration lines until the planned episode fits in max_s seconds.

    Never dropped: the first intro line (the hook), the first line anchored to each ply, the last outro line.
    Among the rest, story lines go first, then epic, then tactical; longer lines first within a class.
    Returns (kept, dropped). Lines are dropped whole; nothing is rewritten, so the fact check still holds."""
    kept = list(lines)
    dropped: list[dict] = []
    rank = {"story": 0, "epic": 1, "tactical": 2}
    while duration_of(kept) > max_s:
        protected = set()
        seen = set()
        intro = [l for l in kept if l.get("anchor") == "intro"]
        outro = [l for l in kept if l.get("anchor") == "outro"]
        if intro:
            protected.add(id(intro[0]))
        if outro:
            protected.add(id(outro[-1]))
        for l in kept:
            if l.get("anchor") == "ply" and l.get("ply") not in seen:
                seen.add(l.get("ply"))
                protected.add(id(l))
            if l.get("anchor") in ("ask", "reveal"):     # V3.1 pacing: a think moment keeps its question and reveal
                protected.add(id(l))
        cands = [l for l in kept if id(l) not in protected]
        if not cands:
            break
        victim = min(cands, key=lambda l: (rank.get(l.get("beat"), 3), -durations.get(l.get("id"), 0)))
        kept.remove(victim)
        dropped.append(victim)
    return kept, dropped


def produce(game_id: str, *, ep_id: str, aspect: str = "16:9", plies=None, target_words: int = 2600, voice: str | None = None,
            env: str = "colosseum", event: str = "", title: str = "", subtitle: str = "", style_note: str = "", hook: str | None = None,
            k_moments: int = 8, effort: str = "medium", max_duration: float | None = None,
            pacing: str | None = None, think: list[int] | None = None, writer_opts: dict | None = None,
            script_only: bool = False) -> dict:
    """pacing: None keeps the V1/V2/V3 planner (plan_episode); "broadcast" or "short" uses the V3.1 adaptive
    planner (plan_episode_paced) with think moments chosen from the analysis (or given), and sizes the script
    from the planned length (target_words is then only used if the entry asks for a fixed count)."""
    out = WORK / ep_id
    out.mkdir(parents=True, exist_ok=True)
    voice = voice or giong_cho(ep_id, out / "tts" / "manifest.json")
    an = json.loads((ROOT / "evidence" / "analysis" / f"{game_id}.json").read_text())
    gfile = ROOT / "evidence" / "games" / f"{game_id}.json"
    if gfile.exists():
        record = E.record_from_game_json(gfile)
    else:
        record = {"start_fen": an["start_fen"], "moves": an["moves"], "result": an["meta"].get("result"),
                  "white": {"name": an["meta"].get("white"), "sub": an["meta"].get("event", "")},
                  "black": {"name": an["meta"].get("black"), "sub": ""}}
    # the eval bar always uses the post-game analysis (white POV after each ply), the same numbers the narration and
    # panels quote. A tournament record's own evals come from whichever engine budget was to move (100k vs 800k nodes)
    # and made the bar swing between two opinions.
    by_ply = {p["ply"]: E.eval_after(p.get("white_cp_after"), p.get("white_mate_after"), p["side"] == "white") for p in an["plies"]}
    record["evals"] = [by_ply.get(i + 1) for i in range(len(record["moves"]))]
    for side in ("white", "black"):
        if isinstance(record[side], dict) and not record[side].get("sub") and an["meta"].get(f"{side}_sub"):
            record[side]["sub"] = an["meta"][f"{side}_sub"]
    lo, hi = plies or (1, len(an["plies"]))
    moments = [m for m in selection.key_moments(an, k=k_moments) if lo <= m["ply"] <= hi]
    sub_an = dict(an, plies=[p for p in an["plies"] if lo <= p["ply"] <= hi])
    script_p = out / "script.json"
    pace_info = None
    if pacing:
        if think is None:
            think = PACE.select_think(an, lo, hi, pacing)
        pre = E.replay(record["start_fen"], record["moves"])[1]
        dec = {ev["ply"] for ev in pre if ev.get("mate")} | {n for n in think if pre[n - 1]["capture"]}
        target_s = PACE.target_seconds(hi - lo + 1, len(think), pacing)
        nonspeech = PACE.estimate_nonspeech(an, pre, lo, hi, think, dec, pacing)
        if not target_words:
            # words_factor: the voice reads faster than SPEECH_WPS and the writer tends to land short (Season 01)
            target_words = int(PACE.words_for(target_s, nonspeech) * PACE.PROFILES[pacing].get("words_factor", 1.0))
        pace_info = {"profile": pacing, "think": think, "target_s": target_s, "nonspeech_s": nonspeech,
                     "target_words": target_words}
    if script_p.exists():
        script = json.loads(script_p.read_text())
    else:
        full = {v: k for k, v in E.ENV_KEYS.items()}.get(env, env)
        meta = dict(an["meta"], setting=None if (writer_opts or {}).get("world") == "steel" else E.ENV_SETTING_VI.get(full))   # Season 03: only the board is on screen
        if pacing:
            script = writer.write_paced(sub_an, meta, [m["ply"] for m in moments], think, target_words=target_words,
                                        style_note=style_note, label=ep_id, effort=effort, **(writer_opts or {}))
        else:
            script = writer.write(sub_an, meta, [m["ply"] for m in moments], target_words=target_words, style_note=style_note,
                                  label=ep_id, effort=effort)
        script_p.write_text(json.dumps(script, ensure_ascii=False, indent=1))
    if script_only:                      # write the commentary ahead (API only, no CPU); TTS and plans come later
        return {"script": str(script_p), "words": script.get("words"), "lines": len(script["lines"]), "pacing": pace_info}
    if pacing and script.get("think") is not None:
        think = script["think"]          # the script was written for these think moments: keep them
    lines = []
    for i, l in enumerate(script["lines"]):
        l["id"] = l.get("id") or f"L{i + 1:03d}"   # stable ids once saved (trimmed Shorts keep their audio)
        lines.append({"id": l["id"], "text": l["text"]})
    if pacing and any("id" not in l for l in json.loads(script_p.read_text())["lines"]):
        script_p.write_text(json.dumps(script, ensure_ascii=False, indent=1))   # V3.1: ids saved for QA and overlays
    man = run_tts(lines, out / "tts", voice)
    durations = {k: v["seconds"] for k, v in man.items()}
    for l in script["lines"]:
        l["wav"] = str(out / "tts" / f"{l['id']}.wav")
    tight = False

    def _plan(ls):
        if pacing:
            return plan_episode_paced(record, an, ls, durations, aspect=aspect, env=env, plies=(lo, hi), ep_id=ep_id,
                                      event=event, title=title, subtitle=subtitle, analysis_moments=moments, hook=hook,
                                      think=think, profile=pacing)
        return plan_episode(record, an, ls, durations, aspect=aspect, env=env, plies=(lo, hi), ep_id=ep_id,
                            event=event, title=title, subtitle=subtitle, analysis_moments=moments, hook=hook, tight=tight)

    ep, placements = _plan(script["lines"])
    if max_duration is None and aspect == "9:16":
        max_duration = SHORTS_MAX_S
    if max_duration and ep["duration"] > max_duration and not pacing:
        tight = True   # first shorten pauses, then (if still too long) drop secondary lines
        ep, placements = _plan(script["lines"])
    if max_duration and ep["duration"] > max_duration:
        kept, dropped = fit_duration(script["lines"], durations, max_duration, lambda ls: _plan(ls)[0]["duration"])
        if dropped:
            script["lines"] = kept
            script["dropped_for_length"] = dropped
            script["words"] = sum(len(l["text"].split()) for l in kept)
            script_p.write_text(json.dumps(script, ensure_ascii=False, indent=1))
            ep, placements = _plan(kept)
    ep["voice"] = {"engine": "VieNeu-TTS v3 Turbo (Apache-2.0)", "voice": voice}
    (out / "episode.json").write_text(json.dumps(ep, ensure_ascii=False))
    (out / "narration.json").write_text(json.dumps(placements, ensure_ascii=False))
    (out / "subtitles.srt").write_text(srt(ep["hud"]["captions"]))
    info = {"episode": str(out / "episode.json"), "duration_s": ep["duration"], "lines": len(script["lines"]), "words": script["words"],
            "beat_mix_pct": script["beat_mix_pct"], "issues_final": len(script["issues_final"]), "source": script["source"],
            "game_id": game_id, "title": title, "subtitle": subtitle, "event": event, "aspect": aspect, "plies": [lo, hi],
            "result": record.get("result"), "voice": voice, "env": env,
            "key_moments": [{"ply": m["ply"], "san": next((p["san"] for p in an["plies"] if p["ply"] == m["ply"]), ""),
                             "label": next((p.get("label") for p in an["plies"] if p["ply"] == m["ply"]), None)} for m in moments]}
    if pace_info:
        info["pacing"] = dict(pace_info, think=think, planned_s=ep["duration"])
    (out / "plan_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=1))
    return info


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", required=True)
    ap.add_argument("--ep", required=True)
    ap.add_argument("--aspect", default="16:9")
    ap.add_argument("--plies")
    ap.add_argument("--words", type=int, default=2600)
    ap.add_argument("--voice", help="bỏ trống: giọng của kênh (tts/giong.py)")
    ap.add_argument("--env", default="colosseum")
    ap.add_argument("--title", default="")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--event", default="")
    ap.add_argument("--hook")
    ap.add_argument("--style", default="")
    ap.add_argument("--moments", type=int, default=8)
    a = ap.parse_args()
    pl = tuple(int(x) for x in a.plies.split(":")) if a.plies else None
    print(json.dumps(produce(a.game, ep_id=a.ep, aspect=a.aspect, plies=pl, target_words=a.words, voice=a.voice, env=a.env, event=a.event,
                             title=a.title, subtitle=a.subtitle, style_note=a.style, hook=a.hook, k_moments=a.moments), ensure_ascii=False))


if __name__ == "__main__":
    main()
