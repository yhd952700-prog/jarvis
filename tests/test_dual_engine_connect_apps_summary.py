"""Connect-apps summary judgement: TS sole authority (dual127 A)."""
from __future__ import annotations

import pytest

from src.dual_engine import connect_apps_summary as contract


def test_contract_methods_and_envelope():
    assert {"summary", "exceptions", "activepieces"} <= contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"


def test_summary_through_ts_core():
    out = contract.judge("summary", "global_legacy", {
        "statuses": [{"kind": "str", "value": "connected"},
                     {"kind": "str", "value": "degraded"}]})
    assert out["total_accounts"] == 2
    assert out["needs_attention"] == 1
    assert out["status_counts"]["connected"] == 1
    assert len(out["statuses"]) == 9


def test_core_unavailable_fails_closed(monkeypatch):
    def _down(*args, **kwargs):
        raise contract.SidecarUnavailableError("core down")
    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        contract.judge("summary", "global_legacy", {"statuses": []})


def test_gateway_summary_and_activepieces_through_ts_core(monkeypatch):
    from types import SimpleNamespace

    from src.gateway import connect_apps as gw

    accounts = [
        {"account_id": "a1", "label": "x", "status": "connected",
         "space_id": None, "auth_method": "api_key",
         "updated_at": 1.0},
        {"account_id": "a2", "label": "y", "status": "degraded",
         "space_id": None, "auth_method": "api_key",
         "updated_at": 2.0},
    ]
    svc = SimpleNamespace(list_accounts=lambda **kw: accounts)
    monkeypatch.setattr(gw, "get_service", lambda: svc)
    monkeypatch.setattr(gw, "_list_filters", lambda ctx, sid: {})
    ctx = SimpleNamespace(principal="hughes", is_root=True,
                          subtree=("hughes",))
    out = gw.summary(space_id=None, context=ctx)
    assert out["total_accounts"] == 2
    assert out["needs_attention"] == 1
    assert out["status_counts"]["connected"] == 1
    assert out["status_labels"]["connected"] == "已连接（已验证）"

    import src.integrations.activepieces.adapter as adapter
    monkeypatch.setattr(adapter, "runtime_available", lambda: False)
    status = gw._activepieces_status(ctx, None)
    # connected account + probe failure -> degraded, never faked.
    assert status["status"] == "degraded"
    assert status["verified"] is False
    assert status["can_connect"] is True
    assert [a["account_id"] for a in status["accounts"]] == ["a1", "a2"]
