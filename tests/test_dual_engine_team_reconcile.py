"""Dual-engine 222A: team reconcile judgement TS sole authority."""
from __future__ import annotations

from src.ai.team_reconcile import reconcile_team_tasks
from src.dual_engine.team_reconcile_judgement import build_request


def test_contract_shape():
    request = build_request(
        "team_reconcile", "global_legacy", {"phase": "diff"})
    assert request["method"] == "team_reconcile"
    assert request["space_id"] == "global_legacy"


class _Store:
    def __init__(self, records):
        self._records = records

    def list_all_tasks(self):
        return list(self._records)


class _Ledger:
    def __init__(self, rows, others=None):
        self._rows = rows
        self._others = others or {}
        self.synced = []

    def list_tasks(self, *, source, limit, offset):
        assert source == "team"
        items = self._rows[offset:offset + limit]
        return {"items": items, "total": len(self._rows)}

    def get_task(self, task_id):
        return self._others.get(task_id)

    def map_view_status(self, status, *, has_assignee):
        return {"done": "completed"}.get(status, status)

    def sync_team_execution(self, record, *, space_id):
        self.synced.append((record["task_id"], space_id))


def _record(task_id, **over):
    base = {
        "task_id": task_id, "title": "T", "status": "done",
        "agent_id": "a1", "role": "dev", "meta": {"space_id": "s1"},
        "artifacts": ["x"],
    }
    base.update(over)
    return base


def _row(task_id, **over):
    base = {
        "task_id": task_id, "title": "T", "status": "completed",
        "assignee": {"id": "a1", "name": "dev"}, "space_id": "s1",
        "artifacts": ["x"],
    }
    base.update(over)
    return base


def test_classification_counts_and_samples():
    store = _Store([
        _record("ok"), _record("miss"), _record("conf"),
        _record("diff", title="Other"), _record("held", title="Other"),
    ])
    ledger = _Ledger(
        [_row("ok"), _row("diff"), _row("held", human_hold=True),
         _row("orphan")],
        others={"conf": {"task_id": "conf", "source": "goal"}},
    )
    report = reconcile_team_tasks(store, ledger, sample_limit=1)
    assert report["store_total"] == 5
    assert report["ledger_team_total"] == 4
    assert report["matched"] == 1
    assert report["missing_in_ledger"] == 1
    assert report["mismatched"] == 1
    assert report["conflicts"] == 1
    assert report["orphans_in_ledger"] == 1
    assert report["manual_override"] == 1
    assert report["zero_diff"] is False
    assert report["samples"]["missing_in_ledger"] == ["miss"]
    assert report["samples"]["mismatched"] == [
        {"task_id": "diff", "fields": ["title"]}]
    assert report["samples"]["orphans_in_ledger"] == ["orphan"]
    assert report["applied"] == 0


def test_apply_targets_missing_then_mismatched_and_zero_diff():
    store = _Store([_record("miss"), _record("diff", title="Other")])
    ledger = _Ledger([_row("diff")])
    report = reconcile_team_tasks(store, ledger, apply=True)
    assert ledger.synced == [("miss", "s1"), ("diff", "s1")]
    assert report["applied"] == 2
    assert report["failure_total"] == 0

    clean = reconcile_team_tasks(
        _Store([_record("ok")]), _Ledger([_row("ok")]))
    assert clean["zero_diff"] is True
    assert clean["matched"] == 1
