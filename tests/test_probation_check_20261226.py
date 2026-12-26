"""Probation check 2026-12-26: slip consume/submit persist failure
must fail closed on both dispatch paths (docs/PROBATION-CHECK-20261226.md).

check_dispatch mutates the probation record when it submits an
approval or consumes an approved slip. If that mutation cannot be
persisted, proceeding as allowed loses the consumption on reload --
the same approved slip can be replayed for another dispatch. The
gate decide path already rolls back on persist failure (F3); the two
dispatch callers must not swallow it either.
"""
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _Employee:
    name = "prob-bot"
    probation = {"state": "probation", "pending": {}, "history": []}


def _boom(_employee):
    raise OSError("disk full")


def test_pump_gate_persist_failure_does_not_allow():
    from src.ai import pump_binding

    emp = _Employee()
    gate = pump_binding.build_probation_gate(
        employee_loader=lambda key: emp,
        employee_saver=_boom,
        check_dispatch_fn=lambda record, bot_key, approval_id=None: {
            "allowed": True, "reason": "approved_dispatch",
            "mutated": True, "approval_id": approval_id,
        },
    )
    verdict = gate({"bot_id": "prob-bot", "probation_approval_id": "apr_1"})
    assert verdict["allow"] is False
    assert verdict["reason"] == "probation_persist_failed"


def test_ai_management_gate_persist_failure_raises_503(monkeypatch):
    from src.ai import probation as probation_mod
    from src.gateway.ai_management import AIStateManager, GoalWorkError

    monkeypatch.setattr(
        probation_mod, "check_dispatch",
        lambda record, bot_key, approval_id=None: {
            "allowed": True, "reason": "approved_dispatch",
            "mutated": True, "approval_id": approval_id,
        },
    )
    manager = object.__new__(AIStateManager)
    manager._save_employee = _boom
    with pytest.raises(GoalWorkError) as exc:
        manager._employee_probation_gate(_Employee(), approval_id="apr_1")
    assert exc.value.status_code == 503
    assert exc.value.code == "probation_persist_failed"


def test_probation_check_doc_present():
    doc = os.path.join(ROOT, "docs/PROBATION-CHECK-20261226.md")
    text = open(doc, encoding="utf-8").read()
    assert "probation_persist_failed" in text
    assert "replay" in text
