"""Route I/J v23: fallback circuit-breaker half-open concurrency.

Probed 2026-12-31 before writing; real gaps found and fixed:

- BreakerCore delegated execution to pybreaker ``call``, which holds
  its internal lock for the whole func: 20 concurrent 0.2s calls
  through a CLOSED breaker serialised to 4.0s (peak concurrency 1),
  and half-open callers queued behind the probe instead of failing
  over. Fix: admission + outcome recording under lock, execution
  outside; closed unlimited, half-open probes capped at
  success_threshold, excess rejected immediately so the fallback
  layer serves degraded; epoch guard drops stale outcomes (late
  success must not close a re-opened breaker, late failure must not
  renew cooldown). Non-expected exceptions also reset the failure
  counter via pybreaker exclude handling, contradicting the stated
  "not counted, not reset" contract; now neutral.
- ProviderHealthRegistry.allow() was a pure check: at cooldown
  expiry 50/50 concurrent callers were admitted as the "single"
  half-open probe, and 10 concurrent probe failures each doubled
  the backoff straight to the 600s cap. Fix: single-flight probe
  claim in FailoverProvider (busy -> backup, never block when no
  candidate remains), settled by record/release on every path
  including stream abandonment. LLM tool-choice/garak remain
  NOT_VERIFIED (no real model connected).
"""
from __future__ import annotations

import threading
import time
from collections import Counter

import pytest

from src.ai.providers import (
    BaseProvider,
    FailoverProvider,
    ProviderHealthRegistry,
    ProviderTimeoutError,
    provider_health_key,
)
from src.resilience.circuit_breaker import (
    CircuitBreaker,
    CircuitOpenError,
    CircuitState,
)
from src.resilience.fallback import FallbackHandler


def _trip(cb: CircuitBreaker, times: int = 1) -> None:
    for _ in range(times):
        with pytest.raises(RuntimeError):
            cb.call(lambda: (_ for _ in ()).throw(RuntimeError("down")))


def _run_threads(fns) -> list:
    results: list = []
    lock = threading.Lock()

    def wrap(fn):
        try:
            value = fn()
        except BaseException as exc:  # noqa: BLE001 - outcome capture
            value = exc
        with lock:
            results.append(value)

    threads = [threading.Thread(target=wrap, args=(fn,)) for fn in fns]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)
    assert all(not thread.is_alive() for thread in threads)
    return results


def test_closed_breaker_calls_run_concurrently():
    cb = CircuitBreaker(failure_threshold=5, recovery_timeout=30,
                        name="v23-closed")
    barrier = threading.Barrier(10, timeout=5)

    def work():
        barrier.wait()  # only passes if 10 calls are in flight at once
        return "ok"

    started = time.monotonic()
    results = _run_threads([lambda: cb.call(work) for _ in range(10)])
    assert results == ["ok"] * 10
    assert time.monotonic() - started < 3
    assert cb.state is CircuitState.CLOSED


def test_half_open_single_probe_excess_rejected_immediately():
    cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.05,
                        half_open_limit=1, name="v23-half")
    _trip(cb)
    time.sleep(0.08)
    assert cb.state is CircuitState.HALF_OPEN
    entered = []
    release = threading.Event()

    def slow_ok():
        entered.append(1)
        assert release.wait(timeout=5)
        return "ok"

    results_box: list = []
    probe = threading.Thread(
        target=lambda: results_box.append(cb.call(slow_ok)))
    probe.start()
    deadline = time.monotonic() + 5
    while not entered and time.monotonic() < deadline:
        time.sleep(0.005)
    assert entered == [1]
    started = time.monotonic()
    rejected = _run_threads([lambda: cb.call(lambda: "ok")
                             for _ in range(20)])
    assert time.monotonic() - started < 2  # not queued behind probe
    assert all(isinstance(r, CircuitOpenError) for r in rejected)
    assert entered == [1]
    release.set()
    probe.join(timeout=5)
    assert results_box == ["ok"]
    assert cb.state is CircuitState.CLOSED
    assert cb.call(lambda: "ok") == "ok"


def test_half_open_probe_cap_matches_success_threshold():
    cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.05,
                        half_open_limit=3, name="v23-cap3")
    _trip(cb)
    time.sleep(0.08)
    entered = []
    lock = threading.Lock()
    release = threading.Event()

    def slow_ok():
        with lock:
            entered.append(1)
        assert release.wait(timeout=5)
        return "ok"

    results: list = []
    threads = [threading.Thread(
        target=lambda: results.append(cb.call(slow_ok)))
        for _ in range(3)]
    for thread in threads:
        thread.start()
    deadline = time.monotonic() + 5
    while len(entered) < 3 and time.monotonic() < deadline:
        time.sleep(0.005)
    assert len(entered) == 3
    with pytest.raises(CircuitOpenError):
        cb.call(lambda: "ok")
    release.set()
    for thread in threads:
        thread.join(timeout=5)
    assert results == ["ok"] * 3
    assert cb.state is CircuitState.CLOSED


