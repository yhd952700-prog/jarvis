"""deadline-check-d: residual deadline shapes (2026-12-28).

Probes: negative/over-day wait bounds minted past/forever
deadlines; computed breach deadline accepted negative/1e308
(never/ever overdue fabrication); 100-year derived window;
error fallback container/shadow/unbounded rode verbatim;
shadow-spelled open gap status vanished from deadline rows
and open-gap counts (missed deadline).
"""
from src.common.deadline_value import (
    computed_deadline_or_none,
    deadline_error_parts,
    derived_epoch_deadline,
    monotonic_deadline,
    upcoming_deadline_row,
    wait_seconds_or_default,
)


def test_wait_bounds_never_negative_or_over_day():
    assert wait_seconds_or_default(-50, 10, low=-100, high=-1) == 10.0
    assert wait_seconds_or_default(-5, 10, low=-10, high=100) == 10.0
    assert wait_seconds_or_default(1e308, 10, low=0, high=1e308) == 10.0
    assert wait_seconds_or_default(200000, 10, low=100000,
                                   high=200000) == 10.0
    assert wait_seconds_or_default("x", -5, low=-10, high=100) == 10.0
    # legit waits unchanged
    assert wait_seconds_or_default(30, 10, low=0.1, high=300) == 30.0
    assert wait_seconds_or_default(86400, 10) == 86400.0
    assert monotonic_deadline(-50, 10, low=-100, high=-1,
                              clock=lambda: 1000.0) == 1010.0


def test_computed_deadline_is_real_epoch():
    assert computed_deadline_or_none(-5) is None
    assert computed_deadline_or_none(0) is None
    assert computed_deadline_or_none(1e308) is None
    assert computed_deadline_or_none("1700000000") is None
    assert computed_deadline_or_none(1700000000) == 1700000000.0


def test_derived_window_bounded():
    assert derived_epoch_deadline(1700000000, 86400 * 365 * 100) is None
    assert derived_epoch_deadline(1700000000, 86400 * 30) == \
        1700000000.0 + 86400 * 30


def test_error_fallback_judged():
    parts = deadline_error_parts({}, ["x"])
    assert type(parts["message"]) is str and parts["message"]
    parts = deadline_error_parts({}, "a\u202eb")
    assert "\u202e" not in parts["message"]
    parts = deadline_error_parts({}, "x" * 100000)
    assert len(parts["message"]) <= 2000
    parts = deadline_error_parts({}, "plain fallback")
    assert parts["message"] == "plain fallback"


class _Gap:
    pass


def _gap(status):
    gap = _Gap()
    gap.status = status
    gap.target_date = 1700000000
    gap.gap_id = "g1"
    gap.description = "d"
    gap.severity = "high"
    return gap


def test_shadow_open_status_still_deadline_row():
    for status in ("open", " OPEN ", "Open", "ＯＰＥＮ"):
        row = upcoming_deadline_row(_gap(status))
        assert row is not None and row["gap_id"] == "g1", status
    for status in ("closed", "in_progress", "open\u200b", ["open"]):
        assert upcoming_deadline_row(_gap(status)) is None, status


def test_open_gap_count_matches_deadline_row():
    from src.compliance.registry import ComplianceRegistry, GapFinding

    registry = ComplianceRegistry()
    gap = GapFinding(gap_id="g1", framework="iso27001",
                     control_id="c1", description="d",
                     severity="high", target_date=1700000000.0,
                     status="ＯＰＥＮ")
    registry._gaps = {"g1": gap}
    assert [g.gap_id for g in registry.get_open_gaps()] == ["g1"]
