"""Hybrid endgame oracle: exact sources are labelled exact, search never is."""
import chess
import pytest

from chess_analysis import endgame as E


def test_category_honours_fifty_move_rule():
    assert E._category(2, 10, 0) == ("win", True)
    assert E._category(2, 30, 80) == ("cursed_win", False)
    assert E._category(0, 0, 0)[0] == "draw"


@pytest.mark.skipif(E._local_tb() is None, reason="Syzygy 3-5 not installed")
def test_local_syzygy_kqk_is_exact_win():
    r = E.probe(chess.Board("8/8/8/8/4k3/8/3Q4/4K3 w - - 0 1"), online=False, search_nodes=None)
    assert r["source"] == "syzygy_local" and r["exact"] and r["category"] == "win"
    assert r["best_uci"]


def test_castling_rights_skip_tablebases():
    b = chess.Board("4k3/8/8/8/8/8/8/R3K3 w Q - 0 1")
    r = E.probe(b, online=False, search_nodes=None)
    assert r["source"] is None and not r["exact"] and "tablebase_skipped_castling_rights" in r["tried"]


def test_label_never_calls_search_exact():
    assert "không phải tablebase" in E.label_vi({"source": "stockfish_search", "exact": False})
    assert "chính xác" in E.label_vi({"source": "syzygy_local", "exact": True, "category": "win"})
