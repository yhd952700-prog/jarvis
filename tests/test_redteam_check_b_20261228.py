"""Redteam-check-b: shadow identity must not bypass approval/budget.

Probed 2026-12-28 (temp dir only): approver ``ａｌｉｃｅ`` /
``аlice`` / ``ｈｕｍａｎ：ａｌｉｃｅ`` self-approved alice's
request; employee ``аlice`` always passed require_employee_budget
while record_goal_usage dropped the usage (unlimited spend);
``human:alice`` was a second budget bucket beside ``alice`` and
reserved ``role:admin``/``null`` got their own buckets.
"""
import pytest

from src.common.owner_value import decider_allowed, is_human_principal
from src.common.principal_names import (
    normalize_principal, principal_or_none, principals_or_empty)


def test_shadow_principal_is_one_identity():
    assert principal_or_none("ａｌｉｃｅ") == "alice"
    assert principal_or_none("ｈｕｍａｎ：ａｌｉｃｅ") == "alice"
    assert principal_or_none("human:ａｌｉｃｅ") == "alice"
    assert normalize_principal("ｏｗｎｅｒ") == "owner"
    assert is_human_principal("ｏｗｎｅｒ") is True
    # Mixed-script homoglyph is impersonation, never an identity;
    # pure non-Latin and accented names stay.
    assert principal_or_none("аlice") is None
    assert principal_or_none("Αlice") is None
    assert principal_or_none("алиса") == "алиса"
    assert principal_or_none("café") == "café"
    assert principal_or_none("中文名") == "中文名"
    # Space-visibility identity set: one alice, homoglyph dropped.
    assert principals_or_empty(["ａｌｉｃｅ", "аlice", "alice"]) == {"alice"}


def test_shadow_approver_cannot_self_approve():
    from src.ai.approval import ApprovalWorkflow

    class Audit:
        def log_event(self, **kw):
            pass

    wf = ApprovalWorkflow(audit_store=Audit())
    for approver in ("alice", "human:alice", "ｈｕｍａｎ：ａｌｉｃｅ",
                     "ａｌｉｃｅ", "аlice", "ALICE"):
        req = wf.submit("s", "a", "alice")
        assert wf.approve(req.id, approver) is None, approver
        assert wf.status(req.id) == "pending"
    # Legacy shadow requester row vs canonical approver: same shadow.
    assert decider_allowed("аlice", "alice") is False
    assert decider_allowed("ａｌｉｃｅ", "alice") is False
    assert decider_allowed("alice", "bob") is True
    # Fullwidth requester is stored as the one identity.
    req = wf.submit("s", "a", "ａｌｉｃｅ")
    assert req.requester == "alice"
    assert wf.approve(req.id, "alice") is None


def _budget(tmp_path, monkeypatch):
    from src.ai import budget

    path = str(tmp_path / "budgets.json")
    monkeypatch.setattr(budget, "default_path", lambda: path)
    monkeypatch.setattr(
        budget, "legacy_default_path", lambda: str(tmp_path / "legacy.json"))
    return budget


def test_homoglyph_employee_budget_fails_closed(tmp_path, monkeypatch):
    budget = _budget(tmp_path, monkeypatch)
    with pytest.raises(budget.BudgetExceeded):
        budget.require_employee_budget("аlice")
    with pytest.raises(budget.BudgetError):
        budget.set_employee_budget("аlice", {"cost_limit": 0})
    with pytest.raises(budget.BudgetError):
        budget.grant_employee_budget_release("аlice", extra_cost=100)
    assert budget.record_goal_usage(
        "аlice", {"calls": 1, "total_tokens": 10}) is None


def test_budget_shadow_and_reserved_names_one_bucket(tmp_path, monkeypatch):
    budget = _budget(tmp_path, monkeypatch)
    budget.set_employee_budget("alice", {"cost_limit": 0})
    # human:/fullwidth spellings are alice, not a fresh bucket.
    with pytest.raises(budget.BudgetExceeded):
        budget.require_employee_budget("human:alice")
    with pytest.raises(budget.BudgetExceeded):
        budget.require_employee_budget("ａｌｉｃｅ")
    recorded = budget.record_goal_usage(
        "human:alice", {"calls": 3, "total_tokens": 30})
    assert recorded["usage"]["calls"] == 3
    assert budget.get_employee_budget("alice")["usage"]["calls"] == 3
    # Reserved identities never get a budget bucket.
    for name in ("role:admin", "ｒｏｌｅ：ａｄｍｉｎ", "null", "none",
                 "undefined", "n/a", "global_legacy"):
        with pytest.raises(budget.BudgetError):
            budget.set_employee_budget(name, {"cost_limit": 0})
        with pytest.raises(budget.BudgetExceeded):
            budget.require_employee_budget(name)
    # Real names keep working.
    assert budget.require_employee_budget("café")["exceeded"] is False
    assert budget.require_employee_budget("中文名")["exceeded"] is False
