"""
Web Chess - 国际象棋Web应用
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

一个基于Flask的国际象棋Web游戏，支持PvE模式（1-10级难度）。

使用方法:
    >>> from web_chess import create_app
    >>> app = create_app()
    >>> app.run()

:copyright: (c) 2026
:license: MIT
"""

from flask import Flask, render_template


def create_app(config_name: str = "default") -> Flask:
    """
    创建并配置Flask应用实例。

    参数:
        config_name: 配置名称（'default', 'testing', 'production'）

    返回:
        配置好的Flask应用实例
    """
    app = Flask(__name__)

    # 加载配置
    from .config import config_map
    app.config.from_object(config_map.get(config_name, config_map["default"]))

    # 注册蓝图
    from .routes.game import game_bp
    app.register_blueprint(game_bp, url_prefix="/api/game")

    # 注册根路由
    @app.route("/")
    def index():
        """渲染主页面。"""
        return render_template("index.html")

    # 错误处理器
    @app.errorhandler(404)
    def not_found(error):
        """处理404错误。"""
        return {"error": "资源未找到"}, 404

    @app.errorhandler(500)
    def internal_error(error):
        """处理500错误。"""
        return {"error": "服务器内部错误"}, 500

    return app
