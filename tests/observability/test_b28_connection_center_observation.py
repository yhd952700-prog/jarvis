"""B28 旧 16 条 connection-center 路由删除守卫（2026-12-23）。

观察窗零调用（epoch 2026-12-23T12:54:22Z 后常驻网关账本 0 行）
+ Hughes 批准后旧面已删。本守卫钉住：旧 16 路由在网关源码/
main 挂载/openapi/api-client/api_usage 登记中全不存在，新
connect-apps 账号面等价端点逐条在位，api_usage 账本损坏仍
fail-closed（不可读不读成零调用）。
"""
from __future__ import annotations

import re
from pathlib import Path

from src.observability.api_usage import (
    LEGACY_SURFACES,
    ApiUsageStore,
    classify_template,
)

_ROOT = Path(__file__).resolve().parents[2]
_SURFACE = "/v1/connection-center"

#: 已删旧 16 路由（删除前实盘清单，守卫逐条断言不存在）。
_DELETED_OPS = (
    ("GET", "/v1/connection-center"),
    ("POST", "/v1/connection-center/test-field/run"),
    ("GET", "/v1/connection-center/test-field/runs"),
    ("GET", "/v1/connection-center/google-drive/files"),
    ("GET", "/v1/connection-center/{service_id}"),
    ("POST", "/v1/connection-center/{service_id}/revoke"),
    ("PUT", "/v1/connection-center/{service_id}/ownership"),
    ("PUT", "/v1/connection-center/{service_id}/visible-bots"),
    ("POST", "/v1/connection-center/{service_id}/oauth/start"),
    ("GET", "/v1/connection-center/oauth/callback/{service_id}"),
    ("POST", "/v1/connection-center/wordpress/connect"),
    ("POST", "/v1/connection-center/notion/connect"),
    ("POST", "/v1/connection-center/slack/connect"),
    ("GET", "/v1/connection-center/channels"),
    ("POST", "/v1/connection-center/{service_id}/revoke-with-provider"),
    ("POST", "/v1/connection-center/{service_id}/verify"),
)

#: 账号面等价端点（旧路逐条对应，google-drive/files 由
#: test-field 只读 list_files 覆盖、无独立等价路）。
_ACCOUNT_EQUIVALENTS = (
    ("GET", "/v1/connect-apps/catalog"),
    ("GET", "/v1/connect-apps/accounts"),
    ("POST", "/v1/connect-apps/test-field/run"),
    ("GET", "/v1/connect-apps/test-field/runs"),
    ("GET", "/v1/connect-apps/accounts/{account_id}"),
    ("POST", "/v1/connect-apps/accounts/{account_id}/revoke"),
    ("PUT", "/v1/connect-apps/accounts/{account_id}/ownership"),
    ("PUT", "/v1/connect-apps/accounts/{account_id}/visible-bots"),
    ("POST", "/v1/connect-apps/accounts/{account_id}/oauth/start"),
    ("GET", "/v1/connect-apps/oauth/callback/{service_id}"),
    ("POST", "/v1/connect-apps/accounts/{account_id}/connect-wordpress"),
    ("POST", "/v1/connect-apps/accounts/{account_id}/connect-api-key"),
    ("POST", "/v1/connect-apps/accounts/{account_id}/connect-slack"),
    ("POST", "/v1/connect-apps/accounts/{account_id}/revoke-with-provider"),
    ("POST", "/v1/connect-apps/accounts/{account_id}/health-check"),
)


def _gateway_ops(rel, prefix):
    text = (_ROOT / rel).read_text(encoding="utf-8")
    return {
        (m.group(1).upper(), prefix + m.group(2))
        for m in re.finditer(
            r"@(?:router|callback_router)"
            r"\.(get|post|put|delete|patch)\(\"([^\"]*)\"\)", text)
    }


def test_old_sixteen_routes_deleted_everywhere():
    assert len(_DELETED_OPS) == 16
    # 路由本体文件已删，e11 不再挂旧前缀。
    assert not (_ROOT / "src/gateway/connection_center.py").exists()
    e11 = (_ROOT / "src/gateway/e11_capabilities.py").read_text(
        encoding="utf-8")
    assert _SURFACE not in e11
    assert "connection_router" not in e11
    # main 无旧挂载。
    main = (_ROOT / "src/gateway/main.py").read_text(encoding="utf-8")
    assert "connctr" not in main
    assert "e11_connection_router" not in main
    # openapi / api-client 无旧路径。
    openapi = (_ROOT / "openapi.yaml").read_text(encoding="utf-8")
    assert f"\n  {_SURFACE}" not in openapi
    client = (_ROOT / "frontend/src/generated/api-client.ts").read_text(
        encoding="utf-8")
    assert _SURFACE not in client
    # api_usage 登记随删：不再分类计数。
    assert _SURFACE not in LEGACY_SURFACES
    for _method, template in _DELETED_OPS:
        assert classify_template(template) is None, template


def test_account_surface_equivalents_present():
    ops = _gateway_ops("src/gateway/connect_apps.py",
                       "/v1/connect-apps")
    for op in _ACCOUNT_EQUIVALENTS:
        assert op in ops, op
    openapi = (_ROOT / "openapi.yaml").read_text(encoding="utf-8")
    for _method, template in _ACCOUNT_EQUIVALENTS:
        assert f"\n  {template}:" in openapi, template


def test_corrupt_ledger_still_fail_closed_not_zero(tmp_path):
    db = tmp_path / "usage.db"
    db.write_bytes(b"not-a-sqlite-database" * 64)
    store = ApiUsageStore(str(db))
    assert store.start() is False
    snap = store.snapshot(legacy_ops=[("GET", "/v1/spaces")])
    assert snap["observation_ledger_error"]
    assert snap["observation_persisted"] is False
    assert snap["legacy_zero_call_ops"] == []
    gate = snap["legacy_surfaces"]["/v1/spaces"]["observation_gate"]
    assert gate["zero_call_evidence_valid"] is False
    assert "observation_ledger_unreadable" in gate["reasons"]
