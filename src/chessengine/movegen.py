"""Legal move generation, attack detection, game-end rules and perft."""
from __future__ import annotations

from .board import Board, Move, color_of, file_of, opponent, parse_square, rank_of, sq

KNIGHT_DELTAS = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]
KING_DELTAS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
BISHOP_DIRS = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
ROOK_DIRS = [(1, 0), (-1, 0), (0, 1), (0, -1)]


def _on(file: int, rank: int) -> bool:
    return 0 <= file < 8 and 0 <= rank < 8


def is_square_attacked(board: Board, square: int, by: str) -> bool:
    f, r = file_of(square), rank_of(square)
    squares = board.squares

    # Pawns: a white pawn attacks from one rank below the target.
    pawn = "P" if by == "w" else "p"
    src_rank = r - 1 if by == "w" else r + 1
    for df in (-1, 1):
        if _on(f + df, src_rank) and squares[sq(f + df, src_rank)] == pawn:
            return True
    # Knights.
    knight = "N" if by == "w" else "n"
    for df, dr in KNIGHT_DELTAS:
        if _on(f + df, r + dr) and squares[sq(f + df, r + dr)] == knight:
            return True
    # King.
    king = "K" if by == "w" else "k"
    for df, dr in KING_DELTAS:
        if _on(f + df, r + dr) and squares[sq(f + df, r + dr)] == king:
            return True
    # Sliders.
    bishop, rook, queen = ("B", "R", "Q") if by == "w" else ("b", "r", "q")
    for df, dr in BISHOP_DIRS:
        nf, nr = f + df, r + dr
        while _on(nf, nr):
            p = squares[sq(nf, nr)]
            if p != ".":
                if p in (bishop, queen):
                    return True
                break
            nf += df
            nr += dr
    for df, dr in ROOK_DIRS:
        nf, nr = f + df, r + dr
        while _on(nf, nr):
            p = squares[sq(nf, nr)]
            if p != ".":
                if p in (rook, queen):
                    return True
                break
            nf += df
            nr += dr
    return False


def in_check(board: Board, color: str) -> bool:
    return is_square_attacked(board, board.king_square(color), opponent(color))


def _pseudo_moves(board: Board, color: str) -> list[Move]:
    moves: list[Move] = []
    squares = board.squares
    for s in range(64):
        piece = squares[s]
        if piece == "." or color_of(piece) != color:
            continue
        f, r = file_of(s), rank_of(s)
        kind = piece.upper()

        def add(to: int, **kw) -> None:
            target = squares[to]
            moves.append(
                Move(s, to, captured=None if target == "." else target, **kw)
            )

        if kind == "P":
            direction = 1 if color == "w" else -1
            start_rank = 1 if color == "w" else 6
            promo_rank = 7 if color == "w" else 0
            one = sq(f, r + direction) if _on(f, r + direction) else None
            if one is not None and squares[one] == ".":
                if rank_of(one) == promo_rank:
                    for promo in "QRBN":
                        moves.append(Move(s, one, promotion=promo))
                else:
                    add(one)
                    two = sq(f, r + 2 * direction)
                    if r == start_rank and squares[two] == ".":
                        add(two)
            for df in (-1, 1):
                if not _on(f + df, r + direction):
                    continue
                to = sq(f + df, r + direction)
                target = squares[to]
                if target != "." and color_of(target) != color:
                    if rank_of(to) == promo_rank:
                        for promo in "QRBN":
                            moves.append(
                                Move(s, to, promotion=promo, captured=target)
                            )
                    else:
                        add(to)
                elif board.en_passant is not None and to == board.en_passant:
                    moves.append(Move(s, to, is_en_passant=True))
        elif kind == "N":
            for df, dr in KNIGHT_DELTAS:
                if _on(f + df, r + dr):
                    to = sq(f + df, r + dr)
                    if squares[to] == "." or color_of(squares[to]) != color:
                        add(to)
        elif kind == "K":
            for df, dr in KING_DELTAS:
                if _on(f + df, r + dr):
                    to = sq(f + df, r + dr)
                    if squares[to] == "." or color_of(squares[to]) != color:
                        add(to)
            moves.extend(_castle_moves(board, color))
        else:
            dirs = []
            if kind in ("B", "Q"):
                dirs += BISHOP_DIRS
            if kind in ("R", "Q"):
                dirs += ROOK_DIRS
            for df, dr in dirs:
                nf, nr = f + df, r + dr
                while _on(nf, nr):
                    to = sq(nf, nr)
                    target = squares[to]
                    if target == ".":
                        add(to)
                    else:
                        if color_of(target) != color:
                            add(to)
                        break
                    nf += df
                    nr += dr
    return moves