def test_stale_probe_success_does_not_close_reopened_breaker():
    cb = CircuitBreaker(failure_threshold=1, recovery_timeout=30,
                        half_open_limit=2, name="v23-stale")
    _trip(cb)
    cb._core.force_half_open()
    release = threading.Event()
    outcomes: list = []

    def slow_ok():
        assert release.wait(timeout=5)
        return "ok"

    probe = threading.Thread(
        target=lambda: outcomes.append(cb.call(slow_ok)))
    probe.start()
    time.sleep(0.1)  # slow probe admitted, in flight
    with pytest.raises(RuntimeError):
        cb.call(lambda: (_ for _ in ()).throw(RuntimeError("still down")))
    assert cb.state is CircuitState.OPEN
    release.set()
    probe.join(timeout=5)
    assert outcomes == ["ok"]  # caller still gets its result
    assert cb.state is CircuitState.OPEN  # stale success did not close
    with pytest.raises(CircuitOpenError):
        cb.call(lambda: "ok")


def test_stale_closed_failure_does_not_renew_cooldown():
    cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.3,
                        name="v23-stale-fail")
    release = threading.Event()

    def slow_fail():
        assert release.wait(timeout=5)
        raise RuntimeError("late failure")

    outcomes: list = []

    def run_slow():
        try:
            cb.call(slow_fail)
        except RuntimeError as exc:
            outcomes.append(exc)

    thread = threading.Thread(target=run_slow)
    thread.start()
    time.sleep(0.1)  # admitted while closed
    _trip(cb)  # trips open now; cooldown ends ~0.3s after this
    assert cb.state is CircuitState.OPEN
    time.sleep(0.2)
    release.set()  # stale failure lands 0.2s into cooldown
    thread.join(timeout=5)
    assert len(outcomes) == 1
    time.sleep(0.15)  # >0.3s since trip, <0.3s since stale failure
    assert cb.state is CircuitState.HALF_OPEN


def test_non_expected_exception_neither_counts_nor_resets():
    cb = CircuitBreaker(failure_threshold=2, recovery_timeout=30,
                        expected_exceptions=(RuntimeError,),
                        name="v23-neutral")
    _trip(cb)
    with pytest.raises(ValueError, match="bug"):
        cb.call(lambda: (_ for _ in ()).throw(ValueError("bug")))
    assert cb.state is CircuitState.CLOSED
    _trip(cb)  # second counted failure: counter was not reset
    assert cb.state is CircuitState.OPEN


def test_context_manager_half_open_single_probe():
    cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.05,
                        half_open_limit=1, name="v23-ctx")
    _trip(cb)
    time.sleep(0.08)
    entered = []
    release = threading.Event()

    def use_ctx():
        with cb:
            entered.append(1)
            assert release.wait(timeout=5)
        return "ok"

    probe = threading.Thread(target=use_ctx)
    probe.start()
    deadline = time.monotonic() + 5
    while not entered and time.monotonic() < deadline:
        time.sleep(0.005)
    assert entered == [1]
    rejected = _run_threads([use_ctx for _ in range(10)])
    assert all(isinstance(r, CircuitOpenError) for r in rejected)
    release.set()
    probe.join(timeout=5)
    assert cb.state is CircuitState.CLOSED


def test_fallback_serves_degraded_while_probe_in_flight():
    cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.05,
                        half_open_limit=1, name="v23-fallback")
    handler = FallbackHandler(fallbacks=[lambda: "degraded"])
    _trip(cb)
    time.sleep(0.08)
    release = threading.Event()
    entered = []

    def slow_ok():
        entered.append(1)
        assert release.wait(timeout=5)
        return "primary"

    probe = threading.Thread(target=lambda: cb.call(slow_ok))
    probe.start()
    deadline = time.monotonic() + 5
    while not entered and time.monotonic() < deadline:
        time.sleep(0.005)
    results = _run_threads([
        lambda: handler.call(lambda: cb.call(lambda: "primary"))
        for _ in range(10)])
    assert Counter(r.source for r in results) == {"fallback_1": 10}
    assert all(r.value == "degraded" for r in results)
    release.set()
    probe.join(timeout=5)
    assert cb.state is CircuitState.CLOSED
    assert handler.call(lambda: cb.call(lambda: "primary")).source \
        == "primary"


