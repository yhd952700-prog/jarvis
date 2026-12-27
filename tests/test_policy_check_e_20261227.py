"""policy-check-e: budget/email policy adapter shapes fail-closed."""
import math
from unittest.mock import patch

import pytest

import src.integrations.paperclip.budget_policy as bp
import src.company_space.email_policy as ep

EVAL = {"policy_id": "x", "scope_type": "space", "scope_id": "s",
        "metric": "billed_cents", "window_kind": "lifetime",
        "amount": "100", "space_id": "", "observed_amount": "1",
        "remaining_amount": "99", "utilization_percent": 1.0,
        "warn_percent": 80, "hard_stop_enabled": False,
        "unpriced_usage_policy": "allow", "unpriced_event_count": "0",
        "unpriced_usage_blocked": False, "is_active": True,
        "status": "ok", "threshold_type": None,
        "window_start_ms": None, "window_end_ms": None,
        "incident": None, "recommended_action": "none"}


def test_evaluate_usd_garbage_never_rides_or_fake_flags():
    calls = []
    def fake(m, s, p):
        calls.append((m, s, p)); return {"evaluation": dict(EVAL)}
    with patch.object(bp, "_call", fake):
        with pytest.raises(ValueError):
            bp.evaluate_usd_budget(
                limit_usd={"api_key": "SECRET"}, observed_usd=1.0,
                scope_type="space", scope_id="s")
        with pytest.raises(ValueError):
            bp.evaluate_usd_budget(
                limit_usd=1.0, observed_usd=math.nan,
                scope_type="space", scope_id="s")
        bp.evaluate_usd_budget(
            limit_usd=10.0, observed_usd=1.0, scope_type="space",
            scope_id={"k": "SECRET"}, space_id=["SECRET"],
            unpriced_event_count=True, hard_stop_enabled="false",
            is_active="false")
    _, space, params = calls[-1]
    assert "SECRET" not in repr((space, params))
    assert params["hard_stop_enabled"] is False
    assert params["is_active"] is False
    assert params["unpriced_event_count"] == 0
    assert params["scope_id"] == "" and params["space_id"] == ""


def test_usd_to_micro_garbage_rejected_before_core():
    with patch.object(bp, "_call") as call:
        for bad in ({"api_key": "SECRET"}, True, math.inf, "5", None):
            with pytest.raises(ValueError):
                bp.usd_to_micro(bad)
        call.assert_not_called()
    with patch.object(bp, "_call", return_value={"micro": True}):
        with pytest.raises(ValueError):
            bp.usd_to_micro(1.5)


def test_evaluation_garbage_verdict_judged():
    raw = dict(EVAL, policy_id={"api_key": "SECRET"},
               scope_id=["SECRET"], amount=True, space_id={"x": 1},
               remaining_amount=1.9,
               utilization_percent={"api_key": "SECRET"},
               warn_percent=True, unpriced_event_count=True,
               window_start_ms=True, window_end_ms=math.inf,
               recommended_action={"api_key": "SECRET"})
    ev = bp._evaluation_from(raw)
    assert "SECRET" not in repr(ev)
    assert ev.amount == 0 and ev.warn_percent == 0
    assert ev.unpriced_event_count == 0
    assert ev.utilization_percent is None
    assert ev.window_start is None and ev.window_end is None
    assert ev.recommended_action == "none"


def test_evaluation_non_mapping_incident_ignored():
    ev = bp._evaluation_from(dict(EVAL, incident="junk"))
    assert ev.incident is None


def test_email_container_space_never_repr():
    seen = []
    class C:
        def call(self, m, s, p):
            seen.append((m, s, p)); return {}
    with patch.object(ep, "_core_client", lambda: C()):
        ep._call("check_member_email", {"api_key": "SECRET"}, {})
    assert "SECRET" not in repr(seen)
