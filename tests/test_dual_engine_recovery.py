"""Sidecar unavailable / crash / restart experience (dual-engine 6B).

Real processes only (pinned Node via PATH in CI/dev): kill -> monitor
auto-recovers with backoff and callers wait instead of refusing;
emergency stop latches and never silently respawns; restart-budget
exhaustion is FAILED with honest status and only explicit manual
restart recovers; health surfaces (ready check / system health)
report the true state instead of dressing a down sidecar up as ok.
"""

from __future__ import annotations

import os
import shutil
import signal
import time

import pytest

from src.dual_engine import SidecarConfig, SidecarSupervisor, SupervisorState
from src.dual_engine.computer import (
    ComputerSidecarClient,
    SidecarUnavailable,
    SidecarUnavailableError,
    default_sidecar_status,
    emergency_stop_default_sidecar,
    ensure_default_supervisor,
    get_default_sidecar_client,
    reset_default_client,
    restart_default_sidecar,
    sidecar_health_check,
)
from src.dual_engine.protocol import ErrorCode, SidecarError

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="Node runtime not installed"
)

FAST = SidecarConfig(
    startup_timeout_s=10.0,
    shutdown_grace_s=3.0,
    request_timeout_s=5.0,
    max_restarts=5,
    restart_window_s=30.0,
    backoff_base_s=0.1,
    backoff_max_s=1.0,
)


def wait_until(predicate, timeout_s: float = 15.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.05)
    return predicate()


@pytest.fixture(autouse=True)
def _reset_default():
    reset_default_client()
    yield
    reset_default_client()


def test_status_not_started_is_honest_not_ok():
    status = default_sidecar_status()
    assert status["state"] == "not_started"
    assert status["needs_manual_restart"] is False
    check = sidecar_health_check()
    assert check["status"] == "degraded"  # never dressed up as ok
    assert check["blocks_readiness"] is False
    assert check["state"] == "not_started"


def test_kill_auto_recovers_and_ensure_waits():
    sup = SidecarSupervisor(FAST)
    sup.start()
    try:
        old_pid = sup.pid
        os.kill(old_pid, signal.SIGKILL)
        # Once death is observed (monitor flips to RESTARTING), a
        # caller waits for the bounded-backoff respawn instead of
        # refusing with a wrong reason.
        assert wait_until(
            lambda: sup.status()["state"] in ("restarting", "running")
            and sup.pid != old_pid
            or sup.state is SupervisorState.RESTARTING)
        sup.ensure_running(allow_start=False, wait_s=15.0)
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid not in (None, old_pid)
        assert sup.health()["status"] == "ok"
        status = sup.status()
        assert status["state"] == "running"
        assert status["needs_manual_restart"] is False
        assert status["restarts_in_window"] >= 1
        assert status["last_error"] is None
    finally:
        sup.stop()


def test_emergency_stop_latches_no_silent_respawn_manual_restart():
    sup = SidecarSupervisor(FAST)
    sup.start()
    try:
        sup.emergency_stop()
        status = sup.status()
        assert status["emergency_stopped"] is True
        assert status["needs_manual_restart"] is True
        # Neither ensure path respawns silently, even allow_start.
        for allow in (False, True):
            with pytest.raises(SidecarError) as exc:
                sup.ensure_running(allow_start=allow)
            assert "sidecar_emergency_stopped" in exc.value.message
            assert exc.value.code is ErrorCode.SIDECAR_UNAVAILABLE
        time.sleep(0.5)
        assert sup.state is SupervisorState.STOPPED
        assert sup.pid is None
        # Explicit manual restart is the recovery.
        health = sup.restart()
        assert health["status"] == "ok"
        assert sup.status()["emergency_stopped"] is False
    finally:
        sup.stop()


def test_restart_budget_exhausted_failed_honest_manual_only():
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=1, restart_window_s=60.0,
        backoff_base_s=0.05, backoff_max_s=0.2,
    )
    sup = SidecarSupervisor(config)
    sup.start()
    try:
        os.kill(sup.pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.state is SupervisorState.RUNNING
            and sup.status()["restarts_in_window"] >= 1)
        os.kill(sup.pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.state is SupervisorState.FAILED), sup.status()
        status = sup.status()
        assert status["needs_manual_restart"] is True
        assert "budget exhausted" in (status["last_error"] or "")
        # ensure refuses with the honest FAILED reason (not the old
        # misleading emergency-latch message) and does not silently
        # reset the restart budget.
        with pytest.raises(SidecarError) as exc:
            sup.ensure_running(allow_start=True)
        assert "sidecar_failed" in exc.value.message
        assert "emergency" not in exc.value.message
        assert sup.state is SupervisorState.FAILED
        # Facade callers fail closed too (no silent budget reset).
        facade = ComputerSidecarClient(supervisor=sup)
        with pytest.raises(SidecarUnavailable):
            facade.health()
        assert sup.state is SupervisorState.FAILED
        # Manual restart recovers.
        assert facade.restart()["ok"] is True
        assert sup.state is SupervisorState.RUNNING
    finally:
        sup.stop()


def test_default_supervisor_single_truth_and_manual_recovery():
    sup = ensure_default_supervisor()
    assert sup.state is SupervisorState.RUNNING
    # The default facade shares the ONE default supervisor.
    assert get_default_sidecar_client().supervisor is sup
    assert default_sidecar_status()["state"] == "running"
    assert sidecar_health_check()["status"] == "healthy"
    # Global emergency stop latches the started default sidecar.
    assert emergency_stop_default_sidecar()["latched"] is True
    with pytest.raises(SidecarUnavailableError) as exc:
        ensure_default_supervisor()
    assert "sidecar_emergency_stopped" in str(exc.value)
    check = sidecar_health_check()
    assert check["status"] == "degraded"
    assert check["needs_manual_restart"] is True
    assert "急停" in check["user_message"]
    # Manual restart (settings path) recovers for real.
    status = restart_default_sidecar()
    assert status["state"] == "running"
    assert ensure_default_supervisor() is sup


def test_estop_trigger_latches_started_sidecar_only():
    from src.automation.estop import EmergencyStop

    # Not started yet: trigger must not poison lazy first start.
    report = EmergencyStop().trigger("test")
    assert report["sidecar"] == {"latched": False, "state": "not_started"}
    sup = ensure_default_supervisor()
    assert sup.state is SupervisorState.RUNNING
    report = EmergencyStop().trigger("test")
    assert report["sidecar"]["latched"] is True
    assert sup.status()["emergency_stopped"] is True
    with pytest.raises(SidecarUnavailableError):
        ensure_default_supervisor()
    assert restart_default_sidecar()["state"] == "running"


def test_system_health_and_restart_endpoint():
    import asyncio

    from src.gateway.system_health import sidecar_restart, system_health

    body = asyncio.run(system_health(None))
    assert body["sidecar"]["state"] == "not_started"
    result = asyncio.run(sidecar_restart())
    assert result["ok"] is True
    assert result["sidecar"]["state"] == "running"
    body = asyncio.run(system_health(None))
    assert body["sidecar"]["state"] == "running"
    assert body["sidecar"]["pid"]


def test_ready_payload_carries_sidecar_check():
    from src.gateway.health import _readiness_payload_sync

    payload, _code = _readiness_payload_sync("test-trace")
    check = payload["checks"]["dual_engine_sidecar"]
    assert check["state"] == "not_started"
    assert check["status"] == "degraded"
    assert check["blocks_readiness"] is False
    assert "dual_engine_sidecar" in payload.get("advisories", [])
