"""End-to-end demo: perft correctness gate, mate puzzles, evaluation
breakdown, and the seeded self-play benchmark.

Run:  python examples/demo.py
Everything is deterministic — the same numbers come out on every run.
The full report is also written to outputs/demo_report.json.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from chessengine.board import Board  # noqa: E402
from chessengine.engine import Engine, run_benchmark  # noqa: E402
from chessengine.evaluate import explain  # noqa: E402
from chessengine.movegen import perft  # noqa: E402
from chessengine.search import find_mate  # noqa: E402

PERFT_CASES = [
    ("start position", None, [(1, 20), (2, 400), (3, 8902)]),
    ("kiwipete", "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1",
     [(1, 48), (2, 2039), (3, 97862)]),
    ("position 3 (en-passant pins)", "8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1",
     [(1, 14), (2, 191), (3, 2812)]),
]

MATE_PUZZLES = [
    ("back-rank mate in 1", "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1", 1),
    ("scholar's mate in 1", "r1bqkb1r/pppp1ppp/2n2n2/4p2Q/2B1P3/8/PPPP1PPP/RNB1K1NR w KQkq - 0 1", 1),
    ("interposition mate in 2", "6k1/2b2ppp/8/8/8/8/8/Q5K1 w - - 0 1", 2),
]


def main() -> int:
    report: dict = {}

    print("== Perft correctness gate (published node counts) ==")
    perft_rows = []
    for name, fen, cases in PERFT_CASES:
        board = Board(fen) if fen else Board()
        for depth, expected in cases:
            got = perft(board, depth)
            status = "OK" if got == expected else "MISMATCH"
            print(f"{name} perft({depth}) = {got} (expected {expected}) {status}")
            perft_rows.append({"position": name, "depth": depth,
                               "nodes": got, "expected": expected, "ok": got == expected})
    report["perft"] = perft_rows

    print("\n== Forced-mate puzzles ==")
    mate_rows = []
    for name, fen, max_moves in MATE_PUZZLES:
        result = find_mate(Board(fen), max_moves)
        move = result.best_move.uci() if result else None
        print(f"{name}: best {move}, mate in {result.mate_in if result else '-'}")
        mate_rows.append({"puzzle": name, "best_move": move,
                          "mate_in": result.mate_in if result else None})
    report["mates"] = mate_rows

    print("\n== Evaluation breakdown (Kiwipete) ==")
    parts = explain(Board(PERFT_CASES[1][1]))
    print(json.dumps(parts, indent=2))
    report["kiwipete_eval"] = parts

    print("\n== Engine from the start position ==")
    engine = Engine(depth=3)
    move = engine.choose_move(Board())
    print(f"book move: {move.uci()}")

    print("\n== Self-play benchmark (depth 2, 4 games per opponent, seed 42) ==")
    bench = run_benchmark(games_per_opponent=4, depth=2)
    for name, stats in bench["opponents"].items():
        print(f"vs {name}: {stats['wins']}W {stats['draws']}D {stats['losses']}L")
    report["benchmark"] = bench

    out = Path(__file__).resolve().parents[1] / "outputs"
    out.mkdir(exist_ok=True)
    (out / "demo_report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"\nreport written to {out / 'demo_report.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
