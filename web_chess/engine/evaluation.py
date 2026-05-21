"""
局面评估模块
~~~~~~~~~~~~

提供国际象棋局面的静态评估函数，包括:
- 子力评估
- 棋子位置价值（Piece-Square Tables）
- 王安全性
- 兵结构评估
- 游戏阶段检测（开局/中局/残局）

评估值以百分之一兵（centipawn）为单位，正值对白方有利，负值对黑方有利。
"""

import chess

# ============================================================
# 常量定义
# ============================================================

#: 将杀分数（足够大以确保将杀优先于任何子力优势）
CHECKMATE_SCORE = 100000

#: 将杀深度衰减（用于优先选择更快的将杀）
CHECKMATE_DEPTH_BONUS = 100

#: 棋子基础子力价值（单位: centipawn）
PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000,
}

#: 各棋子在游戏阶段中的权重
PHASE_WEIGHTS = {
    chess.PAWN: 0,
    chess.KNIGHT: 1,
    chess.BISHOP: 1,
    chess.ROOK: 2,
    chess.QUEEN: 4,
}

#: 游戏阶段总权重（开局所有非王棋子的权重和）
TOTAL_PHASE = 24  # 4*1 + 4*1 + 4*2 + 2*4 = 24

# ============================================================
# 棋子位置价值表 (Piece-Square Tables)
# ============================================================
# 这些表编码了位置知识：中心格子更有价值，马喜欢前哨，
# 象喜欢长对角线，车喜欢开放线和第七横排等。
# 每张表是64元素数组，索引为square ^ 56（适配黑方视角）。

# 兵的位置价值
PAWN_PST = [
     0,  0,  0,  0,  0,  0,  0,  0,
    50, 50, 50, 50, 50, 50, 50, 50,
    10, 10, 20, 30, 30, 20, 10, 10,
     5,  5, 10, 25, 25, 10,  5,  5,
     0,  0,  0, 20, 20,  0,  0,  0,
     5, -5,-10,  0,  0,-10, -5,  5,
     5, 10, 10,-20,-20, 10, 10,  5,
     0,  0,  0,  0,  0,  0,  0,  0,
]

# 马的位置价值
KNIGHT_PST = [
    -50,-40,-30,-30,-30,-30,-40,-50,
    -40,-20,  0,  0,  0,  0,-20,-40,
    -30,  0, 10, 15, 15, 10,  0,-30,
    -30,  5, 15, 20, 20, 15,  5,-30,
    -30,  0, 15, 20, 20, 15,  0,-30,
    -30,  5, 10, 15, 15, 10,  5,-30,
    -40,-20,  0,  5,  5,  0,-20,-40,
    -50,-40,-30,-30,-30,-30,-40,-50,
]

# 象的位置价值
BISHOP_PST = [
    -20,-10,-10,-10,-10,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5, 10, 10,  5,  0,-10,
    -10,  5,  5, 10, 10,  5,  5,-10,
    -10,  0, 10, 10, 10, 10,  0,-10,
    -10, 10, 10, 10, 10, 10, 10,-10,
    -10,  5,  0,  0,  0,  0,  5,-10,
    -20,-10,-10,-10,-10,-10,-10,-20,
]

# 车的位置价值
ROOK_PST = [
     0,  0,  0,  0,  0,  0,  0,  0,
     5, 10, 10, 10, 10, 10, 10,  5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
    -5,  0,  0,  0,  0,  0,  0, -5,
     0,  0,  0,  5,  5,  0,  0,  0,
]

# 后的位置价值
QUEEN_PST = [
    -20,-10,-10, -5, -5,-10,-10,-20,
    -10,  0,  0,  0,  0,  0,  0,-10,
    -10,  0,  5,  5,  5,  5,  0,-10,
     -5,  0,  5,  5,  5,  5,  0, -5,
      0,  0,  5,  5,  5,  5,  0, -5,
    -10,  5,  5,  5,  5,  5,  0,-10,
    -10,  0,  5,  0,  0,  0,  0,-10,
    -20,-10,-10, -5, -5,-10,-10,-20,
]

# 开局王的位置价值
KING_OPENING_PST = [
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -30,-40,-40,-50,-50,-40,-40,-30,
    -20,-30,-30,-40,-40,-30,-30,-20,
    -10,-20,-20,-20,-20,-20,-20,-10,
     20, 20,  0,  0,  0,  0, 20, 20,
     20, 30, 10,  0,  0, 10, 30, 20,
]

# 残局王的位置价值（王要活跃，向中心靠拢）
KING_ENDGAME_PST = [
    -50,-40,-30,-20,-20,-30,-40,-50,
    -30,-20,-10,  0,  0,-10,-20,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 30, 40, 40, 30,-10,-30,
    -30,-10, 20, 30, 30, 20,-10,-30,
    -30,-30,  0,  0,  0,  0,-30,-30,
    -50,-30,-30,-30,-30,-30,-30,-50,
]

