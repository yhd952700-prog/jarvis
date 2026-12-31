"""team-check guards: reconcile adapter garbage shapes fail-closed."""
from unittest.mock import patch

import src.ai.team_reconcile as tr


def _fake_judge(params):
    if params["phase"] == "diff":
        return {"fields": [["title"]]}
    if params["phase"] == "classify":
        return {"targets": [0]}
    return {
        "apply": params["apply"], "store_total": 1, "ledger_team_total": 1,
        "matched": 0, "missing_in_ledger": 0, "mismatched": 1,
        "conflicts": 0, "orphans_in_ledger": 0, "manual_override": 0,
        "applied": sum(params["outcomes"]), "failure_positions": [],
        "failure_total": 0, "zero_diff": False,
        "samples": {"missing_in_ledger": [], "mismatched": [],
                    "conflicts": [], "orphans_in_ledger": [],
                    "manual_override": []},
    }


class _Store:
    def __init__(self, recs):
        self.recs = recs

    def list_all_tasks(self):
        return self.recs


class _Ledger:
    def __init__(self, row=None):
        self.applied = []
        self.row = row or {
            "task_id": "t1", "title": "x", "status": "running",
            "assignee": {"id": "", "name": ""}, "space_id": "",
            "artifacts": [], "human_hold": "false",
        }

    def list_tasks(self, **kw):
        return {"items": [self.row], "total": 1}

    def get_task(self, task_id):
        return None

    def sync_view_task(self, **kw):
        self.applied.append(kw)


_REC = {"task_id": "t1", "title": "y", "status": "running",
        "meta": {}, "artifacts": "abc"}


def test_apply_false_string_never_applies():
    led = _Ledger()
    with patch.object(tr, "_judge", _fake_judge):
        report = tr.reconcile_team_tasks(_Store([_REC]), led, apply="false")
    assert led.applied == []
    assert report["apply"] is False


def test_garbage_sample_limit_and_records_do_not_crash():
    with patch.object(tr, "_judge", _fake_judge):
        report = tr.reconcile_team_tasks(
            _Store(["SECRET", _REC]), _Ledger(),
            sample_limit={"s": "SECRET"})
    assert "SECRET" not in str(report)


def test_diff_facts_garbage_shapes():
    led = _Ledger()
    row = {**led.row, "assignee": "SECRET", "artifacts": "abc"}
    rec = {**_REC, "meta": {"space_id": {"s": "SECRET"}},
           "title": {"s": "SECRET"}}
    facts = tr._diff_facts(led, rec, row)
    assert facts["space_present"] is False
    assert facts["artifacts_eq"] is True  # bare strings never split
    assert "SECRET" not in str(facts)


def test_human_hold_false_string_not_manual_override():
    seen = {}

    def judge(params):
        if params["phase"] == "classify":
            seen["human_hold"] = params["records"][0]["human_hold"]
        return _fake_judge(params)

    with patch.object(tr, "_judge", judge):
        tr.reconcile_team_tasks(_Store([_REC]), _Ledger())
    assert seen["human_hold"] is False


def test_ledger_page_garbage_rows_skipped():
    class Bad:
        def list_tasks(self, **kw):
            return {"items": [{"task_id": {"s": "SECRET"}},
                              {"task_id": "t1", "title": "x"}],
                    "total": "x"}

    rows = tr._ledger_team_rows(Bad())
    assert list(rows) == ["t1"]
