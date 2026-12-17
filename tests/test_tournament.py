import itertools

from tournament import manager, players


def test_sixteen_players_unique():
    ps = players.all_players()
    assert len(ps) == 16 and len({p["id"] for p in ps}) == 16 and len({p["name"] for p in ps}) == 16
    from chess_database import openings
    keys = {e["key"] for e in openings.active()["entries"]}
    for p in ps:
        assert set(p["white_repertoire"]) <= keys and set(p["black_repertoire"]) <= keys


def test_round_robin_complete():
    ids = [p["id"] for p in players.all_players()]
    rounds = manager.round_robin_pairings(ids)
    assert len(rounds) == 15
    seen = set()
    for rnd in rounds:
        in_round = [x for pair in rnd for x in pair]
        assert len(in_round) == len(set(in_round)) == 16
        seen |= {frozenset(p) for p in rnd}
    assert seen == {frozenset(c) for c in itertools.combinations(ids, 2)}


def test_round_robin_odd_has_bye():
    rounds = manager.round_robin_pairings(["A", "B", "C"])
    assert len(rounds) == 3 and all(len(r) == 1 for r in rounds)


def test_swiss_avoids_rematch():
    ids = [p["id"] for p in players.all_players()]
    st = manager.new_standings(ids)
    hist, colors = set(), {}
    for rnd in range(4):
        pairs = manager.swiss_pairings(st, hist, colors)
        assert len(pairs) == 8
        for w, b in pairs:
            assert frozenset((w, b)) not in hist
            manager.apply_result(st, w, b, "1-0" if rnd % 2 else "1/2-1/2", f"g{rnd}{w}")
            hist.add(frozenset((w, b)))
            colors[w] = colors.get(w, 0) + 1
            colors[b] = colors.get(b, 0) - 1
    t = manager.table(st)
    assert t[0]["rank"] == 1 and sum(r["points"] for r in t) == 4 * 8 * 1.0 - 0  # 1 point per game


def test_bracket_order():
    assert manager._bracket_order(8) == [0, 7, 3, 4, 1, 6, 2, 5]


def test_swiss_no_rematch_seven_rounds():
    import random
    from tournament import manager as M, players as P
    for seed in range(30):
        random.seed(seed)
        ids = [p["id"] for p in P.all_players()]
        st, hist, col = M.new_standings(ids), set(), {}
        for _ in range(7):
            pr = M.swiss_pairings(st, hist, col)
            assert len({x for p in pr for x in p}) == 16
            for w, b in pr:
                assert frozenset((w, b)) not in hist
                M.apply_result(st, w, b, random.choice(["1-0", "0-1", "1/2-1/2"]), "g")
                hist.add(frozenset((w, b)))
                col[w] = col.get(w, 0) + 1
                col[b] = col.get(b, 0) - 1


def test_swiss_round1_top_half_vs_bottom_half():
    from tournament import manager as M, players as P
    ids = [p["id"] for p in P.all_players()]
    pr = M.swiss_pairings(M.new_standings(ids), set(), {})
    assert {frozenset(p) for p in pr} == {frozenset((ids[i], ids[i + 8])) for i in range(8)}


def test_pgn_time_control_shows_each_sides_real_budget():
    from chess_engine import match
    mode = {"base_s": None, "nodes": 100000, "time_control": "100,000 nodes/move"}
    uneven = {"mode": mode, "white": {"nodes": 800000}, "black": {"nodes": 100000}}
    even = {"mode": mode, "white": {"nodes": None}, "black": {}}
    assert match.time_control(uneven) == "White 800,000 / Black 100,000 nodes/move"
    assert match.time_control(even) == "100,000 nodes/move"
