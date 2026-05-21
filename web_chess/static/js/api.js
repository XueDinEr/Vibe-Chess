/**
 * API 客户端模块
 * ===============
 *
 * 封装与后端Flask API的所有HTTP通信。
 * 所有方法返回Promise，便于异步调用。
 *
 * 依赖: 无
 */

const ChessAPI = {
    /**
     * RESTful API基础路径。
     * @type {string}
     */
    BASE_URL: "/api/game",

    /**
     * 通用请求方法。
     *
     * @param {string} endpoint - API端点路径
     * @param {string} [method="GET"] - HTTP方法
     * @param {Object} [body=null] - 请求体（将自动转为JSON）
     * @returns {Promise<Object>} 解析后的JSON响应
     */
    async _request(endpoint, method = "GET", body = null) {
        const options = {
            method,
            headers: {
                "Content-Type": "application/json",
            },
        };

        if (body !== null) {
            options.body = JSON.stringify(body);
        }

        const response = await fetch(`${this.BASE_URL}${endpoint}`, options);

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || `HTTP ${response.status}`);
        }

        return data;
    },

    /**
     * 创建新游戏。
     *
     * @param {number} [difficulty=5] - AI难度（1-10）
     * @param {string} [playerColor="white"] - 玩家颜色
     * @returns {Promise<Object>} { game_id, state }
     */
    async newGame(difficulty = 5, playerColor = "white") {
        return this._request("/new", "POST", {
            difficulty,
            player_color: playerColor,
        });
    },

    /**
     * 执行走棋。
     *
     * @param {string} gameId - 游戏ID
     * @param {string} moveUci - UCI格式走法（如 "e2e4"）
     * @returns {Promise<Object>} { state, ai_move }
     */
    async makeMove(gameId, moveUci) {
        return this._request(`/${gameId}/move`, "POST", {
            move: moveUci,
        });
    },

    /**
     * 获取游戏状态。
     *
     * @param {string} gameId - 游戏ID
     * @returns {Promise<Object>} { state }
     */
    async getGameState(gameId) {
        return this._request(`/${gameId}/state`);
    },

    /**
     * 获取所有合法走法。
     *
     * @param {string} gameId - 游戏ID
     * @returns {Promise<Object>} { moves, fen, count }
     */
    async getLegalMoves(gameId) {
        return this._request(`/${gameId}/moves`);
    },

    /**
     * 玩家认输。
     *
     * @param {string} gameId - 游戏ID
     * @returns {Promise<Object>} { state }
     */
    async resign(gameId) {
        return this._request(`/${gameId}/resign`, "POST");
    },

    /**
     * 获取难度等级列表。
     *
     * @returns {Promise<Object>} { levels }
     */
    async getLevels() {
        return this._request("/levels");
    },
};
