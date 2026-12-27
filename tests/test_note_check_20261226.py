"""Note check 2026-12-26: persisted note fields bounded at authority.

登记: docs/NOTE-CHECK-20261226.md
"""
from __future__ import annotations

from datetime import date

import pytest

from src.calendar_ledger.ledger import Expense, LedgerStore
from src.common.note_value import note_or_none
from src.gateway.meetings import WrapupStore
from src.permission_center.service import (
    PermissionCenterService, PermissionValidationError)
from src.permission_center.store import PermissionCenterStore
from src.workbench.agent_registry import WorkbenchAgentRegistry
from src.workbench.store import WorkbenchStore


def test_note_authority():
    assert note_or_none("  ok  ", 10) == "ok"
    assert note_or_none("   ", 10) == ""
    assert note_or_none("x" * 11, 10) is None
    for bad in (None, 1, True, ["x"], {"x": 1}):
        assert note_or_none(bad, 10) is None


def _svc(tmp_path):
    db = str(tmp_path / "workbench.db")
    registry = WorkbenchAgentRegistry(db)
    WorkbenchStore(db).create_bot("alice", {"id": "agent-1", "name": "a"})
    return PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=registry.exists)


def test_decision_note_bounded_stays_pending(tmp_path):
    svc = _svc(tmp_path)
    req = svc.create_approval_request(
        agent_id="agent-1", title="t", category="filesystem",
        action="delete", operation_type="delete", actor="bot:agent-1")
    for bad in ("x" * 1001, ["x"], None):
        with pytest.raises(PermissionValidationError):
            svc.decide_approval_request(req["request_id"], True, note=bad)
    decided = svc.decide_approval_request(
        req["request_id"], True, note="  fine  ")
    assert decided["decision_note"] == "fine"


def test_meeting_notes_bounded(tmp_path):
    store = WrapupStore(str(tmp_path / "m.db"))
    with pytest.raises(ValueError):
        store.save("e1", title="t", decisions=[], follow_ups=[],
                   task_ids=[], notes="x" * 5001, account_id="a")
    with pytest.raises(ValueError):
        store.save("e1", title="t", decisions=[], follow_ups=[],
                   task_ids=[], notes=["x"], account_id="a")
    saved = store.save("e1", title="t", decisions=[], follow_ups=[],
                       task_ids=[], notes="  hi  ", account_id="a")
    assert saved["notes"] == "hi"


def test_expense_note_bounded(tmp_path):
    store = LedgerStore(tmp_path / "l.db")
    base = dict(id="e1", occurred_on=date(2026, 12, 26),
                amount_cents=100, category="food")
    with pytest.raises(ValueError):
        store.add(Expense(**base, note="x" * 501))
    with pytest.raises(ValueError):
        store.add(Expense(**{**base, "id": "e2"}, note=["x"]))
    added = store.add(Expense(**{**base, "id": "e3"}, note="  hi  "))
    assert added.note == "hi"
    assert store.get("e3").note == "hi"
