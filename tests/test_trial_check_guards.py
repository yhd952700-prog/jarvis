"""trial-check guards (2026-12-26, docs/TRIAL-CHECK-20261226.md): false-string decision never
promotes, no duplicate promotion approvals, directory keys never
collide, garbage shapes refuse/read missing."""
from __future__ import annotations

import json

import pytest

from src.ai.trial_zone import TrialZone
from src.common.trial_value import clean_report, dir_key


class _Req:
    id = "ap1"


class _Workflow:
    def __init__(self):
        self.submits = 0
        self.decisions = []

    def submit(self, **kw):
        self.submits += 1
        return _Req()

    def approve(self, *a):
        self.decisions.append(("approve", a))
        return object()

    def reject(self, *a):
        self.decisions.append(("reject", a))
        return object()


class _Gate:
    def __init__(self):
        self.workflow = _Workflow()


class _Formal:
    def __init__(self):
        self.created = []

    def load(self, name):
        return None

    def create_employee(self, **kw):
        self.created.append(kw["name"])


def _zone(tmp_path):
    gate, formal = _Gate(), _Formal()
    return TrialZone(root=tmp_path, formal_store=formal, gate=gate), gate, formal


def test_false_string_decision_never_promotes(tmp_path):
    zone, gate, formal = _zone(tmp_path)
    report = zone.run_trial("bot1", "例程", lambda ctx: {"output": "ok"})
    assert zone.request_promotion("bot1", report["run_id"])["ok"]
    out = zone.decide_promotion("bot1", report["run_id"], "owner",
                                approved="false")
    assert out == {"ok": False, "reason": "invalid_decision_shape"}
    assert gate.workflow.decisions == [] and formal.created == []
    assert zone.get_report("bot1", report["run_id"])["promotion_status"] == "pending"


def test_no_duplicate_promotion_approvals(tmp_path):
    zone, gate, formal = _zone(tmp_path)
    report = zone.run_trial("bot1", "例程", lambda ctx: {"output": "ok"})
    assert zone.request_promotion("bot1", report["run_id"])["ok"]
    again = zone.request_promotion("bot1", report["run_id"])
    assert again["ok"] is False
    assert again["reason"] == "promotion_already_pending"
    assert gate.workflow.submits == 1
    out = zone.decide_promotion("bot1", report["run_id"], "owner",
                                approved=True)
    assert out["promoted"] is True and formal.created == ["bot1"]
    after = zone.request_promotion("bot1", report["run_id"])
    assert after == {"ok": False, "reason": "promotion_already_promoted"}
    assert gate.workflow.submits == 1


def test_dir_keys_never_collide_and_safe_unchanged(tmp_path):
    assert dir_key("bot1") == "bot1"
    assert dir_key("a/b") != dir_key("a-b")
    assert dir_key("..") != dir_key(".")
    zone, _, _ = _zone(tmp_path)
    assert zone.bot_dir("a/b") != zone.bot_dir("a-b")


def test_garbage_shapes_refuse_or_read_missing(tmp_path):
    zone, gate, formal = _zone(tmp_path)
    with pytest.raises(ValueError):
        zone.run_trial(["evil"], "例程", lambda ctx: {"output": 1})
    with pytest.raises(ValueError):
        zone.run_trial("bot1", "x" * 501, lambda ctx: {"output": 1})
    assert zone.get_report(["bot1"], "trial-1") is None
    assert zone.get_report("bot1", "../escape") is None
    report = zone.run_trial(
        "bot1", "例程",
        lambda ctx: {"output": "y" * 30000,
                     "usage": {"model": ["m"], "tokens_in": True,
                               "junk": "z" * 5000}})
    assert len(report["output"]) == 20000
    assert report["estimated_cost"]["usage"] == {}
    # tampered report identity reads as missing
    path = zone.run_dir("bot1", report["run_id"]) / "report.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["run_id"] = "trial-other"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert zone.get_report("bot1", report["run_id"]) is None
    assert clean_report({"bot": "b", "run_id": "r", "status": "weird",
                         "promotion_status": "pending"}, "b", "r")[
        "promotion_status"] == "none"
