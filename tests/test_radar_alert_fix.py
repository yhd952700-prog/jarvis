"""G1 P0：巡检/雷达通报无 account 被吞根修。

唯一机主根账号真通报；多根/无根 fail-closed 不广播；显式
account 优先；雷达按 Space owner 传 account。
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.ai import opportunity_radar as radar
from src.tasks import alert_push


@pytest.fixture(autouse=True)
def _reset():
    alert_push._ATTEMPTED.clear()
    yield
    alert_push._ATTEMPTED.clear()


def _node(principal, root=True, active=True):
    return SimpleNamespace(principal=principal, is_root=root, is_active=active)


def _patch_roots(monkeypatch, nodes):
    manager = SimpleNamespace(account_nodes=lambda: {n.principal: n for n in nodes})
    monkeypatch.setattr(
        "src.kernels.identity.get_identity_manager", lambda: manager)


def _capture(captured):
    def send(payload, account=None):
        captured.append((payload, account))
        return {"sent": 1, "failed": 0}
    return send


def test_patrol_without_account_reaches_unique_machine_owner(monkeypatch):
    _patch_roots(monkeypatch, [_node("hughes"), _node("member", root=False)])
    captured = []
    result = alert_push.emit_patrol_event(
        "radar-fix-1", "巡检通报", "机主应收到", sender=_capture(captured))
    assert result["status"] == "sent"
    assert captured[0][1] == "hughes"
    entry = alert_push.alert_ledger()["entries"]["patrol:radar-fix-1"]
    assert entry["account"] == "hughes" and entry["status"] == "sent"


def test_multiple_roots_fail_closed_no_broadcast(monkeypatch):
    _patch_roots(monkeypatch, [_node("root-a"), _node("root-b")])
    captured = []
    result = alert_push.emit_patrol_event(
        "radar-fix-2", "巡检通报", "不应广播", sender=_capture(captured))
    assert result["status"] == "skipped_no_account"
    assert captured == []


def test_no_root_fail_closed(monkeypatch):
    _patch_roots(monkeypatch, [_node("member", root=False)])
    captured = []
    result = alert_push.emit_patrol_event(
        "radar-fix-3", "巡检通报", "不应广播", sender=_capture(captured))
    assert result["status"] == "skipped_no_account"
    assert captured == []


def test_explicit_account_wins_over_machine_owner(monkeypatch):
    _patch_roots(monkeypatch, [_node("hughes")])
    captured = []
    result = alert_push.emit_patrol_event(
        "radar-fix-4", "巡检通报", "归属账号优先",
        account="space-owner", sender=_capture(captured))
    assert result["status"] == "sent"
    assert captured[0][1] == "space-owner"


def test_radar_notify_passes_space_owner_account(monkeypatch):
    store = SimpleNamespace(list_members=lambda sid: [
        {"principal_id": "space-owner", "role": "owner"},
        {"principal_id": "member", "role": "member"},
    ])
    monkeypatch.setattr(
        "src.company_space.company_space_store_if_exists", lambda: store)
    calls = []
    radar._notify(
        {"id": "f1", "verdict": "risk", "label": "库存", "reason": "低",
         "plan": "已备方案", "space_id": "space-a"},
        notifier=lambda *a, **k: calls.append((a, k)))
    assert calls[0][1]["account"] == "space-owner"


def test_radar_notify_ambiguous_owner_passes_none(monkeypatch):
    store = SimpleNamespace(list_members=lambda sid: [
        {"principal_id": "owner-a", "role": "owner"},
        {"principal_id": "owner-b", "role": "owner"},
    ])
    monkeypatch.setattr(
        "src.company_space.company_space_store_if_exists", lambda: store)
    calls = []
    radar._notify(
        {"id": "f2", "verdict": "risk", "label": "库存", "reason": "低",
         "plan": "已备方案", "space_id": "space-a"},
        notifier=lambda *a, **k: calls.append((a, k)))
    assert calls[0][1]["account"] is None
