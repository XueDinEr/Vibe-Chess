/**
 * 应用主控模块
 * =============
 *
 * 连接棋盘、UI和API，管理整体游戏逻辑。
 *
 * 依赖: api.js, board.js, ui.js
 */

class ChessApp {
    /**
     * 初始化应用。
     */
    constructor() {
        /** @type {string|null} 当前游戏ID */
        this.gameId = null;

        /** @type {string} 玩家颜色 */
        this.playerColor = "white";

        /** @type {boolean} AI是否正在思考 */
        this.isAiThinking = false;

        /** @type {boolean} 游戏是否已结束 */
        this.isGameOver = false;

        /** @type {string|null} 上一次FEN（用于回滚） */
        this._lastFen = null;

        // 初始化各模块
        /** @type {ChessBoard} */
        this.board = new ChessBoard("board", {
            onMove: (from, to) => this._onBoardInteraction(from, to),
        });

        /** @type {UIManager} */
        this.ui = new UIManager();

        // 启动应用
        this._init();
    }

    /**
     * 异步初始化。
     * @private
     */
    async _init() {
        // 初始化UI
        await this.ui.init();

        // 绑定事件
        this.ui.newGameBtn.addEventListener("click", () => this.startNewGame());
        this.ui.resignBtn.addEventListener("click", () => this._resign());

        // 开始第一局
        await this.startNewGame();
    }

    /**
     * 开始新游戏。
     */
    async startNewGame() {
        this.isAiThinking = false;
        this.isGameOver = false;

        // 重置UI
        this.ui.reset();
        this.board.clearHighlights();
        this.board.setInteractive(false);

        try {
            const difficulty = this.ui.getSelectedDifficulty();
            const result = await ChessAPI.newGame(difficulty, this.playerColor);

            this.gameId = result.game_id;

            // 应用初始状态
            this._applyGameState(result.state);

            this.board.setInteractive(true);
        } catch (err) {
            this.ui.showError("创建游戏失败: " + err.message);
            this.board.setInteractive(true);
        }
    }

    /**
     * 处理棋盘交互事件。
     *
     * @param {string} from - 来源格UCI
     * @param {string|null} to - 目标格UCI（null表示仅选中）
     * @private
     */
    async _onBoardInteraction(from, to) {
        if (this.isAiThinking || this.isGameOver) return;

        if (to === null) {
            // 仅选中棋子，查询并显示合法走法
            await this._showLegalMoves(from);
            return;
        }

        // 执行走棋
        await this._playerMove(from, to);
    }

    /**
     * 显示指定格子上棋子的合法走法。
     *
     * @param {string} from - 来源格UCI
     * @private
     */
    async _showLegalMoves(from) {
        if (!this.gameId) return;

        try {
            const result = await ChessAPI.getLegalMoves(this.gameId);
            const moves = result.moves || [];

            // 过滤出来源于指定格子的走法
            const filteredMoves = moves.filter(m => m.startsWith(from));
            if (filteredMoves.length > 0) {
                this.board.showLegalMoves(filteredMoves);
            }
        } catch (err) {
            // 静默失败
        }
    }

    /**
     * 处理玩家走棋——在棋盘上先显示玩家的走法，再异步等待AI响应。
     *
     * @param {string} from - 来源格UCI
     * @param {string} to - 目标格UCI
     * @private
     */
    async _playerMove(from, to) {
        if (!this.gameId || this.isAiThinking || this.isGameOver) return;

        // 处理兵升变：默认升变为后
        let moveUci = `${from}${to}`;
        const piece = this.board.getPieceAt(this.board._uciToIndex(from));

        if (piece === "♙" && to[1] === "8") {
            moveUci = `${from}${to}q`;
        } else if (piece === "♟" && to[1] === "1") {
            moveUci = `${from}${to}q`;
        }

        // ============================================================
        // 立即在棋盘上显示玩家的走法（不等AI响应），提升流畅感
        // ============================================================
        this.board.movePiece(from, to);
        this.board.clearHighlights();
        this.board.highlightLastMove(from, to);

        this.isAiThinking = true;
        this.board.setInteractive(false);
        this.ui.setLoading(true);

        try {
            const result = await ChessAPI.makeMove(this.gameId, moveUci);
            // 以服务端返回的完整状态为准（包含AI走法），覆盖本地预览
            this._applyGameState(result.state);

            if (result.state.status !== "active" && result.state.status !== "check") {
                this.isGameOver = true;
            }

            // 额外高亮AI的最后一步（_applyGameState已做一次，这里加动画延迟）
            if (result.ai_move && result.ai_move.length >= 4) {
                const aiFrom = result.ai_move.substring(0, 2);
                const aiTo = result.ai_move.substring(2, 4);
                setTimeout(() => {
                    this.board.highlightLastMove(aiFrom, aiTo);
                }, 80);
            }
        } catch (err) {
            this.ui.showError("走棋失败: " + err.message);
            // 服务端拒绝：回滚到上一步FEN
            if (this._lastFen) {
                this.board.setPosition(this._lastFen);
            }
        } finally {
            this.isAiThinking = false;
            this.ui.setLoading(false);

            if (!this.isGameOver) {
                this.board.setInteractive(true);
            }
        }
    }

    /**
     * 应用游戏状态到棋盘和UI。
     *
     * @param {Object} state - 游戏状态对象
     */
    _applyGameState(state) {
        if (!state) return;

        // 保存当前FEN用于回滚
        this._lastFen = state.fen;

        // 更新棋盘
        this.board.setPosition(state.fen);
        this.board.clearHighlights();

        // 高亮最后一步走法
        const moveHistory = state.move_history || [];
        if (moveHistory.length > 0) {
            const lastMove = moveHistory[moveHistory.length - 1];
            if (lastMove && lastMove.length >= 4) {
                const fromSq = lastMove.substring(0, 2);
                const toSq = lastMove.substring(2, 4);
                this.board.highlightLastMove(fromSq, toSq);
            }
        }

        // 更新UI
        this.ui.updateGameState(state);

        // 更新游戏结束状态
        const terminalStatuses = ["checkmate", "stalemate", "draw_insufficient", "draw_fifty", "draw_repetition"];
        if (terminalStatuses.includes(state.status)) {
            this.isGameOver = true;
            this.board.setInteractive(false);
        }
    }

    /**
     * 玩家认输。即使游戏已结束也可调用（直接开始新游戏）。
     * @private
     */
    async _resign() {
        if (!this.gameId) return;

        // 游戏已结束时直接开始新局，无需确认
        if (this.isGameOver) {
            await this.startNewGame();
            return;
        }

        if (!confirm("确定要认输吗？")) return;

        try {
            const result = await ChessAPI.resign(this.gameId);
            this._applyGameState(result.state);
            this.isGameOver = true;
            this.board.setInteractive(false);
        } catch (err) {
            // 如果认输API失败（如游戏已不可认输），直接开始新局
            this.ui.showError("认输失败，开始新游戏: " + err.message);
            await this.startNewGame();
        }
    }
}

// ============================================================
// 启动应用
// ============================================================

/**
 * 当DOM加载完成后启动应用。
 */
document.addEventListener("DOMContentLoaded", () => {
    new ChessApp();
});
