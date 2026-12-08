"""Hand-crafted evaluation: material + piece-square tables + mobility +
king safety, with an explainable breakdown. Scores are centipawns from
White's perspective; positive favours White.
"""
from __future__ import annotations

from .board import Board, file_of, rank_of, sq

VALUES = {"P": 100, "N": 320, "B": 330, "R": 500, "Q": 900, "K": 0}

# Piece-square tables from White's perspective, a1 first (rank 1 .. rank 8).
_PST = {
    "P": [
        0, 0, 0, 0, 0, 0, 0, 0,
        5, 10, 10, -20, -20, 10, 10, 5,
        5, -5, -10, 0, 0, -10, -5, 5,
        0, 0, 0, 20, 20, 0, 0, 0,
        5, 5, 10, 25, 25, 10, 5, 5,
        10, 10, 20, 30, 30, 20, 10, 10,
        50, 50, 50, 50, 50, 50, 50, 50,
        0, 0, 0, 0, 0, 0, 0, 0,
    ],
    "N": [
        -50, -40, -30, -30, -30, -30, -40, -50,
        -40, -20, 0, 5, 5, 0, -20, -40,
        -30, 5, 10, 15, 15, 10, 5, -30,
        -30, 0, 15, 20, 20, 15, 0, -30,
        -30, 5, 15, 20, 20, 15, 5, -30,
        -30, 0, 10, 15, 15, 10, 0, -30,
        -40, -20, 0, 0, 0, 0, -20, -40,
        -50, -40, -30, -30, -30, -30, -40, -50,
    ],
    "B": [
        -20, -10, -10, -10, -10, -10, -10, -20,
        -10, 5, 0, 0, 0, 0, 5, -10,
        -10, 10, 10, 10, 10, 10, 10, -10,
        -10, 0, 10, 10, 10, 10, 0, -10,
        -10, 5, 5, 10, 10, 5, 5, -10,
        -10, 0, 5, 10, 10, 5, 0, -10,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -20, -10, -10, -10, -10, -10, -10, -20,
    ],
    "R": [
        0, 0, 0, 5, 5, 0, 0, 0,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        5, 10, 10, 10, 10, 10, 10, 5,
        0, 0, 0, 0, 0, 0, 0, 0,
    ],
    "Q": [
        -20, -10, -10, -5, -5, -10, -10, -20,
        -10, 0, 5, 0, 0, 5, 0, -10,
        -10, 5, 5, 5, 5, 5, 5, -10,
        0, 0, 5, 5, 5, 5, 0, -5,
        -5, 0, 5, 5, 5, 5, 0, -5,
        -10, 0, 5, 5, 5, 5, 0, -10,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -20, -10, -10, -5, -5, -10, -10, -20,
    ],
    "K": [
        20, 30, 10, 0, 0, 10, 30, 20,
        20, 20, 0, 0, 0, 0, 20, 20,
        -10, -20, -20, -20, -20, -20, -20, -10,
        -20, -30, -30, -40, -40, -30, -30, -20,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
    ],
}

MOBILITY_WEIGHT = 2
PAWN_SHIELD_BONUS = 10


def _pst_value(piece: str, square: int) -> int:
    table = _PST[piece.upper()]
    if piece.isupper():
        return table[square]
    # Mirror vertically for Black.
    mirrored = sq(file_of(square), 7 - rank_of(square))
    return table[mirrored]


def _pawn_shield(board: Board, color: str) -> int:
    king = board.king_square(color)
    kf, kr = file_of(king), rank_of(king)
    pawn = "P" if color == "w" else "p"
    shield_rank = kr + 1 if color == "w" else kr - 1
    if not (0 <= shield_rank < 8):
        return 0
    count = 0
    for df in (-1, 0, 1):
        if 0 <= kf + df < 8 and board.squares[sq(kf + df, shield_rank)] == pawn:
            count += 1
    return count * PAWN_SHIELD_BONUS


def _mobility(board: Board, color: str) -> int:
    """Cheap pseudo-mobility: attacked/empty squares per piece, no legality."""
    from .movegen import BISHOP_DIRS, KING_DELTAS, KNIGHT_DELTAS, ROOK_DIRS

    total = 0
    for s in range(64):
        piece = board.squares[s]
        if piece == "." or (piece.isupper() != (color == "w")):
            continue
        kind = piece.upper()
        f, r = file_of(s), rank_of(s)
        if kind == "N":
            total += sum(
                1
                for df, dr in KNIGHT_DELTAS
                if 0 <= f + df < 8
                and 0 <= r + dr < 8
                and (
                    board.squares[sq(f + df, r + dr)] == "."
                    or board.squares[sq(f + df, r + dr)].isupper() != (color == "w")
                )
            )
        elif kind == "K":
            total += sum(
                1
                for df, dr in KING_DELTAS
                if 0 <= f + df < 8
                and 0 <= r + dr < 8
                and (
                    board.squares[sq(f + df, r + dr)] == "."
                    or board.squares[sq(f + df, r + dr)].isupper() != (color == "w")
                )
            )
        elif kind in ("B", "R", "Q"):
            dirs = []
            if kind in ("B", "Q"):
                dirs += BISHOP_DIRS
            if kind in ("R", "Q"):
                dirs += ROOK_DIRS
            for df, dr in dirs:
                nf, nr = f + df, r + dr
                while 0 <= nf < 8 and 0 <= nr < 8:
                    target = board.squares[sq(nf, nr)]
                    if target == ".":
                        total += 1
                    else:
                        if target.isupper() != (color == "w"):
                            total += 1
                        break
                    nf += df
                    nr += dr
    return total


def explain(board: Board) -> dict:
    """Break the evaluation into named components (White's perspective)."""
    material = pst = 0
    for s, piece in enumerate(board.squares):
        if piece == ".":
            continue
        sign = 1 if piece.isupper() else -1
        material += sign * VALUES[piece.upper()]
        pst += sign * _pst_value(piece, s)
    mobility = MOBILITY_WEIGHT * (_mobility(board, "w") - _mobility(board, "b"))
    king_safety = _pawn_shield(board, "w") - _pawn_shield(board, "b")
    total = material + pst + mobility + king_safety
    return {
        "material": material,
        "piece_square": pst,
        "mobility": mobility,
        "king_safety": king_safety,
        "total": total,
        "side_to_move": board.turn,
        "side_to_move_score": total if board.turn == "w" else -total,
    }


def evaluate(board: Board) -> int:
    """Static evaluation in centipawns from White's perspective."""
    return explain(board)["total"]
