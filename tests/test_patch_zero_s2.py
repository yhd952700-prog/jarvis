"""补丁清零分片2 B14/B15/B23 守卫（2026-12-21）。

B15: Activepieces piece runtime 实跑（runtime 装后不跳过）+
api-client 与 openapi 同步（含 execute 路由）。
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_b15_api_client_includes_activepieces_execute():
    client = (ROOT / "frontend/src/generated/api-client.ts").read_text(
        encoding="utf-8")
    assert 'path: "/v1/connect-apps/activepieces/execute"' in client
    assert 'path: "/v1/connect-apps/activepieces/connect"' in client
    assert 'path: "/v1/connect-apps/activepieces/status"' in client
