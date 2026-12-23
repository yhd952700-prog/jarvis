"""Sidecar startup-timeout ruling (2026-12-23 live E2E).

A first start that merely exceeded its startup budget under load
locked FAILED with zero retries, while a crashed sidecar got five
backoff respawns. The ruling: startup budget 10s -> 20s, timeout
failures get their own ErrorCode and two bounded retries
(1s/3s backoff) on the manual start path, deterministic failures
still land FAILED in one attempt, estop/plain-stop fences win
mid-retry, ensure/restart-probe waits derive from the startup
budget, and the monitor restart window covers slow failures so
respawn cannot slide unbounded. Also covers the owner/usage
residual: economy billing must not wrap sidecar-unavailable
errors in RuntimeError past the gateway's 503 handler.
"""
from __future__ import annotations

import threading
import time
from collections import deque
from types import SimpleNamespace

import pytest

import src.dual_engine.supervisor as supervisor_module
from src.dual_engine.protocol import ErrorCode, SidecarError
from src.dual_engine.supervisor import (
    SidecarConfig,
    SidecarSupervisor,
    SupervisorState,
)


def _supervisor(**overrides) -> SidecarSupervisor:
    config = SidecarConfig(
        startup_timeout_s=overrides.pop("startup_timeout_s", 5.0),
        shutdown_grace_s=1.0,
        **overrides,
    )
    return SidecarSupervisor(config)


def _fake_child():
    return SimpleNamespace(
        proc=SimpleNamespace(pid=424242, poll=lambda: None))


def _install_fake(sup, child):
    def install(installed, generation):
        with sup._lock:
            sup._child = installed
            sup._ever_started = True
            sup._state = SupervisorState.RUNNING

    sup._install_spawned_child = install
    return child


def test_startup_defaults_and_derived_budgets():
    config = SidecarConfig()
    assert config.startup_timeout_s == 20.0
    assert supervisor_module._STARTUP_TIMEOUT_RETRY_BACKOFFS_S == (
        1.0, 3.0)
    # ensure / restart-probe waits derive from the startup bound.
    assert config.ensure_wait_s() == 25.0
    assert config.restart_probe_timeout_s() == 30.0
    small = SidecarConfig(startup_timeout_s=5.0)
    assert small.ensure_wait_s() == 15.0  # floor stands
    assert small.restart_probe_timeout_s() == 15.0


def test_timeout_retries_then_succeeds(monkeypatch):
    monkeypatch.setattr(
        supervisor_module, "_STARTUP_TIMEOUT_RETRY_BACKOFFS_S",
        (0.01, 0.02))
    sup = _supervisor()
    child = _install_fake(sup, _fake_child())
    calls = []

    def spawn():
        calls.append(1)
        if len(calls) < 3:
            raise SidecarError(
                ErrorCode.SIDECAR_STARTUP_TIMEOUT,
                "sidecar did not become ready before startup "
                "timeout")
        return child

    sup._verify_node = lambda: None
    sup._spawn_and_handshake = spawn
    sup.start()
    assert len(calls) == 3  # first attempt + two retries
    assert sup.state is SupervisorState.RUNNING


def test_timeout_retries_exhaust_into_failed(monkeypatch):
    monkeypatch.setattr(
        supervisor_module, "_STARTUP_TIMEOUT_RETRY_BACKOFFS_S",
        (0.01, 0.02))
    sup = _supervisor()
    calls = []

    def spawn():
        calls.append(1)
        raise SidecarError(
            ErrorCode.SIDECAR_STARTUP_TIMEOUT,
            "sidecar did not become ready before startup timeout")

    sup._verify_node = lambda: None
    sup._spawn_and_handshake = spawn
    try:
        with pytest.raises(SidecarError) as exc:
            sup.start()
        assert exc.value.code is ErrorCode.SIDECAR_STARTUP_TIMEOUT
        assert len(calls) == 3  # bounded: never a fourth attempt
        assert sup.state is SupervisorState.FAILED
    finally:
        sup.stop()


