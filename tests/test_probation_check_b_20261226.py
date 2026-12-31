"""Probation check B 2026-12-26 (docs/PROBATION-CHECK-B-20261226.md).

Shape judgement on the ProbationGate surface: a string "false"
decision must never approve, garbage ids/containers must not crash
or orphan a submitted approval, and bot/action/by/reason text must
not be str()-ified or unbounded into pending/history/audit.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class _Req:
    id = "apr_1"


class _WF:
    def __init__(self):
        self.calls = []

    def submit(self, **kw):
        self.calls.append(("submit", kw))
        return _Req()

    def approve(self, *a):
        self.calls.append(("approve", a))
        return _Req()

    def reject(self, *a):
        self.calls.append(("reject", a))
        return _Req()

    def status(self, _id):
        return "approved"


def _gate():
    from src.ai.probation import ProbationGate

    wf = _WF()
    return ProbationGate(workflow=wf), wf


def _rec(**kw):
    rec = {
        "state": "probation", "origin": "created", "approved_streak": 0,
        "total_approved": 0, "total_rejected": 0, "pending": {},
        "history": [],
    }
    rec.update(kw)
    return rec


def test_false_string_decision_never_approves():
    gate, wf = _gate()
    rec = _rec(pending={"apr_1": {"status": "pending"}})
    out = gate.decide(rec, "apr_1", "owner", "false")
    assert out["ok"] is False
    assert wf.calls == []
    assert rec["pending"]["apr_1"]["status"] == "pending"
    assert rec["total_approved"] == 0


def test_decide_garbage_id_approver_reason_containers():
    gate, wf = _gate()
    rec = _rec(pending={"apr_1": {"status": "pending"}})
    assert gate.decide(rec, ["apr_1"], "owner", True)["ok"] is False
    assert gate.decide(rec, "apr_1", ["owner"], True)["ok"] is False
    assert gate.decide(rec, "apr_1", "owner", True, "x" * 5000)["ok"] is False
    bad = _rec(pending=[])
    assert gate.decide(bad, "apr_1", "owner", True)["ok"] is False
    bad2 = _rec(pending={"apr_1": {"status": "pending"}}, history="x")
    assert gate.decide(bad2, "apr_1", "owner", True)["ok"] is False
    assert wf.calls == []


def test_authorize_garbage_never_submits_orphan():
    gate, wf = _gate()
    for rec, bot, action in [
        (_rec(pending=[]), "bot", {"kind": "chat", "summary": "hi"}),
        (_rec(history="x"), "bot", {"kind": "chat", "summary": "hi"}),
        (_rec(), ["bot"], {"kind": "chat", "summary": "hi"}),
        (_rec(), "bot", {"kind": "chat", "summary": ["hi"]}),
        (_rec(), "bot", {"kind": "chat", "summary": "x" * 100000}),
        (_rec(), "bot", "chat"),
    ]:
        out = gate.authorize(rec, bot, action)
        assert out["decision"] == "deny", out
    assert wf.calls == []


def test_execute_and_dispatch_garbage_id():
    from src.ai.probation import check_dispatch

    gate, _wf = _gate()
    ran = []
    out = gate.execute_approved(_rec(), ["apr_1"], lambda: ran.append(1))
    assert out["executed"] is False and ran == []
    out = check_dispatch(_rec(), "bot", ["apr_1"])
    assert out["allowed"] is False and out["mutated"] is False


def test_set_state_garbage_by_reason_refused():
    gate, _wf = _gate()
    rec = _rec()
    for by, reason in [(["owner"], ""), ("owner", "x" * 5000), ("", "")]:
        try:
            gate.set_state(rec, "promoted", by, reason)
        except ValueError:
            pass
        else:
            raise AssertionError((by, reason[:10]))
        assert rec["state"] == "probation"


def test_probation_check_b_doc_present():
    doc = os.path.join(ROOT, "docs/PROBATION-CHECK-B-20261226.md")
    text = open(doc, encoding="utf-8").read()
    assert "probation_value" in text
    assert '"false"' in text
