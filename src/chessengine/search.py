"""Negamax search with alpha-beta pruning, quiescence, a Zobrist
transposition table, iterative deepening and MVV-LVA + killer/history
move ordering.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .board import Board, Move
from .evaluate import VALUES, evaluate
from .movegen import game_result, in_check, legal_captures, legal_moves

MATE = 100_000
_INF = 10 * MATE
_EXACT, _LOWER, _UPPER = 0, 1, 2


@dataclass
class SearchResult:
    best_move: Move | None
    score: int  # centipawns from the side to move's perspective
    depth: int
    nodes: int
    mate_in: int | None = None  # moves to mate for the side to move, if forced


@dataclass
class _TTEntry:
    depth: int
    score: int
    flag: int
    best_move: str | None = None


@dataclass
class Searcher:
    tt: dict[int, _TTEntry] = field(default_factory=dict)
    killers: dict[int, list[str]] = field(default_factory=dict)
    history: dict[str, int] = field(default_factory=dict)
    nodes: int = 0

    # ------------------------------------------------------------- ordering
    def _order(self, moves: list[Move], ply: int, tt_move: str | None) -> list[Move]:
        killers = self.killers.get(ply, [])

        def score(move: Move) -> int:
            uci = move.uci()
            if uci == tt_move:
                return 10_000_000
            if move.captured is not None or move.is_en_passant:
                victim = move.captured or "P"
                return 1_000_000 + VALUES[victim.upper()] * 10
            if move.promotion:
                return 900_000 + VALUES[move.promotion]
            if uci in killers:
                return 500_000
            return self.history.get(uci, 0)

        return sorted(moves, key=score, reverse=True)

    def _record_cutoff(self, move: Move, ply: int, depth: int) -> None:
        if move.captured is None and not move.is_en_passant and not move.promotion:
            slot = self.killers.setdefault(ply, [])
            uci = move.uci()
            if uci not in slot:
                slot.insert(0, uci)
                del slot[2:]
            self.history[uci] = self.history.get(uci, 0) + depth * depth

    # ------------------------------------------------------------ quiescence
    def _quiescence(self, board: Board, alpha: int, beta: int, ply: int) -> int:
        self.nodes += 1
        if in_check(board, board.turn):
            # No stand-pat while in check: every legal evasion must be
            # searched, and having none is checkmate, not a quiet score.
            evasions = legal_moves(board)
            if not evasions:
                return -MATE + ply
            for move in self._order(evasions, ply, None):
                board.make_move(move)
                score = -self._quiescence(board, -beta, -alpha, ply + 1)
                board.unmake_move()
                if score >= beta:
                    return beta
                if score > alpha:
                    alpha = score
            return alpha
        stand_pat = evaluate(board) if board.turn == "w" else -evaluate(board)
        if stand_pat >= beta:
            return beta
        if stand_pat > alpha:
            alpha = stand_pat
        for move in self._order(legal_captures(board), ply, None):
            board.make_move(move)
            score = -self._quiescence(board, -beta, -alpha, ply + 1)
            board.unmake_move()
            if score >= beta:
                return beta
            if score > alpha:
                alpha = score
        return alpha

    # ---------------------------------------------------------------- negamax
    def _negamax(
        self, board: Board, depth: int, alpha: int, beta: int, ply: int
    ) -> int:
        if depth <= 0:
            return self._quiescence(board, alpha, beta, ply)
        self.nodes += 1

        tt_entry = self.tt.get(board.zobrist)
        tt_move = tt_entry.best_move if tt_entry else None
        if tt_entry and tt_entry.depth >= depth and ply > 0:
            if tt_entry.flag == _EXACT:
                return tt_entry.score
            if tt_entry.flag == _LOWER:
                alpha = max(alpha, tt_entry.score)
            elif tt_entry.flag == _UPPER:
                beta = min(beta, tt_entry.score)
            if alpha >= beta:
                return tt_entry.score

        moves = legal_moves(board)
        if not moves:
            return -MATE + ply if in_check(board, board.turn) else 0
        if board.halfmove >= 100 or board.hash_history.count(board.zobrist) >= 3:
            return 0

        alpha_orig = alpha
        best_move = None
        for move in self._order(moves, ply, tt_move):
            board.make_move(move)
            score = -self._negamax(board, depth - 1, -beta, -alpha, ply + 1)
            board.unmake_move()
            if score > alpha:
                alpha = score
                best_move = move
            if alpha >= beta:
                self._record_cutoff(move, ply, depth)
                break

        if alpha <= alpha_orig:
            flag = _UPPER
        elif alpha >= beta:
            flag = _LOWER
        else:
            flag = _EXACT
        self.tt[board.zobrist] = _TTEntry(
            depth=depth,
            score=alpha,
            flag=flag,
            best_move=best_move.uci() if best_move else None,
        )
        return alpha

    def search(self, board: Board, max_depth: int = 3) -> SearchResult:
        if max_depth < 1:
            raise ValueError("max_depth must be >= 1")
        result = game_result(board)
        moves = legal_moves(board)
        if result is not None or not moves:
            score = 0
            if result in ("1-0", "0-1"):
                score = -MATE  # side to move is checkmated
            return SearchResult(None, score, 0, 0)

        self.nodes = 0
        best_move, best_score = moves[0], -_INF
        for depth in range(1, max_depth + 1):
            alpha = -_INF
            cur_best, cur_score = best_move, -_INF
            tt_entry = self.tt.get(board.zobrist)
            ordered = self._order(
                moves, 0, tt_entry.best_move if tt_entry else best_move.uci()
            )
            for move in ordered:
                board.make_move(move)
                score = -self._negamax(board, depth - 1, -_INF, -alpha, 1)
                board.unmake_move()
                if score > cur_score:
                    cur_best, cur_score = move, score
                if score > alpha:
                    alpha = score
            best_move, best_score = cur_best, cur_score
            if abs(best_score) > MATE - 1000:
                break  # forced mate found; deeper search cannot improve it

        mate_in = None
        if best_score > MATE - 1000:
            mate_in = (MATE - best_score + 1) // 2
        return SearchResult(best_move, best_score, max_depth, self.nodes, mate_in)


def minimax(board: Board, depth: int) -> int:
    """Plain minimax (no pruning, no quiescence) — a correctness oracle.

    Returns the score from the side to move's perspective at the root.
    Used by the tests to prove alpha-beta returns the same value.
    """
    if depth == 0:
        return evaluate(board) if board.turn == "w" else -evaluate(board)
    moves = legal_moves(board)
    if not moves:
        return -MATE if in_check(board, board.turn) else 0
    best = -_INF
    for move in moves:
        board.make_move(move)
        score = -minimax(board, depth - 1)
        board.unmake_move()
        best = max(best, score)
    return best


def find_mate(board: Board, max_moves: int) -> SearchResult | None:
    """Search for a forced mate within ``max_moves`` moves for the mover."""
    if max_moves < 1:
        raise ValueError("max_moves must be >= 1")
    result = Searcher().search(board, max_depth=2 * max_moves - 1)
    if result.mate_in is not None and result.mate_in <= max_moves:
        return result
    return None
