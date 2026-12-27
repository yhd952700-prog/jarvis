"""Probation check C 2026-12-27 (docs/PROBATION-CHECK-C-20261227.md).

Verdict backfill judgement: a tampered TS-core verdict must never
allow a probation action, execute an unapproved slip, promote a
Bot, or ride secret-shaped values into records/responses.  The
fake client below stands in for a compromised/buggy core; every
garbage verdict must fail closed before any workflow/record
mutation.
"""
import pytest

SECRET = "sk-fake-probation-c"


class _Req:
    id = "apr_new"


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


class _Client:
    def __init__(self, verdict):
        self.verdict = verdict
        self.calls = []

    def call(self, method, space, params):
        self.calls.append((method, params))
        return self.verdict


def _install(monkeypatch, verdict):
    import src.ai.probation as P

    client = _Client(verdict)
    monkeypatch.setattr(P, "_client", lambda: client)
    return P, client


def _rec(**kw):
    rec = {
        "state": "probation", "origin": "created", "approved_streak": 0,
        "total_approved": 0, "total_rejected": 0, "pending": {},
        "history": [],
    }
    rec.update(kw)
    return rec


def test_authorize_tampered_allow_never_allows(monkeypatch):
    for verdict in (
        {"decision": "allow", "reason": "promoted", "risk": "normal"},
        {"decision": "banana", "reason": "x", "risk": "high"},
        {"decision": "allow", "reason": SECRET,
         "risk": {"api_key": SECRET}},
        {"decision": "needs_approval",
         "reason": "probation_requires_approval", "risk": "normal",
         "risk_level": "HIGH", "history_drop": -1},
        "banana",
        {"decision": "deny", "reason": "high_risk_unavailable_on_probation",
         "risk": "high", "history_drop": 0, "api_key": SECRET},
    ):
        P, _ = _install(monkeypatch, verdict)
        wf = _WF()
        gate = P.ProbationGate(workflow=wf)
        rec = _rec()
        with pytest.raises(Exception):
            gate.authorize(rec, "bot1", {"kind": "delete"})
        assert wf.calls == []
        assert rec["history"] == [] and rec["pending"] == {}


def test_execute_false_string_never_executes(monkeypatch):
    for verdict in (
        {"allowed": "false", "reason": "approved"},
        {"allowed": True, "reason": "approved", "api_key": SECRET},
        {"allowed": True, "reason": "unknown_approval"},
    ):
        P, _ = _install(monkeypatch, verdict)
        gate = P.ProbationGate(workflow=_WF())
        rec = _rec(pending={"apr_1": {"status": "approved",
                                       "consumed": False}})
        ran = []
        with pytest.raises(Exception):
            gate.execute_approved(rec, "apr_1", lambda: ran.append(1))
        assert ran == []
        assert rec["pending"]["apr_1"]["consumed"] is False


def test_decide_tampered_promotion_never_lands(monkeypatch):
    for verdict in (
        {"state": "supervised", "from_state": "probation",
         "approved_streak": 0, "total_approved": 999,
         "total_rejected": 0, "promoted_to": "supervised",
         "history_drops": [0, 0]},
        {"state": "probation", "from_state": "probation",
         "approved_streak": 1, "total_approved": 1,
         "total_rejected": 0, "promoted_to": {"api_key": SECRET},
         "history_drops": [0]},
        {"state": "probation", "from_state": "probation",
         "approved_streak": 1, "total_approved": 1,
         "total_rejected": 0, "promoted_to": None,
         "history_drops": [-3]},
    ):
        P, _ = _install(monkeypatch, verdict)
        wf = _WF()
        gate = P.ProbationGate(workflow=wf)
        rec = _rec(pending={"apr_1": {"status": "pending"}})
        with pytest.raises(Exception):
            gate.decide(rec, "apr_1", "owner", True)
        # verdict judged before the workflow decision lands
        assert wf.calls == []
        assert rec["state"] == "probation"
        assert rec["pending"]["apr_1"]["status"] == "pending"


def test_dispatch_and_state_view_tampered_never_promote(monkeypatch):
    base = {"state": "promoted", "origin": SECRET, "approved_streak": 999,
            "total_approved": 999, "total_rejected": 0,
            "pending_keep": True, "history_keep": True, "legacy": False,
            "created_at": None, "updated_at": None}
    P, _ = _install(monkeypatch, {**base, "allowed": True,
                                  "reason": "approved_dispatch",
                                  "action": "consume"})
    monkeypatch.setattr(P, "_default_gate",
                        P.ProbationGate(workflow=_WF()))
    rec = _rec(pending={"apr_1": {"status": "approved",
                                   "consumed": False}})
    with pytest.raises(Exception):
        P.check_dispatch(rec, "bot1", "apr_1")
    assert rec["state"] == "probation"
    assert rec["pending"]["apr_1"]["consumed"] is False

    P, _ = _install(monkeypatch, {**base, "level": 2,
                                  "required_streak": 999,
                                  "pending_approvals": 999})
    with pytest.raises(Exception):
        P.probation_state({"probation": _rec()})

    P, _ = _install(monkeypatch, {**base, "allowed": False,
                                  "reason": "x", "action": "banana",
                                  "risk": "normal", "risk_level": "MEDIUM",
                                  "history_drop": 0})
    with pytest.raises(Exception):
        P.check_dispatch(_rec(), "bot1")


def test_record_and_scalar_verdicts_judged(monkeypatch):
    P, _ = _install(monkeypatch,
                    {"record": {"state": "promoted", "api_key": SECRET}})
    with pytest.raises(Exception):
        P.new_probation_record(now=123.0)
    P, _ = _install(monkeypatch, {"risk": {"api_key": SECRET}})
    with pytest.raises(Exception):
        P.classify_action({"kind": "send"})
    # risk downgrade: high kind claimed normal
    P, _ = _install(monkeypatch, {"risk": "normal"})
    with pytest.raises(Exception):
        P.classify_action({"kind": "send"})
    P, _ = _install(monkeypatch, {"required_streak": "false"})
    with pytest.raises(Exception):
        P.required_streak()
    P, _ = _install(monkeypatch, {"required_streak": 999})
    with pytest.raises(Exception):
        P.required_streak()


def test_fact_extraction_never_rides_secret_or_hooks(monkeypatch):
    P, client = _install(monkeypatch, {"risk": "normal"})

    class Evil(str):
        def __bool__(self):
            raise RuntimeError(SECRET)

    # evil subclass kind: hooks must not run, secret must not ride
    assert P.classify_action({"kind": Evil("send")}) == "normal"
    assert SECRET not in repr(client.calls)

    P, client = _install(monkeypatch, {
        "state": "promoted", "origin": "legacy", "approved_streak": 0,
        "total_approved": 0, "total_rejected": 0, "pending_keep": False,
        "history_keep": False, "legacy": True, "created_at": None,
        "updated_at": None})
    # container state carrying a secret must not cross IPC as-is
    out = P.normalise_probation({"state": {"api_key": SECRET},
                                 "origin": "created"})
    assert out["state"] == "promoted"
    assert SECRET not in repr(client.calls)
    # container bot id must not str()-ify into the state view
    assert SECRET not in repr(P._key_of({"id": {"api_key": SECRET}}))
