# Vibe Chess ♟️

一个基于 Flask + python-chess 的国际象棋 Web 游戏，内置 AI 引擎，支持 **PvE 模式 1-10 级难度**。

![Python](https://img.shields.io/badge/Python-3.8+-blue)
![Flask](https://img.shields.io/badge/Flask-3.0+-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 功能

- **PvE 人机对战** — 与内置 AI 对弈，10 级难度可选
- **点击走棋** — 点击棋子 → 显示合法走法 → 点击目标格
- **局面评估** — 子力、位置价值、兵结构、游戏阶段感知
- **走法高亮** — 上一步走法、合法目标、将军指示
- **走法记录** — 代数记谱法实时显示
- **被吃棋子** — 双方被吃棋子一目了然
- **深色主题** — 护眼深色 UI，响应式布局
- **纯 Python AI** — 无需安装 Stockfish 等外部引擎

## 快速开始

### 环境要求

- Python 3.8+
- pip

### 安装与运行

```bash
# 克隆仓库
git clone https://github.com/XueDinEr/Vibe-Chess.git
cd Vibe-Chess

# 安装依赖
pip install -r requirements.txt

# 启动服务
python run.py
```

浏览器打开 **http://localhost:5000** 即可开始游戏。

## 难度等级

| 等级 | 名称 | 搜索深度 | 评估策略 | 特点 |
|------|------|---------|---------|------|
| 1-2 | 入门 | 1 | 仅子力 | 高失误率，会随机走棋 |
| 3-4 | 初级 | 2 | 子力+位置 | 低失误率，启用静态搜索 |
| 5-6 | 中级 | 3 | 完整评估 | 极低失误，走法排序优化 |
| 7-8 | 高级 | 4 | 完整评估 | 零失误，迭代加深搜索 |
| 9-10 | 大师 | 5-6 | 完整评估 | 迭代加深 + 时间控制 |

> 等级越高 AI 思考时间越长（约 0.5s → 8s），高等级推荐 3-5 秒一步。

## 项目结构

```
Vibe-Chess/
├── run.py                         # 启动入口
├── requirements.txt               # 依赖
├── web_chess/                     # 主包
│   ├── engine/                    # AI 引擎
│   │   ├── evaluation.py          #   局面评估（子力/PST/兵结构）
│   │   ├── search.py              #   搜索算法（Alpha-Beta/静态搜索）
│   │   └── ai.py                  #   AI 决策（难度调度）
│   ├── models/game.py             # 数据模型
│   ├── services/game_manager.py   # 业务逻辑
│   ├── routes/game.py             # RESTful API
│   ├── static/js/                 # 前端 JS
│   │   ├── api.js                 #   API 客户端
│   │   ├── board.js               #   棋盘渲染
│   │   ├── ui.js                  #   UI 管理器
│   │   └── app.js                 #   应用主控
│   ├── static/css/style.css       # 样式
│   └── templates/index.html       # 页面
└── tests/                         # 测试
    ├── test_engine_quick.py
    └── test_api.py
```

## API 文档

| 方法 | 端点 | 说明 |
|------|------|------|
| `POST` | `/api/game/new` | 创建新游戏 |
| `POST` | `/api/game/<id>/move` | 走棋 |
| `GET` | `/api/game/<id>/state` | 查询状态 |
| `GET` | `/api/game/<id>/moves` | 合法走法 |
| `POST` | `/api/game/<id>/resign` | 认输 |
| `GET` | `/api/game/levels` | 难度列表 |

## 运行测试

```bash
# 引擎层测试（评估、搜索、AI 难度）
python tests/test_engine_quick.py

# API 测试
python tests/test_api.py
```

## 技术栈

- **后端**: Flask, python-chess
- **前端**: 原生 JavaScript, CSS3 (无框架依赖)
- **搜索**: Negamax + Alpha-Beta 剪枝 + 静态搜索 + 迭代加深
- **评估**: Piece-Square Tables + 兵结构 + 游戏阶段插值

## 许可

MIT License
