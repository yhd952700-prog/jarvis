"""decision-check-b 20261227: intel decision adapter/verdict judged."""
import pytest

SECRET = "SECRET-decision-b"


def _evil_dict():
    class E(dict):
        def get(self, *a, **k):
            raise RuntimeError(SECRET)
    return E()


def test_envelope_build_judged():
    from src.dual_engine import intel_decision_judgement as c

    assert c.envelope_space_id(None) == "global_legacy"
    assert c.envelope_space_id(" s1 ") == "s1"
    for bad in ({"api_key": SECRET}, ["x"], "x" * 100000,
                type("E", (str,), {
                    "strip": lambda s: (_ for _ in ()).throw(
                        RuntimeError(SECRET))})("s1")):
        with pytest.raises(c.IntelDecisionContractError) as e:
            c.envelope_space_id(bad)
        assert SECRET not in str(e.value)
    with pytest.raises(c.IntelDecisionContractError):
        c.build_request(["risk_signals"], "s1")
    with pytest.raises(c.IntelDecisionContractError) as e:
        c.build_request(SECRET, "s1")
    assert SECRET not in str(e.value)
    with pytest.raises(c.IntelDecisionContractError):
        c.build_request("risk_signals", "s1", "abc")
    with pytest.raises(c.IntelDecisionContractError):
        c.build_request("risk_signals", "s1", _evil_dict())
    req = c.build_request("risk_signals", "s1", {
        "api_key": SECRET, "phase": "body"})
    assert SECRET not in repr(req)
    assert req["params"]["phase"] == "body"


def test_unwrap_judged():
    from src.dual_engine import intel_decision_judgement as c

    with pytest.raises(c.IntelDecisionContractError):
        c.unwrap_response("nope")
    with pytest.raises(c.IntelDecisionContractError):
        c.unwrap_response(_evil_dict())
    with pytest.raises(c.IntelDecisionContractError) as e:
        c.unwrap_response({"ok": False, "error": {
            "name": {"k": SECRET}, "message": {"k": SECRET},
            "reason": {"k": SECRET},
            "params": {"api_key": SECRET}}})
    assert SECRET not in str(e.value)
    with pytest.raises(c.IntelDecisionContractError) as e:
        c.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET, "reason": SECRET,
            "params": {"api_key": SECRET}}})
    assert SECRET not in str(e.value)
    with pytest.raises(c.IntelDecisionRefusalError) as e:
        c.unwrap_response({"ok": False, "error": {
            "name": "IntelDecisionCoreError",
            "reason": "space_mismatch",
            "message": "payload space does not match",
            "params": {"api_key": SECRET}}})
    assert e.value.reason == "space_mismatch"
    assert SECRET not in str(e.value)
    assert SECRET not in repr(e.value.params)


def test_transport_sidecar_no_echo_no_garbage_touch():
    from src.dual_engine import intel_decision_judgement as c
    from src.dual_engine.computer import SidecarUnavailableError

    def boom(req):
        raise RuntimeError(SECRET)
    with pytest.raises(SidecarUnavailableError) as e:
        c.IntelDecisionClient(boom).call("risk_signals", "s1", {})
    assert SECRET not in str(e.value)

    calls = []

    class Side:
        def call(self, *a, **k):
            calls.append((a, k))
            raise RuntimeError(SECRET)
    with pytest.raises(SidecarUnavailableError) as e:
        c.sidecar_transport(Side())(
            {"space_id": "s1", "method": "risk_signals",
             "params": {}})
    assert SECRET not in str(e.value)
    calls.clear()
    for req in ({"space_id": {"k": SECRET},
                 "method": "risk_signals", "params": {}},
                {"space_id": "s1", "method": ["risk_signals"],
                 "params": {}},
                {"space_id": "s1", "method": "risk_signals",
                 "params": "abc"},
                "garbage"):
        with pytest.raises(SidecarUnavailableError):
            c.sidecar_transport(Side())(req)
    assert calls == []

    class Ok:
        def call(self, *a, **k):
            calls.append((a, k))
            return {"outcome": {"action": "continue"}}
    out = c.sidecar_transport(Ok())(
        {"space_id": "s1", "method": "risk_signals",
         "params": {"api_key": SECRET, "phase": "space"}})
    assert out["ok"] is True and SECRET not in repr(calls)

    class Garbage:
        def call(self, *a, **k):
            return "garbage"
    with pytest.raises(SidecarUnavailableError):
        c.sidecar_transport(Garbage())(
            {"space_id": "s1", "method": "risk_signals",
             "params": {}})


