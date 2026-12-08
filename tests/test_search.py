"""Search tests: forced mates, alpha-beta vs the minimax oracle, and
the mate-aware quiescence fix (a mated side must score as mate, not
as a quiet stand-pat evaluation)."""
import pytest

from chessengine.board import Board
from chessengine.search import MATE, Searcher, find_mate, minimax

BACK_RANK_MATE = "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"        # Ra8#
SCHOLARS_MATE = "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 0 1"  # Qxf7#
MATE_IN_2 = "6k1/2b2ppp/8/8/8/8/8/Q5K1 w - - 0 1"            # Qa8+ Bb8 Qxb8#
QUIET = "4k3/pppppppp/8/8/8/8/PPPPPPPP/4K3 w - - 0 1"        # no captures in tree


def test_mate_in_1_back_rank():
    result = find_mate(Board(BACK_RANK_MATE), 1)
    assert result is not None
    assert result.best_move.uci() == "a1a8"
    assert result.mate_in == 1


def test_mate_in_1_scholars():
    result = find_mate(Board(SCHOLARS_MATE), 1)
    assert result is not None
    assert result.best_move.uci() == "h5f7"
    assert result.mate_in == 1


def test_mate_in_2_needs_two_moves():
    board = Board(MATE_IN_2)
    assert find_mate(board, 1) is None
    result = find_mate(board, 2)
    assert result is not None
    assert result.best_move.uci() == "a1a8"
    assert result.mate_in == 2


def test_no_forced_mate_in_start_position():
    assert find_mate(Board(), 2) is None


def test_alpha_beta_matches_minimax_on_quiet_position():
    board = Board(QUIET)
    result = Searcher().search(board, max_depth=2)
    assert result.score == minimax(board, 2)


def test_both_searches_find_the_forced_mate():
    board = Board(BACK_RANK_MATE)
    assert Searcher().search(board, max_depth=2).score > MATE - 1000
    assert minimax(board, 2) > MATE - 1000


def test_search_returns_legal_move_and_counts_nodes():
    board = Board()
    result = Searcher().search(board, max_depth=2)
    from chessengine.movegen import legal_moves
    assert result.best_move in legal_moves(board)
    assert result.nodes > 0
    assert result.depth == 2


def test_search_on_finished_game_returns_no_move():
    board = Board("rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3")
    result = Searcher().search(board, max_depth=2)
    assert result.best_move is None
    assert result.score == -MATE


def test_search_depth_must_be_positive():
    with pytest.raises(ValueError):
        Searcher().search(Board(), max_depth=0)


def test_find_mate_rejects_zero():
    with pytest.raises(ValueError):
        find_mate(Board(), 0)


def test_search_is_deterministic():
    a = Searcher().search(Board(), max_depth=2)
    b = Searcher().search(Board(), max_depth=2)
    assert a.best_move.uci() == b.best_move.uci()
    assert a.score == b.score
