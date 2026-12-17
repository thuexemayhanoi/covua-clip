"""Tournament Manager: round robin, Swiss, knockout (with final + 3rd place), rematches,
multi-season standings. Games are played by chess_engine.match (independent processes)."""
from __future__ import annotations

import hashlib
import itertools
import json
from pathlib import Path

from chess_database import openings
from chess_engine import match
from . import players as P

ROOT = Path(__file__).resolve().parents[1]
SEASONS = ROOT / "tournament" / "seasons"


def _seed_pick(options: list[str], *keys) -> str:
    h = int(hashlib.sha256("|".join(map(str, keys)).encode()).hexdigest(), 16)
    return options[h % len(options)]


def choose_opening(white: dict, black: dict, round_no: int) -> dict:
    common = [k for k in white["white_repertoire"] if k in black["black_repertoire"]]
    pool = common or white["white_repertoire"]
    return openings.by_key(_seed_pick(pool, white["id"], black["id"], round_no))


def round_robin_pairings(ids: list[str], double: bool = False) -> list[list[tuple[str, str]]]:
    """Circle method. Returns rounds of (white, black)."""
    ids = list(ids)
    if len(ids) % 2:
        ids.append("BYE")
    n = len(ids)
    rounds = []
    arr = ids[:]
    for r in range(n - 1):
        pairs = []
        for i in range(n // 2):
            a, b = arr[i], arr[n - 1 - i]
            if "BYE" in (a, b):
                continue
            pairs.append((a, b) if (r + i) % 2 == 0 else (b, a))
        rounds.append(pairs)
        arr = [arr[0]] + [arr[-1]] + arr[1:-1]
    if double:
        rounds += [[(b, a) for a, b in rnd] for rnd in rounds]
    return rounds


def swiss_pairings(standings: dict, history: set, colors: dict) -> list[tuple[str, str]]:
    """Score-group pairing (Dutch-style, simplified) with a no-rematch guarantee.

    Players are ranked by (points, seed). Inside a score group of size g the preferred opponent of the
    i-th player is the player g/2 places below (round 1: 1-9, 2-10, ...). Every candidate pairing gets a
    cost = 100 * score difference + distance from that preferred slot; a depth-first search takes the
    cheapest candidates first and backtracks whenever a later player could only be paired as a rematch.
    Colours: the player with fewer White games gets White."""
    order = sorted(standings, key=lambda p: (-standings[p]["points"], standings[p]["seed"]))
    rank = {p: i for i, p in enumerate(order)}
    pts = {p: standings[p]["points"] for p in order}
    group = {}
    for p in order:
        members = [q for q in order if pts[q] == pts[p]]
        group[p] = (rank[members[0]], len(members))

    def cost(a: str, b: str) -> float:
        g0, gn = group[a]
        target = rank[a] + max(1, gn // 2) if rank[a] - g0 < gn // 2 else rank[a] - max(1, gn // 2)
        return 100 * abs(pts[a] - pts[b]) + abs(rank[b] - target)

    def solve(unpaired: list[str]) -> list[tuple[str, str]] | None:
        if len(unpaired) < 2:
            return []
        a = unpaired[0]
        for b in sorted(unpaired[1:], key=lambda b: (cost(a, b), rank[b])):
            if frozenset((a, b)) in history:
                continue
            rest = solve([x for x in unpaired if x not in (a, b)])
            if rest is not None:
                return [(a, b)] + rest
        return None

    raw = solve(order)
    if raw is None:  # impossible only when everyone has met everyone; fall back to allowing rematches
        raw = [(order[i], order[i + 1]) for i in range(0, len(order) - 1, 2)]
    pairs = []
    for a, b in raw:
        ca, cb = colors.get(a, 0), colors.get(b, 0)  # +1 per white game, -1 per black
        pairs.append((a, b) if ca <= cb else (b, a))
    return pairs


def new_standings(ids: list[str]) -> dict:
    return {pid: {"seed": i + 1, "points": 0.0, "w": 0, "d": 0, "l": 0, "opponents": [], "buchholz": 0.0,
                  "sb": 0.0, "games": []} for i, pid in enumerate(ids)}


def apply_result(st: dict, white: str, black: str, result: str, game_id: str) -> None:
    sw = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}[result]
    for pid, s, opp in ((white, sw, black), (black, 1 - sw, white)):
        r = st[pid]
        r["points"] += s
        r["w" if s == 1 else "d" if s == 0.5 else "l"] += 1
        r["opponents"].append((opp, s))
        r["games"].append(game_id)


def tiebreaks(st: dict) -> None:
    for pid, r in st.items():
        r["buchholz"] = sum(st[o]["points"] for o, _ in r["opponents"])
        r["sb"] = sum(st[o]["points"] * s for o, s in r["opponents"])


def table(st: dict) -> list[dict]:
    tiebreaks(st)
    rows = sorted(st.items(), key=lambda kv: (-kv[1]["points"], -kv[1]["buchholz"], -kv[1]["sb"], kv[1]["seed"]))
    out = []
    for rank, (pid, r) in enumerate(rows, 1):
        p = P.get(pid)
        out.append({"rank": rank, "id": pid, "name": p["name"], "tier": p["tier"], "nodes": p["nodes"],
                    "points": r["points"], "w": r["w"], "d": r["d"], "l": r["l"],
                    "buchholz": r["buchholz"], "sb": round(r["sb"], 2)})
    return out


def _play(season: str, gid: str, w: str, b: str, rnd: int, event: str, mode: str) -> dict:
    wp, bp = P.get(w), P.get(b)
    op = choose_opening(wp, bp, rnd)
    rec = match.play_game(gid, wp, bp, mode_name=mode, book_uci=op["uci"], event=event, round_=str(rnd),
                          verbose=False)
    if "opening" not in rec:
        rec["opening"] = {"key": op["key"], "eco": op["eco"], "name": op["name"]}
        (match.RECORDS / f"{gid}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(f"[{season}] R{rnd} {gid}: {wp['name']} - {bp['name']} {rec['result']} ({rec['termination']}, "
          f"{rec['plies']} plies, {op['eco']})", flush=True)
    return rec


def run_swiss(season: str, ids: list[str], rounds: int, mode: str = "fast") -> dict:
    path = SEASONS / f"{season}.json"
    state = json.loads(path.read_text()) if path.exists() else {
        "season": season, "format": f"Swiss {rounds} rounds", "players": ids, "rounds": [], "mode": mode,
        "standings": new_standings(ids), "history": [], "colors": {}}
    st = state["standings"]
    history = {frozenset(h) for h in state["history"]}
    for rnd in range(len(state["rounds"]) + 1, rounds + 1):
        pairs = swiss_pairings(st, history, state["colors"])
        games = []
        for i, (w, b) in enumerate(pairs, 1):
            gid = f"{season}R{rnd:02d}G{i:02d}"
            rec = _play(season, gid, w, b, rnd, f"Chess Arena 3D {season} — Swiss", mode)
            apply_result(st, w, b, rec["result"], gid)
            history.add(frozenset((w, b)))
            state["colors"][w] = state["colors"].get(w, 0) + 1
            state["colors"][b] = state["colors"].get(b, 0) - 1
            games.append({"game_id": gid, "white": w, "black": b, "result": rec["result"],
                          "termination": rec["termination"], "plies": rec["plies"]})
        state["rounds"].append(games)
        state["history"] = [sorted(h) for h in history]
        state["table"] = table(st)
        SEASONS.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    return state


def run_round_robin(season: str, ids: list[str], mode: str = "fast", double: bool = False) -> dict:
    path = SEASONS / f"{season}.json"
    state = json.loads(path.read_text()) if path.exists() else {
        "season": season, "format": "Double round robin" if double else "Round robin", "players": ids,
        "rounds": [], "mode": mode, "standings": new_standings(ids)}
    st = state["standings"]
    for rnd, pairs in enumerate(round_robin_pairings(ids, double)[len(state["rounds"]):], len(state["rounds"]) + 1):
        games = []
        for i, (w, b) in enumerate(pairs, 1):
            gid = f"{season}R{rnd:02d}G{i:02d}"
            rec = _play(season, gid, w, b, rnd, f"Chess Arena 3D {season} — Round robin", mode)
            apply_result(st, w, b, rec["result"], gid)
            games.append({"game_id": gid, "white": w, "black": b, "result": rec["result"]})
        state["rounds"].append(games)
        state["table"] = table(st)
        SEASONS.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    return state


def knockout(season: str, seeds: list[str], mode: str = "fast", max_tiebreak_pairs: int = 2) -> dict:
    """Seeded bracket; each tie = 2 games with colours swapped; drawn ties replay up to
    `max_tiebreak_pairs` extra pairs, then the higher seed advances (rule stated up front).
    Includes final and third-place match."""
    path = SEASONS / f"{season}.json"
    state = json.loads(path.read_text()) if path.exists() else {
        "season": season, "format": "Knockout", "players": seeds, "mode": mode, "ties": []}
    done = {t["tie_id"]: t for t in state["ties"]}

    def play_tie(tie_id: str, a: str, b: str, rnd: int) -> str:
        if tie_id in done:
            return done[tie_id]["winner"]
        score = {a: 0.0, b: 0.0}
        games = []
        for k in range(1 + max_tiebreak_pairs):
            for j, (w, bl) in enumerate(((a, b), (b, a)), 1):
                gid = f"{season}{tie_id}G{k * 2 + j}"
                rec = _play(season, gid, w, bl, rnd, f"Chess Arena 3D {season} — Knockout", mode)
                s = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}[rec["result"]]
                score[w] += s
                score[bl] += 1 - s
                games.append({"game_id": gid, "white": w, "black": bl, "result": rec["result"]})
            if score[a] != score[b]:
                break
        winner = a if score[a] > score[b] else b if score[b] > score[a] else (a if seeds.index(a) < seeds.index(b) else b)
        tie = {"tie_id": tie_id, "round": rnd, "a": a, "b": b, "score": score, "winner": winner, "games": games,
               "decided_by": "games" if score[a] != score[b] else "higher seed rule"}
        state["ties"].append(tie)
        done[tie_id] = tie
        SEASONS.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state, ensure_ascii=False, indent=1))
        return winner

    n = len(seeds)
    order = [0, 1] if n == 2 else _bracket_order(n)
    current = [seeds[i] for i in order]
    rnd = 1
    losers_semis = []
    while len(current) > 1:
        nxt = []
        for i in range(0, len(current), 2):
            a, b = current[i], current[i + 1]
            w = play_tie(f"K{rnd}T{i // 2 + 1}", a, b, rnd)
            if len(current) == 4:
                losers_semis.append(b if w == a else a)
            nxt.append(w)
        if len(nxt) == 1:
            break
        if len(current) == 4:
            state["third_place"] = play_tie("THIRD", losers_semis[0], losers_semis[1], rnd + 1)
        current = nxt
        rnd += 1
    state["champion"] = current[0] if len(current) == 1 else done[f"K{rnd}T1"]["winner"]
    path.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    return state


