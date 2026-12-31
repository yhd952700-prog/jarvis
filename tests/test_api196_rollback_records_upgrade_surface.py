"""api196 R1b 守卫（2026-12-26 Hughes 批准删旧面）。

旧面 GET /v1/a3s/upgrade/rollback-records 已删、不得复活；
新面 GET /v1/upgrade/rollback-records 为唯一正式面、非 deprecated。
openapi.yaml 与生成客户端只登记新面。
"""

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OLD_PATH = "/v1/a3s/upgrade/rollback-records"
NEW_PATH = "/v1/upgrade/rollback-records"


def test_rollback_records_old_surface_deleted_new_sole():
    from src.gateway.a3s import http_rollback_records
    from src.gateway.a3s import upgrade_records_router

    assert not [
        r for r in upgrade_records_router.routes
        if getattr(r, "path", None) == OLD_PATH
    ]
    matches = [
        r for r in upgrade_records_router.routes
        if getattr(r, "path", None) == NEW_PATH
    ]
    assert len(matches) == 1
    assert matches[0].endpoint is http_rollback_records
    assert "GET" in matches[0].methods
    assert not matches[0].deprecated


def test_rollback_records_openapi_and_client_new_only():
    openapi = (REPO / "openapi.yaml").read_text(encoding="utf-8")
    assert f"  {OLD_PATH}:\n" not in openapi
    assert f"  {NEW_PATH}:\n" in openapi
    client = (
        REPO / "frontend" / "src" / "generated" / "api-client.ts"
    ).read_text(encoding="utf-8")
    assert f'path: "{OLD_PATH}"' not in client
    assert f'path: "{NEW_PATH}"' in client
