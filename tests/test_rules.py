"""Rules regression + perft. Run: python -m pytest -q tests/test_rules.py"""
import subprocess
from pathlib import Path

import chess
import pytest

from chess_engine import match

ROOT = Path(__file__).resolve().parents[1]
SF = ROOT / ".cache" / "bin" / "stockfish"

# Reference perft numbers (chessprogramming.org "Perft Results").
PERFT = [
    ("startpos", chess.STARTING_FEN, [20, 400, 8902, 197281, 4865609]),
    ("kiwipete", "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", [48, 2039, 97862, 4085603]),
    ("pos3", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", [14, 191, 2812, 43238, 674624]),
    ("pos4", "r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", [6, 264, 9467, 422333]),
    ("pos5", "rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", [44, 1486, 62379, 2103487]),
    ("pos6", "r4rk1/1pp1qppp/p1np1n2/2b1p1B1/2B1P1b1/P1NP1N2/1PP1QPPP/R4RK1 w - - 0 10", [46, 2079, 89890, 3894594]),
]


def perft(board: chess.Board, depth: int) -> int:
    if depth == 1:
        return board.legal_moves.count()
    n = 0
    for mv in board.legal_moves:
        board.push(mv)
        n += perft(board, depth - 1)
        board.pop()
    return n


@pytest.mark.parametrize("name,fen,expected", PERFT)
def test_perft_python_chess(name, fen, expected):
    b = chess.Board(fen)
    for d, exp in enumerate(expected[:3], 1):  # python is slow; depth<=3 here
        assert perft(b, d) == exp, f"{name} depth {d}"


@pytest.mark.skipif(not SF.exists(), reason="stockfish not built")
@pytest.mark.parametrize("name,fen,expected", PERFT)
def test_perft_stockfish_deep(name, fen, expected):
    d = len(expected)
    out = subprocess.run([str(SF)], input=f"position fen {fen}\ngo perft {d}\nquit\n",
                         capture_output=True, text=True, timeout=300).stdout
    total = int([l for l in out.splitlines() if l.startswith("Nodes searched")][0].split(":")[1])
    assert total == expected[-1], f"{name} perft({d})"


def test_castling_rules():
    b = chess.Board("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    assert chess.Move.from_uci("e1g1") in b.legal_moves and chess.Move.from_uci("e1c1") in b.legal_moves
    # cannot castle through an attacked square (f1 attacked by rook on f8)
    b2 = chess.Board("r3kr2/8/8/8/8/8/8/R3K2R w KQq - 0 1")
    assert chess.Move.from_uci("e1g1") not in b2.legal_moves
    # cannot castle out of check
    b3 = chess.Board("r3k2r/8/8/8/4r3/8/8/R3K2R w KQkq - 0 1")
    assert not any(b3.is_castling(m) for m in b3.legal_moves)
    # moving the h1 rook loses kingside right permanently
    b.push_uci("h1h2"); b.push_uci("a8a7"); b.push_uci("h2h1"); b.push_uci("a7a8")
    assert not b.has_kingside_castling_rights(chess.WHITE)
    # rook moves correctly when castling
    b4 = chess.Board("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    b4.push_uci("e1g1")
    assert b4.piece_at(chess.F1) == chess.Piece(chess.ROOK, chess.WHITE) and b4.piece_at(chess.H1) is None


def test_en_passant():
    b = chess.Board("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
    ep = chess.Move.from_uci("e5d6")
    assert b.is_en_passant(ep) and ep in b.legal_moves
    b.push(ep)
    assert b.piece_at(chess.D5) is None  # captured pawn removed from d5, not d6
    # right expires after one move
    b2 = chess.Board("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
    b2.push_uci("e1e2"); b2.push_uci("e8e7")
    assert chess.Move.from_uci("e5d6") not in b2.legal_moves
    # en passant illegal when it exposes the king on the rank (horizontal pin)
    b3 = chess.Board("8/8/8/K2pP2r/8/8/8/7k w - d6 0 1")
    assert chess.Move.from_uci("e5d6") not in b3.legal_moves


def test_promotion_and_underpromotion():
    b = chess.Board("8/P6k/8/8/8/8/8/K7 w - - 0 1")
    promos = {m.promotion for m in b.legal_moves if m.from_square == chess.A7}
    assert promos == {chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT}
    b.push_uci("a7a8n")
    assert b.piece_at(chess.A8) == chess.Piece(chess.KNIGHT, chess.WHITE)


def test_check_mate_stalemate():
    fools = chess.Board()
    for u in ["f2f3", "e7e5", "g2g4", "d8h4"]:
        fools.push_uci(u)
    assert fools.is_checkmate() and match.termination(fools) == ("0-1", "checkmate")
    stale = chess.Board("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
    assert stale.is_stalemate() and match.termination(stale)[0] == "1/2-1/2"


def test_king_never_capturable():
    # a position where black king is "attacked" can never arise with white to move in legal play:
    for fen in [p[1] for p in PERFT]:
        b = chess.Board(fen)
        for mv in b.legal_moves:
            assert b.piece_type_at(mv.to_square) != chess.KING


def test_repetition_rules():
    b = chess.Board()
    cycle = ["g1f3", "g8f6", "f3g1", "f6g8"]
    for u in cycle * 2:
        b.push_uci(u)
    assert b.can_claim_threefold_repetition() and not b.is_fivefold_repetition()
    assert match.termination(b) == ("1/2-1/2", "threefold repetition (claimed by arbiter)")
    for u in cycle * 2:
        b.push_uci(u)
    assert b.is_fivefold_repetition() and "fivefold" in match.termination(b)[1]


def test_fifty_and_seventyfive_move_rule():
    b = chess.Board("4k3/8/8/8/8/8/4R3/4K3 w - - 99 80")
    b.push_uci("e2d2")
    assert b.can_claim_fifty_moves() and not b.is_seventyfive_moves()
    b2 = chess.Board("4k3/8/8/8/8/8/4R3/4K3 w - - 149 120")
    b2.push_uci("e2d2")
    assert b2.is_seventyfive_moves() and "75-move" in match.termination(b2)[1]


def test_dead_position():
    for fen in ["8/8/4k3/8/8/4K3/8/8 w - - 0 1", "8/8/4k3/8/8/4KB2/8/8 w - - 0 1", "8/8/4kn2/8/8/4K3/8/8 w - - 0 1"]:
        b = chess.Board(fen)
        assert b.is_insufficient_material() and match.termination(b)[1].startswith("dead position")


def test_time_forfeit_vs_insufficient_material():
    # flag fall against a lone king cannot be a loss: opponent has no mating material
    b = chess.Board("8/8/4k3/8/8/4K3/4Q3/8 b - - 0 1")
    assert b.has_insufficient_material(chess.BLACK) and not b.has_insufficient_material(chess.WHITE)
