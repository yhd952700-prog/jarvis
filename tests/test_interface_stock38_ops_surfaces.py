"""stock38 可判小件: ops observe/takeover/release 三面钉住.

586 证明轮 (2026-12-25) B 片 3 弱 UI 无法判定; 本轮实查三面全齐:
后端路由 (openapi client 生成面) + ops_console 实现 + computer-island UI.
其余 35 存量 CSV 缺失仍无法判定, 不在此冒充.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_ops_three_surfaces_present():
    client = (ROOT / "frontend/src/generated/api-client.ts").read_text(encoding="utf-8")
    for path in ("/v1/ops/bots/{bot_id}/observe",
                 "/v1/ops/bots/{bot_id}/takeover",
                 "/v1/ops/bots/{bot_id}/release"):
        assert path in client, path
    backend = (ROOT / "src/ai/ops_console.py").read_text(encoding="utf-8")
    assert "def takeover_bot" in backend
    ui = (ROOT / "frontend/src/workbench/computer-island.tsx").read_text(encoding="utf-8")
    assert 'onAction("takeover")' in ui
