/**
 * UI管理器模块
 * =============
 *
 * 管理所有非棋盘UI组件：
 * - 难度选择器
 * - 游戏状态显示
 * - 走法历史
 * - 被吃棋子
 * - 游戏控制
 * - 错误提示
 *
 * 依赖: 无
 */

class UIManager {
    /**
     * 初始化UI管理器，缓存DOM引用。
     */
    constructor() {
        // 难度选择
        this.difficultyContainer = document.getElementById("difficulty-selector");
        this.currentDifficulty = 5;

        // 游戏控制
        this.newGameBtn = document.getElementById("new-game-btn");
        this.resignBtn = document.getElementById("resign-btn");
        this.flipBtn = document.getElementById("flip-btn");

        // 状态显示
        this.statusText = document.getElementById("status-text");
        this.statusDetail = document.getElementById("status-detail");

        // AI思考动画
        this.aiThinking = document.getElementById("ai-thinking");

        // 走法历史
        this.moveHistoryEl = document.getElementById("move-history");
        this.moveList = null;
        this.moveCount = 0;

        // 被吃棋子
        this.capturedByBlack = document.getElementById("captured-by-black");
        this.capturedByWhite = document.getElementById("captured-by-white");

        // 当前回合提示
        this.turnIndicator = document.getElementById("turn-indicator");

        // 错误提示
        this.errorToast = document.getElementById("error-toast");
        this._toastTimer = null;
    }

    /**
     * 初始化UI组件（创建难度按钮、绑定事件等）。
     */
    async init() {
        await this._buildDifficultySelector();
        this._setupMoveHistory();
    }

    /**
     * 构建难度等级选择器。
     * 创建1-10级的按钮网格。
     * @private
     */
    async _buildDifficultySelector() {
        const grid = document.createElement("div");
        grid.className = "difficulty-grid";

        const levels = [
            { level: 1, name: "入门Ⅰ" },
            { level: 2, name: "入门Ⅱ" },
            { level: 3, name: "初级Ⅰ" },
            { level: 4, name: "初级Ⅱ" },
            { level: 5, name: "中级Ⅰ" },
            { level: 6, name: "中级Ⅱ" },
            { level: 7, name: "高级Ⅰ" },
            { level: 8, name: "高级Ⅱ" },
            { level: 9, name: "大师Ⅰ" },
            { level: 10, name: "大师Ⅱ" },
        ];

        for (const { level, name } of levels) {
            const btn = document.createElement("button");
            btn.className = `difficulty-btn${level === this.currentDifficulty ? " active" : ""}`;
            btn.dataset.level = level;
            btn.innerHTML = `<span class="level-num">${level}</span><span class="level-name">${name}</span>`;

            btn.addEventListener("click", () => {
                this.difficultyContainer.querySelectorAll(".difficulty-btn").forEach(b => b.classList.remove("active"));
                btn.classList.add("active");
                this.currentDifficulty = level;
            });

            grid.appendChild(btn);
        }

        this.difficultyContainer.appendChild(grid);
    }

    /**
     * 初始化走法历史列表。
     * @private
     */
    _setupMoveHistory() {
        this.moveList = document.createElement("div");
        this.moveList.className = "move-list";
        this.moveHistoryEl.appendChild(this.moveList);
        this.moveCount = 0;
    }

    /**
     * 获取当前选中的难度等级。
     *
     * @returns {number} 1-10
     */
    getSelectedDifficulty() {
        return this.currentDifficulty;
    }

    /**
     * 更新所有UI以匹配游戏状态。
     *
     * @param {Object} state - 游戏状态对象
     */
    updateGameState(state) {
        this.updateStatus(state.status, state.result, state.current_turn);
        this.updateMoveHistory(state.move_history_san || []);
        this.updateCapturedPieces(
            state.captured_by_white || [],   // 白方吃的（黑子）
            state.captured_by_black || [],   // 黑方吃的（白子）
        );
    }

    /**
     * 更新游戏状态显示。
     *
     * @param {string} status - 游戏状态
     * @param {string} result - 游戏结果
     * @param {string} currentTurn - 当前走棋方
     */
    updateStatus(status, result, currentTurn) {
        let text = "";
        let detail = "";
        let className = "status-active";

        // 回合指示
        if (this.turnIndicator) {
            if (status === "active" || status === "check") {
                this.turnIndicator.textContent = currentTurn === "white" ? "⚪ 白方走棋" : "⚫ 黑方走棋";
            }
        }

        switch (status) {
            case "active":
                text = "游戏中";
                break;
            case "check":
                text = "将军!";
                detail = "请应将";
                className = "status-check";
                break;
            case "checkmate":
                if (result === "1-0") {
                    text = "白方胜!";
                    detail = "将杀";
                    className = "status-win";
                } else {
                    text = "黑方胜!";
                    detail = "将杀";
                    className = "status-lose";
                }
                break;
            case "stalemate":
                text = "和棋";
                detail = "逼和";
                className = "status-draw";
                break;
            case "draw_insufficient":
                text = "和棋";
                detail = "子力不足";
                className = "status-draw";
                break;
            case "draw_fifty":
                text = "和棋";
                detail = "50步规则";
                className = "status-draw";
                break;
            default:
                text = status;
        }

        this.statusText.textContent = text;
        this.statusText.className = `status-text ${className}`;
        this.statusDetail.textContent = detail;
    }

