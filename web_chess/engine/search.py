"""
搜索算法模块
~~~~~~~~~~~~

实现国际象棋AI的搜索算法，包括:
- Negamax + Alpha-Beta剪枝
- 走法排序（提高剪枝效率）
- 静态搜索（Quiescence Search，解决水平线效应）
- 迭代加深（Iterative Deepening）
- 时间控制

搜索算法的效率直接影响AI的棋力。
"""

import chess
import time
from typing import Callable, Optional

from .evaluation import PIECE_VALUES, CHECKMATE_SCORE


# ============================================================
# 走法排序
# ============================================================

def _score_move(board: chess.Board, move: chess.Move) -> int:
    """
    对走法进行评分，用于走法排序。

    评分规则：
    1. 吃子走法：按 MVV-LVA（最价值受害者-最廉价攻击者）排序
    2. 升变走法：高优先级
    3. 其他走法：默认分值

    参数:
        board: 当前棋盘
        move: 待评分的走法

    返回:
        走法评分（越高越优先搜索）
    """
    score = 0

    # MVV-LVA 吃子排序
    if board.is_capture(move):
        victim = board.piece_at(move.to_square)
        attacker = board.piece_at(move.from_square)
        if victim is not None and attacker is not None:
            # 受害者价值×10 - 攻击者价值 = 优先吃高价值子，用低价值子吃
            score += PIECE_VALUES.get(victim.piece_type, 0) * 10
            score -= PIECE_VALUES.get(attacker.piece_type, 0)

    # 升变
    if move.promotion is not None:
        score += PIECE_VALUES.get(move.promotion, 0)

    return score


def order_moves(board: chess.Board, moves: list) -> list:
    """
    对走法列表进行排序，提高Alpha-Beta剪枝效率。

    好的排序可以让剪枝更早发生，大幅减少搜索节点数。

    参数:
        board: 当前棋盘
        moves: 待排序的走法列表

    返回:
        排序后的走法列表
    """
    return sorted(moves, key=lambda m: _score_move(board, m), reverse=True)


# ============================================================
# Negamax + Alpha-Beta 剪枝
# ============================================================

def _negamax(
    board: chess.Board,
    depth: int,
    alpha: int,
    beta: int,
    color: int,
    evaluator: Callable,
    start_time: float,
    max_time: float,
    node_count: list,
) -> int:
    """
    Negamax搜索算法（带Alpha-Beta剪枝）。

    这是搜索的核心算法。Negamax是Minimax的变体，利用零和博弈
    性质简化了实现：max(a, b) = -min(-a, -b)。

    参数:
        board: 棋盘状态
        depth: 剩余搜索深度
        alpha: Alpha值（下界）
        beta: Beta值（上界）
        color: 当前走棋方（1=白方，-1=黑方）
        evaluator: 评估函数
        start_time: 开始时间（用于超时检查）
        max_time: 最大搜索时间（秒）
        node_count: 节点计数器（列表引用，便于修改）

    返回:
        最佳评估分数（从当前走棋方角度）
    """
    # 超时检查（每5000个节点检查一次）
    node_count[0] += 1
    if node_count[0] % 5000 == 0:
        if time.time() - start_time > max_time:
            raise TimeoutError("搜索超时")

    # 检查终局
    if board.is_game_over():
        if board.is_checkmate():
            # 将杀：越早将杀分数越高（奖励快速将杀）
            return -CHECKMATE_SCORE + (10 - depth)  # type: ignore  # noqa: F821
        return 0  # 和棋

    # 达到深度限制，返回静态评估
    if depth == 0:
        return color * evaluator(board)

    # 获取并排序走法
    moves = list(board.legal_moves)
    moves = order_moves(board, moves)

    best_value = -10**9

    for move in moves:
        board.push(move)
        try:
            value = -_negamax(board, depth - 1, -beta, -alpha, -color, evaluator, start_time, max_time, node_count)
        finally:
            board.pop()

        if value > best_value:
            best_value = value
        if value > alpha:
            alpha = value
        if alpha >= beta:
            break  # Beta截断

    return best_value


# ============================================================
# 带静态搜索的Negamax
# ============================================================

def _quiescence(
    board: chess.Board,
    alpha: int,
    beta: int,
    color: int,
    evaluator: Callable,
    max_depth: int,
    depth: int = 0,
    start_time: float = 0,
    max_time: float = 10,
    node_count: list = None,
) -> int:
    """
    静态搜索（Quiescence Search）。

    解决"水平线效应"：在达到搜索深度时，如果还有吃子走法，
    继续搜索这些走法，避免错过重要的战术变化。

    参数:
        board: 棋盘状态
        alpha: Alpha值
        beta: Beta值
        color: 当前走棋方
        evaluator: 评估函数
        max_depth: 静态搜索的最大深度
        depth: 当前搜索深度
        start_time: 开始时间
        max_time: 最大搜索时间
        node_count: 节点计数器

    返回:
        评估分数
    """
    if node_count is not None:
        node_count[0] += 1
        if node_count[0] % 5000 == 0:
            if time.time() - start_time > max_time:
                raise TimeoutError("搜索超时")

    if board.is_game_over():
        if board.is_checkmate():
            return -CHECKMATE_SCORE + (10 - depth)  # type: ignore  # noqa: F821
        return 0

    # 当前位置的静态评估（stand pat）
    stand_pat = color * evaluator(board)

    if depth >= max_depth:
        return stand_pat

    # Beta截断
    if stand_pat >= beta:
        return beta

    # 更新Alpha
    if stand_pat > alpha:
        alpha = stand_pat

    # 只搜索吃子和升变走法
    moves = []
    for move in board.legal_moves:
        if board.is_capture(move) or move.promotion is not None:
            moves.append(move)

    moves = order_moves(board, moves)

    for move in moves:
        board.push(move)
        try:
            value = -_quiescence(board, -beta, -alpha, -color, evaluator, max_depth, depth + 1, start_time, max_time, node_count)
        finally:
            board.pop()

        if value >= beta:
            return beta
        if value > alpha:
            alpha = value

    return alpha


