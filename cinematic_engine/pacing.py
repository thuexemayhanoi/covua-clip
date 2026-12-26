"""Adaptive pacing (V3.1): how long the board rests after each move, decided from the Stockfish analysis and the
narration, and where the viewer is invited to think before a special move.

Rules (owner's brief "ADAPTIVE COMMENTARY PACING"):
- a move's commentary starts once the piece has landed on the board (it never talks over the move itself), and the
  next move starts only after that commentary has ended and a natural pause of 1-3 s (longer for richer moves);
- a move without commentary still rests on the board (1.3-2.6 s) before the next one, so moves never run together;
- before a special move (a sacrifice, an only move, a forced mate, the punishment of a mistake) the viewer is asked
  what they would play, the position is held for 3-5 s of silence, and only then does the piece move;
- the voice is never sped up: every line keeps its TTS length, the timeline grows to fit it.

Everything here is a pure function of the engine analysis, the script and the TTS durations, so a rerun gives the
same timeline. The complexity score only decides time; it never decides or changes a move.
"""
from __future__ import annotations

from cinematic_engine import broadcast as B
from cinematic_engine import episode as E

PROFILES = {
    # 16:9 broadcast: 10-25 min depending on the game
    "broadcast": {"settle": 0.8, "line_gap": 0.35, "reveal_lead": 0.25, "reveal_gap": 0.5, "reveal_clear": 0.2, "pause": (1.0, 3.0),
                  "rest": (1.3, 2.6), "think": (3.0, 5.0), "min_after_action": 0.4, "intro_start": 0.8,
                  "intro_pause": 1.2, "min_intro": 4.0, "outro_lead": 0.6, "outro_pad": 2.5, "min_outro": 6.0,
                  "mate_hold": 6.0, "think_spacing": 6, "max_think": 4, "plies_per_think": 12,
                  "target_s": (600.0, 1500.0)},
    # Season 01 (World Chess Legends): 15-45 min. Every move on the board, 5-8 s think holds, 4-8 think moments
    "season01": {"settle": 0.8, "line_gap": 0.35, "reveal_lead": 0.25, "reveal_gap": 0.5, "reveal_clear": 0.2, "pause": (1.0, 3.0),
                 "rest": (1.3, 2.6), "think": (5.0, 8.0), "min_after_action": 0.4, "intro_start": 0.8,
                 "intro_pause": 1.2, "min_intro": 4.0, "outro_lead": 0.6, "outro_pad": 2.5, "min_outro": 6.0,
                 "mate_hold": 6.0, "think_spacing": 8, "max_think": 8, "min_think": 4, "plies_per_think": 14,
                 "target_s": (900.0, 2700.0), "words_factor": 1.25, "relaxed_score": 0.45, "base_s": 420.0, "per_ply_s": 9.0, "per_think_s": 60.0},
    # Season 02: one full game per video, 20-60 min (owner, 2026-12-19). Same rhythm as Season 01, wider window.
    "season02": {"settle": 0.8, "line_gap": 0.35, "reveal_lead": 0.25, "reveal_gap": 0.5, "reveal_clear": 0.2, "pause": (1.0, 3.0),
                 "rest": (1.3, 2.6), "think": (5.0, 8.0), "min_after_action": 0.4, "intro_start": 0.8,
                 "intro_pause": 1.2, "min_intro": 4.0, "outro_lead": 0.6, "outro_pad": 2.5, "min_outro": 6.0,
                 "mate_hold": 6.0, "think_spacing": 8, "max_think": 10, "min_think": 5, "plies_per_think": 14,
                 "target_s": (1200.0, 3600.0), "words_factor": 1.25, "relaxed_score": 0.45, "base_s": 540.0, "per_ply_s": 10.0, "per_think_s": 60.0},
    # Season 03: one game per video, 10-40 minutes (season03/README.md); no padding of the short classics to 20 minutes
    "season03": {"settle": 0.8, "line_gap": 0.35, "reveal_lead": 0.25, "reveal_gap": 0.5, "reveal_clear": 0.2, "pause": (1.0, 3.0),
                 "rest": (1.3, 2.6), "think": (5.0, 8.0), "min_after_action": 0.4, "intro_start": 0.8,
                 "intro_pause": 1.2, "min_intro": 4.0, "outro_lead": 0.6, "outro_pad": 2.5, "min_outro": 6.0,
                 "mate_hold": 6.0, "think_spacing": 8, "max_think": 8, "min_think": 4, "plies_per_think": 14,
                 "target_s": (900.0, 2400.0), "words_factor": 1.25, "relaxed_score": 0.45, "base_s": 460.0, "per_ply_s": 8.0, "per_think_s": 50.0},
    # Shorts: one tactical situation, tighter pauses, a 3 s think hold, under 58 s
    "short": {"settle": 0.5, "line_gap": 0.25, "reveal_lead": 0.2, "reveal_gap": 0.35, "reveal_clear": 0.15, "pause": (0.6, 1.2),
              "rest": (0.8, 1.2), "think": (3.0, 3.0), "min_after_action": 0.3, "intro_start": 0.3,
              "intro_pause": 0.5, "min_intro": 2.0, "outro_lead": 0.4, "outro_pad": 1.2, "min_outro": 3.0,
              "mate_hold": 3.0, "think_spacing": 99, "max_think": 1, "plies_per_think": 99,
              "target_s": (40.0, 58.0)},
}
SPEECH_WPS = 3.7        # measured: VieNeu "Thiện Minh" speaks 3.75-3.78 words/s (V3EP001, V3EP003 manifests)

