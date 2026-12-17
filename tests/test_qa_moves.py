"""QA move check: the rendered plan must replay the source record exactly."""
from pathlib import Path

from quality_control.qa import check_moves, pgn_record

PGN = Path(__file__).parent.parent / "chess_database/data/historical_games.pgn"


def _episode(rec):
    return {"start_fen": rec["start_fen"], "plies": [{"uci": m["uci"]} for m in rec["moves"]]}


def test_plan_matching_the_pgn_passes():
    rec = pgn_record(PGN, 6)   # Légal trap
    assert len(rec["moves"]) == 13
    r = check_moves(_episode(rec), rec)
    assert r["matches_record"] is True and r["pass"] is True


def test_a_changed_move_fails():
    rec = pgn_record(PGN, 6)
    ep = _episode(rec)
    assert ep["plies"][-1]["uci"] == "c3d5"
    ep["plies"][-1] = {"uci": "c3b5"}          # Nd5# replaced by another legal knight move
    r = check_moves(ep, rec)
    assert r["matches_record"] is False and r["pass"] is False
