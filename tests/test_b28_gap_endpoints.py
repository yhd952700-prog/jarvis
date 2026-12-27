"""B28 界面迁移缺口处置：ownership 改绑 / visible-bots 整表 /
revoke-with-provider / test-field 账号面 / whatsapp 成对。"""
import pytest

from src.integrations.connect_apps import ConnectAppsService
from src.integrations.connection_center import (
    ConnectionCenter, InMemoryCredentialVault,
)
from src.integrations.test_field import list_runs, run_account_test_field

SPACES = {"space-a": "comp-a", "space-b": "comp-b"}


def _validator(meta, owners=None):
    if meta.get("space_id") not in SPACES:
        raise LookupError("space_not_found")
    company = meta.get("company_id")
    if company and SPACES[meta["space_id"]] != company:
        from src.company_space import IsolationError
        raise IsolationError("mismatch")


@pytest.fixture()
def svc(tmp_path):
    center = ConnectionCenter(path=str(tmp_path / "cc.db"),
                              vault=InMemoryCredentialVault())
    return ConnectAppsService(
        center, space_validator=_validator,
        agent_in_space=lambda a, s: {"agent-a": "space-a"}.get(a) == s,
        upstream_verifier=lambda service_id, key: True)


def _connected(svc, service="notion", label="主账号", space="space-a"):
    account = svc.create_account(
        service, label=label, owner_principal="hughes",
        space_id=space, company_id=SPACES.get(space) if space else None)
    return svc.connect_api_key(account["account_id"],
                               api_key="key-aaa", actor="hughes")


def test_ownership_rebind_and_dup_guard(svc):
    account = _connected(svc)
    moved = svc.set_account_ownership(
        account["account_id"], space_id="space-b",
        company_id="comp-b", actor="hughes")
    assert moved["space_id"] == "space-b"
    assert moved["status"] == "connected"  # 改绑不触碰凭据
    other = svc.create_account(
        "notion", label="主账号", owner_principal="hughes",
        space_id="space-a", company_id="comp-a")
    with pytest.raises(ValueError):
        svc.set_account_ownership(
            other["account_id"], space_id="space-b",
            company_id="comp-b", actor="hughes")
    with pytest.raises(LookupError):
        svc.set_account_ownership(
            account["account_id"], space_id="space-x", actor="hughes")
    unbound = svc.set_account_ownership(
        account["account_id"], space_id=None, actor="hughes")
    assert unbound["space_id"] is None


def test_visible_bots_replace_fail_closed(svc):
    account = _connected(svc)
    svc.set_tool_grant(account["account_id"], agent_id="agent-x",
                       tool_id="notion.search", actor="hughes")
    # grant-check: a blank entry is garbage, the whole replace is
    # refused and existing grants stay (fail-closed, no partial wipe).
    import pytest as _pytest
    with _pytest.raises(ValueError):
        svc.set_visible_bots(account["account_id"],
                             ["agent-a", "agent-a", " "],
                             actor="hughes")
    assert [(g["agent_id"], g["tool_id"])
            for g in svc.tool_grants(account["account_id"])] == [
        ("agent-x", "notion.search")]
    out = svc.set_visible_bots(account["account_id"],
                               ["agent-a", "agent-a"],
                               actor="hughes")
    assert out["visible_bots"] == ["agent-a"]
    grants = svc.tool_grants(account["account_id"])
    assert [(g["agent_id"], g["tool_id"]) for g in grants] == [
        ("agent-a", "*")]  # 名单外精细授权一并删除
    decision = svc.authorize(account["account_id"], agent_id="agent-a",
                             tool_id="anything", principal="hughes",
                             is_root=True)
    assert decision["allowed"] is True
    svc.set_visible_bots(account["account_id"], [], actor="hughes")
    assert svc.tool_grants(account["account_id"]) == []


def test_revoke_with_provider_two_stage(svc):
    account = _connected(svc, service="google-drive")
    seen = {}

    def transport(url, value):
        seen["url"] = url
        seen["value"] = value
        return 200

    out = svc.revoke_account_with_provider(
        account["account_id"], actor="hughes", transport=transport)
    assert out["provider"]["provider_revoke"] == "succeeded"
    assert "google" in seen["url"] or "oauth" in seen["url"]
    assert out["local"]["status"] == "revoked"
    assert "key-aaa" not in str(out)  # 凭据不回显


def test_revoke_with_provider_unsupported_honest(svc):
    account = _connected(svc, service="notion")
    out = svc.revoke_account_with_provider(
        account["account_id"], actor="hughes",
        transport=lambda url, value: 200)
    # notion 无 revoke_url 契约时 unsupported；有则 succeeded，
    # 两者都不得假装且本地必撤销
    assert out["provider"]["provider_revoke"] in (
        "unsupported", "succeeded")
    assert out["local"]["status"] == "revoked"


def test_whatsapp_paired(svc):
    account = svc.create_account(
        "whatsapp", label="wa", owner_principal="hughes",
        space_id="space-a", company_id="comp-a")
    with pytest.raises(ValueError):
        svc.connect_whatsapp(account["account_id"], account_sid="AC1",
                             auth_token="", actor="hughes")
    saved = svc.connect_whatsapp(
        account["account_id"], account_sid="AC1", auth_token="tok-1",
        actor="hughes")
    assert saved["status"] == "saved_unverified"  # 无真验不冒充
    assert "tok-1" not in str(saved)
    with pytest.raises(ValueError):
        svc.connect_whatsapp(
            account["account_id"], account_sid="AC1",
            auth_token="tok-2", actor="hughes",
            validator=lambda sid, tok: False)


def test_account_test_field(svc):
    account = _connected(svc)
    svc.set_visible_bots(account["account_id"], ["agent-a"],
                         actor="hughes")
    refused = run_account_test_field(
        svc, account_id=account["account_id"], operation="send_message",
        principal="hughes", is_root=True)
    assert refused["status"] == "refused"
    assert refused["external_send"] is False
    ok = run_account_test_field(
        svc, account_id=account["account_id"], operation="status",
        bot_id="agent-a", principal="hughes", is_root=True)
    assert ok["status"] == "completed"
    assert ok["summary"]["visible_bots"] == ["agent-a"]
    blocked = run_account_test_field(
        svc, account_id=account["account_id"], operation="status",
        bot_id="agent-z", principal="hughes", is_root=True)
    assert blocked["status"] == "blocked"  # 未分配 fail-closed
    runs = list_runs(svc.center, limit=10)
    assert len(runs) == 3  # 与旧面同表
