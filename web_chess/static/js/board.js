/**
 * 棋盘渲染模块
 * =============
 *
 * 使用纯DOM操作渲染国际象棋棋盘。
 * 支持点击走棋、高亮显示、棋子动画。
 *
 * 依赖: 无
 */

/**
 * 棋子Unicode字符映射表。
 * 键为FEN中的棋子字符，值为显示的Unicode字符。
 * @type {Object<string, string>}
 */
const PIECE_UNICODE = {
    "K": "♔",  // ♔ 白王
    "Q": "♕",  // ♕ 白后
    "R": "♖",  // ♖ 白车
    "B": "♗",  // ♗ 白象
    "N": "♘",  // ♘ 白马
    "P": "♙",  // ♙ 白兵
    "k": "♚",  // ♚ 黑王
    "q": "♛",  // ♛ 黑后
    "r": "♜",  // ♜ 黑车
    "b": "♝",  // ♝ 黑象
    "n": "♞",  // ♞ 黑马
    "p": "♟",  // ♟ 黑兵
};

/**
 * 棋盘类 - 负责渲染和交互。
 */
class ChessBoard {
    /**
     * @param {string|HTMLElement} container - 棋盘容器元素或其ID
     * @param {Object} [options={}] - 配置选项
     * @param {Function} [options.onMove] - 走棋回调 (from, to) => void
     * @param {string} [options.orientation="white"] - 棋盘朝向
     */
    constructor(container, options = {}) {
        /** @type {HTMLElement} */
        this.container = typeof container === "string"
            ? document.getElementById(container)
            : container;

        /** @type {Function|undefined} */
        this.onMove = options.onMove || null;

        /** @type {string} */
        this.orientation = options.orientation || "white";

        /** @type {HTMLElement[]} 64个格子元素 */
        this.squareElements = [];

        /** @type {number|null} 当前选中的格子索引 */
        this.selectedSquare = null;

        /** @type {string[]} 当前高亮的合法走法目标 */
        this.legalMoveTargets = [];

        /** @type {boolean} 是否启用交互 */
        this.interactive = true;

        /** @type {string|null} 来源格（用于拖动） */
        this.dragFrom = null;

        // 初始化渲染
        this._createBoard();
    }

    /**
     * 创建棋盘DOM结构。
     * 生成8x8网格，设置颜色和坐标标签。
     * @private
     */
    _createBoard() {
        this.container.innerHTML = "";
        this.squareElements = [];

        for (let rank = 7; rank >= 0; rank--) {
            for (let file = 0; file < 8; file++) {
                const squareIndex = rank * 8 + file;
                const isLight = (rank + file) % 2 === 0;

                const square = document.createElement("div");
                square.className = `square ${isLight ? "light" : "dark"}`;
                square.dataset.square = squareIndex;

                // 列坐标（a-h）
                if (rank === 0) {
                    const label = document.createElement("span");
                    label.className = "coord-label coord-file";
                    label.textContent = "abcdefgh"[file];
                    square.appendChild(label);
                }

                // 行坐标（1-8）
                if (file === 7) {
                    const label = document.createElement("span");
                    label.className = "coord-label coord-rank";
                    label.textContent = rank + 1;
                    square.appendChild(label);
                }

                // 点击事件
                square.addEventListener("click", () => this._onSquareClick(squareIndex));

                this.container.appendChild(square);
                this.squareElements[squareIndex] = square;
            }
        }
    }

    /**
     * 根据FEN字符串设置棋盘上的棋子位置。
     *
     * @param {string} fen - FEN格式的棋盘状态字符串
     */
    setPosition(fen) {
        // 清除所有棋子
        this.squareElements.forEach(sq => {
            const piece = sq.querySelector(".piece");
            if (piece) piece.remove();
        });

        // 解析FEN的棋盘部分（第一个空格前的部分）
        const boardPart = fen.split(" ")[0];
        if (!boardPart) return;

        const rows = boardPart.split("/");
        let squareIndex = 56; // a8 (从第8行开始)

        for (const row of rows) {
            let file = 0;
            for (const char of row) {
                if (char >= "1" && char <= "8") {
                    // 数字表示连续的空格
                    file += parseInt(char, 10);
                    squareIndex += parseInt(char, 10);
                } else {
                    // 棋子字符
                    const pieceChar = char;
                    const unicode = PIECE_UNICODE[pieceChar];
                    if (unicode) {
                        const pieceElem = document.createElement("span");
                        pieceElem.className = `piece ${
                            pieceChar === pieceChar.toUpperCase()
                                ? "piece-white" : "piece-black"
                        }`;
                        pieceElem.textContent = unicode;
                        this.squareElements[squareIndex].appendChild(pieceElem);
                    }
                    file++;
                    squareIndex++;
                }
            }
            squareIndex -= 16; // 移到下一行
        }
    }

