"""Probation check E 2026-12-28 (docs/PROBATION-CHECK-E-20261228.md).

Residual shapes after probation a/b/c + binding a-d: shadow action
keys/values downgraded high-risk classification, secret text rode
summary/reason/origin/history, unbounded pending/history rode the
state view, tampered counters/state spellings fabricated or
promoted, garbage slip ids echoed, and a non-callable fn burned an
approved slip.  Fake clients stand in for the honest TS core.
"""
import pytest

SECRET = "sk-probe1234567890abcdef"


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
    def __init__(self, fn):
        self.fn = fn
        self.calls = []

    def call(self, method, space, params):
        self.calls.append((method, params))
        return self.fn(method, params)


def _install(monkeypatch, fn):
    import src.ai.probation as P

    client = _Client(fn)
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


def _risk(params):
    if params.get("risk") in ("high", "critical"):
        return "high"
    if params.get("kind") in ("delete", "delete_file", "send",
                              "send_external", "external_send",
                              "publish", "payment", "pay",
                              "host_command", "computer_control",
                              "credential"):
        return "high"
    return "normal"


def test_shadow_action_keys_and_values_never_downgrade(monkeypatch):
    def honest(method, params):
        risk = _risk(params)
        if method == "classify":
            return {"risk": risk}
        # supervised: high needs approval, normal allows
        if risk == "high":
            return {"decision": "needs_approval",
                    "reason": "high_risk_requires_approval",
                    "risk": "high", "risk_level": "HIGH",
                    "history_drop": 0}
        return {"decision": "allow",
                "reason": "supervised_normal_action", "risk": "normal"}

    P, client = _install(monkeypatch, honest)
    gate = P.ProbationGate(workflow=_WF())
    for action in (
        {"kind": "ｄｅｌｅｔｅ"},
        {"ｋｉｎｄ": "delete"},
        {"Kind": "delete"},
        {"kind": "dеlete"},  # Cyrillic e
        {"kind": "chat", "risk": "ｈｉｇｈ"},
        {"kind": "chat", "ｒｉｓｋ": "high"},
        {"kind": "send-external"},
        {"kind": "delete", "ｋｉｎｄ": "chat"},  # conflicting shadow
    ):
        assert P.classify_action(action) == "high", action
        verdict = gate.authorize(
            _rec(state="supervised"), "bot1", action)
        assert verdict["decision"] != "allow", action
    # exact high kind still high, ordinary kind still normal
    assert P.classify_action({"kind": "delete"}) == "high"
    assert P.classify_action({"kind": "chat"}) == "normal"


def test_secret_text_never_rides_action_reason_origin(monkeypatch):
    P, _ = _install(monkeypatch, lambda m, p: {
        "decision": "needs_approval",
        "reason": "probation_requires_approval", "risk": "normal",
        "risk_level": "MEDIUM", "history_drop": 0})
    wf = _WF()
    gate = P.ProbationGate(workflow=wf)
    for action in (
        {"kind": "chat", "summary": f"use {SECRET}"},
        {"kind": "chat", "summary": "s.k-probe1234567890abcdef"},
        {"kind": SECRET},
        {"kind": "chat", "ｓｕｍｍａｒｙ": SECRET},
    ):
        rec = _rec()
        verdict = gate.authorize(rec, "bot1", action)
        assert verdict["decision"] == "deny", action
        assert SECRET not in repr(rec)
    assert wf.calls == []
    # decide reason secret / bidi refuses before workflow
    rec = _rec(pending={"apr_1": {"status": "pending"}})
    out = gate.decide(rec, "apr_1", "owner", True,
                      reason=f"ok {SECRET}")
    assert out["ok"] is False and wf.calls == []
    out = gate.decide(rec, "apr_1", "owner", True,
                      reason="ok‮evil")
    assert out["ok"] is False and wf.calls == []
    # new record origin secret / garbage now refuses, nothing created
    with pytest.raises(ValueError):
        P.new_probation_record(origin=SECRET, now=123.0)
    with pytest.raises(ValueError):
        P.new_probation_record(origin="created", now=-5.0)
    with pytest.raises(ValueError):
        P.new_probation_record(origin="created", now=99999999999.0)


def test_state_view_bounded_and_cleaned(monkeypatch):
    def honest(method, params):
        verdict = {
            "state": params.get("state") or "promoted",
            "origin": params.get("origin") or "created",
            "approved_streak": params.get("approved_streak") or 0,
            "total_approved": params.get("total_approved") or 0,
            "total_rejected": params.get("total_rejected") or 0,
            "pending_keep": True, "history_keep": True,
            "legacy": False,
            "created_at": params.get("created_at"),
            "updated_at": params.get("updated_at"),
        }
        if method == "state_view":
            verdict.update({
                "level": 0, "required_streak": 5,
                "pending_approvals": sum(
                    1 for s in params.get("pending_statuses", [])
                    if s == "pending")})
        return verdict

    P, client = _install(monkeypatch, honest)
    pending = {f"apr_{i}": {"status": "pending",
                            "action": {"summary": SECRET}}
               for i in range(20000)}
    history = [{"event": "x", "reason": SECRET, "api_key": SECRET}
               for _ in range(20000)]
    rec = _rec(origin=SECRET, created_at=SECRET,
               updated_at="9999-01-01", pending=pending,
               history=history)
    view = P.probation_state({"probation": rec, "id": SECRET})
    assert SECRET not in repr(view)
    assert len(view["history"]) <= 100
    # pending statuses crossing IPC are bounded
    sent = client.calls[-1][1]["pending_statuses"]
    assert len(sent) <= 10000
    normalised = P.normalise_probation(rec)
    assert SECRET not in repr(normalised)
    assert len(normalised["pending"]) <= 10000
    assert len(normalised["history"]) <= 100