TACTICAL = {"fork", "pin", "skewer", "sacrifice", "discovered_check", "discovered_attack", "double_check",
            "deflection", "back_rank_mate", "smothered_mate", "promotion", "underpromotion"}
PUZZLE_MOTIFS = {"sacrifice", "fork", "skewer", "deflection", "discovered_check", "discovered_attack", "double_check"}
LABEL_W = {"brilliant": 1.0, "great": 0.85, "mate": 1.0, "blunder": 0.9, "mistake": 0.7, "inaccuracy": 0.4,
           "best": 0.15, "good": 0.1, "excellent": 0.15, "book": 0.0}


def _mover_mate(pa: dict) -> int | None:
    """Moves to a forced mate for the side that just moved (positive), from the analysis."""
    m = pa.get("mate_played_mover")
    return m if isinstance(m, int) and m > 0 else None


def complexity(pa: dict, prev: dict | None, prev_own: dict | None = None) -> dict:
    """0-1 score of how much a move deserves time, with the evidence behind it. Uses only engine facts: the label,
    the win-chance lost, tactics found by the motif detector, an only move (second line >= 15 win-% points worse),
    a forced mate, and whether the move punishes the opponent's mistake just before it."""
    label = pa.get("label") or "good"
    motifs = sorted({m["type"] for m in pa.get("motifs", [])} & TACTICAL)
    loss = float(pa.get("wp_loss") or 0.0)
    gap = float(pa.get("second_gap") or 0.0)
    only = gap >= 15.0
    mate = _mover_mate(pa)
    punish = bool(prev and float(prev.get("wp_loss") or 0) >= 10.0 and loss <= 1.0)
    parts = {"label": LABEL_W.get(label, 0.1), "loss": min(1.0, loss / 20.0), "only_move": 0.5 if only else 0.0,
             "forced_mate": 0.7 if mate else 0.0, "punish": 0.45 if punish else 0.0}
    base = max(parts.values())
    raw = base + 0.25 * min(2, len(motifs)) + (0.1 if pa.get("san", "").endswith(("+", "#")) else 0.0) \
        + (0.05 if "x" in pa.get("san", "") else 0.0)
    if label == "book" or (pa["ply"] <= 10 and not motifs and loss < 5 and not only):
        raw = min(raw, 0.2)
    return {"ply": pa["ply"], "score": round(min(1.0, raw), 3), "rank": round(raw + min(gap, 50) / 500, 4),
            "label": label, "motifs": motifs, "wp_loss": round(loss, 1), "second_gap": round(gap, 1),
            "only_move": only, "forced_mate": mate, "punishes_mistake": punish,
            "combo_continues": bool(prev_own and _mover_mate(prev_own))}


def scores(an: dict, lo: int, hi: int) -> dict[int, dict]:
    by = {p["ply"]: p for p in an["plies"]}
    return {n: complexity(by[n], by.get(n - 1), by.get(n - 2)) for n in range(lo, hi + 1) if n in by}


def think_candidates(an: dict, sc: dict[int, dict], lo: int, min_score: float = 0.6) -> list[int]:
    """Moves worth a "what would you play?" pause: the mover found the engine's best move (a puzzle has an answer),
    and it is a sacrifice/fork/deflection-type tactic, an only move, the start of a forced mate, or the punishment of
    a mistake. Moves that merely continue a mate already announced (the follow-up of a combination) are left out,
    as is the first move of the excerpt (there is no position on screen yet to think about)."""
    by = {p["ply"]: p for p in an["plies"]}
    out = []
    for n, c in sc.items():
        pa = by[n]
        if n <= lo or c["combo_continues"] or c["score"] < min_score:
            continue
        found_best = pa.get("label") in ("brilliant", "great", "best", "mate") or (pa.get("wp_loss") or 0) <= 1.0
        why = (c["label"] in ("brilliant", "great") or c["only_move"] or c["forced_mate"] or c["punishes_mistake"]
               or bool(set(c["motifs"]) & PUZZLE_MOTIFS))
        if found_best and why:
            out.append(n)
    return out


