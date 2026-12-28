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


def test_portraits_fill_only_free_moments_and_repeat_safely():
    from cinematic_engine.broadcast import add_portraits
    ply = lambda n, t, **k: {"ply": n, "t0": t, "t1": t + 1, "moves": [{"id": f"p{n}"}], "capture": None, "promotion": None, **k}
    battle = {"fps": 30, "plies": [ply(1, 10), ply(2, 20, capture={"id": "x"}), ply(3, 30), ply(4, 40), ply(5, 50), ply(6, 53)],
              "canCanh": {"cua": [[20, 21.25, 20]]}}
    ui = {"can_canh": {"cua": [[20, 21.25]]}, "pv_blocks": [{"t0": 33, "t1": 36}], "think": [{"t0": 39, "t1": 45}], "cards": [{"t0": 60, "t1": 70}]}
    add_portraits(ui, battle)
    first = json.dumps([ui, battle]); add_portraits(ui, battle)
    assert json.dumps([ui, battle]) == first
    cua = battle["canCanh"]["cua"]
    assert [c[2] for c in cua] == [10, 20, 30, 50, 53] and [len(c) for c in cua] == [4, 3, 4, 4, 4]     # ply 4 is in a "your move" panel
    assert cua[2][1] <= 32.8 and cua[3][1] <= 52.7 and [len(c) for c in ui["can_canh"]["cua"]] == [3, 2, 3, 3, 3]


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


def test_composite_accepts_portrait_windows(tmp_path):
    """The final overlay step reads windows with and without the portrait mark (a real, tiny ffmpeg run)."""
    import subprocess
    from cinematic_engine import v3_render as R
    ui, battle, out = tmp_path / "ui.mp4", tmp_path / "battle.mp4", tmp_path / "out.mp4"
    for f, colour, size in ((ui, "black", "320x180"), (battle, "white", "160x140")):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", f"color={colour}:s={size}:r=30:d=3", str(f)], check=True)
    can = {"rect": [240, 100, 60, 40], "cua": [[0.2, 0.8], [1.5, 2.5, 1]]}
    R.composite(ui, battle, [40, 0, 160, 100], None, None, out, 3.0, preset="ultrafast", draft=True, can=can)

    def luma(t):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", str(out), "-frames:v", "1", "-vf", "crop=20:20:260:110",
                              "-f", "rawvideo", "-pix_fmt", "gray", "-"], check=True, capture_output=True).stdout
        return sum(raw) / len(raw)
    assert luma(0.5) > 200 and luma(2.0) > 200 and luma(1.1) < 40