    /**
     * 在棋盘上直接移动一个棋子（不经过API，仅前端本地预览）。
     * 用于在AI思考前立即显示玩家的走法，提升流畅感。
     *
     * @param {string} fromUci - 来源格（如 "e2"）
     * @param {string} toUci - 目标格（如 "e4"）
     */
    movePiece(fromUci, toUci) {
        const fromIdx = this._uciToIndex(fromUci);
        const toIdx = this._uciToIndex(toUci);
        if (fromIdx === -1 || toIdx === -1) return;

        const fromSquare = this.squareElements[fromIdx];
        const toSquare = this.squareElements[toIdx];

        // 获取来源格上的棋子
        const piece = fromSquare.querySelector(".piece");
        if (!piece) return;

        // 移除目标格上的原有棋子（吃子）
        const targetPiece = toSquare.querySelector(".piece");
        if (targetPiece) targetPiece.remove();

        // 移动棋子DOM元素
        fromSquare.removeChild(piece);
        toSquare.appendChild(piece);
    }

    /**
     * 清除所有高亮。
     */
    clearHighlights() {
        this.squareElements.forEach(sq => {
            sq.classList.remove(
                "highlight-last",
                "highlight-selected",
                "highlight-check",
                "highlight-premove",
            );
            const indicators = sq.querySelectorAll(".legal-move-indicator, .legal-capture-indicator");
            indicators.forEach(el => el.remove());
        });
        this.selectedSquare = null;
        this.legalMoveTargets = [];
    }

    /**
     * 高亮最后一步走法的起始和目标格子。
     *
     * @param {string} fromUci - 起始格UCI（如 "e2"）
     * @param {string} toUci - 目标格UCI（如 "e4"）
     */
    highlightLastMove(fromUci, toUci) {
        if (fromUci) {
            const fromIdx = this._uciToIndex(fromUci);
            if (fromIdx !== -1) {
                this.squareElements[fromIdx].classList.add("highlight-last");
            }
        }
        if (toUci) {
            const toIdx = this._uciToIndex(toUci);
            if (toIdx !== -1) {
                this.squareElements[toIdx].classList.add("highlight-last");
            }
        }
    }

    /**
     * 高亮被将军的王的格子。
     *
     * @param {string} kingSquare - 王所在格子的UCI坐标
     */
    highlightCheck(kingSquare) {
        if (!kingSquare) return;
        const idx = this._uciToIndex(kingSquare);
        if (idx !== -1) {
            this.squareElements[idx].classList.add("highlight-check");
        }
    }

    /**
     * 高亮合法走法目标格。
     *
     * @param {string[]} moveUcis - UCI走法字符串数组
     */
    showLegalMoves(moveUcis) {
        this.legalMoveTargets = [];

        // 去重目标格子
        const targets = new Set();
        for (const moveUci of moveUcis) {
            const toSq = moveUci.substring(2, 4);
            targets.add(toSq);
        }

        for (const target of targets) {
            const idx = this._uciToIndex(target);
            if (idx === -1) continue;

            this.legalMoveTargets.push(target);
            const square = this.squareElements[idx];

            // 检查目标格是否有棋子（吃子走法用环形指示器）
            const hasPiece = square.querySelector(".piece") !== null;
            const indicator = document.createElement("div");
            indicator.className = hasPiece
                ? "legal-capture-indicator"
                : "legal-move-indicator";
            square.appendChild(indicator);
        }
    }

    /**
     * 选中一个格子。
     *
     * @param {number} squareIndex - 格子索引
     */
    selectSquare(squareIndex) {
        if (!this.interactive) return;

        this.squareElements[squareIndex].classList.add("highlight-selected");
        this.selectedSquare = squareIndex;
    }

    /**
     * 设置棋盘朝向。
     *
     * @param {string} orientation - "white" 或 "black"
     */
    setOrientation(orientation) {
        // 目前仅支持白方视角
        this.orientation = orientation;
    }