def _negamax_with_quiescence(
    board: chess.Board,
    depth: int,
    alpha: int,
    beta: int,
    color: int,
    evaluator: Callable,
    qsearch_depth: int,
    start_time: float,
    max_time: float,
    node_count: list,
) -> int:
    """
    带静态搜索的Negamax + Alpha-Beta搜索。

    在达到深度限制后，不直接返回评估值，而是进入静态搜索
    继续搜索吃子走法，提供更准确的评估。

    参数:
        board: 棋盘状态
        depth: 剩余搜索深度
        alpha: Alpha值
        beta: Beta值
        color: 当前走棋方
        evaluator: 评估函数
        qsearch_depth: 静态搜索深度
        start_time: 开始时间
        max_time: 最大搜索时间
        node_count: 节点计数器

    返回:
        最佳评估分数
    """
    # 超时检查
    node_count[0] += 1
    if node_count[0] % 5000 == 0:
        if time.time() - start_time > max_time:
            raise TimeoutError("搜索超时")

    # 检查终局
    if board.is_game_over():
        if board.is_checkmate():
            return -CHECKMATE_SCORE + (10 - depth)  # type: ignore  # noqa: F821
        return 0

    # 达到深度限制，进入静态搜索
    if depth == 0:
        if qsearch_depth > 0:
            return _quiescence(board, alpha, beta, color, evaluator, qsearch_depth, 0, start_time, max_time, node_count)
        return color * evaluator(board)

    # 获取并排序走法
    moves = list(board.legal_moves)
    moves = order_moves(board, moves)

    best_value = -10**9

    for move in moves:
        board.push(move)
        try:
            value = -_negamax_with_quiescence(
                board, depth - 1, -beta, -alpha, -color,
                evaluator, qsearch_depth, start_time, max_time, node_count,
            )
        finally:
            board.pop()

        if value > best_value:
            best_value = value
        if value > alpha:
            alpha = value
        if alpha >= beta:
            break

    return best_value


# ============================================================
# 根层搜索（返回最佳走法）
# ============================================================

def _alpha_beta_root(
    board: chess.Board,
    depth: int,
    evaluator: Callable,
    qsearch_depth: int = 0,
    start_time: float = 0,
    max_time: float = 10,
) -> tuple:
    """
    Alpha-Beta根层搜索，返回最佳走法及其评分。

    这是搜索入口函数，根层特殊处理以返回走法本身。

    参数:
        board: 棋盘状态
        depth: 搜索深度
        evaluator: 评估函数
        qsearch_depth: 静态搜索深度（0=不启用）
        start_time: 开始时间
        max_time: 最大搜索时间

    返回:
        (最佳走法, 最佳分数) 元组
    """
    color = 1 if board.turn == chess.WHITE else -1
    alpha = -10**9
    beta = 10**9
    best_move = None
    node_count = [0]

    moves = list(board.legal_moves)
    moves = order_moves(board, moves)

    for move in moves:
        board.push(move)

        try:
            if qsearch_depth > 0:
                value = -_negamax_with_quiescence(
                    board, depth - 1, -beta, -alpha, -color,
                    evaluator, qsearch_depth, start_time, max_time, node_count,
                )
            else:
                value = -_negamax(
                    board, depth - 1, -beta, -alpha, -color,
                    evaluator, start_time, max_time, node_count,
                )
        finally:
            board.pop()

        if value > alpha:
            alpha = value
            best_move = move

    return best_move, alpha


# ============================================================
# 迭代加深
# ============================================================

def iterative_deepening(
    board: chess.Board,
    max_depth: int,
    evaluator: Callable,
    qsearch_depth: int = 0,
    max_time: float = 10,
) -> Optional[chess.Move]:
    """
    迭代加深搜索。

    从深度1开始逐步增加搜索深度，每层使用上一层的搜索结果
    作为走法排序参考。这样即使在中途超时，也能返回一个合法走法。

    参数:
        board: 棋盘状态
        max_depth: 最大搜索深度
        evaluator: 评估函数
        qsearch_depth: 静态搜索深度
        max_time: 最大搜索时间（秒）

    返回:
        最佳走法（如果超时则返回已找到的最佳走法）
    """
    start_time = time.time()
    best_move = None

    for depth in range(1, max_depth + 1):
        try:
            move, score = _alpha_beta_root(
                board, depth, evaluator, qsearch_depth, start_time, max_time,
            )
            best_move = move
        except TimeoutError:
            # 超时了，返回当前找到的最佳走法
            break

    return best_move


__all__ = [
    "order_moves",
    "iterative_deepening",
    "_alpha_beta_root",
]
