"""Mùa Lê Quang Liêm – Carlsen: hồ sơ dữ kiện và cấu hình."""
import json
from pathlib import Path

from hub_quang_liem import dossier

ROOT = Path(__file__).resolve().parents[1]


def test_every_game_has_verified_facts_and_a_valid_title():
    games = {g["id"]: g for g in json.loads((ROOT / "chess_database/hub_quang_liem/legends.json").read_text())["games"]}
    sel = json.loads((ROOT / "hub_quang_liem/selection.json").read_text())["episodes"]
    rows = {e["code"]: e for e in json.loads((ROOT / "hub_quang_liem/games.json").read_text())["episodes"]}
    assert len(sel) == len(games) == len(rows) == 30
    for e in sel:
        g = games[e["game"]]
        assert len(g["facts"]) >= 5 and all(f["verified"] for f in g["facts"]), e["ep"]
        assert g["moves_sha256"] == rows[e["ep"]]["moves_sha256"] and g["result"] == rows[e["ep"]]["result"]
        assert len(rows[e["ep"]]["title_vi"]) <= 70


def test_a_quote_that_is_not_in_the_source_is_not_verified():
    pages = {"W:X": dossier.norm("He was born  in 1991 – in a city")}
    assert dossier.check("W:X", "born in 1991 - in", {}, pages)
    assert not dossier.check("W:X", "born in 1992", {}, pages)
    assert dossier.check("G", "QL22 1-0; QL14 1/2-1/2", {"QL22": "1-0", "QL14": "1/2-1/2"}, {})
    assert not dossier.check("G", "QL22 0-1", {"QL22": "1-0"}, {})


def test_level_needs_two_records_with_the_same_moves():
    from hub_quang_liem.dossier import level
    orig, same, diff, gone = ({"status": k} for k in ("original_record", "identical", "different", "not_found"))
    assert level([same, same]) == level([orig, same]) == "two_sources_identical"
    assert level([orig]) == level([same]) == level([same, gone]) == level([]) == "single_record"
    assert level([same, same, diff]) == "sources_differ"


def test_season_plan_switches_on_the_large_column_and_the_framed_close_up(tmp_path, monkeypatch):
    from season01 import run as R
    for n, d in (("ui.json", {"layout": {"names": True}}), ("battle.json", {"canCanh": {"w": 434}, "boardView": {"set": "steel"}})):
        (tmp_path / n).write_text(json.dumps(d))
    before = [(tmp_path / n).read_bytes() for n in ("ui.json", "battle.json")]
    monkeypatch.setattr(R, "_S", {})
    sig = R.plan_sig("QL04"); R.season_plan(tmp_path, "QL04")
    assert [(tmp_path / n).read_bytes() for n in ("ui.json", "battle.json")] == before      # other seasons stay as they were
    assert R.short_site("Trực tuyến (chess24)") == "Trực tuyến (chess24)"
    monkeypatch.setattr(R, "_S", {"plan": {"phone": 2, "vua": True, "chien": 2, "elev": 71}, "plan_ep": {"QL02": {"elev": 66}}})
    R.season_plan(tmp_path, "QL04")
    assert json.loads((tmp_path / "ui.json").read_text())["layout"] == {"names": True, "phone": 2}
    assert json.loads((tmp_path / "battle.json").read_text())["canCanh"] == {"w": 434, "vua": True}
    assert json.loads((tmp_path / "battle.json").read_text())["boardView"] == {"set": "steel", "chien": 2, "elev": 71}
    assert R.plan_for("QL02")["elev"] == 66 and R.plan_for("QL02")["phone"] == 2
    assert R.plan_sig("QL04") != sig and R.short_site("Trực tuyến (chess24)") == "chess24" and R.short_site("Oslo, Na Uy") == "Oslo, Na Uy"
