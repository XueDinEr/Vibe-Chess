"""
API快速测试脚本
~~~~~~~~~~~~~~~

测试所有API端点是否正常工作。
"""
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import json
from web_chess import create_app


def test_api():
    """测试所有API端点。"""
    print("=" * 60)
    print("API测试")
    print("=" * 60)

    app = create_app("testing")
    client = app.test_client()

    # ============================================================
    # 1. 获取难度等级
    # ============================================================
    print("\n1. 获取难度等级...")
    resp = client.get("/api/game/levels")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "levels" in data
    assert len(data["levels"]) == 10
    print(f"   ✓ 获取到 {len(data['levels'])} 个难度等级")

    # ============================================================
    # 2. 创建游戏
    # ============================================================
    print("\n2. 创建游戏...")

    # 2.1 创建默认游戏
    resp = client.post("/api/game/new",
        data=json.dumps({}),
        content_type="application/json",
    )
    assert resp.status_code == 201
    data = resp.get_json()
    assert "game_id" in data
    assert "state" in data
    game_id = data["game_id"]
    print(f"   ✓ 创建游戏: {game_id[:8]}...")

    # 2.2 创建指定难度的游戏
    resp = client.post("/api/game/new",
        data=json.dumps({"difficulty": 10, "player_color": "black"}),
        content_type="application/json",
    )
    assert resp.status_code == 201
    data = resp.get_json()
    print(f"   ✓ 创建游戏(难度10,执黑): {data['game_id'][:8]}...")

    # ============================================================
    # 3. 获取游戏状态
    # ============================================================
    print("\n3. 获取游戏状态...")
    resp = client.get(f"/api/game/{game_id}/state")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["state"]["fen"] is not None
    print(f"   ✓ 获取状态成功: {data['state']['status']}")

    # ============================================================
    # 4. 获取合法走法
    # ============================================================
    print("\n4. 获取合法走法...")
    resp = client.get(f"/api/game/{game_id}/moves")
    assert resp.status_code == 200
    data = resp.get_json()
    assert "moves" in data
    assert data["count"] == 20
    print(f"   ✓ 初始局面有 {data['count']} 个合法走法")

    # ============================================================
    # 5. 走棋
    # ============================================================
    print("\n5. 走棋测试...")

    # 5.1 合法走法
    resp = client.post(f"/api/game/{game_id}/move",
        data=json.dumps({"move": "e2e4"}),
        content_type="application/json",
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert "state" in data
    state = data["state"]
    print(f"   ✓ 走e2e4后状态: {state['status']}, FEN={state['fen'][:40]}...")
    if data["ai_move"]:
        print(f"   ✓ AI回应: {data['ai_move']}")

    # 5.2 非法走法
    resp = client.post(f"/api/game/{game_id}/move",
        data=json.dumps({"move": "e2e5"}),
        content_type="application/json",
    )
    assert resp.status_code == 400
    data = resp.get_json()
    assert "error" in data
    print(f"   ✓ 非法走法被拒绝: {data['error']}")

    # ============================================================
    # 6. 错误处理
    # ============================================================
    print("\n6. 错误处理测试...")

    # 6.1 不存在的游戏
    resp = client.get("/api/game/nonexistent/state")
    assert resp.status_code == 404
    print(f"   ✓ 不存在游戏返回404")

    # 6.2 走法格式错误
    resp = client.post(f"/api/game/{game_id}/move",
        data=json.dumps({"move": "invalid"}),
        content_type="application/json",
    )
    assert resp.status_code == 400
    print(f"   ✓ 走法格式错误返回400")

    # ============================================================
    # 7. 认输
    # ============================================================
    print("\n7. 认输测试...")
    resp = client.post(f"/api/game/{game_id}/resign")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["state"]["status"] == "checkmate"
    print(f"   ✓ 认输成功: {data['state']['result']}")

    print("\n" + "=" * 60)
    print("所有API测试通过！")
    print("=" * 60)


if __name__ == "__main__":
    test_api()
