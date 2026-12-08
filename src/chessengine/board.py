"""Board representation, FEN, Zobrist hashing and make/unmake.

Square indexing: 0 = a1, 7 = h1, 56 = a8, 63 = h8
(square = rank * 8 + file, rank 0 is White's home rank).
Pieces: uppercase letters are White, lowercase are Black, '.' is empty.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

FILES = "abcdefgh"
PIECE_TYPES = "PNBRQK"

_rng = random.Random(20261127)
# Zobrist tables: [piece index 0..11][square], castling mask 0..15,
# en-passant file 0..7, side to move.
_Z_PIECE = [[_rng.getrandbits(64) for _ in range(64)] for _ in range(12)]
_Z_CASTLE = [_rng.getrandbits(64) for _ in range(16)]
_Z_EP = [_rng.getrandbits(64) for _ in range(8)]
_Z_SIDE = _rng.getrandbits(64)

_PIECE_INDEX = {p: i for i, p in enumerate("PNBRQKpnbrqk")}
_CASTLE_ORDER = "KQkq"


def sq(file: int, rank: int) -> int:
    return rank * 8 + file


def file_of(square: int) -> int:
    return square % 8


def rank_of(square: int) -> int:
    return square // 8


def square_name(square: int) -> str:
    return FILES[file_of(square)] + str(rank_of(square) + 1)


def parse_square(name: str) -> int:
    if len(name) != 2 or name[0] not in FILES or name[1] not in "12345678":
        raise ValueError(f"bad square: {name!r}")
    return sq(FILES.index(name[0]), int(name[1]) - 1)


def color_of(piece: str) -> str:
    return "w" if piece.isupper() else "b"


def opponent(color: str) -> str:
    return "b" if color == "w" else "w"


@dataclass(frozen=True)
class Move:
    from_sq: int
    to_sq: int
    promotion: str | None = None  # 'Q' | 'R' | 'B' | 'N' (always uppercase type)
    captured: str | None = None
    is_en_passant: bool = False
    is_castle: bool = False

    def uci(self) -> str:
        u = square_name(self.from_sq) + square_name(self.to_sq)
        if self.promotion:
            u += self.promotion.lower()
        return u

    def __str__(self) -> str:
        return self.uci()


class Board:
    def __init__(self, fen: str = START_FEN):
        self.squares: list[str] = ["."] * 64
        self.turn = "w"
        self.castling: set[str] = set()
        self.en_passant: int | None = None
        self.halfmove = 0
        self.fullmove = 1
        self._undo_stack: list[tuple] = []
        self.hash_history: list[int] = []
        self._load_fen(fen)
        self.zobrist = self.compute_hash()
        self.hash_history = [self.zobrist]

    # ------------------------------------------------------------------ FEN
    def _load_fen(self, fen: str) -> None:
        parts = fen.strip().split()
        if len(parts) < 4:
            raise ValueError(f"bad FEN: {fen!r}")
        rows = parts[0].split("/")
        if len(rows) != 8:
            raise ValueError(f"bad FEN board: {fen!r}")
        for i, row in enumerate(rows):
            rank = 7 - i
            file = 0
            for ch in row:
                if ch.isdigit():
                    file += int(ch)
                elif ch in "PNBRQKpnbrqk":
                    if file > 7:
                        raise ValueError(f"bad FEN row: {row!r}")
                    self.squares[sq(file, rank)] = ch
                    file += 1
                else:
                    raise ValueError(f"bad FEN character: {ch!r}")
            if file != 8:
                raise ValueError(f"bad FEN row width: {row!r}")
        self.turn = parts[1]
        if self.turn not in ("w", "b"):
            raise ValueError(f"bad FEN turn: {parts[1]!r}")
        self.castling = set() if parts[2] == "-" else set(parts[2])
        if not self.castling.issubset(set(_CASTLE_ORDER)):
            raise ValueError(f"bad FEN castling: {parts[2]!r}")
        self.en_passant = None if parts[3] == "-" else parse_square(parts[3])
        self.halfmove = int(parts[4]) if len(parts) > 4 else 0
        self.fullmove = int(parts[5]) if len(parts) > 5 else 1

    def fen(self) -> str:
        rows = []
        for rank in range(7, -1, -1):
            row, empty = "", 0
            for file in range(8):
                p = self.squares[sq(file, rank)]
                if p == ".":
                    empty += 1
                else:
                    if empty:
                        row += str(empty)
                        empty = 0
                    row += p
            if empty:
                row += str(empty)
            rows.append(row)
        castle = "".join(c for c in _CASTLE_ORDER if c in self.castling) or "-"
        ep = square_name(self.en_passant) if self.en_passant is not None else "-"
        return f"{'/'.join(rows)} {self.turn} {castle} {ep} {self.halfmove} {self.fullmove}"

    def fen_key(self) -> str:
        """First four FEN fields — the position identity used by the book."""
        return " ".join(self.fen().split()[:4])

    # --------------------------------------------------------------- hashing
    def _castle_mask(self) -> int:
        mask = 0
        for i, c in enumerate(_CASTLE_ORDER):
            if c in self.castling:
                mask |= 1 << i
        return mask

    def compute_hash(self) -> int:
        h = 0
        for s, p in enumerate(self.squares):
            if p != ".":
                h ^= _Z_PIECE[_PIECE_INDEX[p]][s]
        h ^= _Z_CASTLE[self._castle_mask()]
        if self.en_passant is not None:
            h ^= _Z_EP[file_of(self.en_passant)]
        if self.turn == "b":
            h ^= _Z_SIDE
        return h

    # -------------------------------------------------------------- helpers
    def copy(self) -> "Board":
        b = Board.__new__(Board)
        b.squares = list(self.squares)
        b.turn = self.turn
        b.castling = set(self.castling)
        b.en_passant = self.en_passant
        b.halfmove = self.halfmove
        b.fullmove = self.fullmove
        b._undo_stack = list(self._undo_stack)
        b.hash_history = list(self.hash_history)
        b.zobrist = self.zobrist
        return b

    def king_square(self, color: str) -> int:
        target = "K" if color == "w" else "k"
        return self.squares.index(target)

    def piece_at(self, square: int) -> str:
        return self.squares[square]

    # ------------------------------------------------------------ make/unmake
    def make_move(self, move: Move) -> None:
        piece = self.squares[move.from_sq]
        if piece == ".":
            raise ValueError(f"no piece on {square_name(move.from_sq)}")
        captured = move.captured
        if move.is_en_passant:
            cap_sq = move.to_sq - 8 if piece.isupper() else move.to_sq + 8
            captured = self.squares[cap_sq]
        undo = (
            move,
            captured,
            set(self.castling),
            self.en_passant,
            self.halfmove,
            self.zobrist,
        )
        self._undo_stack.append(undo)

        # Remove captured piece (en passant captures beside the target).
        if move.is_en_passant:
            cap_sq = move.to_sq - 8 if piece.isupper() else move.to_sq + 8
            self.squares[cap_sq] = "."

        self.squares[move.from_sq] = "."
        placed = piece
        if move.promotion:
            placed = move.promotion if piece.isupper() else move.promotion.lower()
        self.squares[move.to_sq] = placed

        # Castling rook hop.
        if move.is_castle:
            if move.to_sq == sq(6, 0):
                self.squares[sq(5, 0)], self.squares[sq(7, 0)] = "R", "."
            elif move.to_sq == sq(2, 0):
                self.squares[sq(3, 0)], self.squares[sq(0, 0)] = "R", "."
            elif move.to_sq == sq(6, 7):
                self.squares[sq(5, 7)], self.squares[sq(7, 7)] = "r", "."
            elif move.to_sq == sq(2, 7):
                self.squares[sq(3, 7)], self.squares[sq(0, 7)] = "r", "."

        # Castling rights.
        if piece == "K":
            self.castling.discard("K")
            self.castling.discard("Q")
        elif piece == "k":
            self.castling.discard("k")
            self.castling.discard("q")
        rook_homes = {sq(0, 0): "Q", sq(7, 0): "K", sq(0, 7): "q", sq(7, 7): "k"}
        if move.from_sq in rook_homes and piece.upper() == "R":
            self.castling.discard(rook_homes[move.from_sq])
        if move.to_sq in rook_homes and captured and captured.upper() == "R":
            self.castling.discard(rook_homes[move.to_sq])

        # En-passant target after a double pawn push.
        self.en_passant = None
        if piece.upper() == "P" and abs(rank_of(move.to_sq) - rank_of(move.from_sq)) == 2:
            self.en_passant = (move.from_sq + move.to_sq) // 2

        if piece.upper() == "P" or captured:
            self.halfmove = 0
        else:
            self.halfmove += 1
        if self.turn == "b":
            self.fullmove += 1
        self.turn = opponent(self.turn)
        self.zobrist = self.compute_hash()
        self.hash_history.append(self.zobrist)

    def unmake_move(self) -> Move:
        if not self._undo_stack:
            raise ValueError("no move to unmake")
        move, captured, castling, en_passant, halfmove, zobrist = self._undo_stack.pop()
        self.turn = opponent(self.turn)
        if self.turn == "b":
            self.fullmove -= 1
        placed = self.squares[move.to_sq]
        piece = placed
        if move.promotion:
            piece = "P" if self.turn == "w" else "p"
        self.squares[move.from_sq] = piece
        self.squares[move.to_sq] = "."
        if move.is_en_passant:
            cap_sq = move.to_sq - 8 if self.turn == "w" else move.to_sq + 8
            self.squares[cap_sq] = captured
        elif captured:
            self.squares[move.to_sq] = captured
        if move.is_castle:
            if move.to_sq == sq(6, 0):
                self.squares[sq(7, 0)], self.squares[sq(5, 0)] = "R", "."
            elif move.to_sq == sq(2, 0):
                self.squares[sq(0, 0)], self.squares[sq(3, 0)] = "R", "."
            elif move.to_sq == sq(6, 7):
                self.squares[sq(7, 7)], self.squares[sq(5, 7)] = "r", "."
            elif move.to_sq == sq(2, 7):
                self.squares[sq(0, 7)], self.squares[sq(3, 7)] = "r", "."
        self.castling = castling
        self.en_passant = en_passant
        self.halfmove = halfmove
        self.zobrist = zobrist
        self.hash_history.pop()
        return move

    # --------------------------------------------------------------- display
    def ascii(self) -> str:
        lines = []
        for rank in range(7, -1, -1):
            row = " ".join(self.squares[sq(f, rank)] for f in range(8))
            lines.append(f"{rank + 1}  {row}")
        lines.append("   a b c d e f g h")
        return "\n".join(lines)

    def __str__(self) -> str:
        return self.ascii()
