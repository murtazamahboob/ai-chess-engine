"""Move-generation tests. Perft node counts are the standard published
values (chess programming wiki) — a hard correctness gate."""
import pytest

from chessengine.board import Board
from chessengine.movegen import find_move, game_result, legal_moves, perft

KIWIPETE = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
POSITION3 = "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1"  # en-passant pins


@pytest.mark.parametrize("depth,expected", [(1, 20), (2, 400), (3, 8902)])
def test_perft_start_position(depth, expected):
    assert perft(Board(), depth) == expected


@pytest.mark.parametrize("depth,expected", [(1, 48), (2, 2039), (3, 97862)])
def test_perft_kiwipete(depth, expected):
    assert perft(Board(KIWIPETE), depth) == expected


@pytest.mark.parametrize("depth,expected", [(1, 14), (2, 191), (3, 2812)])
def test_perft_position3(depth, expected):
    assert perft(Board(POSITION3), depth) == expected


def test_perft_depth0_is_one():
    assert perft(Board(), 0) == 1


def test_perft_negative_depth_raises():
    with pytest.raises(ValueError):
        perft(Board(), -1)


def test_castling_through_check_is_illegal():
    # Black rook on f8 attacks f1, so O-O is illegal but O-O-O is fine.
    board = Board("5r1k/8/8/8/8/8/8/R3K2R w KQ - 0 1")
    ucis = [m.uci() for m in legal_moves(board)]
    assert "e1g1" not in ucis
    assert "e1c1" in ucis


def test_castling_out_of_check_is_illegal():
    board = Board("4r2k/8/8/8/8/8/8/R3K2R w KQ - 0 1")
    ucis = [m.uci() for m in legal_moves(board)]
    assert "e1g1" not in ucis and "e1c1" not in ucis


def test_en_passant_capture_is_generated():
    board = Board()
    for uci in ("e2e4", "a7a6", "e4e5", "d7d5"):
        board.make_move(find_move(board, uci))
    ucis = [m.uci() for m in legal_moves(board)]
    assert "e5d6" in ucis
    board.make_move(find_move(board, "e5d6"))
    assert board.piece_at(board.en_passant or 0) != "p"  # captured pawn gone
    assert "p" not in [board.squares[35]]  # d5 empty after e.p. capture


def test_promotion_generates_four_moves():
    board = Board("4k3/P7/8/8/8/8/8/4K3 w - - 0 1")
    promos = sorted(m.uci() for m in legal_moves(board) if m.promotion)
    assert promos == ["a7a8b", "a7a8n", "a7a8q", "a7a8r"]


def test_pinned_piece_cannot_expose_king():
    # Knight on e2 is pinned by the rook on e8 against the king on e1.
    board = Board("4r2k/8/8/8/8/8/4N3/4K3 w - - 0 1")
    ucis = [m.uci() for m in legal_moves(board)]
    assert not any(u.startswith("e2") for u in ucis)


def test_stalemate_is_a_draw():
    board = Board("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1")
    assert game_result(board) == "1/2-1/2"


def test_checkmate_result():
    board = Board("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3")
    assert game_result(board) == "0-1"  # fool's mate, White to move is mated


def test_fifty_move_rule_draw():
    board = Board("4k3/8/8/8/8/8/8/R3K3 w - - 100 60")
    assert game_result(board) == "1/2-1/2"


def test_insufficient_material_draw():
    board = Board("4k3/8/8/8/8/8/8/2B1K3 w - - 0 1")  # K+B vs K
    assert game_result(board) == "1/2-1/2"


def test_threefold_repetition_draw():
    board = Board()
    for _ in range(2):
        for uci in ("g1f3", "g8f6", "f3g1", "f6g8"):
            board.make_move(find_move(board, uci))
    assert game_result(board) == "1/2-1/2"


def test_live_position_has_no_result():
    assert game_result(Board()) is None


def test_find_move_rejects_illegal_uci():
    with pytest.raises(ValueError):
        find_move(Board(), "e2e5")