#: 棋子到其位置价值表的映射
PIECE_PST_MAP = {
    chess.PAWN: PAWN_PST,
    chess.KNIGHT: KNIGHT_PST,
    chess.BISHOP: BISHOP_PST,
    chess.ROOK: ROOK_PST,
    chess.QUEEN: QUEEN_PST,
    chess.KING: KING_OPENING_PST,   # 开局王表（默认使用）
}

#: 残局王表
PIECE_PST_ENDGAME_MAP = {
    chess.PAWN: PAWN_PST,
    chess.KNIGHT: KNIGHT_PST,
    chess.BISHOP: BISHOP_PST,
    chess.ROOK: ROOK_PST,
    chess.QUEEN: QUEEN_PST,
    chess.KING: KING_ENDGAME_PST,   # 残局王表
}


def _get_pst_value(piece: chess.Piece, square: int, use_endgame: bool = False) -> int:
    """
    获取指定棋子在指定格子的位置价值。

    参数:
        piece: 棋子对象
        square: 格子索引（0-63）
        use_endgame: 是否使用残局价值表

    返回:
        位置价值（centipawn）
    """
    pst_table = PIECE_PST_ENDGAME_MAP if use_endgame else PIECE_PST_MAP
    pst = pst_table[piece.piece_type]

    # 黑方的棋子在棋盘上是倒过来的，需要翻转索引
    if piece.color == chess.BLACK:
        square = square ^ 56  # 垂直翻转（rank 0 <-> rank 7）

    return pst[square]


def get_game_phase(board: chess.Board) -> int:
    """
    计算当前游戏阶段。

    通过计算剩余非王棋子的权重总和来判断游戏阶段：
    - 接近 TOTAL_PHASE（24）= 开局
    - 接近 0 = 残局

    参数:
        board: 棋盘状态

    返回:
        游戏阶段值（0-24），越大越接近开局
    """
    phase = 0
    for square in chess.SQUARES:
        piece = board.piece_at(square)
        if piece is not None and piece.piece_type != chess.KING:
            phase += PHASE_WEIGHTS.get(piece.piece_type, 0)
    return min(phase, TOTAL_PHASE)


# ============================================================
# 兵结构评估相关
# ============================================================

def _get_pawn_attacks(square: int, color: bool) -> list:
    """
    获取兵在指定格子的攻击目标格子。

    参数:
        square: 兵所在格子
        color: 兵的颜色

    返回:
        被攻击的格子列表
    """
    attacks = []
    rank = square // 8
    file = square % 8

    direction = 1 if color == chess.WHITE else -1
    target_rank = rank + direction

    if 0 <= target_rank < 8:
        for df in [-1, 1]:
            target_file = file + df
            if 0 <= target_file < 8:
                attacks.append(target_rank * 8 + target_file)

    return attacks


def _evaluate_pawn_structure(board: chess.Board) -> int:
    """
    评估兵结构质量。

    评估以下方面：
    1. 叠兵（doubled pawns）：同一列上有多个己方兵 - 惩罚
    2. 孤兵（isolated pawns）：左右列没有己方兵 - 惩罚
    3. 通路兵（passed pawns）：前方没有对方兵阻挡 - 奖励

    参数:
        board: 棋盘状态

    返回:
        兵结构评分（从白方角度）
    """
    score = 0

    for color in [chess.WHITE, chess.BLACK]:
        # 收集该方所有兵的位置
        pawn_squares = list(board.pieces(chess.PAWN, color))

        if not pawn_squares:
            continue

        # 按列统计兵的数量
        files = [sq % 8 for sq in pawn_squares]

        # 叠兵惩罚：每多出一个同列兵 -10
        doubled_penalty = 0
        for f in range(8):
            count = files.count(f)
            if count > 1:
                doubled_penalty += (count - 1) * 10

        # 孤兵惩罚：左右列都没有己方兵 -20
        isolated_penalty = 0
        pawn_files = set(files)
        for f in pawn_files:
            has_neighbor = (f - 1) in pawn_files or (f + 1) in pawn_files
            if not has_neighbor:
                isolated_penalty += 20

        # 通路兵奖励
        passed_bonus = 0
        direction = 1 if color == chess.WHITE else -1
        opponent = chess.BLACK if color == chess.WHITE else chess.WHITE
        opponent_pawn_files = set(sq % 8 for sq in board.pieces(chess.PAWN, opponent))

        for sq in pawn_squares:
            rank = sq // 8
            file = sq % 8
            is_passed = True

            # 检查该列及左右列前方是否有对方兵
            for check_file in [file - 1, file, file + 1]:
                if check_file < 0 or check_file > 7:
                    continue
                if check_file in opponent_pawn_files:
                    # 检查对方兵是否在前方
                    opp_ranks = [
                        opp_sq // 8
                        for opp_sq in board.pieces(chess.PAWN, opponent)
                        if opp_sq % 8 == check_file
                    ]
                    for opp_rank in opp_ranks:
                        if direction == 1 and opp_rank > rank:
                            is_passed = False
                            break
                        elif direction == -1 and opp_rank < rank:
                            is_passed = False
                            break
                    if not is_passed:
                        break

            if is_passed:
                # 通路兵奖励：越靠近底线奖励越高
                if color == chess.WHITE:
                    passed_bonus += 10 + rank * 5
                else:
                    passed_bonus += 10 + (7 - rank) * 5

        # 累加得分（从白方角度）
        if color == chess.WHITE:
            score -= doubled_penalty
            score -= isolated_penalty
            score += passed_bonus
        else:
            score += doubled_penalty
            score += isolated_penalty
            score -= passed_bonus

    return score


