"""
游戏管理器
~~~~~~~~~~

管理游戏生命周期：创建、走棋、状态查询。
是路由层和引擎层之间的业务逻辑层。
"""

import uuid
import chess
from datetime import datetime
from typing import Optional

from ..models.game import GameState, GameStatus, RESULT_NONE
from ..engine import get_ai_move

#: 棋子FEN字符到Unicode符号的映射（仅用于被吃棋子显示）
PIECE_SYMBOL_MAP = {
    "P": "♙", "N": "♘", "B": "♗", "R": "♖", "Q": "♕", "K": "♔",
    "p": "♟", "n": "♞", "b": "♝", "r": "♜", "q": "♛", "k": "♚",
}


# ============================================================
# 自定义异常
# ============================================================

class GameError(Exception):
    """游戏相关的基类异常。"""
    pass


class GameNotFoundError(GameError):
    """游戏未找到异常。"""
    def __init__(self, game_id: str):
        self.game_id = game_id
        super().__init__(f"游戏 {game_id} 未找到")


class InvalidMoveError(GameError):
    """非法走法异常。"""
    def __init__(self, message: str = "非法走法"):
        super().__init__(message)


class GameAlreadyFinishedError(GameError):
    """游戏已结束异常。"""
    def __init__(self, game_id: str):
        self.game_id = game_id
        super().__init__(f"游戏 {game_id} 已结束")


class NotYourTurnError(GameError):
    """不是你的回合异常。"""
    def __init__(self):
        super().__init__("还没到你的回合")


# ============================================================
# 走法转换工具
# ============================================================