def select_think(an: dict, lo: int, hi: int, profile: str = "broadcast", forbid: set[int] | None = None) -> list[int]:
    """The think moments: best-ranked candidates, at least `think_spacing` plies apart, about one per
    `plies_per_think` plies (at most `max_think`)."""
    P = PROFILES[profile]
    sc = scores(an, lo, hi)
    cands = [n for n in think_candidates(an, sc, lo) if n not in (forbid or set())]
    if len(cands) < P.get("min_think", 0):      # Season 01: a positional game still gets its pauses, at a lower bar
        cands = [n for n in think_candidates(an, sc, lo, P.get("relaxed_score", 0.45)) if n not in (forbid or set())]
    want = max(P.get("min_think", 1), min(P["max_think"], round((hi - lo + 1) / P["plies_per_think"])))
    picked: list[int] = []
    for n in sorted(cands, key=lambda n: (-sc[n]["rank"], -n)):
        if all(abs(n - m) >= P["think_spacing"] for m in picked):
            picked.append(n)
        if len(picked) >= want:
            break
    return sorted(picked)


def target_seconds(n_plies: int, n_think: int, profile: str = "broadcast") -> float:
    """Planned video length: grows with the game and its think moments, inside the profile's window (10-25 min for
    a broadcast; a short game gets the floor, a long one the cap)."""
    lo, hi = PROFILES[profile]["target_s"]
    if profile == "short":
        return hi
    P = PROFILES[profile]
    return max(lo, min(hi, P.get("base_s", 240.0) + P.get("per_ply_s", 8.0) * n_plies + P.get("per_think_s", 45.0) * n_think))


def pause_after(score: float, profile: str = "broadcast") -> float:
    a, b = PROFILES[profile]["pause"]
    return round(a + (b - a) * max(0.0, min(1.0, score)), 3)


def rest_after(score: float, profile: str = "broadcast") -> float:
    a, b = PROFILES[profile]["rest"]
    return round(a + (b - a) * max(0.0, min(1.0, score)), 3)


def think_hold(score: float, profile: str = "broadcast") -> float:
    a, b = PROFILES[profile]["think"]
    return round(a + (b - a) * max(0.0, min(1.0, score)), 3)


def landing_offset(ev: dict, D: float) -> float:
    """Seconds from a move's start to the moment it lands on the 2D board (a capture lands at the 3D strike)."""
    return B.impact_time(dict(ev, t0=0.0, t1=D)) - 0.0


def words_for(target_s: float, nonspeech_s: float) -> int:
    return max(200, int((target_s - nonspeech_s) * SPEECH_WPS * 0.97))


def estimate_nonspeech(an: dict, record_events: list[dict], lo: int, hi: int, think: list[int],
                       decisive: set[int], profile: str = "broadcast") -> float:
    """Seconds of a planned episode that are not speech: move actions, settles, pauses, think holds, intro/outro pads.
    Used to size the script so the episode lands near its target length."""
    P = PROFILES[profile]
    sc = scores(an, lo, hi)
    by = {e["ply"]: e for e in record_events}
    tot = P["intro_start"] + P["intro_pause"] + P["outro_pad"]
    for n in range(lo, hi + 1):
        ev = by[n]
        D = E.action_duration(ev, n in decisive)
        s = sc.get(n, {"score": 0.3})["score"]
        tot += D + P["settle"] + pause_after(s, profile)
        if n in think:
            tot += think_hold(s, profile)
    return round(tot, 1)


def short_window(an: dict, profile: str = "short") -> tuple[int, int, int]:
    """A Short tells one tactical situation: the best think moment of the whole game, the four plies that set it
    up, and the forcing sequence after it (to the mate when it is one, else two more plies)."""
    last = an["plies"][-1]["ply"]
    first = an["plies"][0]["ply"]
    sc = scores(an, first, last)
    cands = think_candidates(an, sc, first)
    if not cands:
        raise ValueError("no tactical moment in this game for a Short")
    by = {p["ply"]: p for p in an["plies"]}
    # a short forced mate is the most satisfying payoff for one minute, so it goes first among equals
    short_mate = lambda n: 0.5 if (_mover_mate(by[n]) or 99) <= 3 else 0.0
    m = max(cands, key=lambda n: (sc[n]["rank"] + short_mate(n), -n))
    mate = _mover_mate(by[m]) if short_mate(m) else None
    hi = min(last, m + (2 * mate - 2 if mate else 2))
    return max(first, m - 4), hi, m