class _Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def _registry(clock: _Clock) -> ProviderHealthRegistry:
    return ProviderHealthRegistry(
        failure_threshold=1, base_cooldown_seconds=10.0,
        max_cooldown_seconds=600.0, clock=clock)


def test_provider_probe_claim_single_flight_and_backoff_once():
    clock = _Clock()
    registry = _registry(clock)
    registry.record_failure("m1")
    assert registry.try_claim_probe("m1") == "cooling"
    clock.now += 11
    claims = _run_threads([lambda: registry.try_claim_probe("m1")
                           for _ in range(50)])
    assert Counter(claims) == {"claimed": 1, "busy": 49}
    assert registry.allow("m1") is False  # others keep cooling view
    registry.record_failure("m1")  # the one probe fails: backoff x2
    snap = registry.snapshot()[0]
    assert snap["circuit_opens"] == 2
    assert snap["cooldown_remaining_seconds"] == 20.0
    assert snap["probe_in_flight"] is False
    clock.now += 21
    assert registry.try_claim_probe("m1") == "claimed"
    registry.release_probe("m1")  # unrecorded outcome frees the slot
    assert registry.try_claim_probe("m1") == "claimed"
    registry.record_success("m1")
    assert registry.snapshot() == []
    assert registry.try_claim_probe("m1") == "free"


class _Scripted(BaseProvider):
    def __init__(self, name: str, script: list):
        super().__init__(name, f"{name}-model")
        self.script = list(script)
        self.calls = 0
        self.lock = threading.Lock()

    def _act(self) -> str:
        with self.lock:
            self.calls += 1
            action = self.script.pop(0) if self.script else "ok"
        if action == "timeout":
            raise ProviderTimeoutError("upstream", 5.0)
        if callable(action):
            return action()
        return f"from {self.name}"

    def chat(self, messages, **kwargs):
        return self._act()

    def chat_stream(self, messages, **kwargs):
        yield self._act()


def test_failover_concurrent_half_open_only_one_probe_rest_backup():
    clock = _Clock()
    registry = _registry(clock)
    release = threading.Event()
    entered = []

    def slow_ok():
        entered.append(1)
        assert release.wait(timeout=5)
        return "from primary"

    primary = _Scripted("primary", ["timeout", slow_ok])
    backup = _Scripted("backup", [])
    chain = FailoverProvider([primary, backup], labels=["P", "B"],
                             health_registry=registry)
    assert chain.chat([]) == "from backup"  # trips primary
    clock.now += 11  # cooldown expired: half-open
    probe_result: list = []
    probe = threading.Thread(
        target=lambda: probe_result.append(chain.chat([])))
    probe.start()
    deadline = time.monotonic() + 5
    while not entered and time.monotonic() < deadline:
        time.sleep(0.005)
    assert entered == [1]
    results = _run_threads([lambda: chain.chat([]) for _ in range(10)])
    assert results == ["from backup"] * 10  # busy -> backup, no herd
    assert primary.calls == 2
    release.set()
    probe.join(timeout=5)
    assert probe_result == ["from primary"]
    assert not registry.in_cooldown(provider_health_key(primary))
    assert chain.chat([]) == "from primary"


def test_failover_probe_failure_reopens_once_under_concurrency():
    clock = _Clock()
    registry = _registry(clock)
    primary = _Scripted("primary", ["timeout"] * 20)
    backup = _Scripted("backup", [])
    chain = FailoverProvider([primary, backup], labels=["P", "B"],
                             health_registry=registry)
    assert chain.chat([]) == "from backup"
    clock.now += 11
    results = _run_threads([lambda: chain.chat([]) for _ in range(10)])
    assert results == ["from backup"] * 10
    # Exactly one probe reached primary; backoff doubled once (10->20),
    # not per concurrent caller.
    assert primary.calls == 2
    snap = {s["key"]: s for s in registry.snapshot()}
    state = snap[provider_health_key(primary)]
    assert state["circuit_opens"] == 2
    assert state["cooldown_remaining_seconds"] == 20.0


def test_stream_probe_claim_released_on_abandonment():
    clock = _Clock()
    registry = _registry(clock)
    primary = _Scripted("primary", ["timeout", "ok", "ok"])
    backup = _Scripted("backup", [])
    chain = FailoverProvider([primary, backup], labels=["P", "B"],
                             health_registry=registry)
    assert list(chain.chat_stream([]))[-1] == "from backup"
    clock.now += 11
    stream = chain.chat_stream([])
    assert next(stream) == "from primary"  # probe token produced
    stream.close()  # consumer abandons before success is recorded
    key = provider_health_key(primary)
    snap = {s["key"]: s for s in registry.snapshot()}
    assert snap[key]["probe_in_flight"] is False
    # Next request can probe again instead of being stuck busy.
    assert chain.chat([]) == "from primary"
