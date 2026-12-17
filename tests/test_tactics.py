import chess
from chess_analysis import tactics


def motifs(fen, san):
    b = chess.Board(fen)
    return {m["type"]: m["evidence"] for m in tactics.detect(b, b.parse_san(san))}


def test_fork_knight_king_rook():
    m = motifs("r3k3/8/8/1N6/8/8/8/4K3 w - - 0 1", "Nc7+")
    assert "fork" in m and {t["square"] for t in m["fork"]["targets"]} >= {"e8", "a8"}


def test_absolute_pin():
    m = motifs("4k3/8/2n5/8/8/8/8/4KB2 w - - 0 1", "Bb5")
    assert m["pin"]["pinned"] == "c6" and m["pin"]["by"] == "b5"


def test_back_rank_mate():
    m = motifs("6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1", "Ra8#")
    assert "checkmate" in m and "back_rank_mate" in m


def test_smothered_mate():
    m = motifs("6rk/6pp/7N/8/8/8/8/6K1 w - - 0 1", "Nf7#")
    assert "smothered_mate" in m


def test_sacrifice_greek_gift():
    # Bxh7+ gives the bishop for a pawn (SEE says the bishop can be taken)
    m = motifs("rnbq1rk1/pppn1ppp/4p3/3pP3/1b1P4/2NB1N2/PPP2PPP/R1BQK2R w KQ - 0 7", "Bxh7+")
    assert "sacrifice" in m and m["sacrifice"]["material_offered"] >= 2


def test_skewer():
    m = motifs("8/8/8/3k4/8/8/6r1/1B2K3 w - - 0 1", "Be4+")
    assert "skewer" not in m  # bishop e4 is attacked by king: not a clean skewer test
    m = motifs("8/1q6/8/3k4/8/8/8/4K2B w - - 0 1", "Be4+")
    assert "skewer" in m and m["skewer"]["behind"] == "b7"


def test_no_false_fork_when_piece_hangs():
    # Nc7+ "forks" king and rook, but the queen simply takes the knight -> no fork claimed
    m = motifs("r2qk3/8/8/1N6/8/8/8/4K3 w - - 0 1", "Nc7+")
    assert "fork" not in m


def test_see_basic():
    b = chess.Board("4k3/8/8/3p4/4P3/8/8/4K3 w - - 0 1")
    assert tactics.see(b, chess.D5, chess.WHITE) == 1


def test_relative_pin_bishop_g4():
    # Opera game 3...Bg4: knight f3 pinned against queen d1 (relative pin)
    b = chess.Board("rnbqkbnr/ppp2ppp/3p4/4p3/3PP3/5N2/PPP2PPP/RNBQKB1R b KQkq - 0 3")
    m = tactics.detect(b, chess.Move.from_uci("c8g4"))
    assert any(x["type"] == "pin" and x["evidence"]["pinned"] == "f3" and x["evidence"].get("relative") for x in m)


def test_self_pin_interposition():
    # Opera game 12...Nbd7: the interposing knight is pinned to its own king by Bb5
    b = chess.Board("rn2kb1r/p3qppp/5n2/1B2p1B1/4P3/1Q6/PPP2PPP/R3K2R b KQkq - 0 12")
    m = tactics.detect(b, chess.Move.from_uci("b8d7"))
    assert any(x["type"] == "pin" and x["evidence"]["pinned"] == "d7" and x["evidence"].get("self") for x in m)


def test_mate_after_counts_moves_left():
    from chess_analysis.analyze import mate_after
    # scores are searched before the move: the mover's "mate N" still includes the move just played
    assert mate_after(2, True) == (1, None)        # 22.Qf6+ (mate in 2 incl. this move) -> White mates in 1 more
    assert mate_after(1, True) == (None, "w")      # 23.Be7# delivers mate
    assert mate_after(1, False) == (1, None)       # Black moved into a mate-in-1 for White
    assert mate_after(-1, False) == (None, "b")    # Black's mating move
    assert mate_after(-3, True) == (-3, None)      # White moved, Black mates in 3
    assert mate_after(None, True) == (None, None)


def test_hud_eval_after_mate_is_hash():
    from cinematic_engine.episode import eval_after
    assert eval_after(99999, 1, True) == {"cp": 100000, "mate": None, "mated": "w"}
    assert eval_after(99998, 2, True) == {"cp": 99998, "mate": 1}
