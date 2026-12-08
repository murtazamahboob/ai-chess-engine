"""Evaluation tests: the breakdown must sum to the total, and the
sign convention is centipawns from White's perspective."""
from chessengine.board import Board
from chessengine.evaluate import VALUES, evaluate, explain


def test_start_position_is_balanced():
    assert evaluate(Board()) == 0


def test_explain_components_sum_to_total():
    for fen in (
        None,
        "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
        "8/8/4k3/8/8/3QK3/8/8 w - - 0 1",
    ):
        parts = explain(Board(fen) if fen else Board())
        assert (parts["material"] + parts["piece_square"] + parts["mobility"]
                + parts["king_safety"]) == parts["total"]


def test_extra_queen_is_worth_about_a_queen():
    parts = explain(Board("4k3/8/8/8/8/8/8/3QK3 w - - 0 1"))
    assert parts["material"] == VALUES["Q"]
    assert parts["total"] > 800


def test_side_to_move_score_flips_for_black():
    parts = explain(Board("4k3/8/8/8/8/8/8/3QK3 b - - 0 1"))
    assert parts["side_to_move"] == "b"
    assert parts["side_to_move_score"] == -parts["total"]


def test_mirror_position_negates_score():
    # Same position with colours swapped and ranks flipped.
    a = evaluate(Board("4k3/8/8/3q4/8/8/8/4K3 w - - 0 1"))
    b = evaluate(Board("4k3/8/8/8/3Q4/8/8/4K3 b - - 0 1"))
    assert a == -b
