"""Command-line interface.

Usage:
    chessengine perft <depth> [FEN]     count legal move-tree nodes
    chessengine best [FEN] [--depth N]  engine's best move + score
    chessengine explain [FEN]           evaluation breakdown
    chessengine bench [--games N] [--depth N]
                                        seeded self-play benchmark
    chessengine play [--depth N]        play vs the engine in UCI moves
"""
from __future__ import annotations

import argparse
import json
import sys

from .board import Board, START_FEN
from .engine import Engine, run_benchmark
from .evaluate import explain
from .movegen import find_move, game_result, perft


def _board(fen: str | None) -> Board:
    return Board(fen) if fen else Board(START_FEN)


def cmd_perft(args: argparse.Namespace) -> int:
    board = _board(args.fen)
    print(f"perft({args.depth}) = {perft(board, args.depth)}")
    return 0


def cmd_best(args: argparse.Namespace) -> int:
    board = _board(args.fen)
    engine = Engine(depth=args.depth)
    move = engine.choose_move(board)
    result = engine.last_result
    print(f"bestmove {move.uci()}")
    print(f"score {result.score} cp (side to move), depth {result.depth}, "
          f"nodes {result.nodes}")
    if result.mate_in is not None:
        print(f"forced mate in {result.mate_in}")
    return 0


def cmd_explain(args: argparse.Namespace) -> int:
    board = _board(args.fen)
    print(board.ascii())
    print(json.dumps(explain(board), indent=2))
    return 0


def cmd_bench(args: argparse.Namespace) -> int:
    report = run_benchmark(games_per_opponent=args.games, depth=args.depth)
    for name, stats in report["opponents"].items():
        print(f"vs {name}: {stats['wins']}W {stats['draws']}D {stats['losses']}L")
    return 0


def cmd_play(args: argparse.Namespace) -> int:
    board = Board(START_FEN)
    engine = Engine(depth=args.depth)
    print("You are White. Enter moves in UCI (e.g. e2e4). 'quit' to stop.")
    while game_result(board) is None:
        print(board.ascii())
        try:
            text = input("your move> ").strip()
        except EOFError:
            break
        if text in ("quit", "exit", ""):
            break
        try:
            board.make_move(find_move(board, text))
        except ValueError as exc:
            print(f"illegal move: {exc}")
            continue
        if game_result(board) is not None:
            break
        move = engine.choose_move(board)
        print(f"engine plays {move.uci()}")
        board.make_move(move)
    print(board.ascii())
    print(f"result: {game_result(board) or 'unfinished'}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="chessengine")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("perft", help="count legal move-tree nodes")
    p.add_argument("depth", type=int)
    p.add_argument("fen", nargs="?", default=None)
    p.set_defaults(func=cmd_perft)

    p = sub.add_parser("best", help="engine best move for a position")
    p.add_argument("fen", nargs="?", default=None)
    p.add_argument("--depth", type=int, default=3)
    p.set_defaults(func=cmd_best)

    p = sub.add_parser("explain", help="evaluation breakdown")
    p.add_argument("fen", nargs="?", default=None)
    p.set_defaults(func=cmd_explain)

    p = sub.add_parser("bench", help="seeded self-play benchmark")
    p.add_argument("--games", type=int, default=4)
    p.add_argument("--depth", type=int, default=2)
    p.set_defaults(func=cmd_bench)

    p = sub.add_parser("play", help="play vs the engine (UCI input)")
    p.add_argument("--depth", type=int, default=3)
    p.set_defaults(func=cmd_play)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
