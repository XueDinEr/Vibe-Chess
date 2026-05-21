"""
游戏数据模型
~~~~~~~~~~~~

定义游戏状态的数据结构，使用dataclass实现轻量级数据模型。
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional
import chess


class GameStatus:
    """游戏状态常量。"""

    ACTIVE = "active"               # 游戏中
    CHECK = "check"                 # 将军
    CHECKMATE = "checkmate"         # 将杀
    STALEMATE = "stalemate"         # 逼和
    DRAW_INSUFFICIENT = "draw_insufficient"  # 子力不足和棋
    DRAW_FIFTY = "draw_fifty"       # 50步规则和棋
    DRAW_REPETITION = "draw_repetition"      # 三次重复和棋

    #: 终局状态集合
    TERMINAL_STATUSES = {
        CHECKMATE, STALEMATE, DRAW_INSUFFICIENT, DRAW_FIFTY, DRAW_REPETITION,
    }


#: 结果表示（国际象棋标准）
RESULT_WHITE_WIN = "1-0"
RESULT_BLACK_WIN = "0-1"
RESULT_DRAW = "1/2-1/2"
RESULT_NONE = "*"


@dataclass
class GameState:
    """
    游戏状态数据类。

    存储一局游戏的所有状态信息，可序列化为字典用于API响应。
    使用FEN字符串作为棋盘的规范表示。
    """

    #: FEN字符串（棋盘状态的规范表示）
    fen: str = chess.STARTING_FEN

    #: 走法历史（UCI格式字符串列表）
    move_history: list = field(default_factory=list)

    #: 走法历史（代数记谱法）
    move_history_san: list = field(default_factory=list)

    #: AI难度等级（1-10）
    difficulty: int = 5

    #: 玩家执棋颜色
    player_color: bool = chess.WHITE

    #: 当前走棋方
    current_turn: bool = chess.WHITE

    #: 游戏状态
    status: str = GameStatus.ACTIVE

    #: 游戏结果（"1-0", "0-1", "1/2-1/2", "*"）
    result: str = RESULT_NONE

    #: 白方被吃掉的棋子
    captured_by_black: list = field(default_factory=list)

    #: 黑方被吃掉的棋子
    captured_by_white: list = field(default_factory=list)

    #: 最后一次AI走法（UCI格式）
    last_ai_move: Optional[str] = None

    #: 创建时间
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    #: 更新时间
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        """
        将游戏状态序列化为字典（用于JSON响应）。

        返回:
            可JSON序列化的字典
        """
        # 使用dataclasses.asdict并排除内部字段
        result = asdict(self)

        # 将枚举/布尔值转为JSON兼容格式
        result["player_color"] = "white" if self.player_color else "black"
        result["current_turn"] = "white" if self.current_turn else "black"

        return result

    @classmethod
    def create_new(cls, difficulty: int = 5, player_color: bool = chess.WHITE) -> "GameState":
        """
        创建新的游戏状态实例。

        参数:
            difficulty: AI难度等级（1-10）
            player_color: 玩家执棋颜色

        返回:
            新的GameState实例
        """
        return cls(
            fen=chess.STARTING_FEN,
            move_history=[],
            move_history_san=[],
            difficulty=difficulty,
            player_color=player_color,
            current_turn=chess.WHITE,
            status=GameStatus.ACTIVE,
            result=RESULT_NONE,
        )
