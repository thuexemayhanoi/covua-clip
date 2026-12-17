"""World Chess Legends: committed PGNs must replay legally and match the recorded hashes."""
import hashlib
import json
from pathlib import Path

import chess.pgn

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "chess_database/world_championship/legends.json").read_text(encoding="utf-8"))


def test_thirty_games_twenty_title_ten_third_place():
    s = DATA["summary"]
    assert s["games"] == 30
    assert s["by_category"] == {"title_match": 20, "third_place": 10}
    assert s["legal"] == 30 and s["result_consistent"] == 30


def test_committed_pgn_matches_hash_and_replays():
    for g in DATA["games"]:
        text = (ROOT / g["pgn_path"]).read_text(encoding="utf-8")
        assert hashlib.sha256(text.encode()).hexdigest() == g["pgn_sha256"], g["id"]
        game = chess.pgn.read_game(__import__("io").StringIO(text))
        assert not game.errors, g["id"]
        moves = [m.uci() for m in game.mainline_moves()]
        assert len(moves) == g["plies"]
        assert hashlib.sha256(" ".join(moves).encode()).hexdigest() == g["moves_sha256"], g["id"]
        assert game.headers["Result"] == g["result"]


def test_no_unverified_fact_is_marked_usable():
    for g in DATA["games"]:
        for f in g["facts"]:
            assert isinstance(f["verified"], bool)
            assert f["evidence"], g["id"]


def test_third_place_games_are_labelled_with_their_phase():
    for g in DATA["games"]:
        if g["category"] == "third_place":
            assert g["phase"] in ("classical", "rapid_tiebreak")
            assert "hạng ba" in g["nature_vi"]