def _castle_moves(board: Board, color: str) -> list[Move]:
    moves = []
    enemy = opponent(color)
    home = 0 if color == "w" else 7
    king_sq = sq(4, home)
    if board.squares[king_sq] != ("K" if color == "w" else "k"):
        return moves
    specs = [
        ("K" if color == "w" else "k", 7, [5, 6], [4, 5, 6]),
        ("Q" if color == "w" else "q", 0, [1, 2, 3], [4, 3, 2]),
    ]
    rook = "R" if color == "w" else "r"
    for right, rook_file, empty_files, safe_files in specs:
        if right not in board.castling:
            continue
        if board.squares[sq(rook_file, home)] != rook:
            continue
        if any(board.squares[sq(fl, home)] != "." for fl in empty_files):
            continue
        if any(
            is_square_attacked(board, sq(fl, home), enemy) for fl in safe_files
        ):
            continue
        moves.append(Move(king_sq, sq(6 if rook_file == 7 else 2, home), is_castle=True))
    return moves


def legal_moves(board: Board, color: str | None = None) -> list[Move]:
    color = color or board.turn
    legal = []
    for move in _pseudo_moves(board, color):
        board.make_move(move)
        if not in_check(board, color):
            legal.append(move)
        board.unmake_move()
    return legal


def legal_captures(board: Board, color: str | None = None) -> list[Move]:
    return [
        m
        for m in legal_moves(board, color)
        if m.captured is not None or m.is_en_passant or m.promotion
    ]


def find_move(board: Board, uci: str) -> Move:
    """Resolve a UCI string like 'e2e4' or 'e7e8q' to a legal Move."""
    uci = uci.strip().lower()
    if len(uci) not in (4, 5):
        raise ValueError(f"bad UCI move: {uci!r}")
    from_sq, to_sq = parse_square(uci[:2]), parse_square(uci[2:4])
    promo = uci[4].upper() if len(uci) == 5 else None
    for move in legal_moves(board):
        if move.from_sq == from_sq and move.to_sq == to_sq and move.promotion == promo:
            return move
    raise ValueError(f"illegal move: {uci!r} in {board.fen()}")


def insufficient_material(board: Board) -> bool:
    pieces = [p for p in board.squares if p != "." and p.upper() != "K"]
    if not pieces:
        return True
    if len(pieces) == 1 and pieces[0].upper() in ("B", "N"):
        return True
    if all(p.upper() == "B" for p in pieces):
        colors = {
            (file_of(s) + rank_of(s)) % 2
            for s, p in enumerate(board.squares)
            if p.upper() == "B"
        }
        return len(colors) == 1
    return False


def repetition_count(board: Board) -> int:
    return board.hash_history.count(board.zobrist)


def game_result(board: Board) -> str | None:
    """Return '1-0', '0-1', '1/2-1/2' or None if the game is live."""
    moves = legal_moves(board)
    if not moves:
        if in_check(board, board.turn):
            return "0-1" if board.turn == "w" else "1-0"
        return "1/2-1/2"  # stalemate
    if board.halfmove >= 100:
        return "1/2-1/2"  # fifty-move rule
    if repetition_count(board) >= 3:
        return "1/2-1/2"  # threefold repetition
    if insufficient_material(board):
        return "1/2-1/2"
    return None


def perft(board: Board, depth: int) -> int:
    if depth < 0:
        raise ValueError("depth must be >= 0")
    if depth == 0:
        return 1
    moves = legal_moves(board)
    if depth == 1:
        return len(moves)
    total = 0
    for move in moves:
        board.make_move(move)
        total += perft(board, depth - 1)
        board.unmake_move()
    return total