    /**
     * 更新走法历史列表。
     *
     * @param {string[]} moves - 代数记谱法走法数组
     */
    updateMoveHistory(moves) {
        if (!this.moveList) return;

        // 只追加新增的走法
        if (moves.length <= this.moveCount) return;

        const newMoves = moves.slice(this.moveCount);

        for (let i = 0; i < newMoves.length; i++) {
            const moveSan = newMoves[i];
            const moveIndex = this.moveCount + i;

            // 每两个走法为一组（白+黑），显示步数
            if (moveIndex % 2 === 0) {
                const numSpan = document.createElement("span");
                numSpan.className = "move-number";
                numSpan.textContent = `${Math.floor(moveIndex / 2) + 1}.`;
                this.moveList.appendChild(numSpan);
            }

            // 走法内容
            const moveSpan = document.createElement("span");
            moveSpan.className = `move-item ${moveIndex % 2 === 0 ? "player-move" : "ai-move"}`;
            moveSpan.textContent = moveSan;
            this.moveList.appendChild(moveSpan);
        }

        this.moveCount = moves.length;

        // 自动滚动到底部
        this.moveHistoryEl.scrollTop = this.moveHistoryEl.scrollHeight;
    }

    /**
     * 更新被吃棋子显示。
     *
     * captured_by_white 存储白方吃的子（黑子，用FEN小写如 "p","n"）
     * captured_by_black 存储黑方吃的子（白子，用FEN大写如 "P","N"）
     *
     * @param {string[]} whiteCaptures - 白方吃的子（黑方棋子，小写FEN）
     * @param {string[]} blackCaptures - 黑方吃的子（白方棋子，大写FEN）
     */
    updateCapturedPieces(whiteCaptures, blackCaptures) {
        // "黑方吃"区域 = 黑方吃了什么 = 被吃的白子 = captured_by_black
        if (this.capturedByBlack) {
            this.capturedByBlack.innerHTML = "";
            for (const piece of blackCaptures) {
                const span = document.createElement("span");
                span.className = "captured-piece piece-white";
                span.textContent = PIECE_UNICODE[piece] || piece;
                this.capturedByBlack.appendChild(span);
            }
        }

        // "白方吃"区域 = 白方吃了什么 = 被吃的黑子 = captured_by_white
        if (this.capturedByWhite) {
            this.capturedByWhite.innerHTML = "";
            for (const piece of whiteCaptures) {
                const span = document.createElement("span");
                span.className = "captured-piece piece-black";
                span.textContent = PIECE_UNICODE[piece] || piece;
                this.capturedByWhite.appendChild(span);
            }
        }
    }

    /**
     * 显示/隐藏AI思考动画。
     *
     * @param {boolean} loading - 是否正在加载
     */
    setLoading(loading) {
        if (this.aiThinking) {
            this.aiThinking.classList.toggle("visible", loading);
        }
    }

    /**
     * 显示错误提示（3秒后自动消失）。
     *
     * @param {string} message - 错误消息
     */
    showError(message) {
        if (!this.errorToast) return;

        this.errorToast.textContent = message;
        this.errorToast.classList.add("visible");

        clearTimeout(this._toastTimer);
        this._toastTimer = setTimeout(() => {
            this.errorToast.classList.remove("visible");
        }, 3000);
    }

    /**
     * 重置UI到初始状态（开始新游戏时调用）。
     */
    reset() {
        // 清空走法历史
        if (this.moveList) {
            this.moveList.innerHTML = "";
        }
        this.moveCount = 0;

        // 清空被吃棋子
        if (this.capturedByBlack) this.capturedByBlack.innerHTML = "";
        if (this.capturedByWhite) this.capturedByWhite.innerHTML = "";

        // 重置状态
        this.updateStatus("active", "*", "white");

        // 隐藏AI思考动画
        this.setLoading(false);

        if (this.turnIndicator) {
            this.turnIndicator.textContent = "⚪ 白方走棋";
        }
    }
}