def test_shadow_state_and_tampered_counters_never_promote(monkeypatch):
    def honest(method, params):
        if method == "authorize":
            if params.get("state") == "probation":
                return {"decision": "needs_approval",
                        "reason": "probation_requires_approval",
                        "risk": "normal", "risk_level": "MEDIUM",
                        "history_drop": 0}
            return {"decision": "allow", "reason": "promoted",
                    "risk": "normal"}
        if method == "decide":
            streak = (params.get("approved_streak") or 0) + 1
            promoted = None
            if params.get("state") == "probation" and streak >= 5:
                promoted, streak = "supervised", 0
            return {"state": promoted or params.get("state"),
                    "from_state": params.get("state"),
                    "approved_streak": streak,
                    "total_approved":
                        (params.get("total_approved") or 0) + 1,
                    "total_rejected": params.get("total_rejected"),
                    "promoted_to": promoted,
                    "history_drops": [0, 0] if promoted else [0]}
        if method == "state_view":
            return {"state": params.get("state"),
                    "origin": params.get("origin") or "created",
                    "approved_streak":
                        params.get("approved_streak") or 0,
                    "total_approved":
                        params.get("total_approved") or 0,
                    "total_rejected":
                        params.get("total_rejected") or 0,
                    "pending_keep": True, "history_keep": True,
                    "legacy": False,
                    "created_at": params.get("created_at"),
                    "updated_at": params.get("updated_at"),
                    "level": 0, "required_streak": 5,
                    "pending_approvals": 0}
        raise AssertionError(method)

    P, _ = _install(monkeypatch, honest)
    gate = P.ProbationGate(workflow=_WF())
    for state in ("ｐｒｏｂａｔｉｏｎ", "Probation", " probation "):
        verdict = gate.authorize(_rec(state=state), "bot1",
                                 {"kind": "chat"})
        assert verdict["decision"] == "needs_approval", state
    # tampered streak 999 / negative totals: one approval must not
    # promote, counters read judged non-negative
    rec = _rec(approved_streak=999, total_approved=-100,
               total_rejected=-5,
               pending={"apr_1": {"status": "pending"}})
    out = gate.decide(rec, "apr_1", "owner", True)
    assert out["ok"] is True
    assert out["promoted_to"] is None
    assert rec["state"] == "probation"
    assert rec["approved_streak"] >= 0
    assert rec["total_approved"] >= 0
    assert rec["total_rejected"] >= 0


def test_garbage_slip_and_state_never_echo(monkeypatch):
    def honest(method, params):
        return {"state": "probation", "origin": "created",
                "approved_streak": 0, "total_approved": 0,
                "total_rejected": 0, "pending_keep": True,
                "history_keep": True, "legacy": False,
                "created_at": None, "updated_at": None,
                "allowed": False, "reason": "approval_not_valid",
                "action": "invalid"}

    P, _ = _install(monkeypatch, honest)
    for slip in (SECRET, ["x", SECRET], {"api_key": SECRET}):
        out = P.check_dispatch(_rec(), "bot1", slip)
        assert out["allowed"] is False
        assert SECRET not in repr(out)
    gate = P.ProbationGate(workflow=_WF())
    with pytest.raises(ValueError) as excinfo:
        gate.set_state(_rec(), SECRET, "owner")
    assert SECRET not in str(excinfo.value)


def test_noncallable_fn_never_burns_slip(monkeypatch):
    P, _ = _install(monkeypatch, lambda m, p: {
        "allowed": True, "reason": "approved"})
    gate = P.ProbationGate(workflow=_WF())
    rec = _rec(pending={"apr_1": {"status": "approved",
                                  "consumed": False}})
    out = gate.execute_approved(rec, "apr_1", None)
    assert out["executed"] is False
    assert rec["pending"]["apr_1"]["consumed"] is False
    # record extra secret/shadow keys are cleaned at the gate
    P2, _ = _install(monkeypatch, lambda m, p: {
        "decision": "deny",
        "reason": "high_risk_unavailable_on_probation",
        "risk": "high", "history_drop": 0})
    gate2 = P2.ProbationGate(workflow=_WF())
    rec2 = _rec(api_key=SECRET, **{"ｓｔａｔｅ": "promoted"})
    gate2.authorize(rec2, "bot1", {"kind": "delete"})
    assert SECRET not in repr(rec2)
    assert "ｓｔａｔｅ" not in rec2
