"""deadline-check guards: garbage deadlines fail closed, never hang/crash."""
import math

from src.common.deadline_value import (
    derived_epoch_deadline,
    epoch_deadline_or_none,
    monotonic_deadline,
    wait_seconds_or_default,
    wall_deadline,
)
from src.compliance.gdpr import DataSubjectRequest, DataSubjectRight


def test_wait_seconds_judged():
    assert wait_seconds_or_default(5, 1.2) == 5.0
    assert wait_seconds_or_default(0, 1.2) == 0.0
    for bad in ("5", [], {}, None, True, float("nan"), float("inf"), -1, 1e308):
        assert wait_seconds_or_default(bad, 1.2) == 1.2
    assert wait_seconds_or_default(999999, 1.2, high=60.0) == 1.2
    assert wait_seconds_or_default("x", "y") == 10.0


def test_monotonic_and_wall_deadline_bounded():
    assert monotonic_deadline(5, 1.0, clock=lambda: 100.0) == 105.0
    assert monotonic_deadline(float("inf"), 2.0, clock=lambda: 100.0) == 102.0
    assert monotonic_deadline([], 2.0, clock=lambda: float("nan")) >= 2.0
    assert wall_deadline("x", 3.0, clock=lambda: 1000.0) == 1003.0
    assert math.isfinite(wall_deadline(1e308, 3.0, clock=lambda: 1000.0))


def test_epoch_deadline_shapes():
    assert epoch_deadline_or_none(1000) == 1000.0
    for bad in ("1000", [], {}, None, True, float("nan"), float("inf"), -5, 0):
        assert epoch_deadline_or_none(bad) is None
    assert derived_epoch_deadline(1000, 2592000) == 2593000.0
    assert derived_epoch_deadline([], 2592000) is None
    assert derived_epoch_deadline(float("nan"), 2592000) is None


def test_gdpr_request_deadline_judged():
    right = list(DataSubjectRight)[0]
    r = DataSubjectRequest(request_id="r", user_id="u", right=right,
                           submitted_at=1000.0)
    assert r.deadline == 1000.0 + 30 * 24 * 3600
    for kw in (dict(submitted_at=[]), dict(submitted_at="x"),
               dict(submitted_at=float("nan")), dict(submitted_at=True),
               dict(deadline=[]), dict(deadline="false"),
               dict(deadline=float("inf"))):
        r = DataSubjectRequest(request_id="r", user_id="u", right=right, **kw)
        assert isinstance(r.submitted_at, float) and math.isfinite(r.submitted_at)
        assert isinstance(r.deadline, float) and math.isfinite(r.deadline)
        assert r.deadline > r.submitted_at


def test_gateway_await_settled_garbage_timeout():
    from src.gateway.workflow import _await_settled

    class Store:
        def get_run(self, run_id):
            return {"run_id": run_id, "status": "running"}

    # inf/nan/str must not hang or crash: judged to the 1.2s default
    # would wait; use monkeypatched small default via timeout=0 check first
    assert _await_settled(Store(), "r", timeout=0)["status"] == "running"
    assert _await_settled(Store(), "r", timeout="x")["status"] == "running"
