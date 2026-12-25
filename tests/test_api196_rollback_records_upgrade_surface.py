"""api196 R1b 备面守卫（2026-12-25）：rollback-records 双挂。

旧面 GET /v1/a3s/upgrade/rollback-records（deprecated）保留不删；
新面 GET /v1/upgrade/rollback-records 同 handler、非 deprecated。
openapi.yaml 与生成客户端两面都在位。界面迁移（ui2-clean /
ui2-workbench 的 upgradeRollbackRecords）只登记排队，见
docs/API196-DELETE-LIST-20261225.md 批 R1b，本测试不碰界面文件。
"""

from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OLD_PATH = "/v1/a3s/upgrade/rollback-records"
NEW_PATH = "/v1/upgrade/rollback-records"


def _route(router, path):
    matches = [r for r in router.routes if getattr(r, "path", None) == path]
    assert len(matches) == 1, (path, [r.path for r in router.routes])
    return matches[0]


def test_rollback_records_dual_mounted_same_handler():
    from src.gateway.a3s import http_rollback_records, router
    from src.gateway.a3s import upgrade_records_router

    old = _route(router, OLD_PATH)
    new = _route(upgrade_records_router, NEW_PATH)
    assert old.endpoint is http_rollback_records
    assert new.endpoint is http_rollback_records
    assert "GET" in old.methods and "GET" in new.methods
    # 旧面仍 deprecated（等界面迁完入删除批），新面是正式面。
    assert old.deprecated is True
    assert not new.deprecated


def test_rollback_records_openapi_and_client_registered():
    openapi = (REPO / "openapi.yaml").read_text(encoding="utf-8")
    assert f"  {OLD_PATH}:\n" in openapi
    assert f"  {NEW_PATH}:\n" in openapi
    assert (
        "operationId: http_rollback_records_v1_upgrade_"
        "rollback_records_get" in openapi
    )
    client = (
        REPO / "frontend" / "src" / "generated" / "api-client.ts"
    ).read_text(encoding="utf-8")
    assert f'path: "{OLD_PATH}"' in client
    assert f'path: "{NEW_PATH}"' in client
