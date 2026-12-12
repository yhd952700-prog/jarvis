"""Wave 5 E11 五项：注销、按条目/时间点恢复、传输预告、第三方/吊销、
自定义端点登记视图。未接入如实标注，不冒充 live。"""
from __future__ import annotations

import pytest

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
    from fastapi import HTTPException

    from src.gateway.e11_capabilities import DeleteAccountRequest, delete_my_account

    root_ctx = _ctx("root1", ("root1", "member1"), True)
    with pytest.raises(HTTPException) as exc:
        delete_my_account(DeleteAccountRequest(confirm=True), context=root_ctx)
    assert exc.value.status_code == 409

    member_ctx = _ctx("member1", ("member1",), False)
    with pytest.raises(HTTPException) as exc:
        delete_my_account(DeleteAccountRequest(confirm=False), context=member_ctx)
    assert exc.value.status_code == 400


def test_delete_account_member_flow(monkeypatch):
    from src.gateway import e11_capabilities as e11

    monkeypatch.setattr(
        "src.gateway.account_erasure.erase_my_data",
        lambda ctx, dry_run=False: {"deleted": {"memories": 2}},
    )

    class _FakeManager:
        def delete_own_account(self, principal):
            return principal == "member1"

        def record_event(self, **kwargs):
            return True

    monkeypatch.setattr(e11, "get_identity_manager", lambda: _FakeManager())

    class _FakeStore:
        def credential_for(self, principal):
            return None

        def remove_credential(self, principal):
            return True

    monkeypatch.setattr(
        "src.gateway.auth.resolve_secret_store", lambda: _FakeStore()
    )
    result = e11.delete_my_account(
        e11.DeleteAccountRequest(confirm=True),
        context=_ctx("member1", ("member1",), False),
    )
    assert result["status"] == "deleted"
    assert result["erased"] == {"memories": 2}
    assert "backups" in result["retained"]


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


def test_provider_revoke_and_verify_honest_states(monkeypatch, tmp_path):
    from src.gateway import e11_capabilities as e11
    from src.gateway.connection_center import set_center
    from src.integrations.connection_center import (
        ConnectionCenter,
        InMemoryCredentialVault,
    )

    center = ConnectionCenter(
        path=str(tmp_path / "center.db"), vault=InMemoryCredentialVault()
    )
    set_center(center)
    try:
        # 未连接：不冒充已吊销/已验证。
        assert e11.provider_side_revoke("gmail")["provider_revoke"] == "not_connected"
        assert e11.verify_connection("gmail")["revoked_suspected"] is False

        center.upsert_connected(
            "whatsapp", scopes=[], credential_ref="connctr/whatsapp"
        )
        # WhatsApp 无官方吊销端点：如实 unsupported。
        assert e11.provider_side_revoke("whatsapp")["provider_revoke"] == "unsupported"
        # Key 被服务商吊销主动发现：探活 401 → 置 invalid。
        result = e11.verify_connection("whatsapp", transport=lambda sid: 401)
        assert result["revoked_suspected"] is True
        assert center.get("whatsapp")["status"] == "invalid"
        # 网络失败不误判吊销。
        center.upsert_connected(
            "telegram", scopes=[], credential_ref="connctr/telegram"
        )

        def boom(sid):
            raise OSError("network down")

        result = e11.verify_connection("telegram", transport=boom)
        assert result["revoked_suspected"] is False
        assert center.get("telegram")["status"] == "connected"
    finally:
        set_center(None)


def test_channel_services_registered_not_connected():
    from src.gateway.e11_capabilities import CHANNEL_SERVICES
    from src.integrations.connection_center import PROVIDERS

    assert set(CHANNEL_SERVICES) == {"whatsapp", "telegram", "x"}
    for service_id in CHANNEL_SERVICES:
        assert service_id in PROVIDERS
        assert CHANNEL_SERVICES[service_id]["revoke_path"]
