"""CLI tests through the real entry point."""
from chessengine.cli import main


def test_cli_perft(capsys):
    assert main(["perft", "2"]) == 0
    assert "perft(2) = 400" in capsys.readouterr().out


def test_cli_perft_custom_fen(capsys):
    fen = "r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1"
    assert main(["perft", "1", fen]) == 0
    assert "perft(1) = 48" in capsys.readouterr().out


def test_cli_best_finds_mate(capsys):
    fen = "6k1/5ppp/8/8/8/8/8/R5K1 w - - 0 1"
    assert main(["best", fen, "--depth", "2"]) == 0
    out = capsys.readouterr().out
    assert "bestmove a1a8" in out
    assert "forced mate in 1" in out


def test_cli_explain(capsys):
    assert main(["explain"]) == 0
    out = capsys.readouterr().out
    assert '"total": 0' in out


def test_cli_bench(capsys):
    assert main(["bench", "--games", "1", "--depth", "1"]) == 0
    out = capsys.readouterr().out
    assert "vs random:" in out
    assert "vs greedy-material:" in out
