"""AI Chess Engine — a complete chess engine written from scratch in
pure Python (standard library only, fully offline).

Full legal move generation (castling, en passant, promotion, draw
rules), negamax search with alpha-beta pruning, quiescence search,
a Zobrist transposition table, iterative deepening, MVV-LVA +
killer/history move ordering, a hand-crafted explainable evaluation,
an opening book, and a seeded self-play benchmark.
"""

from .board import Board, Move, START_FEN
from .engine import Engine, GreedyMaterialPlayer, RandomPlayer, play_game, run_benchmark
from .evaluate import evaluate, explain
from .movegen import game_result, legal_moves, perft
from .search import Searcher, find_mate

__all__ = [
    "Board",
    "Move",
    "START_FEN",
    "Engine",
    "GreedyMaterialPlayer",
    "RandomPlayer",
    "Searcher",
    "evaluate",
    "explain",
    "find_mate",
    "game_result",
    "legal_moves",
    "perft",
    "play_game",
    "run_benchmark",
]

__version__ = "1.0.0"