def _bracket_order(n: int) -> list[int]:
    order = [0, 1]
    while len(order) < n:
        m = len(order) * 2
        order = list(itertools.chain.from_iterable((x, m - 1 - x) for x in order))
    return order


def career_table() -> list[dict]:
    """Aggregate W/D/L and head-to-head over all seasons."""
    agg: dict = {}
    h2h: dict = {}
    for p in sorted(SEASONS.glob("*.json")):
        s = json.loads(p.read_text())
        games = [g for rnd in s.get("rounds", []) for g in rnd] + [g for t in s.get("ties", []) for g in t["games"]]
        for g in games:
            sw = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}[g["result"]]
            for pid, sc, opp in ((g["white"], sw, g["black"]), (g["black"], 1 - sw, g["white"])):
                a = agg.setdefault(pid, {"games": 0, "points": 0.0, "w": 0, "d": 0, "l": 0, "seasons": set()})
                a["games"] += 1
                a["points"] += sc
                a["w" if sc == 1 else "d" if sc == 0.5 else "l"] += 1
                a["seasons"].add(s["season"])
                hh = h2h.setdefault(pid, {}).setdefault(opp, [0, 0, 0])
                hh[0 if sc == 1 else 1 if sc == 0.5 else 2] += 1
    rows = []
    for pid, a in sorted(agg.items(), key=lambda kv: -kv[1]["points"] / max(kv[1]["games"], 1)):
        rows.append({"id": pid, "name": P.get(pid)["name"], **{k: v for k, v in a.items() if k != "seasons"},
                     "seasons": sorted(a["seasons"]), "score_pct": round(100 * a["points"] / a["games"], 1),
                     "head_to_head": h2h.get(pid, {})})
    return rows