# ============================================================
# 主评估函数
# ============================================================

def evaluate_board(board: chess.Board) -> int:
    """
    评估棋盘局面的主函数。

    综合考虑：
    1. 子力（material）- 棋子基础价值
    2. 位置（position）- 棋子位置价值（PST）
    3. 游戏阶段（game phase）- 开局/中局/残局动态插值
    4. 兵结构（pawn structure）- 叠兵、孤兵、通路兵

    参数:
        board: 棋盘状态

    返回:
        评估分数（从白方角度，正值对白方有利）
    """
    # 处理终局
    if board.is_checkmate():
        # 谁被将杀谁输
        return -CHECKMATE_SCORE if board.turn else CHECKMATE_SCORE

    if board.is_stalemate() or board.is_insufficient_material():
        return 0

    # 计算游戏阶段
    phase = get_game_phase(board)

    score = 0

    # 遍历所有格子，累加评估
    for square in chess.SQUARES:
        piece = board.piece_at(square)
        if piece is None:
            continue

        # 子力价值
        material = PIECE_VALUES[piece.piece_type]

        # 位置价值（开局/中局与残局之间插值）
        opening_pst = _get_pst_value(piece, square, use_endgame=False)
        endgame_pst = _get_pst_value(piece, square, use_endgame=True)

        if phase > 0:
            positional = (opening_pst * phase + endgame_pst * (TOTAL_PHASE - phase)) / TOTAL_PHASE
            positional = int(positional)
        else:
            positional = endgame_pst

        total = material + positional

        if piece.color == chess.WHITE:
            score += total
        else:
            score -= total

    # 兵结构评估
    if phase > 8:  # 中局/开局才考虑兵结构
        score += _evaluate_pawn_structure(board)

    return score


def evaluate_board_material(board: chess.Board) -> int:
    """
    简化的评估函数——仅考虑子力（不含位置和兵结构）。

    用于低难度等级（1-2级），计算速度更快。

    参数:
        board: 棋盘状态

    返回:
        子力评估分数（从白方角度）
    """
    if board.is_checkmate():
        return -CHECKMATE_SCORE if board.turn else CHECKMATE_SCORE

    if board.is_stalemate() or board.is_insufficient_material():
        return 0

    score = 0
    for square in chess.SQUARES:
        piece = board.piece_at(square)
        if piece is None:
            continue
        value = PIECE_VALUES[piece.piece_type]
        if piece.color == chess.WHITE:
            score += value
        else:
            score -= value

    return score


def evaluate_board_pst(board: chess.Board) -> int:
    """
    中等评估函数——考虑子力和位置价值（不含兵结构）。

    用于中低难度等级（3-4级）。

    参数:
        board: 棋盘状态

    返回:
        评估分数（从白方角度）
    """
    if board.is_checkmate():
        return -CHECKMATE_SCORE if board.turn else CHECKMATE_SCORE

    if board.is_stalemate() or board.is_insufficient_material():
        return 0

    phase = get_game_phase(board)

    score = 0
    for square in chess.SQUARES:
        piece = board.piece_at(square)
        if piece is None:
            continue

        material = PIECE_VALUES[piece.piece_type]
        opening_pst = _get_pst_value(piece, square, use_endgame=False)
        endgame_pst = _get_pst_value(piece, square, use_endgame=True)

        if phase > 0:
            positional = (opening_pst * phase + endgame_pst * (TOTAL_PHASE - phase)) / TOTAL_PHASE
            positional = int(positional)
        else:
            positional = endgame_pst

        total = material + positional
        if piece.color == chess.WHITE:
            score += total
        else:
            score -= total

    return score
