"""Engine front-end tests: opening book, baselines, benchmark."""
import pytest

from chessengine.board import Board
from chessengine.engine import (BOOK, Engine, GreedyMaterialPlayer,
                                RandomPlayer, build_book, play_game,
                                run_benchmark)
from chessengine.movegen import legal_moves


def test_book_is_built_from_legal_lines():
    # build_book replays every line through find_move, which raises on
    # any illegal move — a non-empty book proves every line is legal.
    assert len(BOOK) > 20
    assert len(build_book()) == len(BOOK)


def test_engine_plays_book_move_from_start():
    engine = Engine(depth=2)
    move = engine.choose_move(Board())
    assert move.uci() == "e2e4"
    assert engine.last_result.depth == 0  # book hit, no search


def test_engine_without_book_searches():
    engine = Engine(depth=2, use_book=False)
    board = Board()
    move = engine.choose_move(board)
    assert move in legal_moves(board)
    assert engine.last_result.nodes > 0


def test_engine_rejects_bad_depth():
    with pytest.raises(ValueError):
        Engine(depth=0)


def test_random_player_is_seeded():
    a = RandomPlayer(seed=7).choose_move(Board())
    b = RandomPlayer(seed=7).choose_move(Board())
    assert a.uci() == b.uci()


def test_greedy_player_takes_free_queen():
    board = Board("4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1")  # exd5 wins queen
    move = GreedyMaterialPlayer().choose_move(board)
    assert move.uci() == "e4d5"


def test_play_game_terminates_with_a_result():
    game = play_game(RandomPlayer(seed=1), RandomPlayer(seed=2), max_plies=40)
    assert game["result"] in ("1-0", "0-1", "1/2-1/2")
    assert game["plies"] <= 40
    assert game["final_fen"]


def test_benchmark_is_deterministic_and_engine_wins():
    first = run_benchmark(games_per_opponent=2, depth=2, max_plies=60)
    second = run_benchmark(games_per_opponent=2, depth=2, max_plies=60)
    assert first == second
    for stats in first["opponents"].values():
        assert stats["wins"] + stats["draws"] + stats["losses"] == 2
    # Depth-2 search with quiescence should not lose to random play.
    assert first["opponents"]["random"]["losses"] == 0