def layout(events: dict[int, dict], lo: int, hi: int, decisive: set[int], lines: dict[str, list[dict]],
           durations: dict[str, float], sc: dict[int, dict], think: list[int], profile: str = "broadcast") -> dict:
    """Times of one episode, as offsets, before the episode is built.

    events: replayed plies by number; lines: {"intro": [...], "outro": [...], ("ply"|"ask"|"reveal", n): [...]}
    keyed as f"{anchor}:{n}" for anchored lines. Returns the holds E.build needs (the board rest after each move's
    action), the intro/outro lengths and, per ply, where its reveal and explanation lines start relative to the
    move's start and where its ask lines start relative to the previous move's start."""
    P = PROFILES[profile]
    gap = P["line_gap"]
    dur = lambda l: float(durations[l["id"]])

    def seq(ls, t):
        out = []
        for l in ls:
            out.append({"id": l["id"], "t": round(t, 3), "d": dur(l)})
            t += dur(l) + gap
        return out, (t - gap if ls else None)

    intro, intro_end = seq(lines.get("intro", []), P["intro_start"])
    intro_s = max(P["min_intro"], (intro_end or 0.0) + P["intro_pause"])
    plies: dict[int, dict] = {}
    holds: dict[int, float] = {}
    for n in range(lo, hi + 1):
        ev = events[n]
        D = E.action_duration(ev, n in decisive)
        land = landing_offset(ev, D)
        s = sc.get(n, {"score": 0.3})["score"]
        reveal, reveal_end = seq(lines.get(f"reveal:{n}", []), P["reveal_lead"])
        pre = 0.0
        if reveal_end is not None and n in think:
            # the reveal is heard whole before the piece lands: spoken over the clash it masked the hit (QA V31EP001,
            # ply 19). The silence ends, the reveal starts, and the move starts late enough to land just after it.
            pre = max(0.0, reveal_end + P["reveal_clear"] - land)
            if pre:
                reveal = [dict(x, t=round(x["t"] - pre, 3)) for x in reveal]
                reveal_end -= pre
        t_exp = land + P["settle"]
        if reveal_end is not None:
            t_exp = max(t_exp, reveal_end + P["reveal_gap"])
        explain, exp_end = seq(lines.get(f"ply:{n}", []), t_exp)
        narr_end = exp_end if exp_end is not None else reveal_end
        if narr_end is None:
            after, gap_kind, gap_s = max(D, land) + rest_after(s, profile), "rest", rest_after(s, profile)
        else:
            after = max(narr_end + pause_after(s, profile), D + P["min_after_action"])
            gap_kind, gap_s = "pause", round(after - narr_end, 3)
        plies[n] = {"D": D, "land": round(land, 3), "score": s, "reveal": reveal, "explain": explain, "pre": round(pre, 3),
                    "narr_end": None if narr_end is None else round(narr_end, 3), "after": round(after, 3),
                    "gap_kind": gap_kind, "gap_s": round(gap_s, 3)}
    for n in range(lo, hi + 1):
        nxt = n + 1
        step = plies[n]["after"]
        if nxt <= hi and nxt in think:
            ask, ask_end = seq(lines.get(f"ask:{nxt}", []), step)
            silent = think_hold(plies[nxt]["score"], profile)
            plies[nxt]["ask"] = ask
            plies[nxt]["think"] = {"ask_off": round(step, 3), "silent_off": round(ask_end if ask_end is not None else step, 3),
                                   "silent_s": silent, "pre": plies[nxt]["pre"]}
            # silence, then the reveal line alone on a still board for `pre` seconds, then the move
            step = (ask_end if ask_end is not None else step) + silent + plies[nxt]["pre"]
        hold = step - plies[n]["D"]
        if n == hi and events[n].get("mate"):
            hold = max(hold, P["mate_hold"])
        holds[n] = round(hold, 3)
    outro_ls = lines.get("outro", [])
    outro_total = sum(dur(l) + gap for l in outro_ls)
    outro_s = max(P["min_outro"], P["outro_lead"] + outro_total + P["outro_pad"]) if outro_ls else P["min_outro"]
    return {"profile": profile, "intro": intro, "intro_s": round(intro_s, 3), "outro_s": round(outro_s, 3),
            "holds": holds, "plies": plies}
