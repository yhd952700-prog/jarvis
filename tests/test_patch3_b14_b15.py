"""B14 双写收敛 + B15 Activepieces 生产执行面（patch3 分片2）。

B14: 连接归属唯一权威 = DB 行（connections / connection_accounts），
vault 只存凭证材料，不再双写 ownership sidecar；存量 sidecar
不一致不再否决 DB 已授权的取用，跨 Space 仍由 DB 归属门拒绝。
B15: piece-http 执行有生产 HTTP 入口（connect_apps 单通道），
不建第二 Workflow 引擎。
"""
import pytest


def _center(tmp_path):
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault)
    vault = InMemoryCredentialVault()
    return ConnectionCenter(path=str(tmp_path / "cc.db"), vault=vault), vault


def test_b14_legacy_ownership_single_authority_db(tmp_path, monkeypatch):
    import src.integrations.connection_center as cc
    monkeypatch.setattr(cc, "_assert_ownership_space",
                        lambda meta, owners=None: meta)
    center, vault = _center(tmp_path)
    center.connect_notion(token="tok-1", validator=lambda t: True,
                          space_id="space-a", company_id="co-a")
    # DB 行是归属权威；vault sidecar 不再双写
    assert center.get("notion")["ownership"]["space_id"] == "space-a"
    assert vault.get_ownership("connctr/notion")["scope"] == "global_legacy"
    assert center.owner_access_token("notion") == "tok-1"
    with pytest.raises(Exception):
        center.owner_access_token("notion", space_id="space-b")
    # 存量/被改 sidecar 不再是第二权威：DB 授权仍可用
    vault.set_ownership("connctr/notion", {"space_id": "space-b"})
    assert center.owner_access_token("notion") == "tok-1"
    # 改绑只写 DB 并清除存量 sidecar 第二份
    center.set_ownership("notion", space_id="space-b", company_id="co-b")
    assert vault.get_ownership("connctr/notion")["scope"] == "global_legacy"
    assert center.owner_access_token("notion", space_id="space-b") == "tok-1"
    with pytest.raises(Exception):
        center.owner_access_token("notion", space_id="space-a")


def test_b14_account_ownership_single_authority_db(tmp_path):
    from src.integrations.connect_apps import ConnectAppsService
    center, vault = _center(tmp_path)
    svc = ConnectAppsService(
        center, space_validator=lambda meta, owners=None: None,
        agent_in_space=lambda agent, space: space == "space-a")
    acct = svc.create_account("notion", label="n1",
                              owner_principal="owner-a",
                              space_id="space-a", company_id="co-a")
    svc.connect_api_key(acct["account_id"], api_key="key-1",
                        validator=lambda k: True)
    ref = svc.get_account(acct["account_id"])["credential_ref"]
    assert vault.get_ownership(ref)["scope"] == "global_legacy"
    svc.set_tool_grant(acct["account_id"], agent_id="bot-1",
                       tool_id="notion.search", access="read")
    # 存量 sidecar 不一致不否决 DB+授权门已放行的取用
    vault.set_ownership(ref, {"space_id": "space-b"})
    assert svc.credential_for_tool(
        acct["account_id"], agent_id="bot-1", tool_id="notion.search",
        space_id="space-a", principal="owner-a") == "key-1"
    with pytest.raises(Exception):
        svc.credential_for_tool(
            acct["account_id"], agent_id="bot-1", tool_id="notion.search",
            space_id="space-b", principal="owner-a")


def test_b15_piece_execute_production_route_wired(monkeypatch):
    import src.gateway.connect_apps as gw
    paths = {getattr(r, "path", "") for r in gw.router.routes}
    assert "/v1/connect-apps/activepieces/execute" in paths

    calls = {}

    class _Svc:
        def get_account(self, account_id, **kw):
            return {"account_id": account_id,
                    "service_id": "activepieces-piece-http",
                    "owner_principal": "emp-member", "space_id": "space-a"}

    class _Ctx:
        principal = "emp-member"
        is_root = False
        subtree = ["emp-member"]

    import src.integrations.activepieces.adapter as adapter

    def fake_execute(service, account_id, ctx, **kw):
        calls.update(account_id=account_id, ctx=ctx, **kw)
        return adapter.PieceHttpResult(
            status=200, headers={}, body={"ok": True},
            piece=adapter.PIECE_NAME, piece_version=adapter.PIECE_VERSION,
            space_id=ctx.space_id, principal_id=ctx.principal_id,
            account_id=account_id)

    monkeypatch.setattr(gw, "get_service", lambda: _Svc())
    monkeypatch.setattr(adapter, "execute_http_request", fake_execute)
    from src.company_space import SpaceContext
    monkeypatch.setattr(
        gw, "require_space_context",
        lambda context, space_id: SpaceContext(
            space_id=space_id, principal_id=context.principal,
            role="member"))
    monkeypatch.setattr(gw, "_space_store", lambda: object())
    body = gw.ActivepiecesExecuteIn(
        account_id="acct-1", agent_id="bot-1", space_id="space-a",
        method="GET", url="http://127.0.0.1:9/ping")
    out = gw.activepieces_execute(body, context=_Ctx())
    assert out["status"] == 200 and out["body"] == {"ok": True}
    assert calls["agent_id"] == "bot-1"
    assert calls["url"] == "http://127.0.0.1:9/ping"


def test_b15_no_second_workflow_engine_registry():
    from src.common.governance_authority import AUTHORITY_REGISTRY
    conn = AUTHORITY_REGISTRY["connector"]
    # B14 停双写登记与实盘一致，不再写待办
    assert "双写" not in conn["vault"]["write"] or \
        "停双写" in conn["vault"]["write"]
    assert "待办" not in conn["vault"]["write"]
    assert "待办" not in conn["connection_center"]["write"]
