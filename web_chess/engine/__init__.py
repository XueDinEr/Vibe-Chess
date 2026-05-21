"""
引擎包
~~~~~~

国际象棋AI引擎，提供局面评估、搜索和AI走法生成。

对外暴露:
    >>> from web_chess.engine import get_ai_move
    >>> move = get_ai_move(board, difficulty=5)

:copyright: (c) 2026
:license: MIT
"""

from .ai import get_ai_move

__all__ = ["get_ai_move"]
