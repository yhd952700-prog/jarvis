"""Wave 5 E11 五项：注销、按条目/时间点恢复、传输预告、第三方/吊销、
自定义端点登记视图。未接入如实标注，不冒充 live。"""
from __future__ import annotations


from src.gateway.account_context import AccountContext
from src.kernels.identity._accounts import AccountNode


def _ctx(principal, subtree, root):
    node = AccountNode(
        principal=principal,
        parent_id=None if root else "root1",
        depth=0 if root else 1,
        root_id=principal if root else "root1",
    )
    return AccountContext(
        principal=principal, node=node, subtree=tuple(subtree), standalone=False
    )


def test_delete_account_root_and_unconfirmed_denied():
    # 单人转向：无账号注销入口（函数/模型/路由全删），不得复活。
    from src.gateway import e11_capabilities as e11

    assert not hasattr(e11, "delete_my_account")
    assert not hasattr(e11, "DeleteAccountRequest")
    assert not hasattr(e11, "accounts_router")
    routes = {getattr(r, "path", "") for r in e11.privacy_router.routes}
    assert not any("delete-account" in path for path in routes)


def test_delete_account_member_flow():
    # 数据擦除仍在 owner 面（erase_my_data），与注销入口删除无关。
    from src.gateway import account_erasure

    assert callable(account_erasure.erase_my_data)
    routes = {getattr(r, "path", "") for r in account_erasure.owner_router.routes}
    assert "/v1/owner/delete-my-data" in routes


def test_restore_items_filters_by_id_and_time(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "memory.sqlite3")
    )
    from src.gateway.e11_capabilities import RestoreItemsRequest, restore_items

    ctx = _ctx("member1", ("member1",), False)
    payload = RestoreItemsRequest(
        categories=["memories", "decisions"],
        since="2026-01-01T00:00:00",
        until="2026-12-31T00:00:00",
        memories=[
            {"id": "m1", "text": "keep", "source": "import",
             "created_at": "2026-06-01T00:00:00"},
            {"id": "m2", "text": "too old", "source": "import",
             "created_at": "2020-01-01T00:00:00"},
        ],
        decisions=[
            {"id": "d1", "trigger": "日报", "action": "先汇总",
             "created_at": "2026-06-01T00:00:00"},
        ],
        dry_run=True,
    )
    preview = restore_items(ctx, payload)
    assert preview["selected"] == {"memories": 1, "knowledge": 0, "decisions": 1}

    payload.dry_run = False
    result = restore_items(ctx, payload)
    assert result["memories"]["imported"] == 1
    assert result["decisions"]["imported"] == 1
    # 重复恢复去重，不产生副本。
    again = restore_items(ctx, payload)
    assert again["memories"]["imported"] == 0
    assert again["decisions"]["imported"] == 0

    # 按 id 限定。
    payload.item_ids = ["m2"]
    payload.since = ""
    payload.dry_run = True
    assert restore_items(ctx, payload)["selected"]["memories"] == 1


def test_transmission_preview_registered_and_custom(monkeypatch):
    from src.gateway.e11_capabilities import (
        TransmissionPreviewRequest,
        transmission_preview,
    )

    ctx = _ctx("member1", ("member1",), False)
    monkeypatch.setattr(
        "src.gateway.a3s.list_custom_endpoints",
        lambda owner: [{"id": "ep1", "name": "我的端点",
                        "base_url": "https://custom.example.com/v1"}],
    )
    registered = transmission_preview(
        ctx, TransmissionPreviewRequest(host="https://api.openai.com/v1")
    )
    assert registered["registered_in_egress_registry"] is True
    assert registered["registry_entry"]["personal_data"] == "是"
    assert "最近对话" in registered["will_send"]

    custom = transmission_preview(
        ctx, TransmissionPreviewRequest(host="custom.example.com")
    )
    assert custom["registered_in_egress_registry"] is False
    assert custom["custom_endpoint"]["endpoint_id"] == "ep1"
    assert "不在出站登记表内" in custom["notice"]


def test_provider_revoke_and_verify_honest_states(tmp_path):
    # 旧 e11 单条目吊销/验证已删，账号面等价：revoke-with-provider
    # 两段如实、health-check 本地不冒充上游验证。
    from src.integrations.connect_apps import ConnectAppsService
    from src.integrations.connection_center import (
        ConnectionCenter,
        InMemoryCredentialVault,
    )

    center = ConnectionCenter(
        path=str(tmp_path / "center.db"), vault=InMemoryCredentialVault()
    )
    svc = ConnectAppsService(
        center, upstream_verifier=lambda service_id, key: True)
    account = svc.create_account(
        "whatsapp", label="wa", owner_principal="hughes")
    # 未连接：不冒充已吊销/已验证。
    out = svc.revoke_account_with_provider(
        account["account_id"], actor="hughes")
    assert out["provider"]["provider_revoke"] == "not_connected"
    health = svc.health_check(account["account_id"])
    assert health["health"]["checked"] is False

    account = svc.create_account(
        "whatsapp", label="wa2", owner_principal="hughes")
    svc.connect_whatsapp(account["account_id"], account_sid="AC1",
                         auth_token="<redacted>", actor="hughes",
                         validator=lambda sid, tok: True)
    # WhatsApp 无官方吊销端点：如实 unsupported，本地必撤销。
    out = svc.revoke_account_with_provider(
        account["account_id"], actor="hughes",
        transport=lambda url, value: 200)
    assert out["provider"]["provider_revoke"] == "unsupported"
    assert out["local"]["status"] == "revoked"


def test_channel_services_registered_not_connected():
    from src.gateway.e11_capabilities import CHANNEL_SERVICES
    from src.integrations.connection_center import PROVIDERS

    assert set(CHANNEL_SERVICES) == {"whatsapp", "telegram", "x"}
    for service_id in CHANNEL_SERVICES:
        assert service_id in PROVIDERS
        assert CHANNEL_SERVICES[service_id]["revoke_path"]
