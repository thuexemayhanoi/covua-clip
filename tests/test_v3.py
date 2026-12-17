"""V3 broadcast invariants that need no browser: master timeline sync rules, camera angle choice, QA gates."""
import chess

from cinematic_engine import broadcast as B
from cinematic_engine import episode as E
from quality_control import qa_v3 as Q3

START = chess.STARTING_FEN
# 1.e4 e5 2.Bc4 Nc6 3.Qh5 Nf6 4.Qxf7# : quiet moves, a queen capture with mate
UCIS = ["e2e4", "e7e5", "f1c4", "b8c6", "d1h5", "g8f6", "h5f7"]


def _setup():
    rec = {"start_fen": START, "moves": UCIS, "result": "1-0", "white": {"name": "A", "sub": ""}, "black": {"name": "B", "sub": ""}}
    ep = E.build(rec, {"aspect": "16:9", "env": "colosseum", "intro_s": 3.0, "outro_s": 3.0, "id": "T", "default_hold": 0.5})
    b = chess.Board()
    plies = []
    for i, u in enumerate(UCIS):
        mv = chess.Move.from_uci(u)
        san = b.san(mv)
        b.push(mv)
        plies.append({"ply": i + 1, "san": san, "side": "white" if i % 2 == 0 else "black", "white_cp_after": 30,
                      "white_mate_after": None, "depth": 20, "label": "best", "best_san": san, "motifs": [], "nodes": 1000})
    an = {"plies": plies, "engine": "sf", "settings": {}}
    return ep, an, B.move_events(ep, an, "T")


def test_timeline_has_every_move_and_required_fields():
    ep, an, ev = _setup()
    assert [e["ply"] for e in ev] == list(range(1, len(UCIS) + 1))
    need = {"game_id", "move_id", "ply", "san", "uci", "fen_before", "fen_after", "from_square", "to_square",
            "piece_id", "captured_piece_id", "move_type", "evaluation_before", "evaluation_after", "commentary",
            "animation_id", "start_time", "impact_time", "end_time"}
    assert need <= set(ev[0])
    assert ev[-1]["mate"] and ev[-1]["captured_piece_id"] and ev[-1]["move_type"] == "capture"


def test_2d_sync_rules():
    ep, an, ev = _setup()
    for e in ev:
        assert 0.3 - 1e-9 <= e["anim_t1"] - e["anim_t0"] <= 0.7 + 1e-9 or e["captured_piece_id"] is None
        if e["captured_piece_id"] or e["mate"]:
            assert e["anim_t1"] == e["impact_time"]           # victim leaves / mate shows on both boards on one frame
            assert e["highlight_t0"] == e["start_time"]       # 2D reacts as soon as the 3D attacker sets off
        else:
            assert e["anim_t0"] == round(e["start_time"], 3)  # 2D starts with the 3D walk
            assert e["anim_t1"] <= e["impact_time"] + 1e-9


def test_qa_gate_moves_catches_tampering():
    ep, an, ev = _setup()
    tl = {"events": ev}
    assert Q3.gate_moves(tl)["pass"]
    bad = [dict(e) for e in ev]
    bad[2]["san"] = "Bb5"
    assert not Q3.gate_moves({"events": bad})["pass"]


def test_occlusion_choice_avoids_blocker():
    # subject at the origin, a blocker straight in front of the default angle: the picker must turn away
    fw = (0.0, -1.0)
    cam0 = B._around((0.0, 0.0), fw, 0.0, 2.5)
    blocker = ((cam0[0] + 0.0) / 2, (cam0[1] + 0.0) / 2)
    a = B._pick_angle([(0.0, 0.0)], fw, 2.5, [0.0, 0.6, -0.6], [blocker], 0.0)
    assert a != 0.0


def test_layout_matches_v3_spec():
    g = Q3.gate_layout({"layout": B.LAYOUT})
    assert g["pass"], g
    assert g["columns_pct"] == [30.0, 45.0, 25.0]


def test_contrast_of_selected_theme():
    assert Q3.gate_contrast("emerald")["pass"]


def test_hold_captions_joins_sentence_pairs_and_bridges_pauses():
    from cinematic_engine.broadcast import hold_captions
    caps = [{"t0": 1.0, "t1": 2.0, "text": "Tượng ăn Tốt, chiếu."}, {"t0": 2.04, "t1": 3.0, "text": "Nước duy nhất giữ thế!"},
            {"t0": 3.8, "t1": 5.0, "text": "Mã về d7."}, {"t0": 9.0, "t1": 10.0, "text": "Xe d8 chiếu hết!"}]
    out = hold_captions(caps, 14.0)
    assert out[0]["text"] == "Tượng ăn Tốt, chiếu. Nước duy nhất giữ thế!" and out[0]["t0"] == 1.0
    assert abs(out[0]["t1"] - 3.76) < 1e-6           # held through the 0.8 s pause up to the next cue
    assert out[1]["t1"] == 5.0                        # a 4 s pause is not bridged
    assert out[-1]["t1"] == 13.8                      # the last cue stays to the end
    assert hold_captions([], 5.0) == []
