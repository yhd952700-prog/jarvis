"""clock-check 2026-12-27 guards.

Probes before fix: garbage injected clocks crashed confirmation
issue (sqlite IntegrityError/TypeError) or issued already-expired
tickets (bool/negative wall); NaN monotonic clock bypassed the
observation rate limit forever; enabled="false" read enabled;
window nan/inf accepted; disable reason container repr leaked;
warmup idle wait looped forever on NaN clock/params and activity
note("x") crashed quiet_seconds; TTL cache NaN clock kept stale
entries forever; lease _now_ms crashed on NaN clock.
"""
import threading

import pytest


def _boom():
    raise RuntimeError("boom")


GARBAGE_CLOCKS = [
    lambda: float("nan"), lambda: float("inf"), lambda: "x",
    lambda: True, lambda: -100.0, lambda: [], _boom, "not-callable",
]


def test_confirm_garbage_clock_fail_closed(tmp_path):
    from src.automation.confirm import SqliteConfirmationBroker
    from src.automation.contracts import AutomationError

    for i, clock in enumerate(GARBAGE_CLOCKS):
        broker = SqliteConfirmationBroker(
            str(tmp_path / f"t{i}.db"), clock=clock)
        with pytest.raises(AutomationError):
            broker.issue(
                principal="alice", principal_kind="human",
                session_id="s", step_no=1,
                action_fingerprint="f", preview="p")
    # Sane fake clock still issues and consumes exactly once.
    now = [1_700_000_000.0]
    broker = SqliteConfirmationBroker(
        str(tmp_path / "ok.db"), clock=lambda: now[0])
    ticket = broker.issue(
        principal="alice", principal_kind="human", session_id="s",
        step_no=1, action_fingerprint="f", preview="p")
    assert ticket.expires_at > now[0]
    result = broker.consume(
        ticket=ticket.ticket, principal="alice", session_id="s",
        step_no=1, action_fingerprint="f")
    assert result.ok is True


def test_observe_garbage_clock_never_bypasses_rate_limit():
    from src.automation.contracts import AutomationError
    from src.automation.observe import ObservationPolicy

    for clock in GARBAGE_CLOCKS:
        policy = ObservationPolicy(
            enabled=True, max_per_window=2, window_seconds=60,
            clock=clock)
        outcomes = []
        for _ in range(4):
            try:
                policy.acquire()
                outcomes.append("ok")
            except AutomationError:
                outcomes.append("limited")
        assert outcomes.count("ok") <= 2, outcomes
        snap = policy.snapshot()
        assert snap["used_in_window"] <= 2
    policy = ObservationPolicy(
        enabled=True, max_per_window=1, window_seconds=60)
    with pytest.raises(AutomationError):
        policy.acquire(now=float("nan"))
    with pytest.raises(AutomationError):
        policy.acquire(now="x")


def test_observe_ctor_and_reason_judged():
    from src.automation.observe import ObservationPolicy

    assert ObservationPolicy(enabled="false").enabled is False
    assert ObservationPolicy(enabled=1).enabled is False
    assert ObservationPolicy(enabled=True).enabled is True
    for kwargs in (
        dict(max_per_window=True), dict(max_per_window="2"),
        dict(max_per_window=float("nan")), dict(max_per_window=0),
        dict(window_seconds=float("nan")),
        dict(window_seconds=float("inf")),
        dict(window_seconds=0),
        dict(window_seconds=True),
    ):
        with pytest.raises(ValueError):
            ObservationPolicy(enabled=True, **kwargs)
    snap = ObservationPolicy(enabled=True).disable(
        reason={"token": "secret-value"})
    assert "secret-value" not in snap["disabled_reason"]
    assert "{" not in snap["disabled_reason"]


def test_warmup_garbage_clock_and_params_never_loop_forever():
    from src.gateway.warmup_schedule import (
        RequestActivity, wait_for_idle_window)

    activity = RequestActivity()
    activity.note(now="x")
    activity.note(now=float("nan"))
    activity.note(now=True)
    assert activity.quiet_seconds(now=100.0) == float("inf")
    activity.note(now=90.0)
    assert activity.quiet_seconds(now="x") == 0.0
    assert activity.quiet_seconds(now=float("nan")) == 0.0

    for overrides in (
        dict(clock=lambda: float("nan")),
        dict(clock=_boom),
        dict(clock="not-callable"),
        dict(min_delay_seconds=float("nan")),
        dict(min_delay_seconds="x"),
        dict(quiet_seconds=float("nan")),
        dict(max_defer_seconds=float("nan")),
        dict(poll_seconds=float("nan")),
    ):
        calls = [0]

        def sleep(_seconds, calls=calls):
            calls[0] += 1
            if calls[0] > 20:
                raise RuntimeError("loop")

        kwargs = dict(
            min_delay_seconds=0, quiet_seconds=0,
            max_defer_seconds=1, stop_event=threading.Event(),
            clock=lambda: 0.0, sleep=sleep)
        kwargs.update(overrides)
        result = wait_for_idle_window(RequestActivity(), **kwargs)
        assert result in ("idle", "max_defer", "stopped")


def test_ttl_cache_garbage_clock_still_expires():
    from src.common.ttl_cache import BoundedTtlDict

    for clock in GARBAGE_CLOCKS:
        cache = BoundedTtlDict(10, max_entries=10, clock=clock)
        cache["a"] = 1
        # Garbage clock falls back to real monotonic: entry is
        # live now, never a crash, never stale-forever by NaN.
        assert cache.get("a") == 1
        assert len(cache) == 1
    with pytest.raises(ValueError):
        BoundedTtlDict(True)
    with pytest.raises(ValueError):
        BoundedTtlDict([1])


def test_lease_garbage_clock_now_ms_finite(tmp_path):
    from src.computer.lease import ComputerLeaseRegistry

    for i, clock in enumerate(GARBAGE_CLOCKS):
        registry = ComputerLeaseRegistry(
            str(tmp_path / f"lease{i}.db"), clock=clock)
        try:
            now_ms = registry._now_ms()
            assert isinstance(now_ms, int) and now_ms > 0
            assert registry.set_space_desktop_enabled(
                "space-1", True) is True
            assert registry.is_space_desktop_enabled("space-1") is True
        finally:
            registry.close()
