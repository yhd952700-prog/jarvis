"""Owner-summary judgement sole authority is the TS
core (dual273 A): src/gateway/owner_summary.py judges
through sidecar/src/owner-summary-judgement.ts via
the resident test transport injected in conftest;
only typed facts cross IPC (viewer/principal/owners/
space ids and exception text stay local) and a core
outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.owner_summary_judgement as contract
from src.gateway import owner_summary as mod


class _Ledger:
    def __init__(self, totals):
        self.totals = totals
        self.calls = []

    def list_tasks(self, **kwargs):
        self.calls.append(kwargs)
        return {"total": self.totals[kwargs["status"]]}


def _patch_sources(monkeypatch, pending=3, notices=2):
    import src.gateway.a2a as a2a
    import src.gateway.approvals as approvals

    monkeypatch.setattr(
        approvals, "pending_approval_count",
        lambda owners, viewer: pending)
    # Double must mirror the real a2a.list_notices signature
    # (owner, *, only_unacked, is_root): owner_summary passes
    # is_root explicitly (unowned notices belong to root only,
    # 80f9cc50b). A stale double raised TypeError, which the
    # per-source guard turned into unread_notifications=None
    # (CI 51753760147/51753760175 shard5). Viewer is None in
    # these tests, so is_root must arrive False.
    def _list_notices(principal, *, only_unacked=True,
                      is_root=False):
        assert only_unacked is True
        assert is_root is False
        return [{}] * notices

    monkeypatch.setattr(a2a, "list_notices", _list_notices)


def test_five_counts_and_window(monkeypatch):
    _patch_sources(monkeypatch)
    ledger = _Ledger({"failed": 1, "running": 4, "completed": 7})
    out = mod.owner_summary(None, now=1_000_000.0, ledger=ledger)
    assert out["counts"] == {
        "pending_approvals": 3, "failed_tasks": 1,
        "running_tasks": 4, "completed_last_24h": 7,
        "unread_notifications": 2}
    assert out["available"] is True
    assert out["window"] == {
        "completed_hours": 24,
        "completed_since": 1_000_000.0 - 86400,
        "completed_until": 1_000_000.0}
    assert out["generated_at"] == 1_000_000.0
    assert set(out["definitions"]) == set(out["counts"])
    done = [c for c in ledger.calls if c["status"] == "completed"][0]
    assert done["completed_since"] == 1_000_000.0 - 86400
    assert done["completed_until"] == 1_000_000.0
    assert done["limit"] == 1
    assert done["offset"] == 0


def test_failed_source_is_null_not_zero(monkeypatch):
    _patch_sources(monkeypatch)

    class _Boom:
        def list_tasks(self, **kwargs):
            raise RuntimeError("ledger down secret")

    out = mod.owner_summary(None, now=10.0, ledger=_Boom())
    assert out["counts"]["failed_tasks"] is None
    assert out["counts"]["pending_approvals"] == 3
    assert out["available"] is False
    assert out["sources"]["failed_tasks"] == {
        "source": "task_ledger", "available": False,
        "error": "暂时读不到，请稍后重试。"}
    assert "secret" not in repr(out)


def test_core_unavailable_fails_closed(monkeypatch):
    _patch_sources(monkeypatch)

    def _down(*args, **kwargs):
        raise contract.OwnerSummaryContractError("core down")

    monkeypatch.setattr(contract, "judge", _down)
    with pytest.raises(contract.OwnerSummaryContractError):
        mod.owner_summary(
            None, now=10.0,
            ledger=_Ledger({"failed": 0, "running": 0,
                            "completed": 0}))


def test_payload_space_claim_refused():
    client = contract.resident_test_client()
    with pytest.raises(contract.OwnerSummaryRefusalError):
        client.call("summary", "global_legacy", {
            "space_id": "other-space",
            "generated_kind": "finite",
            "generated_value": 1.0,
            "rows": []})
