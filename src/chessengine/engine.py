"""Engine front-end: opening book, move choice, baseline opponents and
the seeded self-play benchmark.
"""
from __future__ import annotations

import random

from .board import Board, Move, START_FEN
from .evaluate import VALUES, evaluate
from .movegen import find_move, game_result, legal_moves
from .search import SearchResult, Searcher

# Bundled opening lines (UCI). The book is built by replaying them, so
# every book move is legal by construction.
OPENING_LINES: list[list[str]] = [
    ["e2e4", "e7e5", "g1f3", "b8c6", "f1b5", "a7a6", "b5a4", "g8f6"],  # Ruy Lopez
    ["e2e4", "c7c5", "g1f3", "d7d6", "d2d4", "c5d4", "f3d4", "g8f6"],  # Sicilian
    ["d2d4", "d7d5", "c2c4", "e7e6", "b1c3", "g8f6", "c4d5", "e6d5"],  # Queen's Gambit
    ["e2e4", "e7e6", "d2d4", "d7d5", "b1c3", "g8f6"],  # French
    ["c2c4", "e7e5", "b1c3", "g8f6", "g1f3", "b8c6"],  # English
    ["e2e4", "c7c6", "d2d4", "d7d5", "b1c3", "d5e4"],  # Caro-Kann
]


def build_book(lines: list[list[str]] | None = None) -> dict[str, list[str]]:
    book: dict[str, list[str]] = {}
    for line in lines or OPENING_LINES:
        board = Board(START_FEN)
        for uci in line:
            key = board.fen_key()
            book.setdefault(key, [])
            if uci not in book[key]:
                book[key].append(uci)
            board.make_move(find_move(board, uci))
    return book


BOOK = build_book()


class Engine:
    def __init__(self, depth: int = 3, use_book: bool = True):
        if depth < 1:
            raise ValueError("depth must be >= 1")
        self.depth = depth
        self.use_book = use_book
        self.searcher = Searcher()
        self.last_result: SearchResult | None = None

    def book_move(self, board: Board) -> Move | None:
        options = BOOK.get(board.fen_key())
        if not options:
            return None
        try:
            return find_move(board, options[0])
        except ValueError:
            return None

    def choose_move(self, board: Board) -> Move:
        if self.use_book:
            move = self.book_move(board)
            if move is not None:
                self.last_result = SearchResult(move, 0, 0, 0)
                return move
        result = self.searcher.search(board, max_depth=self.depth)
        self.last_result = result
        if result.best_move is None:
            raise ValueError("no legal move: the game is over")
        return result.best_move


class RandomPlayer:
    def __init__(self, seed: int = 42):
        self.rng = random.Random(seed)

    def choose_move(self, board: Board) -> Move:
        return self.rng.choice(legal_moves(board))


class GreedyMaterialPlayer:
    """1-ply player that maximises material after its move (ties: first)."""

    def choose_move(self, board: Board) -> Move:
        best, best_score = None, None
        for move in legal_moves(board):
            board.make_move(move)
            score = evaluate(board)
            board.unmake_move()
            score = score if board.turn == "w" else -score
            if best_score is None or score > best_score:
                best, best_score = move, score
        if best is None:
            raise ValueError("no legal move: the game is over")
        return best


def play_game(
    white,
    black,
    max_plies: int = 80,
    fen: str = START_FEN,
) -> dict:
    """Play one game. At ``max_plies`` the game is adjudicated on the
    static evaluation (>|200| cp wins) — stated plainly, never hidden."""
    board = Board(fen)
    players = {"w": white, "b": black}
    moves: list[str] = []
    result = game_result(board)
    while result is None and len(moves) < max_plies:
        move = players[board.turn].choose_move(board)
        moves.append(move.uci())
        board.make_move(move)
        result = game_result(board)
    adjudicated = False
    if result is None:
        adjudicated = True
        score = evaluate(board)
        result = "1-0" if score > 200 else "0-1" if score < -200 else "1/2-1/2"
    return {
        "result": result,
        "plies": len(moves),
        "moves": moves,
        "final_fen": board.fen(),
        "final_eval": evaluate(board),
        "adjudicated": adjudicated,
    }


def run_benchmark(
    games_per_opponent: int = 4,
    depth: int = 2,
    seed: int = 42,
    max_plies: int = 80,
) -> dict:
    """Engine vs random and vs greedy-material, alternating colours."""
    report: dict = {"depth": depth, "seed": seed, "opponents": {}}
    for name, make in (
        ("random", lambda i: RandomPlayer(seed=seed + i)),
        ("greedy-material", lambda i: GreedyMaterialPlayer()),
    ):
        wins = draws = losses = 0
        games = []
        for i in range(games_per_opponent):
            engine = Engine(depth=depth)
            opponent = make(i)
            engine_white = i % 2 == 0
            game = play_game(
                engine if engine_white else opponent,
                opponent if engine_white else engine,
                max_plies=max_plies,
            )
            engine_result = game["result"]
            if not engine_white:
                engine_result = {"1-0": "0-1", "0-1": "1-0"}.get(
                    engine_result, engine_result
                )
            if engine_result == "1-0":
                wins += 1
            elif engine_result == "0-1":
                losses += 1
            else:
                draws += 1
            games.append(
                {
                    "engine_white": engine_white,
                    "result": game["result"],
                    "plies": game["plies"],
                    "adjudicated": game["adjudicated"],
                }
            )
        report["opponents"][name] = {
            "wins": wins,
            "draws": draws,
            "losses": losses,
            "games": games,
        }
    return report
