"""Episode planner invariants that do not need a browser or TTS."""
import re
from pathlib import Path

import pytest

from cinematic_engine import episode as E
from commentary import writer

ENV_JS = Path(__file__).resolve().parents[1] / "web" / "arena" / "js" / "environment.js"


def test_every_environment_has_writer_setting():
    assert set(E.ENV_SETTING_VI) == set(E.ENV_KEYS)
    assert all(E.ENV_SETTING_VI.values())


def test_environment_keys_match_renderer():
    js_keys = set(re.findall(r"^\s{2}(\w+): \{ vi:", ENV_JS.read_text(), re.M))
    assert js_keys == set(E.ENV_KEYS)


def test_unknown_environment_rejected():
    with pytest.raises(ValueError):
        E.build({"start_fen": None, "moves": [], "result": "*"}, {"env": "temple_of_doom"})


def test_fact_sheet_carries_setting():
    an = {"plies": [], "engine": "sf", "settings": {}}
    sheet = writer.fact_sheet(an, {"setting": E.ENV_SETTING_VI["night_hall"]}, set())
    assert "Đại Sảnh Đêm Đuốc" in sheet and "bối cảnh" in sheet


def test_no_flash_cuts_in_shot_list():
    import chess
    b = chess.Board()
    moves = []
    for san in ["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "b4", "Bxb4", "c3", "Ba5", "d4", "exd4", "O-O"]:
        moves.append(b.push_san(san).uci())
    rec = {"start_fen": chess.STARTING_FEN, "moves": moves, "result": "*",
           "white": {"name": "W", "sub": ""}, "black": {"name": "B", "sub": ""}}
    for aspect in ("16:9", "9:16"):
        ep = E.build(rec, {"aspect": aspect, "env": "colosseum", "decisive": [8, 12]})
        durs = [s["t1"] - s["t0"] for s in ep["shots"]]
        assert min(durs) >= E.MIN_SHOT_S - 1e-6, (aspect, min(durs))
        assert all(abs(a["t1"] - b["t0"]) < 1e-6 for a, b in zip(ep["shots"], ep["shots"][1:]))


def test_no_back_to_back_identical_static_shots():
    import chess
    b = chess.Board()
    moves = [b.push_san(x).uci() for x in ["e4", "e5", "Nf3", "Nc6", "Bb5", "a6", "Ba4", "Nf6"]]
    rec = {"start_fen": chess.STARTING_FEN, "moves": moves, "result": "*",
           "white": {"name": "W", "sub": ""}, "black": {"name": "B", "sub": ""}}
    ep = E.build(rec, {"aspect": "9:16", "env": "colosseum"})
    names = [s["shot"] for s in ep["shots"]]
    assert all(not (a == b and a in E.STATIC_SHOTS) for a, b in zip(names, names[1:])), names


def _short_game():
    import chess
    b = chess.Board()
    moves = [b.push_san(x).uci() for x in ["e4", "e5", "Nf3", "d6", "Bc4", "Bg4", "Nc3", "g6", "Nxe5", "Bxd1",
                                           "Bxf7+", "Ke7", "Nd5#"]]
    return {"start_fen": chess.STARTING_FEN, "moves": moves, "result": "1-0",
            "white": {"name": "W", "sub": ""}, "black": {"name": "B", "sub": ""}}


@pytest.mark.parametrize("aspect", ["16:9", "9:16"])
def test_hook_shows_before_title_and_cards_never_overlap(aspect):
    from cinematic_engine.produce import plan_episode
    rec = _short_game()
    lines = [{"id": "L001", "anchor": "intro", "text": "Mở đầu ván cờ.", "wav": "a.wav"},
             {"id": "L002", "anchor": "outro", "text": "Hẹn gặp lại.", "wav": "b.wav"}]
    an = {"plies": []}
    ep, _ = plan_episode(rec, an, lines, {"L001": 6.0, "L002": 3.0}, aspect=aspect, title="Bẫy Légal",
                         subtitle="Paris", hook="Bỏ Hậu, chiếu hết", tight=True)
    titles = ep["hud"]["titles"]
    assert [x["title"] for x in titles][:2] == ["Bỏ Hậu, chiếu hết", "Bẫy Légal"]
    spans = sorted((x["t0"], x["t1"]) for x in titles)
    assert all(a[1] < b[0] for a, b in zip(spans, spans[1:])), spans   # the HUD draws only one card at a time
    for x in titles:   # 16:9 cards stay off the board (top box), 9:16 cards sit in the lower third
        assert (x.get("pill") and x["y"] < 0.05) if aspect == "16:9" else x["y"] > 0.8


def test_short_form_landscape_push_keeps_board():
    rec = _short_game()
    ep = E.build(rec, {"aspect": "16:9", "env": "colosseum", "decisive": [9, 13], "intro_s": 3.0, "outro_s": 3.0,
                       "holds": {n: 0.5 for n in range(1, 14)}})
    assert ep["duration"] < 75   # short-form rules apply
    pushes = [s for s in ep["shots"] if s["shot"] == "dolly_in"]
    assert pushes and all(s["params"].get("depth") == E.SHORT_PUSH for s in pushes)


def test_plans_ask_for_near_edge_coordinates():
    ep = E.build(_short_game(), {"aspect": "16:9", "env": "colosseum"})
    assert ep["coords"] == "near"
    js = (Path(__file__).parent.parent / "web/arena/js/main.js").read_text()
    assert "ep.coords === 'near'" in js and "nearCoords" in (Path(__file__).parent.parent / "web/arena/js/board.js").read_text()
