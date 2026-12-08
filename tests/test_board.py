"""Board, FEN and Zobrist-hash tests."""
import pytest

from chessengine.board import Board, START_FEN, parse_square, square_name
from chessengine.movegen import find_move


def test_fen_roundtrip_start():
    assert Board().fen() == START_FEN


@pytest.mark.parametrize("fen", [
    "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
    "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",
    "rnbqkbnr/pppp1ppp/8/4p3/4P3/8/PPPP1PPP/RNBQKBNR w KQkq e6 0 2",
])
def test_fen_roundtrip_positions(fen):
    assert Board(fen).fen() == fen


def test_square_name_roundtrip():
    for sq in range(64):
        assert parse_square(square_name(sq)) == sq


def test_make_unmake_restores_fen_and_hash():
    board = Board()
    fen0, hash0 = board.fen(), board.zobrist
    for uci in ("e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6"):
        board.make_move(find_move(board, uci))
        assert board.zobrist == board.compute_hash()
    for _ in range(6):
        board.unmake_move()
    assert board.fen() == fen0
    assert board.zobrist == hash0


def test_hash_changes_with_side_to_move():
    a = Board("4k3/8/8/8/8/8/8/4K3 w - - 0 1")
    b = Board("4k3/8/8/8/8/8/8/4K3 b - - 0 1")
    assert a.zobrist != b.zobrist


def test_castling_rights_lost_when_rook_moves():
    board = Board("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    board.make_move(find_move(board, "h1h2"))
    assert "K" not in board.castling
    assert "Q" in board.castling


def test_castling_rights_lost_when_rook_captured():
    board = Board("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1")
    board.make_move(find_move(board, "a1a8"))  # Rxa8 removes black's q right
    assert "q" not in board.castling


def test_en_passant_square_set_and_cleared():
    board = Board()
    board.make_move(find_move(board, "e2e4"))
    assert board.en_passant == parse_square("e3")
    board.make_move(find_move(board, "a7a6"))
    assert board.en_passant is None


def test_halfmove_clock_resets_on_pawn_move():
    board = Board()
    board.make_move(find_move(board, "g1f3"))
    assert board.halfmove == 1
    board.make_move(find_move(board, "e7e5"))
    assert board.halfmove == 0
