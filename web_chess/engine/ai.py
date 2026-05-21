"""
AI决策模块
~~~~~~~~~~

协调AI决策，管理1-10级难度配置。

每级的区别：
- 搜索深度
- 评估函数复杂度
- 失误概率（模拟人类错误）
- 随机走法概率
- 是否使用静态搜索
- 是否使用迭代加深
"""

import random
import chess
from typing import Optional

from .search import iterative_deepening, _alpha_beta_root
from .evaluation import evaluate_board, evaluate_board_material, evaluate_board_pst


# ============================================================
# 难度配置
# ============================================================

#: 难度配置表
#: 每级配置包括:
#:   depth: 搜索深度
#:   eval_type: 评估类型（"material", "pst", "full"）
#:   blunder_pct: 失误概率百分比（故意走差棋）
#:   random_pct: 随机走法概率
#:   use_qsearch: 是否使用静态搜索
#:   qsearch_depth: 静态搜索深度
#:   use_iterative: 是否使用迭代加深
#:   max_time: 每步最大搜索时间（秒）
DIFFICULTY_CONFIG = {
    1:  {
        "depth": 1, "eval_type": "material", "blunder_pct": 30, "random_pct": 20,
        "use_qsearch": False, "qsearch_depth": 0, "use_iterative": False, "max_time": 0.5,
    },
    2:  {
        "depth": 1, "eval_type": "material", "blunder_pct": 15, "random_pct": 10,
        "use_qsearch": False, "qsearch_depth": 0, "use_iterative": False, "max_time": 0.5,
    },
    3:  {
        "depth": 2, "eval_type": "pst", "blunder_pct": 10, "random_pct": 0,
        "use_qsearch": False, "qsearch_depth": 0, "use_iterative": False, "max_time": 1.0,
    },
    4:  {
        "depth": 2, "eval_type": "full", "blunder_pct": 5, "random_pct": 0,
        "use_qsearch": True, "qsearch_depth": 2, "use_iterative": False, "max_time": 1.0,
    },
    5:  {
        "depth": 3, "eval_type": "full", "blunder_pct": 2, "random_pct": 0,
        "use_qsearch": True, "qsearch_depth": 2, "use_iterative": False, "max_time": 1.5,
    },
    6:  {
        "depth": 3, "eval_type": "full", "blunder_pct": 0, "random_pct": 0,
        "use_qsearch": True, "qsearch_depth": 3, "use_iterative": False, "max_time": 2.0,
    },
    7:  {
        "depth": 4, "eval_type": "full", "blunder_pct": 0, "random_pct": 0,
        "use_qsearch": True, "qsearch_depth": 3, "use_iterative": False, "max_time": 3.0,
    },
    8:  {
        "depth": 4, "eval_type": "full", "blunder_pct": 0, "random_pct": 0,
        "use_qsearch": True, "qsearch_depth": 3, "use_iterative": True, "max_time": 4.0,
    },
    9:  {
        "depth": 5, "eval_type": "full", "blunder_pct": 0, "random_pct": 0,
        "use_qsearch": True, "qsearch_depth": 4, "use_iterative": True, "max_time": 5.0,
    },
    10: {
        "depth": 6, "eval_type": "full", "blunder_pct": 0, "random_pct": 0,
        "use_qsearch": True, "qsearch_depth": 5, "use_iterative": True, "max_time": 8.0,
    },
}

#: 难度级别的简短描述
DIFFICULTY_DESCRIPTIONS = {
    1: "入门-I",
    2: "入门-II",
    3: "初级-I",
    4: "初级-II",
    5: "中级-I",
    6: "中级-II",
    7: "高级-I",
    8: "高级-II",
    9: "大师-I",
    10: "大师-II",
}


def _get_evaluator(eval_type: str):
    """
    根据评估类型返回对应的评估函数。

    参数:
        eval_type: 评估类型（"material", "pst", "full"）

    返回:
        评估函数
    """
    if eval_type == "material":
        return evaluate_board_material
    elif eval_type == "pst":
        return evaluate_board_pst
    else:
        return evaluate_board


def _pick_blunder(board: chess.Board, best_move: chess.Move) -> chess.Move:
    """
    选择一个"失误"走法（走次优的合法走法）。

    通过给所有合法走法打分，然后从评分较低的走法中随机选一个，
    模拟人类棋手犯的错误。

    参数:
        board: 棋盘状态
        best_move: AI认为的最佳走法

    返回:
        一个次优走法（可能和最佳走法相同）
    """
    moves = list(board.legal_moves)
    if len(moves) <= 1:
        return best_move

    # 快速给走法打分（使用子力评估）
    scored_moves = []
    for move in moves:
        board.push(move)
        score = evaluate_board_material(board)
        board.pop()
        scored_moves.append((score, move))

    # 按分数排序（从低到高）
    scored_moves.sort(key=lambda x: x[0])

    # 从评分最低的1/3走法中随机选一个
    poor_count = max(1, len(scored_moves) // 3)
    poor_moves = [m for _, m in scored_moves[:poor_count]]

    return random.choice(poor_moves)


def get_ai_move(board: chess.Board, difficulty: int = 5) -> Optional[chess.Move]:
    """
    根据指定难度获取AI的最佳走法。

    这是AI模块的主入口函数。

    参数:
        board: 当前棋盘状态
        difficulty: 难度等级（1-10，默认5）

    返回:
        最佳走法（如果无合法走法则返回None）
    """
    # 参数校验
    if difficulty < 1 or difficulty > 10:
        difficulty = 5

    # 检查是否有合法走法
    if board.is_game_over() or board.legal_moves.count() == 0:
        return None

    config = DIFFICULTY_CONFIG[difficulty]

    # ============================================================
    # 随机走法
    # 低难度下有一定概率随机走棋
    # ============================================================
    if config["random_pct"] > 0 and random.randint(1, 100) <= config["random_pct"]:
        moves = list(board.legal_moves)
        return random.choice(moves)

    # ============================================================
    # 搜索最佳走法
    # ============================================================
    evaluator = _get_evaluator(config["eval_type"])

    if config["use_iterative"]:
        # 迭代加深搜索
        best_move = iterative_deepening(
            board,
            max_depth=config["depth"],
            evaluator=evaluator,
            qsearch_depth=config["qsearch_depth"] if config["use_qsearch"] else 0,
            max_time=config["max_time"],
        )
    else:
        # 固定深度搜索
        if config["use_qsearch"]:
            best_move, _ = _alpha_beta_root(
                board,
                depth=config["depth"],
                evaluator=evaluator,
                qsearch_depth=config["qsearch_depth"],
                max_time=config["max_time"],
            )
        else:
            best_move, _ = _alpha_beta_root(
                board,
                depth=config["depth"],
                evaluator=evaluator,
                qsearch_depth=0,
                max_time=config["max_time"],
            )

    if best_move is None:
        moves = list(board.legal_moves)
        return random.choice(moves) if moves else None

    # ============================================================
    # 失误机制
    # 中低难度下有一定概率故意走差棋
    # ============================================================
    if config["blunder_pct"] > 0 and random.randint(1, 100) <= config["blunder_pct"]:
        return _pick_blunder(board, best_move)

    return best_move


__all__ = [
    "get_ai_move",
    "DIFFICULTY_CONFIG",
    "DIFFICULTY_DESCRIPTIONS",
]