def _square_to_algebraic(square: int) -> str:
    """
    将格子索引转换为代数坐标。

    参数:
        square: 格子索引（0-63）

    返回:
        代数坐标字符串（如 "e2", "e4"）
    """
    files = "abcdefgh"
    return files[square % 8] + str(square // 8 + 1)


def _move_to_uci(move: chess.Move) -> str:
    """
    将走法对象转为UCI字符串。

    参数:
        move: 走法对象

    返回:
        UCI格式字符串（如 "e2e4", "e7e8q"）
    """
    return move.uci()


# ============================================================
# 游戏管理器
# ============================================================

class GameManager:
    """
    游戏管理器

    负责：
    - 创建新游戏
    - 处理玩家走棋
    - 触发AI响应
    - 检测终局
    - 管理游戏状态

    游戏数据存储在内存字典中，键为UUID。
    """

    def __init__(self):
        """初始化游戏管理器，创建空的游戏存储。"""
        #: 内存游戏存储 {game_id: GameState}
        self._games: dict[str, GameState] = {}

    def create_game(self, difficulty: int = 5, player_color: str = "white") -> dict:
        """
        创建新游戏。

        参数:
            difficulty: AI难度（1-10）
            player_color: 玩家颜色（"white" 或 "black"）

        返回:
            包含 game_id 和初始状态的字典
        """
        # 参数校验
        if difficulty < 1 or difficulty > 10:
            difficulty = 5

        color_bool = chess.WHITE if player_color == "white" else chess.BLACK

        # 创建游戏状态
        game_state = GameState.create_new(
            difficulty=difficulty,
            player_color=color_bool,
        )

        # 生成唯一ID
        game_id = str(uuid.uuid4())
        self._games[game_id] = game_state

        state = game_state.to_dict()
        state["game_id"] = game_id

        # 如果玩家执黑，AI先走
        if color_bool == chess.BLACK:
            self._make_ai_move(game_id)

        return {"game_id": game_id, "state": self.get_game(game_id)}

    def get_game(self, game_id: str) -> dict:
        """
        获取指定游戏的当前状态。

        参数:
            game_id: 游戏ID

        返回:
            游戏状态字典

        抛出:
            GameNotFoundError: 游戏不存在
        """
        game = self._games.get(game_id)
        if game is None:
            raise GameNotFoundError(game_id)
        return game.to_dict()

    def make_move(self, game_id: str, move_uci: str) -> dict:
        """
        执行玩家走棋并触发AI响应。

        流程：
        1. 验证游戏存在且未结束
        2. 解析并验证走法
        3. 执行走法
        4. 检查是否终局
        5. 如果不是终局，AI走棋
        6. 再次检查是否终局
        7. 返回更新后的状态

        参数:
            game_id: 游戏ID
            move_uci: UCI格式走法（如 "e2e4"）

        返回:
            更新后的游戏状态字典

        抛出:
            GameNotFoundError: 游戏不存在
            GameAlreadyFinishedError: 游戏已结束
            InvalidMoveError: 走法非法
            NotYourTurnError: 不是玩家回合
        """
        game = self._games.get(game_id)
        if game is None:
            raise GameNotFoundError(game_id)

        # 检查游戏是否已结束
        if game.status in GameStatus.TERMINAL_STATUSES:
            raise GameAlreadyFinishedError(game_id)

        # 创建棋盘
        board = chess.Board(game.fen)

        # 校验是否是玩家的回合
        if board.turn != game.player_color:
            raise NotYourTurnError()

        # 解析走法
        try:
            move = chess.Move.from_uci(move_uci)
        except ValueError as e:
            raise InvalidMoveError(f"走法格式错误: {move_uci}") from e

        # 检查走法合法性
        if move not in board.legal_moves:
            raise InvalidMoveError(f"非法走法: {move_uci}")

        # 记录被吃棋子（push之前记录，用FEN字符如 "P","n"）
        captured = board.piece_at(move.to_square)
        captured_fen = captured.symbol() if captured else None

        # 执行玩家走法
        san = board.san(move)
        board.push(move)

        # 更新被吃棋子列表
        if captured_fen:
            if game.player_color == chess.WHITE:
                # 白方吃的子（被吃的黑子，用小写）
                game.captured_by_white.append(captured_fen.lower())
            else:
                # 黑方吃的子（被吃的白子，用大写）
                game.captured_by_black.append(captured_fen.upper())

        # 更新游戏状态（玩家走法）
        game.move_history.append(move_uci)
        game.move_history_san.append(san)
        game.fen = board.fen()
        game.current_turn = board.turn
        game.updated_at = datetime.now().isoformat()

        # 检查终局
        terminal = self._check_game_over(game, board)
        if terminal:
            return game.to_dict()

        # AI走棋
        self._make_ai_move(game_id)

        return game.to_dict()

    def get_legal_moves(self, game_id: str) -> dict:
        """
        获取当前局面的所有合法走法。

        参数:
            game_id: 游戏ID

        返回:
            包含合法走法列表和FEN的字典

        抛出:
            GameNotFoundError: 游戏不存在
        """
        game = self._games.get(game_id)
        if game is None:
            raise GameNotFoundError(game_id)

        board = chess.Board(game.fen)
        moves = [m.uci() for m in board.legal_moves]

        return {
            "moves": moves,
            "fen": game.fen,
            "count": len(moves),
        }

    def _make_ai_move(self, game_id: str):
        """
        内部方法：让AI走一步棋。

        参数:
            game_id: 游戏ID
        """
        game = self._games.get(game_id)
        if game is None:
            return

        board = chess.Board(game.fen)

        # 检查AI是否可以走棋
        if board.is_game_over():
            return

        # 获取AI走法
        ai_move = get_ai_move(board, difficulty=game.difficulty)

        if ai_move is None:
            return

        # 记录被吃棋子（AI吃子）
        ai_captured = board.piece_at(ai_move.to_square)
        ai_captured_fen = ai_captured.symbol() if ai_captured else None

        # 执行AI走法
        san = board.san(ai_move)
        board.push(ai_move)

        # 更新被吃棋子列表
        if ai_captured_fen:
            if game.player_color == chess.WHITE:
                # AI执黑，吃的子是白方的 -> 记录到 captured_by_black（黑方吃的）
                game.captured_by_black.append(ai_captured_fen.upper())
            else:
                # AI执白，吃的子是黑方的 -> 记录到 captured_by_white（白方吃的）
                game.captured_by_white.append(ai_captured_fen.lower())

        # 更新游戏状态
        game.move_history.append(ai_move.uci())
        game.move_history_san.append(san)
        game.fen = board.fen()
        game.current_turn = board.turn
        game.last_ai_move = ai_move.uci()
        game.updated_at = datetime.now().isoformat()

        # 检查终局
        self._check_game_over(game, board)

    def _check_game_over(self, game: GameState, board: chess.Board) -> bool:
        """
        检查并更新游戏终局状态。

        参数:
            game: 游戏状态对象
            board: 棋盘状态

        返回:
            是否终局
        """
        if board.is_checkmate():
            game.status = GameStatus.CHECKMATE
            if board.turn == chess.WHITE:
                # 黑方将杀白方
                game.result = "0-1"
            else:
                game.result = "1-0"
            game.updated_at = datetime.now().isoformat()
            return True

        if board.is_stalemate():
            game.status = GameStatus.STALEMATE
            game.result = "1/2-1/2"
            game.updated_at = datetime.now().isoformat()
            return True

        if board.is_insufficient_material():
            game.status = GameStatus.DRAW_INSUFFICIENT
            game.result = "1/2-1/2"
            game.updated_at = datetime.now().isoformat()
            return True

        if board.can_claim_fifty_moves():
            game.status = GameStatus.DRAW_FIFTY
            game.result = "1/2-1/2"
            game.updated_at = datetime.now().isoformat()
            return True

        if board.is_check():
            game.status = GameStatus.CHECK
        else:
            game.status = GameStatus.ACTIVE

        return False

    def resign_game(self, game_id: str) -> dict:
        """
        玩家认输。

        参数:
            game_id: 游戏ID

        返回:
            更新后的游戏状态
        """
        game = self._games.get(game_id)
        if game is None:
            raise GameNotFoundError(game_id)

        game.status = GameStatus.CHECKMATE
        game.result = "0-1" if game.player_color == chess.WHITE else "1-0"
        game.updated_at = datetime.now().isoformat()

        return game.to_dict()

    def delete_game(self, game_id: str):
        """
        删除游戏。

        参数:
            game_id: 游戏ID
        """
        if game_id in self._games:
            del self._games[game_id]


#: 全局单例（简单应用不需要依赖注入）
game_manager = GameManager()