def _fake_judge(monkeypatch, verdicts):
    import src.dual_engine.intel_decision_judgement as dual
    it = iter(verdicts)
    monkeypatch.setattr(dual, "judge", lambda m, e, p: next(it))


def test_verdict_tamper_fail_closed(monkeypatch):
    from src.intelligence import decision

    # forecast: executed/approval/sensitive tamper, extra secret
    _fake_judge(monkeypatch, [
        {"action": "continue"},
        {"action": "forecast", "decision_ready": True,
         "reasons": [], "confidence": 0.9,
         "approval_required": False, "sensitive_action": False,
         "executed": True, "api_key": SECRET}])
    with pytest.raises(Exception) as e:
        decision.forecast_decision_gate(
            "s1", sample_count=99, action_kind="payment",
            forecast={"confidence": 0.9, "basis": "x"})
    assert SECRET not in str(e.value)

    # raise source container / evil verdict / action container
    for verdicts in (
            [{"action": "continue"},
             {"action": "raise", "source": {"k": SECRET}}],
            [_evil_dict()],
            [{"action": "continue"}, {"action": {"k": SECRET}}]):
        _fake_judge(monkeypatch, verdicts)
        with pytest.raises(Exception) as e:
            decision.forecast_decision_gate(
                "s1", sample_count=1, forecast=None,
                action_kind="x")
        assert SECRET not in str(e.value)

    # score: order -1 wrap + recommendation tamper
    _fake_judge(monkeypatch, [
        {"action": "continue"},
        {"action": "score", "weights_norm": [1.0],
         "order": [-1, 0], "scores": [1.0, 2.0],
         "breakdowns": [[1.0], [2.0]],
         "dropped_cross_space": 0, "recommendation_index": -1,
         "decided_by_hughes": True}])
    with pytest.raises(Exception):
        decision.score_options(
            "s1", weights={"cost": 1}, options=[
                {"id": "a", "scores": {"cost": 9},
                 "evidence_ref": "e1"},
                {"id": "b", "scores": {"cost": 6},
                 "evidence_ref": "e2"}])

    # risk: auto action / probability / alert wrap
    _fake_judge(monkeypatch, [
        {"action": "continue"},
        {"action": "risk", "breached": [True],
         "levels": ["alert"], "probability": 0.99,
         "probability_notes": ["rule_signal_only_no_model"],
         "alert_indices": [-1], "dropped_cross_space": 0,
         "auto_action_taken": True,
         "approval_required_for_action": False}])
    with pytest.raises(Exception):
        decision.risk_signals("s1", signals=[
            {"name": "stock", "value": 3, "threshold": 10,
             "direction": "below", "samples": 50}])

    # opportunity: contacted / order wrap
    _fake_judge(monkeypatch, [
        {"action": "continue"},
        {"action": "opportunity", "order": [-1],
         "age_days_rounded": [1.0], "stale": [False],
         "rejected": 0, "dropped_cross_space": 0,
         "contacted_anyone": True}])
    with pytest.raises(Exception):
        decision.opportunity_cards(
            "s1", now="2026-12-23T00:00:00Z", signals=[
                {"title": "Demand up", "source": "rss",
                 "observed_at": "2026-12-22T00:00:00Z",
                 "relevance": 2}])
