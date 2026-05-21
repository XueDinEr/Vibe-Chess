"""
Web Chess 应用入口
~~~~~~~~~~~~~~~~~~

国际象棋Web游戏启动文件。

使用方法:
    python run.py

然后访问 http://localhost:5000
"""

from web_chess import create_app

# 创建Flask应用实例
app = create_app()

if __name__ == "__main__":
    print("=" * 50)
    print("  Web Chess 国际象棋Web游戏")
    print("  访问地址: http://localhost:5000")
    print("=" * 50)
    app.run(debug=True, host="0.0.0.0", port=5000)
