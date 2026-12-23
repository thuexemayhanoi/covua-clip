from season03 import check


def test_season03_plan_is_legal_unique_and_in_length():
    assert check.check() == []


def test_duplicate_of_an_old_episode_is_caught(monkeypatch):
    real = check.old_episodes()
    g = check._j(check.GAMES)["games"][0]
    uci, _ = check._uci(check.ROOT / g["pgn_path"])
    monkeypatch.setattr(check, "old_episodes", lambda: real + [dict(real[0], ep="X", game="OTHER", uci=uci)])
    assert any("trùng nước đi" in e for e in check.check())


def test_game_from_an_old_match_is_caught(monkeypatch):
    real = check._j

    def fake(p):
        d = real(p)
        if p == check.SELECTION:
            r = d["replaced"][0]
            next(e for e in d["episodes"] if e["ep"] == r["ep"])["game"] = r["old_game"]
        return d
    monkeypatch.setattr(check, "_j", fake)
    assert any("cùng trận tranh ngôi" in e for e in check.check())
