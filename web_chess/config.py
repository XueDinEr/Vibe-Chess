"""
配置模块
~~~~~~~~

包含应用的配置类，管理不同环境（开发、测试、生产）的配置。
"""

import os


class Config:
    """应用基础配置类。"""

    #: Flask密钥，用于session加密
    SECRET_KEY = os.environ.get("SECRET_KEY", "web-chess-dev-key-2026")

    #: 默认AI难度等级（1-10）
    DEFAULT_DIFFICULTY = 5

    #: 每步AI搜索的最大时间（秒）
    AI_MAX_TIME = 5.0

    #: 游戏状态的最大数量（防止内存泄漏）
    MAX_GAMES = 1000

    #: JSON中文编码支持
    JSON_AS_ASCII = False


class TestingConfig(Config):
    """测试环境配置。"""
    TESTING = True
    SECRET_KEY = "test-key"
    MAX_GAMES = 100


class ProductionConfig(Config):
    """生产环境配置。"""
    SECRET_KEY = os.environ.get("SECRET_KEY", "")


#: 配置映射表
config_map = {
    "default": Config,
    "testing": TestingConfig,
    "production": ProductionConfig,
}
