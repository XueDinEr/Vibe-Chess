"""
游戏API路由
~~~~~~~~~~~

Flask蓝图，提供游戏相关的RESTful API端点。

端点:
    POST   /api/game/new              - 创建新游戏
    POST   /api/game/<game_id>/move   - 走棋
    GET    /api/game/<game_id>/state  - 获取状态
    GET    /api/game/<game_id>/moves  - 获取合法走法
    POST   /api/game/<game_id>/resign - 认输
    GET    /api/game/levels           - 获取难度等级列表
"""

from flask import Blueprint, request, jsonify

from ..services.game_manager import (
    game_manager,
    GameNotFoundError,
    InvalidMoveError,
    GameAlreadyFinishedError,
    NotYourTurnError,
)
from ..engine.ai import DIFFICULTY_DESCRIPTIONS

# 创建蓝图
game_bp = Blueprint("game", __name__)


# ============================================================
# 辅助函数
# ============================================================

def _error_response(message: str, status_code: int = 400):
    """
    创建错误响应。

    参数:
        message: 错误消息
        status_code: HTTP状态码

    返回:
        JSON响应元组
    """
    return jsonify({"error": message}), status_code


# ============================================================
# API端点
# ============================================================

@game_bp.route("/new", methods=["POST"])
def create_game():
    """
    创建新游戏。

    请求体（JSON）:
        difficulty: int - AI难度等级（1-10，默认5）
        player_color: str - 玩家颜色（"white"或"black"，默认"white"）

    返回:
        game_id: str - 游戏ID
        state: dict - 初始游戏状态
    """
    data = request.get_json(silent=True) or {}

    try:
        difficulty = int(data.get("difficulty", 5))
    except (ValueError, TypeError):
        difficulty = 5

    player_color = data.get("player_color", "white")
    if player_color not in ("white", "black"):
        player_color = "white"

    result = game_manager.create_game(
        difficulty=difficulty,
        player_color=player_color,
    )

    return jsonify(result), 201


@game_bp.route("/<game_id>/move", methods=["POST"])
def make_move(game_id: str):
    """
    执行玩家走法。

    请求体（JSON）:
        move: str - UCI格式走法（如 "e2e4"）

    返回:
        state: dict - 更新后的游戏状态
        ai_move: str|None - AI的回应走法
    """
    data = request.get_json(silent=True) or {}
    move_uci = data.get("move", "")

    if not move_uci:
        return _error_response("请提供走法", 400)

    try:
        state = game_manager.make_move(game_id, move_uci)
        return jsonify({
            "state": state,
            "ai_move": state.get("last_ai_move"),
        })
    except GameNotFoundError as e:
        return _error_response(str(e), 404)
    except InvalidMoveError as e:
        return _error_response(str(e), 400)
    except GameAlreadyFinishedError as e:
        return _error_response(str(e), 400)
    except NotYourTurnError as e:
        return _error_response(str(e), 400)


@game_bp.route("/<game_id>/state", methods=["GET"])
def get_game_state(game_id: str):
    """
    获取游戏当前状态。

    参数:
        game_id: 游戏ID

    返回:
        游戏状态字典
    """
    try:
        state = game_manager.get_game(game_id)
        return jsonify({"state": state})
    except GameNotFoundError as e:
        return _error_response(str(e), 404)


@game_bp.route("/<game_id>/moves", methods=["GET"])
def get_legal_moves(game_id: str):
    """
    获取当前局面的所有合法走法。

    参数:
        game_id: 游戏ID

    返回:
        moves: list - 合法走法列表（UCI格式）
        fen: str - 当前FEN
        count: int - 合法走法数
    """
    try:
        result = game_manager.get_legal_moves(game_id)
        return jsonify(result)
    except GameNotFoundError as e:
        return _error_response(str(e), 404)


@game_bp.route("/<game_id>/resign", methods=["POST"])
def resign_game(game_id: str):
    """
    玩家认输。

    参数:
        game_id: 游戏ID

    返回:
        更新后的游戏状态
    """
    try:
        state = game_manager.resign_game(game_id)
        return jsonify({"state": state})
    except GameNotFoundError as e:
        return _error_response(str(e), 404)


@game_bp.route("/levels", methods=["GET"])
def get_levels():
    """
    获取所有难度等级列表。

    返回:
        levels: list - 难度等级列表
    """
    levels = []
    for level, desc in DIFFICULTY_DESCRIPTIONS.items():
        levels.append({
            "level": level,
            "name": desc,
        })

    return jsonify({"levels": levels})
