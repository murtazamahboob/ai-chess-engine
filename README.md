# AI Chess Engine — Complete Chess Engine from Scratch in Pure Python

A complete, playable chess engine written from scratch in pure Python —
standard library only, fully offline, no API keys, no external data.
Full legal move generation, negamax alpha-beta search with quiescence
and a Zobrist transposition table, an explainable hand-crafted
evaluation, an opening book, and a seeded self-play benchmark.

## Features

- **Full legal move generation** — castling (including through-check and
  out-of-check rules), en passant (including pinned en-passant edge
  cases), promotion, check/checkmate/stalemate, fifty-move rule,
  threefold repetition, insufficient material.
- **Perft correctness gate** — move generation is verified against the
  standard published node counts (start position depth 3 = 8902,
  Kiwipete depth 3 = 97862, position 3 depth 3 = 2812).
- **Search** — negamax with alpha-beta pruning, quiescence search
  (mate-aware: a mated side scores as mate, never as a quiet stand-pat),
  Zobrist transposition table, iterative deepening, MVV-LVA +
  killer/history move ordering.
- **Explainable evaluation** — material, piece-square tables, mobility
  and king safety, with an `--explain` breakdown that sums to the total.
- **Opening book** — six bundled opening lines (Ruy Lopez, Sicilian,
  Queen's Gambit, French, English, Caro-Kann), built by replaying the
  lines so every book move is legal by construction.
- **Self-play benchmark** — engine vs a seeded random player and a
  greedy-material baseline, alternating colours, fully deterministic.
  Games that reach the ply cap are adjudicated on the static evaluation
  (|score| > 200 cp wins) — stated plainly in the output, never hidden.
- **CLI** — `perft`, `best`, `explain`, `bench`, and `play` (UCI moves
  in the terminal with an ASCII board).

## Installation

```bash
pip install -r requirements.txt   # test dependency only; runtime is stdlib-only
pip install .                     # optional: installs the `chessengine` command
```

Requires Python 3.10+.

## Usage

```bash
python examples/demo.py                                   # full deterministic demo
chessengine perft 3                                       # perft(3) = 8902
chessengine best "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1" --depth 2   # bestmove a1a8, mate in 1
chessengine explain                                       # evaluation breakdown
chessengine bench --games 4 --depth 2                     # self-play benchmark
chessengine play                                          # play vs the engine (UCI input)
```

Without installing, run the CLI with `PYTHONPATH=src python -m chessengine.cli ...`.

## Example output

```
== Perft correctness gate (published node counts) ==
start position perft(3) = 8902 (expected 8902) OK
kiwipete perft(3) = 97862 (expected 97862) OK
position 3 (en-passant pins) perft(3) = 2812 (expected 2812) OK

== Forced-mate puzzles ==
back-rank mate in 1: best a1a8, mate in 1
scholar's mate in 1: best h5f7, mate in 1
interposition mate in 2: best a1a8, mate in 2

== Self-play benchmark (depth 2, 4 games per opponent, seed 42) ==
vs random: 4W 0D 0L
vs greedy-material: 4W 0D 0L
```

## Architecture

| Module | Role |
|---|---|
| `board.py` | Board state, FEN load/emit, Zobrist hashing, make/unmake |
| `movegen.py` | Legal move generation, attack detection, draw rules, perft |
| `evaluate.py` | Hand-crafted evaluation + component breakdown |
| `search.py` | Negamax alpha-beta, quiescence, transposition table, mate finder, minimax oracle |
| `engine.py` | Opening book, move choice, baseline opponents, self-play benchmark |
| `cli.py` | `perft` / `best` / `explain` / `bench` / `play` commands |

The plain `minimax` function is kept as a correctness oracle: the test
suite proves alpha-beta returns the same value as minimax on a quiet
position, and that both find the same forced mates.

## Honest limitations

- Pure-Python search is slow by engine standards: depth 3–4 is practical,
  not depth 20. This is a correctness-and-clarity engine, not a
  strength competitor to Stockfish.
- The evaluation is hand-crafted (material + piece-square tables +
  mobility + king safety); there is no NNUE or learned component.
- Benchmark games are capped at 80 plies and adjudicated on the static
  evaluation when they reach the cap; the report flags every adjudicated
  game.

## Tests

```bash
python -m pytest        # 63 tests: perft gates, legality edge cases,
                        # mate puzzles, hash consistency, CLI, benchmark
```

## License

MIT — see `LICENSE`.