    /**
     * 启用/禁用交互。
     *
     * @param {boolean} enabled
     */
    setInteractive(enabled) {
        this.interactive = enabled;
    }

    /**
     * 获取指定格子上的棋子字符。
     *
     * @param {number} squareIndex - 格子索引
     * @returns {string|null} 棋子字符，若无棋子则返回null
     */
    getPieceAt(squareIndex) {
        const piece = this.squareElements[squareIndex].querySelector(".piece");
        return piece ? piece.textContent : null;
    }

    /**
     * 获取棋盘上所有棋子的FEN格式表示。
     *
     * @returns {string} FEN棋盘部分字符串
     */
    getBoardFen() {
        let fen = "";
        for (let rank = 7; rank >= 0; rank--) {
            let emptyCount = 0;
            for (let file = 0; file < 8; file++) {
                const idx = rank * 8 + file;
                const piece = this.squareElements[idx].querySelector(".piece");
                if (piece) {
                    if (emptyCount > 0) {
                        fen += emptyCount;
                        emptyCount = 0;
                    }
                    // 反查Unicode到FEN字符
                    const unicode = piece.textContent;
                    for (const [key, val] of Object.entries(PIECE_UNICODE)) {
                        if (val === unicode) {
                            fen += key;
                            break;
                        }
                    }
                } else {
                    emptyCount++;
                }
            }
            if (emptyCount > 0) fen += emptyCount;
            if (rank > 0) fen += "/";
        }
        return fen;
    }

    /**
     * 处理格子点击事件。
     * 实现点击走棋逻辑：
     * 1. 点击己方棋子 -> 选中并显示合法走法
     * 2. 点击合法走法目标 -> 触发走棋回调
     * 3. 点击空白或对方棋子（非合法目标）-> 取消选中
     *
     * @param {number} squareIndex - 被点击的格子索引
     * @private
     */
    _onSquareClick(squareIndex) {
        if (!this.interactive) return;

        const square = this.squareElements[squareIndex];
        const piece = square.querySelector(".piece");
        const squareUci = this._indexToUci(squareIndex);

        // 如果已有选中的棋子
        if (this.selectedSquare !== null) {
            const fromUci = this._indexToUci(this.selectedSquare);

            // 如果点击的是合法走法目标 -> 走棋
            if (this.legalMoveTargets.includes(squareUci)) {
                this.onMove && this.onMove(fromUci, squareUci);
                return;
            }

            // 如果点击的是己方另一个棋子 -> 切换选中
            if (piece && this._isPlayerPiece(piece)) {
                this.clearHighlights();
                this.selectSquare(squareIndex);

                // 触发合法走法查询（由app.js处理），传入新选中的格子
                this.onMove && this.onMove(squareUci, null);
                return;
            }

            // 点击非法目标 -> 取消选中
            this.clearHighlights();
            return;
        }

        // 没有选中的棋子，点击己方棋子 -> 选中
        if (piece && this._isPlayerPiece(piece)) {
            this.selectSquare(squareIndex);
            // 通知app需要加载合法走法
            const fromUci = this._indexToUci(squareIndex);
            this.onMove && this.onMove(fromUci, null);
        }
    }

    /**
     * 判断棋子是否属于当前玩家（白色棋子为玩家方）。
     *
     * @param {HTMLElement} pieceElement - 棋子DOM元素
     * @returns {boolean}
     * @private
     */
    _isPlayerPiece(pieceElement) {
        // 目前玩家执白，白棋可点击
        return pieceElement.classList.contains("piece-white");
    }

    /**
     * 将UCI坐标转为格子索引。
     *
     * @param {string} uci - 如 "e2", "a1", "h8"
     * @returns {number} 格子索引（0-63），无效返回-1
     * @private
     */
    _uciToIndex(uci) {
        if (!uci || uci.length < 2) return -1;
        const file = uci.charCodeAt(0) - 97; // 'a' = 97
        const rank = parseInt(uci[1], 10) - 1;
        if (file < 0 || file > 7 || rank < 0 || rank > 7) return -1;
        return rank * 8 + file;
    }

    /**
     * 将格子索引转为UCI坐标。
     *
     * @param {number} index - 格子索引（0-63）
     * @returns {string} 如 "e2"
     * @private
     */
    _indexToUci(index) {
        const file = index % 8;
        const rank = Math.floor(index / 8);
        return "abcdefgh"[file] + (rank + 1);
    }
}
