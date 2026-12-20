"""fe20/buttons: anti-merge-loss re-audit + three true wirings.

Full audit of all 389 adapter keys' host consumption found no new
merge-loss (ops rows snapshot/load/handler all present incl. the
global21 dashboardAnalytics audit-trend row, fe18/fe19 guards still
pinned); zero-external-call recount by true A/JarvisAdapter calls is
33 (fe19's 34 minus dashboardAnalytics, wired by global21).  Three
real gaps wired into existing ops surfaces, no new top-level entry:
identityPermissions (identity ledger row had summary + principal
list but no grant list; backend human gate + account-scope
convergence), readyCheck (system-health row had health metrics but
no readiness probe; /v1/ready is a public redacted probe, degraded
503 body rendered honestly by the host), desktopStatus (global
desktop-control session/lock status had no entry; backend owner
gate, non-owner 403).  Static guard below pins the new wiring and
the global21 dashboard wiring single-definition so a future merge
cannot silently drop either.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.gateway.main import get_app
from src.security.jwt_handler import create_access_token

ROOT = Path(__file__).resolve().parents[1]


def _auth(subject: str) -> dict:
    token, _ = create_access_token(
        subject, roles=["admin"], ttl=600,
        metadata={"kind": "human", "scope": "L0"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def env(tmp_path, monkeypatch):
    from src.ai import ops_console as ops
    from src.company_space import _reset_company_space_store, get_company_space_store
    from src.kernels.identity import get_identity_manager
    from src.workbench.store import _reset_workbench_store

    manager = get_identity_manager()
    manager.register_root_account("boss", permissions={"*"})
    for name in ("alice", "bob"):
        manager.register_self_service_account(name)
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company_space.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("CONVERSATION_DB_PATH", str(tmp_path / "conv.db"))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("JARVIS_OPS_STATE", str(tmp_path / "ops_state.json"))
    ops.set_ops_store(None)
    _reset_company_space_store()
    _reset_workbench_store()
    store = get_company_space_store()
    a = store.create_company("公司A", "alice")
    with TestClient(get_app(), raise_server_exceptions=False) as client:
        yield {"client": client, "a": a["space_id"]}
    ops.set_ops_store(None)
    _reset_company_space_store()
    _reset_workbench_store()


def test_identity_permissions_account_scope(env):
    c = env["client"]
    # 无令牌：human 门拒绝。
    r = c.get("/v1/identity/permissions")
    assert r.status_code in (401, 403), r.text
    # bob 账号作用域收敛：不见 boss/alice 的授权行。
    r = c.get("/v1/identity/permissions", headers=_auth("bob"))
    assert r.status_code == 200, r.text
    principals = {g["principal"] for g in r.json()["grants"]}
    assert "boss" not in principals and "alice" not in principals, principals
    # 正对照：boss 根可见自己的全权授权行。
    r = c.get("/v1/identity/permissions", headers=_auth("boss"))
    assert r.status_code == 200, r.text
    grants = {(g["principal"], g["permission"]) for g in r.json()["grants"]}
    assert ("boss", "*") in grants, grants


def test_ready_check_public_redacted_probe(env):
    c = env["client"]
    # 公开脱敏探针：无令牌可读，就绪 200 / 降级 503 均带人话与检查表，
    # 绝不泄露绝对路径/Traceback（宿主对 503 体如实呈现降级）。
    r = c.get("/v1/ready")
    assert r.status_code in (200, 503), r.text
    body = r.json()
    assert body["status"] in ("ready", "degraded"), body.get("status")
    assert body["user_message"]
    assert isinstance(body["checks"], dict) and body["checks"]
    assert "/home/" not in r.text and "Traceback" not in r.text


def test_desktop_status_owner_gate(env):
    c = env["client"]
    # 无令牌拒绝；非 owner（alice 自助账号）403，不泄露会话表。
    r = c.get("/v1/desktop-control/status")
    assert r.status_code in (401, 403), r.text
    r = c.get("/v1/desktop-control/status", headers=_auth("alice"))
    assert r.status_code == 403, r.text
    assert "sessions" not in r.text
    # 正对照：boss 根 owner 可读会话/锁状态。
    r = c.get("/v1/desktop-control/status", headers=_auth("boss"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert isinstance(body["sessions"], list)
    assert "desktop_held_by_other" in body


def test_fe20_wiring_not_lost_in_merge():
    """防合并丢失守卫：三真接岛钮/宿主调用/handler + global21
    dashboard 接线单定义在位。"""
    html = (ROOT / "ui2-clean" / "index.html").read_text(encoding="utf-8") + (ROOT / "ui2-clean" / "assets" / "host-settings.js").read_text(encoding="utf-8")  # host-modular 设置懒 chunk 同为宿主源
    author = html.split("/*__JARVIS_ISLANDS_START__*/")[0] + \
        html.split("/*__JARVIS_ISLANDS_END__*/", 1)[1]
    island = (ROOT / "frontend" / "src" / "workbench"
              / "settings-island.tsx").read_text(encoding="utf-8")
    for row in ("看权限名单", "权限名单", "就绪检查", "就绪状态",
                "电脑操控", "看会话状态", "会话状态", "审计趋势"):
        assert row in island, row
    for field in ("identityPerms", "readyDetail", "desktopDetail"):
        assert f"{field}:" in author, field
        assert field in island, field
    for call in ("A.identityPermissions()", "A.readyCheck()",
                 "A.desktopStatus()", "A.dashboardAnalytics()"):
        assert author.count(call) == 1, call
    for kind in ('act==="identity-perms"', 'act==="ready-check"',
                 'act==="desktop-status"'):
        assert author.count(kind) == 1, kind
    # global21 dashboard 新面：快照字段单供 + opsLoad 单加载。
    assert author.count("auditTrend:atr.text") == 1
    assert author.count("opsSt.auditTrend=d") == 1