def test_deterministic_failure_never_retries(monkeypatch):
    monkeypatch.setattr(
        supervisor_module, "_STARTUP_TIMEOUT_RETRY_BACKOFFS_S",
        (0.01, 0.02))
    sup = _supervisor()
    calls = []

    def spawn():
        calls.append(1)
        raise SidecarError(
            ErrorCode.SIDECAR_STARTUP_FAILED,
            "sidecar entry not found: /nope/server.ts")

    sup._verify_node = lambda: None
    sup._spawn_and_handshake = spawn
    try:
        with pytest.raises(SidecarError) as exc:
            sup.start()
        assert exc.value.code is ErrorCode.SIDECAR_STARTUP_FAILED
        assert len(calls) == 1  # one attempt, straight to FAILED
        assert sup.state is SupervisorState.FAILED
    finally:
        sup.stop()


def test_estop_during_retry_backoff_stops_at_once(monkeypatch):
    # Long backoff: only the estop fence can end this quickly.
    monkeypatch.setattr(
        supervisor_module, "_STARTUP_TIMEOUT_RETRY_BACKOFFS_S",
        (30.0, 30.0))
    sup = _supervisor()
    calls = []

    def spawn():
        calls.append(1)
        raise SidecarError(
            ErrorCode.SIDECAR_STARTUP_TIMEOUT,
            "sidecar did not become ready before startup timeout")

    sup._verify_node = lambda: None
    sup._spawn_and_handshake = spawn

    def latch():
        with sup._lock:
            sup._emergency_stopped = True

    timer = threading.Timer(0.1, latch)
    timer.start()
    started = time.monotonic()
    try:
        with pytest.raises(SidecarError) as exc:
            sup.start()
        elapsed = time.monotonic() - started
        assert "sidecar_emergency_stopped" in exc.value.message
        assert elapsed < 5.0  # fence wins over the 30s backoff
        assert len(calls) == 1  # no respawn under the stop
        assert sup.state is SupervisorState.STOPPED
        assert sup.emergency_stopped
    finally:
        timer.cancel()
        sup.stop()


def test_slow_failures_still_exhaust_restart_budget():
    # Five 20s-timeout respawn failures stamp attempt starts at
    # roughly 0/21/43/67/95s. Under the plain 60s window the
    # oldest stamps expire before the budget can exhaust and the
    # monitor respawns forever; the effective window covers
    # max_restarts full (backoff cap + startup) cycles.
    config = SidecarConfig()
    assert config.restart_window_s == 60.0
    assert config.effective_restart_window_s() == 250.0
    sup = SidecarSupervisor(config)
    now = time.monotonic()
    sup._restart_times = deque(
        now - age for age in (115.0, 94.0, 72.0, 48.0, 20.0))
    # All five slow-failure stamps still count: budget exhausted,
    # the monitor lands FAILED instead of respawning a sixth time.
    assert sup.status()["restarts_in_window"] == 5


def test_ensure_explicit_wait_still_honoured():
    sup = _supervisor(startup_timeout_s=60.0)
    with sup._lock:
        sup._state = SupervisorState.STARTING
    started = time.monotonic()
    with pytest.raises(SidecarError) as exc:
        sup.ensure_running(wait_s=0.1)
    assert "recovery timed out" in exc.value.message
    assert time.monotonic() - started < 5.0


def test_economy_billing_keeps_sidecar_unavailable_type(monkeypatch):
    # GET /v1/owner/usage 500 residual: usage_summary ->
    # ledger_report -> economy._call wrapped the sidecar error in
    # RuntimeError, bypassing the gateway 503 handler.
    import src.dual_engine.economy_billing as contract
    from src.ai.economy import BillingEngine
    from src.dual_engine.computer import SidecarUnavailableError

    def unavailable():
        raise SidecarUnavailableError(
            "sidecar_failed: startup timeout; manual restart "
            "required")

    monkeypatch.setattr(contract, "default_client", unavailable)
    with pytest.raises(SidecarUnavailableError):
        BillingEngine({"flat": 2.0}).estimate_cost("flat", 1, 1)

    def sidecar_error():
        raise SidecarError(
            ErrorCode.SIDECAR_STARTUP_TIMEOUT, "startup timeout")

    monkeypatch.setattr(contract, "default_client", sidecar_error)
    with pytest.raises(SidecarError):
        BillingEngine({"flat": 2.0}).estimate_cost("flat", 1, 1)

    # Non-sidecar failures keep the RuntimeError fail-closed shape.
    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError, match="core unavailable"):
        BillingEngine({"flat": 2.0}).estimate_cost("flat", 1, 1)
