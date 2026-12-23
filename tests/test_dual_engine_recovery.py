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
from pathlib import Path

import pytest

from src.dual_engine import SidecarConfig, SidecarSupervisor, SupervisorState
from src.dual_engine.computer import (
    ComputerSidecarClient,
    SidecarUnavailable,
    SidecarUnavailableError,
    default_sidecar_status,
    default_supervisor,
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


def test_failed_first_start_is_failed_not_not_started(monkeypatch):
    """Regression (7B): a failed FIRST start used to be masked as
    not_started/needs_manual_restart=False by a second started-flag
    beside the supervisor, so health lied and settings never showed
    the restart button while every caller fail-closed forever."""
    import src.dual_engine.computer as computer_mod

    dead = SidecarSupervisor(SidecarConfig(
        node_executable="/nonexistent/node",
        startup_timeout_s=5.0, shutdown_grace_s=2.0))
    monkeypatch.setattr(computer_mod, "_default_supervisor", dead)
    with pytest.raises(SidecarUnavailableError):
        ensure_default_supervisor()
    status = default_sidecar_status()
    assert status["state"] == "failed"
    assert status["needs_manual_restart"] is True
    assert status["last_error"]
    check = sidecar_health_check()
    assert check["status"] == "degraded"
    assert check["needs_manual_restart"] is True
    assert "重启双引擎" in check["user_message"]
    # Emergency stop does not latch a never-started sidecar, and
    # reports the honest failed state (not not_started).
    assert emergency_stop_default_sidecar() == {
        "latched": False, "state": "failed"}
    # Manual restart is attempted for real and fails honestly.
    with pytest.raises(SidecarUnavailableError):
        restart_default_sidecar()
    assert default_sidecar_status()["state"] == "failed"
    assert default_sidecar_status()["needs_manual_restart"] is True


def test_concurrent_first_start_and_restart_single_child():
    """Parallel first-use callers / double manual restart must share
    one child: lifecycle serialization, no orphan spawn."""
    import threading

    sup = SidecarSupervisor(FAST)
    errors: list[BaseException] = []

    def ensure():
        try:
            sup.ensure_running(allow_start=True, wait_s=20.0)
        except BaseException as exc:  # noqa: BLE001 - collected below
            errors.append(exc)

    threads = [threading.Thread(target=ensure) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    try:
        assert not errors
        assert sup.state is SupervisorState.RUNNING
        first_pid = sup.pid
        assert first_pid and sup.health()["status"] == "ok"

        def restart():
            try:
                assert sup.restart()["status"] == "ok"
            except BaseException as exc:  # noqa: BLE001
                errors.append(exc)

        threads = [threading.Thread(target=restart) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=60)
        assert not errors
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid and sup.health()["status"] == "ok"
        assert sup.status()["needs_manual_restart"] is False
    finally:
        sup.stop()


def test_facade_close_no_silent_respawn_restart_recovers():
    facade = ComputerSidecarClient(supervisor=SidecarSupervisor(FAST))
    try:
        assert facade.health()["ok"] is True
        facade.close()
        # Stopped-after-start: callers fail closed, never silently
        # respawn (and never silently reset the restart budget).
        with pytest.raises(SidecarUnavailable):
            facade.health()
        assert facade.supervisor.state is SupervisorState.STOPPED
        assert facade.supervisor.status()["needs_manual_restart"] is True
        assert facade.restart()["ok"] is True
    finally:
        facade.close()


def test_wedged_child_watchdog_kills_and_recovers():
    """Alive-but-unresponsive (SIGSTOP) used to report running/
    healthy forever: poll() saw a live process, no probe existed.
    The monitor watchdog must kill it into bounded crash recovery."""
    if not hasattr(signal, "SIGSTOP"):
        pytest.skip("SIGSTOP unavailable on this platform")
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=2.0, max_restarts=5, restart_window_s=60.0,
        backoff_base_s=0.05, backoff_max_s=0.2,
        health_probe_interval_s=0.2, health_probe_timeout_s=0.5,
        health_probe_max_failures=2,
    )
    sup = SidecarSupervisor(config)
    sup.start()
    try:
        wedged_pid = sup.pid
        os.kill(wedged_pid, signal.SIGSTOP)
        assert wait_until(
            lambda: sup.state is SupervisorState.RUNNING
            and sup.pid not in (None, wedged_pid), timeout_s=30.0), \
            sup.status()
        with pytest.raises(OSError):
            os.kill(wedged_pid, 0)
        assert sup.health()["status"] == "ok"
        status = sup.status()
        assert status["health_probe_failures"] == 0
        assert status["needs_manual_restart"] is False
    finally:
        if sup.pid:
            try:
                os.kill(sup.pid, signal.SIGCONT)
            except OSError:
                pass
        sup.stop()


def test_monitor_spawn_unexpected_error_counts_budget_failed_honest():
    """A non-SidecarError in respawn (malformed handshake fields)
    used to kill the monitor thread, leaving RESTARTING forever
    with needs_manual_restart=False and no recovery surface."""
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=2.0, max_restarts=2, restart_window_s=60.0,
        backoff_base_s=0.05, backoff_max_s=0.2,
    )
    sup = SidecarSupervisor(config)
    sup.start()
    real_spawn = sup._spawn_and_handshake
    try:
        def boom():
            raise RuntimeError("handshake field missing")
        sup._spawn_and_handshake = boom
        os.kill(sup.pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.state is SupervisorState.FAILED,
            timeout_s=20.0), sup.status()
        status = sup.status()
        assert status["needs_manual_restart"] is True
        assert status["pid"] is None  # no corpse pid dressed as live
        assert "budget exhausted" in (status["last_error"] or "")
        sup._spawn_and_handshake = real_spawn
        assert sup.restart()["status"] == "ok"
    finally:
        sup._spawn_and_handshake = real_spawn
        sup.stop()


def test_restart_during_slow_respawn_no_orphan():
    """Manual restart while a crash-respawn is still spawning: the
    stale respawn must not overwrite the restart's child (orphaning
    it outside supervision) once it finally comes up."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=1.0,
        request_timeout_s=2.0, max_restarts=5, restart_window_s=60.0,
        backoff_base_s=0.05, backoff_max_s=0.2,
    )
    sup = SidecarSupervisor(config)
    sup.start()
    real_spawn = sup._spawn_and_handshake
    entered = threading.Event()
    spawned: list[int] = []

    def slow_spawn():
        entered.set()
        time.sleep(4.0)
        child = real_spawn()
        spawned.append(child.proc.pid)
        return child

    try:
        sup._spawn_and_handshake = slow_spawn
        os.kill(sup.pid, signal.SIGKILL)
        assert entered.wait(timeout=15.0)
        sup._spawn_and_handshake = real_spawn
        assert sup.restart()["status"] == "ok"
        restart_pid = sup.pid
        assert restart_pid
        # Stale respawn completes and is killed, never installed.
        assert wait_until(lambda: bool(spawned), timeout_s=20.0)
        stale_pid = spawned[0]
        assert stale_pid != restart_pid
        assert wait_until(
            lambda: not _pid_alive(stale_pid), timeout_s=10.0)
        assert sup.pid == restart_pid
        assert _pid_alive(restart_pid)
        assert sup.health()["status"] == "ok"
    finally:
        sup._spawn_and_handshake = real_spawn
        sup.stop()


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def test_start_refuses_failed_no_silent_retry_true_cause():
    """FAILED recovers only via explicit restart(): plain start()
    (e.g. a parallel ensure caller) must not silently retry/clear
    the budget, and the reason is the true cause, not a canned
    budget-exhaustion claim for a failed first start."""
    sup = SidecarSupervisor(SidecarConfig(
        node_executable="/nonexistent/node",
        startup_timeout_s=5.0, shutdown_grace_s=1.0))
    attempts = []
    real_verify = sup._verify_node

    def counting_verify():
        attempts.append(1)
        return real_verify()

    sup._verify_node = counting_verify
    with pytest.raises(SidecarError) as first:
        sup.start()
    assert sup.state is SupervisorState.FAILED
    with pytest.raises(SidecarError) as second:
        sup.start()
    assert len(attempts) == 1  # no silent retry
    for exc in (first, second):
        assert "cannot execute Node runtime" in exc.value.message
        assert "budget exhausted" not in exc.value.message
    with pytest.raises(SidecarError) as ensured:
        sup.ensure_running(allow_start=True)
    assert "cannot execute Node runtime" in ensured.value.message
    assert len(attempts) == 1


def test_global_estop_blocks_lazy_start_and_manual_restart():
    """Emergency stop active + sidecar never started used to lazy-
    start on first use and serve decisions under the stop; manual
    restart likewise cleared the latch and respawned. Both must
    fail closed until the stop is cleared (one recovery order)."""
    from src.automation.estop import get_emergency_stop

    estop = get_emergency_stop()
    estop.reset()
    try:
        report = estop.trigger("test")
        assert report["sidecar"] == {"latched": False,
                                     "state": "not_started"}
        with pytest.raises(SidecarUnavailableError) as exc:
            ensure_default_supervisor()
        assert "sidecar_emergency_stopped" in str(exc.value)
        assert default_sidecar_status()["state"] == "not_started"
        with pytest.raises(SidecarUnavailableError):
            restart_default_sidecar()
        assert default_sidecar_status()["state"] == "not_started"
        # The default facade shares the same gate (no bypass).
        with pytest.raises(SidecarUnavailable) as facade_exc:
            get_default_sidecar_client().health()
        assert facade_exc.value.reason == "sidecar_emergency_stopped"
        assert default_sidecar_status()["state"] == "not_started"
    finally:
        estop.reset()
    # After the stop clears, lazy first start works as before.
    sup = ensure_default_supervisor()
    assert sup.state is SupervisorState.RUNNING
    assert sup.health()["status"] == "ok"


def test_global_estop_during_first_start_latches(monkeypatch):
    """Trigger while the first start is still in flight
    (ever_started=False) used to skip the latch; the sidecar then
    finished coming up and served health ok under the stop."""
    import threading

    import src.dual_engine.computer as computer_mod
    from src.automation.estop import get_emergency_stop

    estop = get_emergency_stop()
    estop.reset()
    sup = SidecarSupervisor(FAST)
    monkeypatch.setattr(computer_mod, "_default_supervisor", sup)
    real_spawn = sup._spawn_and_handshake
    entered = threading.Event()

    def slow_spawn():
        entered.set()
        time.sleep(2.0)
        return real_spawn()

    sup._spawn_and_handshake = slow_spawn
    ensure_errors: list[BaseException] = []
    reports: list[dict] = []

    def ensure():
        try:
            ensure_default_supervisor()
        except BaseException as exc:  # noqa: BLE001 - asserted below
            ensure_errors.append(exc)

    def trigger():
        reports.append(estop.trigger("test"))

    try:
        ensure_thread = threading.Thread(target=ensure)
        ensure_thread.start()
        assert entered.wait(timeout=15.0)
        assert sup.ever_started is False
        trigger_thread = threading.Thread(target=trigger)
        trigger_thread.start()
        ensure_thread.join(timeout=30)
        trigger_thread.join(timeout=30)
        assert reports
        assert reports[0]["sidecar"]["latched"] is True
        assert ensure_errors, "ensure must fail closed under estop"
        assert sup.state is SupervisorState.STOPPED
        status = sup.status()
        assert status["emergency_stopped"] is True
        assert status["needs_manual_restart"] is True
        with pytest.raises(SidecarUnavailableError):
            ensure_default_supervisor()
        with pytest.raises(SidecarUnavailableError):
            restart_default_sidecar()
    finally:
        sup._spawn_and_handshake = real_spawn
        estop.reset()
    # Clear-then-restart is the recovery order and it works.
    assert restart_default_sidecar()["state"] == "running"
    assert sup.health()["status"] == "ok"


def test_stop_preserves_failed_no_silent_retry():
    """stop() used to erase FAILED (stopped +
    needs_manual_restart=False), letting ensure silently retry a
    failed first start — contradicting manual-restart-only."""
    sup = SidecarSupervisor(SidecarConfig(
        node_executable="/nonexistent/node",
        startup_timeout_s=5.0, shutdown_grace_s=1.0))
    attempts = []
    real_verify = sup._verify_node

    def counting_verify():
        attempts.append(1)
        return real_verify()

    sup._verify_node = counting_verify
    with pytest.raises(SidecarError):
        sup.start()
    assert sup.state is SupervisorState.FAILED
    sup.stop()
    status = sup.status()
    assert status["state"] == "failed"
    assert status["needs_manual_restart"] is True
    assert "cannot execute Node runtime" in (status["last_error"] or "")
    with pytest.raises(SidecarError) as exc:
        sup.ensure_running(allow_start=True)
    assert "sidecar_failed" in exc.value.message
    assert len(attempts) == 1  # no silent retry after stop either
    # Explicit restart still attempts for real and fails honestly.
    with pytest.raises(SidecarError):
        sup.restart()
    assert len(attempts) == 2
    assert sup.state is SupervisorState.FAILED


def test_malformed_ready_line_is_sidecar_error(tmp_path):
    """A ready line with a non-numeric port used to leak a raw
    ValueError out of start(); startup failures are SidecarError."""
    from src.dual_engine.protocol import PROTOCOL_VERSION, SIDECAR_VERSION

    entry = tmp_path / "bad-ready.ts"
    entry.write_text(
        "process.stdin.resume();\n"
        "console.log(JSON.stringify({event:'ready',host:'127.0.0.1',"
        "port:'not-a-port',pid:process.pid,"
        f"protocol:{PROTOCOL_VERSION},"
        f"sidecar_version:'{SIDECAR_VERSION}',"
        "node_version:process.version}));\n"
        "setInterval(()=>{},1000);\n")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=5.0,
        shutdown_grace_s=1.0))
    with pytest.raises(SidecarError) as exc:
        sup.start()
    assert exc.value.code is ErrorCode.SIDECAR_STARTUP_FAILED
    assert "malformed" in exc.value.message
    status = sup.status()
    assert status["state"] == "failed"
    assert status["needs_manual_restart"] is True
    sup.stop()
    assert sup.status()["state"] == "failed"


def test_unkillable_child_stop_failed_honest_restart_retries():
    """A child surviving SIGKILL used to make stop() raise raw
    TimeoutExpired and stick in STOPPING with
    needs_manual_restart=False. It must land in honest FAILED,
    refuse a second child beside the survivor, and recover once
    the child actually dies."""
    import subprocess

    from src.dual_engine.supervisor import _Child

    sup = SidecarSupervisor(SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=0.2,
        request_timeout_s=2.0, backoff_base_s=0.05,
        backoff_max_s=0.2))

    class StubProc:
        pid = 999999
        stdin = None
        returncode = None
        alive = True

        def poll(self):
            return None if self.alive else 0

        def wait(self, timeout=None):
            if self.alive:
                raise subprocess.TimeoutExpired("node", timeout)
            return 0

        def terminate(self):
            pass

        def kill(self):
            pass

    stub = StubProc()
    sup._child = _Child(proc=stub, token="x")  # type: ignore[arg-type]
    sup._state = SupervisorState.RUNNING
    sup._ever_started = True
    try:
        sup.stop()  # must not raise
        status = sup.status()
        assert status["state"] == "failed"
        assert status["needs_manual_restart"] is True
        assert "did not die" in (status["last_error"] or "")
        # Restart refuses while the survivor lives (no second child).
        with pytest.raises(SidecarError):
            sup.restart()
        assert sup.state is SupervisorState.FAILED
        # Once it dies, manual restart recovers for real.
        stub.alive = False
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid not in (None, stub.pid)
    finally:
        stub.alive = False
        sup.stop()


def test_global_estop_health_never_promises_autostart_or_healthy(monkeypatch):
    """Global estop active but sidecar never started / latch failed
    used to read as 'will auto-start on first use' / healthy-运行中
    while every default call refused under the stop."""
    import src.dual_engine.computer as computer_mod
    from src.automation.estop import get_emergency_stop

    estop = get_emergency_stop()
    estop.reset()
    try:
        report = estop.trigger("test")
        assert report["sidecar"] == {"latched": False,
                                     "state": "not_started"}
        status = default_sidecar_status()
        assert status["global_emergency_stop"] is True
        assert status["needs_manual_restart"] is False
        check = sidecar_health_check()
        assert check["status"] == "degraded"
        assert check["display_status"] == "双引擎急停中"
        assert "不会自动启动" in check["user_message"]
        assert "首次使用预算/租约/例行判定时自动启动" not in (
            check["user_message"])
    finally:
        estop.reset()
    # Latch failure: process keeps running, health must still not
    # dress it up as healthy/判定正常 under the active stop.
    sup = ensure_default_supervisor()
    assert sup.state is SupervisorState.RUNNING

    def boom():
        raise RuntimeError("latch boom")

    monkeypatch.setattr(
        computer_mod, "emergency_stop_default_sidecar", boom)
    try:
        report = estop.trigger("test")
        assert report["sidecar"]["latched"] is False
        assert "error" in report["sidecar"]
        check = sidecar_health_check()
        assert check["state"] == "running"
        assert check["global_emergency_stop"] is True
        assert check["status"] == "degraded"
        assert check["display_status"] == "双引擎急停中"
        assert "判定正常" not in check["user_message"]
        with pytest.raises(SidecarUnavailableError):
            ensure_default_supervisor()
    finally:
        estop.reset()
    # Stop cleared: the still-running sidecar is healthy again.
    assert sidecar_health_check()["status"] == "healthy"


def test_facade_call_racing_close_no_silent_respawn():
    """A facade call entering ensure during the first start
    (allow_start snapshot True) racing an explicit close() used to
    respawn the sidecar after the close and clear the restart
    budget. allow_start is lazy-first-start only, re-checked at
    the STOPPED decision point."""
    import threading

    sup = SidecarSupervisor(FAST)
    facade = ComputerSidecarClient(supervisor=sup)
    real_spawn = sup._spawn_and_handshake
    entered = threading.Event()

    def slow_spawn():
        entered.set()
        time.sleep(2.0)
        return real_spawn()

    sup._spawn_and_handshake = slow_spawn
    results: dict[str, object] = {}

    def call(name: str, delay: float) -> None:
        time.sleep(delay)
        try:
            results[name] = facade.health()
        except BaseException as exc:  # noqa: BLE001 - asserted below
            results[name] = exc

    try:
        first = threading.Thread(target=call, args=("first", 0.0))
        first.start()
        assert entered.wait(timeout=15.0)
        second = threading.Thread(target=call, args=("second", 0.3))
        second.start()
        time.sleep(0.6)
        facade.close()
        assert sup.state is SupervisorState.STOPPED
        first.join(timeout=30)
        second.join(timeout=30)
        # Neither caller respawned after the explicit close.
        assert sup.state is SupervisorState.STOPPED
        assert sup.pid is None
        assert sup.status()["needs_manual_restart"] is True
        assert isinstance(results["second"], SidecarUnavailable)
        # Explicit restart is still the recovery.
        sup._spawn_and_handshake = real_spawn
        assert facade.restart()["ok"] is True
    finally:
        sup._spawn_and_handshake = real_spawn
        facade.close()


def test_reset_racing_ensure_no_forgotten_supervisor_success(monkeypatch):
    """reset_default_client() racing an in-flight ensure used to
    return success on the forgotten, already-stopped supervisor
    while health reported the new default not_started (two
    truths). Ensure must refuse and leave no orphan process."""
    import threading

    import src.dual_engine.computer as computer_mod

    sup = computer_mod.default_supervisor()
    real_spawn = sup._spawn_and_handshake
    entered = threading.Event()

    def slow_spawn():
        entered.set()
        time.sleep(2.0)
        return real_spawn()

    sup._spawn_and_handshake = slow_spawn
    results: dict[str, object] = {}

    def ensure() -> None:
        try:
            results["sup"] = ensure_default_supervisor()
        except BaseException as exc:  # noqa: BLE001 - asserted below
            results["err"] = exc

    thread = threading.Thread(target=ensure)
    thread.start()
    try:
        assert entered.wait(timeout=15.0)
        reset_default_client()
        thread.join(timeout=30)
        assert "sup" not in results
        assert isinstance(results["err"], SidecarUnavailableError)
        assert "reset" in str(results["err"])
        assert sup.state is SupervisorState.STOPPED
        assert sup.pid is None
        assert default_sidecar_status()["state"] == "not_started"
        # Retry against the current default works for real.
        assert ensure_default_supervisor().state is (
            SupervisorState.RUNNING)
    finally:
        sup._spawn_and_handshake = real_spawn
        thread.join(timeout=30)



def test_global_estop_first_start_window_refuses_before_spawn():
    """Stop triggering after the caller's pre-start global check
    but before STARTING (trigger does not latch a never-started
    sidecar) used to leave the first start RUNNING unlatched
    under the stop: ensure raised yet the process stayed alive
    with needs_manual_restart=False, the facade executed calls,
    and manual restart reported running ok. Since 51B the
    supervisor start/restart entry fence refuses before any
    spawn in this window, so nothing comes up and nothing is
    latch-poisoned: stopped/not_started, pid None, refuse --
    the same safety truth without spawn-then-kill. (A stop
    landing mid-spawn still latch-stops via the completion /
    post-start fences.)"""
    from src.automation.estop import get_emergency_stop

    estop = get_emergency_stop()
    estop.reset()
    try:
        # ensure window.
        sup = default_supervisor()
        real_ensure = sup.ensure_running

        def ensure_with_estop(**kwargs):
            report = estop.trigger("test")
            assert report["sidecar"] == {
                "latched": False, "state": "not_started"}
            return real_ensure(**kwargs)

        sup.ensure_running = ensure_with_estop
        with pytest.raises(SidecarUnavailableError) as exc:
            ensure_default_supervisor()
        assert "sidecar_emergency_stopped" in str(exc.value)
        assert sup.state is SupervisorState.STOPPED
        assert sup.pid is None
        assert sup.status()["emergency_stopped"] is False
        assert sup.status()["needs_manual_restart"] is False
        assert sup.status()["state"] == "not_started"

        # Facade direct-call window (fresh default).
        estop.reset()
        reset_default_client()
        facade = get_default_sidecar_client()
        sup = facade.supervisor
        real_ensure = sup.ensure_running

        def facade_ensure_with_estop(**kwargs):
            assert estop.trigger("test")["sidecar"]["latched"] is False
            return real_ensure(**kwargs)

        sup.ensure_running = facade_ensure_with_estop
        with pytest.raises(SidecarUnavailable) as facade_exc:
            facade.call("health")
        assert facade_exc.value.reason == "sidecar_emergency_stopped"
        assert sup.state is SupervisorState.STOPPED
        assert sup.pid is None
        assert sup.status()["emergency_stopped"] is False
        assert sup.status()["state"] == "not_started"

        # Manual-restart window (fresh default, never started).
        estop.reset()
        reset_default_client()
        sup = default_supervisor()
        real_restart = sup.restart

        def restart_with_estop(*, cancel_event=None):
            assert estop.trigger("test")["sidecar"]["latched"] is False
            return real_restart(cancel_event=cancel_event)

        sup.restart = restart_with_estop
        with pytest.raises(SidecarUnavailableError) as restart_exc:
            restart_default_sidecar()
        assert "sidecar_emergency_stopped" in str(restart_exc.value)
        assert sup.state is SupervisorState.STOPPED
        assert sup.pid is None
        assert sup.status()["emergency_stopped"] is False
        assert sup.status()["needs_manual_restart"] is False
        assert sup.status()["state"] == "not_started"
        sup.restart = real_restart
    finally:
        estop.reset()
    # Clear-then-manual-restart is the recovery and it works.
    assert restart_default_sidecar()["state"] == "running"


def test_reset_held_facade_restart_no_forgotten_spawn(monkeypatch):
    """A default facade held across reset_default_client() used
    to respawn the forgotten supervisor on restart() (health-
    blind second process beside the current default) before the
    post-restart identity check stopped it. Identity is checked
    before any spawn; same for restart_default_sidecar when
    reset races its capture of the default."""
    import src.dual_engine.computer as computer_mod

    sup = ensure_default_supervisor()
    facade = get_default_sidecar_client()
    spawns: list[int] = []
    real_spawn = sup._spawn_and_handshake

    def counting_spawn():
        child = real_spawn()
        spawns.append(child.proc.pid)
        return child

    sup._spawn_and_handshake = counting_spawn
    reset_default_client()
    with pytest.raises(SidecarUnavailable) as exc:
        facade.restart()
    assert "reset" in str(exc.value)
    assert spawns == []  # forgotten supervisor never respawned
    assert sup.state is SupervisorState.STOPPED
    assert sup.pid is None

    # Capture race: reset lands between restart_default_sidecar
    # capturing the default and restarting it.
    sup = ensure_default_supervisor()
    spawns.clear()
    real_spawn = sup._spawn_and_handshake
    sup._spawn_and_handshake = counting_spawn
    real_default = computer_mod.default_supervisor

    def capture_then_reset():
        captured = real_default()
        reset_default_client()
        return captured

    monkeypatch.setattr(
        computer_mod, "default_supervisor", capture_then_reset)
    with pytest.raises(SidecarUnavailableError) as restart_exc:
        restart_default_sidecar()
    assert "reset" in str(restart_exc.value)
    assert spawns == []
    assert sup.state is SupervisorState.STOPPED
    monkeypatch.undo()
    # Retry against the current default works for real.
    assert ensure_default_supervisor().state is SupervisorState.RUNNING


def test_settings_label_probe_failures_not_running():
    """Settings health label used to report 运行中 while the
    watchdog health probe was failing (backend health already
    degraded); both ui2 entries must consume the probe truth."""
    root = Path(__file__).resolve().parents[1]
    branch = ('if(sc.state==="running"&&sc.health_probe_failures)'
              'return "探针失败（看门狗恢复中）";')
    # ci-g 2026-12-21: sidecarLabel moved to the host-settings lazy
    # chunk (single authority); each entry must still load that chunk
    # and the chunk must carry the probe branch.
    for entry in ("ui2-clean", "ui2-workbench"):
        index = (root / entry / "index.html").read_text(encoding="utf-8")
        assert "assets/host-settings.js" in index, entry
        text = (root / entry / "assets/host-settings.js").read_text(
            encoding="utf-8")
        label = text[text.find("function sidecarLabel"):]
        assert branch in label[:800], entry



def test_inflight_call_superseded_by_estop_stop_restart():
    """Regression (12B): the server drains in-flight work during
    graceful shutdown, so a call in flight when emergency-stop /
    stop / manual restart landed used to return its verdict ok
    after the latch/stop/new child had already taken over — the
    caller would act on a superseded decision. Completion fence:
    same child + RUNNING + unlatched, or fail closed retryable."""
    import threading

    for action in ("emergency", "stop", "restart"):
        sup = SidecarSupervisor(SidecarConfig(
            startup_timeout_s=10.0, shutdown_grace_s=3.0,
            request_timeout_s=10.0, backoff_base_s=0.1,
            backoff_max_s=1.0))
        sup.start()
        old_pid = sup.pid
        outcome: dict = {}

        def do_call(sup=sup, outcome=outcome):
            try:
                outcome["value"] = sup.call(
                    "probe.echo",
                    {"message": "x", "delay_ms": 2500},
                    timeout_s=10.0)
                outcome["result"] = "ok"
            except SidecarError as exc:
                outcome["result"] = exc.message

        thread = threading.Thread(target=do_call)
        thread.start()
        time.sleep(0.5)  # call is in flight inside the child
        if action == "emergency":
            sup.emergency_stop()
        elif action == "stop":
            sup.stop()
        else:
            sup.restart()
        thread.join(timeout=15)
        try:
            assert outcome["result"] != "ok", (action, outcome)
            if action == "emergency":
                assert "sidecar_emergency_stopped" in outcome["result"]
                assert sup.status()["needs_manual_restart"] is True
                assert sup.restart()["status"] == "ok"
            elif action == "stop":
                # 60B: plain stop now abandons the in-flight
                # call promptly with its true stopped reason
                # instead of the generic superseded one.
                assert "sidecar_stopped" in outcome["result"]
                assert sup.state is SupervisorState.STOPPED
                assert sup.status()["needs_manual_restart"] is True
            else:
                assert "superseded" in outcome["result"]
                assert sup.state is SupervisorState.RUNNING
                assert sup.pid not in (None, old_pid)
                assert sup.health()["status"] == "ok"
        finally:
            sup.stop()


def test_start_during_crash_recovery_refuses_honestly():
    """Regression (12B): start() during monitor crash recovery
    silently returned ok with a corpse pid while health failed
    immediately after. It now refuses retryable; pid/port report
    only a live child (same rule as status); ensure waits."""
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, backoff_base_s=3.0, backoff_max_s=3.0)
    sup = SidecarSupervisor(config)
    sup.start()
    try:
        os.kill(sup.pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.state is SupervisorState.RESTARTING)
        assert sup.pid is None
        assert sup.port is None
        assert sup.status()["pid"] is None
        with pytest.raises(SidecarError) as exc:
            sup.start()
        assert exc.value.code is ErrorCode.SIDECAR_UNAVAILABLE
        assert exc.value.retryable is True
        assert "restarting" in exc.value.message
        # The waiting path still recovers for real.
        sup.ensure_running(allow_start=False, wait_s=20.0)
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid is not None
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def _bundled_supervisor(tmp_path):
    """Supervisor whose bundled runtime-node is the pinned Node on
    PATH; skips honestly where PATH Node is not the pin."""
    import subprocess

    from src.dual_engine.protocol import PINNED_NODE_VERSION

    node = shutil.which("node")
    version = subprocess.run(
        [node, "--version"], capture_output=True, text=True,
        timeout=10).stdout.strip()
    pin = "v" + ".".join(str(p) for p in PINNED_NODE_VERSION)
    if version != pin:
        pytest.skip(f"PATH node {version} is not the pin {pin}")
    root = tmp_path / "payload"
    (root / "runtime-node").mkdir(parents=True)
    # Wrapper script (not a symlink to the real binary): the test
    # delete-guard resolves symlinks and would refuse unlinking a
    # link whose target lives outside the temp root.
    link = root / "runtime-node" / "node"
    link.write_text(f"#!/bin/sh\nexec {node} \"$@\"\n", encoding="utf-8")
    link.chmod(0o755)
    config = SidecarConfig(
        program_root=root,
        server_entry=(Path(__file__).resolve().parents[1]
                      / "sidecar" / "src" / "server.ts"),
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=1,
        backoff_base_s=0.1, backoff_max_s=0.5)
    return SidecarSupervisor(config), link, node, root


def test_bundled_pin_gate_applies_to_crash_respawn(tmp_path):
    """Regression (12B): the exact bundled pin was verified only on
    start(); swapping runtime-node mid-run to an unpinned Node and
    crashing brought the sidecar back up unpinned while status
    still claimed the pinned version. The ready-line gate now
    applies to every spawn and status reports the actual version."""
    from src.dual_engine.protocol import (
        PROTOCOL_VERSION,
        SIDECAR_VERSION,
    )

    sup, link, node, root = _bundled_supervisor(tmp_path)
    sup.start()
    try:
        assert sup.status()["node_version"] == sup.handshake()[
            "node_version"]
        # Swap the bundled runtime for a stub reporting an unpinned
        # (but supported) version on its ready line.
        stub = tmp_path / "stub-node.js"
        stub.write_text(
            f"#!{node}\n"
            "process.stdin.once('data', () => {\n"
            "  process.stdout.write(JSON.stringify({"
            "event: 'ready', host: '127.0.0.1', port: 12345,"
            "pid: process.pid,"
            f"protocol: {PROTOCOL_VERSION!r},"
            f"sidecar_version: {SIDECAR_VERSION!r},"
            "node_version: 'v24.22.1'}) + '\\n');\n"
            "  setTimeout(() => {}, 30000);\n"
            "});\n",
            encoding="utf-8")
        stub.chmod(0o755)
        link.write_text(stub.read_text(encoding="utf-8"),
                        encoding="utf-8")
        link.chmod(0o755)
        os.kill(sup.pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.state is SupervisorState.FAILED,
            timeout_s=20.0), sup.status()
        status = sup.status()
        assert status["needs_manual_restart"] is True
        assert "exactly" in (status["last_error"] or "")
        assert "v24.22.1" in (status["last_error"] or "")
        # Status reports the actual attempted version, not the pin.
        assert status["node_version"] == "v24.22.1"
        # Restoring the pinned runtime + manual restart recovers.
        link.write_text(f"#!/bin/sh\nexec {node} \"$@\"\n",
                        encoding="utf-8")
        link.chmod(0o755)
        assert sup.restart()["status"] == "ok"
        assert sup.status()["node_version"] != "v24.22.1"
        assert sup.status()["node_version"] == sup.handshake()[
            "node_version"]
    finally:
        sup.stop()


def test_bundled_runtime_deleted_no_system_fallback(tmp_path):
    """Regression (12B): once a bundled runtime was resolved, its
    mid-run deletion must fail closed on respawn/restart instead
    of silently falling back to a system Node."""
    sup, link, node, root = _bundled_supervisor(tmp_path)
    sup.start()
    try:
        (root / "runtime-node").rename(root / "runtime-node-gone")
        os.kill(sup.pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.state is SupervisorState.FAILED,
            timeout_s=20.0), sup.status()
        assert "bundled Node runtime missing" in (
            sup.status()["last_error"] or "")
        assert sup.status()["needs_manual_restart"] is True
        # Manual restart while still missing refuses honestly too
        # (no system-Node fallback), then restoring recovers.
        with pytest.raises(SidecarError) as exc:
            sup.restart()
        assert "bundled Node runtime missing" in exc.value.message
        (root / "runtime-node-gone").rename(root / "runtime-node")
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
    finally:
        sup.stop()


def test_emergency_stop_racing_queued_restart_latch_wins():
    """Regression (13B): a restart() queued behind a slow spawn
    while emergency_stop() latched used to clear that latch and
    respawn (or the stop landed after it and left the latch
    cleared), so the sidecar came back / could be start()ed
    without the manual-restart recovery order. Whichever queued
    call wins the lifecycle lock, the final truth must be latched
    stopped with no live child."""
    import threading

    sup = SidecarSupervisor(FAST)
    sup.start()
    real_spawn = sup._spawn_and_handshake
    entered = threading.Event()
    release = threading.Event()
    calls = []

    def slow_first_spawn():
        calls.append(1)
        if len(calls) == 1:
            entered.set()
            release.wait(timeout=20.0)
        return real_spawn()

    sup._spawn_and_handshake = slow_first_spawn
    errors: list[BaseException] = []

    def run(fn):
        try:
            fn()
        except BaseException as exc:  # noqa: BLE001 - asserted below
            errors.append(exc)

    try:
        t1 = threading.Thread(target=run, args=(sup.restart,))
        t1.start()
        assert entered.wait(timeout=15.0)  # t1 holds lifecycle, spawning
        t2 = threading.Thread(target=run, args=(sup.restart,))
        t2.start()
        time.sleep(0.3)  # t2 queued on the lifecycle lock
        t3 = threading.Thread(target=run, args=(sup.emergency_stop,))
        t3.start()
        assert wait_until(lambda: sup.emergency_stopped, timeout_s=5.0)
        release.set()
        for thread in (t1, t2, t3):
            thread.join(timeout=30.0)
            assert not thread.is_alive()
        status = sup.status()
        assert status["emergency_stopped"] is True, status
        assert status["state"] == "stopped", status
        assert status["pid"] is None, status
        assert status["needs_manual_restart"] is True, status
        with pytest.raises(SidecarError) as exc:
            sup.start()
        assert "sidecar_emergency_stopped" in exc.value.message
        with pytest.raises(SidecarError):
            sup.ensure_running(allow_start=True)
    finally:
        release.set()
        sup._spawn_and_handshake = real_spawn
        sup.stop()
    # Explicit manual restart after the stop is the recovery.
    assert sup.restart()["status"] == "ok"
    sup.stop()


def test_emergency_stop_during_slow_respawn_no_live_orphan(tmp_path):
    """Regression (13B): emergency_stop() during a crash respawn
    whose ready line was still seconds away returned latched
    STOPPED (monitor join timeout < startup timeout) while the
    respawn process was still alive beside the reported truth;
    a following restart could then run two children at once.
    The stop must kill the in-flight spawn and return only once
    no sidecar process survives it."""
    count_file = tmp_path / "spawns.txt"
    pid_file = tmp_path / "respawn-pid.txt"
    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    entry = tmp_path / "slow-respawn-entry.mjs"
    entry.write_text(
        "import fs from 'node:fs';\n"
        f"const countFile = {str(count_file)!r};\n"
        f"const pidFile = {str(pid_file)!r};\n"
        "let count = 0;\n"
        "try { count = Number(fs.readFileSync(countFile, 'utf8')); }"
        " catch {}\n"
        "count += 1;\n"
        "fs.writeFileSync(countFile, String(count));\n"
        "if (count === 2) {\n"
        "  fs.writeFileSync(pidFile, String(process.pid));\n"
        "  await new Promise((r) => setTimeout(r, 6000));\n"
        "}\n"
        f"await import({real_entry.as_uri()!r});\n",
        encoding="utf-8")
    config = SidecarConfig(
        server_entry=entry, startup_timeout_s=10.0,
        shutdown_grace_s=0.2, request_timeout_s=5.0,
        max_restarts=5, restart_window_s=60.0,
        backoff_base_s=0.05, backoff_max_s=0.2)
    sup = SidecarSupervisor(config)
    sup.start()
    try:
        os.kill(sup.pid, signal.SIGKILL)
        assert wait_until(lambda: pid_file.exists(), timeout_s=15.0)
        respawn_pid = int(pid_file.read_text(encoding="utf-8"))
        assert _pid_alive(respawn_pid)
        sup.emergency_stop()
        status = sup.status()
        assert status["emergency_stopped"] is True, status
        assert status["state"] == "stopped", status
        assert status["pid"] is None, status
        assert not _pid_alive(respawn_pid), (
            "emergency_stop returned while the respawn process "
            f"{respawn_pid} was still alive")
    finally:
        sup.stop()
    # Manual restart recovers with exactly the reported child.
    assert sup.restart()["status"] == "ok"
    assert sup.pid
    assert _pid_alive(sup.pid)
    sup.stop()


def test_watchdog_kill_not_die_failed_no_respawn_beside_survivor():
    """Regression (13B): the watchdog killed a wedged child and
    respawned unconditionally; a child surviving SIGKILL (the
    stop path already lands honest FAILED for this) would be
    orphaned beside the new child while status reported running
    ok. Kill-not-die must land FAILED, keep the survivor as the
    reported pid, and never spawn a second child beside it."""
    import subprocess

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=0.2,
        request_timeout_s=2.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=0.1,
        health_probe_timeout_s=0.1, health_probe_max_failures=1)
    sup = SidecarSupervisor(config)

    class StubProc:
        pid = 999998
        stdin = None
        returncode = None
        alive = True

        def poll(self):
            return None if self.alive else 0

        def wait(self, timeout=None):
            if self.alive:
                raise subprocess.TimeoutExpired("node", timeout)
            return 0

        def terminate(self):
            pass

        def kill(self):
            pass

    class WedgedClient:
        def health(self, timeout_s=None):
            raise SidecarError(
                ErrorCode.SIDECAR_UNAVAILABLE, "wedged")

        def call(self, method, params=None, timeout_s=None):
            raise SidecarError(
                ErrorCode.SIDECAR_UNAVAILABLE, "wedged")

    stub = StubProc()
    child = _Child(proc=stub, token="x")  # type: ignore[arg-type]
    child.client = WedgedClient()  # type: ignore[assignment]
    sup._child = child
    sup._state = SupervisorState.RUNNING
    sup._ever_started = True
    spawns = []
    sup._spawn_and_handshake = lambda: spawns.append(1)  # noqa: E731
    try:
        recovered = sup._probe_health(child, sup._generation)
        assert recovered is False  # no respawn beside the survivor
        assert spawns == []
        status = sup.status()
        assert status["state"] == "failed", status
        assert status["needs_manual_restart"] is True, status
        assert status["pid"] == stub.pid, status
        assert "did not die" in (status["last_error"] or ""), status
        with pytest.raises(SidecarError):
            sup.ensure_running(allow_start=True)
        # Restart refuses while the survivor lives.
        with pytest.raises(SidecarError):
            sup.restart()
        assert sup.state is SupervisorState.FAILED
    finally:
        stub.alive = False
    # Once it actually dies, manual restart recovers for real.
    del sup._spawn_and_handshake
    assert sup.restart()["status"] == "ok"
    sup.stop()


def _stub_child(pid):
    import subprocess

    from src.dual_engine.supervisor import _Child

    class StubProc:
        stdin = None
        returncode = None

        def __init__(self):
            self.pid = pid
            self.alive = True

        def poll(self):
            return None if self.alive else 0

        def wait(self, timeout=None):
            if self.alive:
                raise subprocess.TimeoutExpired("node", timeout)
            return 0

        def terminate(self):
            pass

        def kill(self):
            pass

    stub = StubProc()
    return stub, _Child(proc=stub, token="x")  # type: ignore[arg-type]


def test_spawn_pump_or_monitor_thread_failure_no_invisible_orphan(
        monkeypatch):
    """Regression (14B): pump-thread setup sat outside the spawn
    containment try, so a thread-start failure after Popen leaked
    the live child invisible in status (pid=None, orphaned=[])
    with _spawning_child stale; a monitor-thread start failure
    left RUNNING with no monitor to ever recover a crash. Both
    must kill the child, land honest FAILED, and manual restart
    must recover for real."""
    import subprocess
    import threading

    import src.dual_engine.supervisor as supervisor_mod

    real_thread = threading.Thread
    real_popen = subprocess.Popen
    for boom_name in ("dual-engine-sidecar-stdout",
                      "dual-engine-sidecar-monitor"):
        spawned = []

        def recording_popen(*args, _spawned=spawned, **kwargs):
            proc = real_popen(*args, **kwargs)
            _spawned.append(proc)
            return proc

        class BoomThread(real_thread):
            _boom_name = boom_name

            def start(self):
                if self.name == self._boom_name:
                    raise RuntimeError("thread boom")
                return super().start()

        sup = SidecarSupervisor(FAST)
        monkeypatch.setattr(
            supervisor_mod.subprocess, "Popen", recording_popen)
        monkeypatch.setattr(threading, "Thread", BoomThread)
        try:
            with pytest.raises(SidecarError):
                sup.start()
        finally:
            monkeypatch.setattr(threading, "Thread", real_thread)
            monkeypatch.setattr(
                supervisor_mod.subprocess, "Popen", real_popen)
        try:
            assert spawned, boom_name
            assert spawned[-1].poll() is not None, (
                f"{boom_name}: spawned child survived invisibly")
            status = sup.status()
            assert status["state"] == "failed", status
            assert status["needs_manual_restart"] is True, status
            assert status["pid"] is None, status
            assert status["orphaned_pids"] == [], status
            assert sup._spawning_child is None
            assert sup.is_fully_stopped()
            assert sup.restart()["status"] == "ok"
            assert sup.pid
            assert _pid_alive(sup.pid)
        finally:
            sup.stop()


def test_reset_keeps_unkillable_survivor_visible_until_dead():
    """Regression (14B): reset_default_client forgot the supervisor
    before stopping it, so a kill survivor vanished behind a
    not_started health report and the next ensure could spawn a
    second child beside it. Reset must keep the survivor as the
    default truth (FAILED + pid + manual-restart surface) and
    forget it only once it is actually dead."""
    import src.dual_engine.computer as computer_mod

    stub, child = _stub_child(999991)
    sup = SidecarSupervisor(SidecarConfig(shutdown_grace_s=0.01))
    sup._child = child
    sup._state = SupervisorState.FAILED
    sup._ever_started = True
    computer_mod._default_supervisor = sup
    try:
        reset_default_client()
        status = default_sidecar_status()
        assert status["state"] == "failed", status
        assert status["pid"] == stub.pid, status
        assert status["needs_manual_restart"] is True, status
        assert computer_mod.peek_default_supervisor() is sup
        with pytest.raises(SidecarUnavailableError):
            ensure_default_supervisor()
    finally:
        stub.alive = False
    reset_default_client()
    assert default_sidecar_status()["state"] == "not_started"
    assert computer_mod.peek_default_supervisor() is None


def test_emergency_stop_latches_failed_first_start_survivor():
    """Regression (14B): a failed first start whose child survived
    the kill (FAILED, never_started, live pid) was not latched by
    the global emergency stop, leaving a live process unlatched
    under the stop. A live process must latch regardless of
    ever_started; clear-then-manual-restart recovers."""
    import src.dual_engine.computer as computer_mod

    stub, child = _stub_child(999992)
    sup = SidecarSupervisor(SidecarConfig(shutdown_grace_s=0.01))
    sup._child = child
    sup._state = SupervisorState.FAILED
    sup._ever_started = False
    computer_mod._default_supervisor = sup
    try:
        result = emergency_stop_default_sidecar()
        assert result["latched"] is True, result
        assert sup.emergency_stopped is True
        status = sup.status()
        assert status["state"] == "failed", status
        assert status["pid"] == stub.pid, status
        assert status["needs_manual_restart"] is True, status
    finally:
        stub.alive = False
    assert restart_default_sidecar()["state"] == "running"
    reset_default_client()


def test_running_with_orphan_survivor_needs_manual_restart():
    """Regression (14B): running beside a kill survivor reported
    needs_manual_restart=False, so health said manual restart
    while the settings restart button (gated on that flag) never
    appeared. An orphaned survivor is a manual-restart surface
    in every state."""
    import src.dual_engine.computer as computer_mod

    stub, child = _stub_child(999993)
    ostub, ochild = _stub_child(999994)
    sup = SidecarSupervisor(SidecarConfig(shutdown_grace_s=0.01))
    sup._child = child
    sup._survivors = [ochild]
    sup._state = SupervisorState.RUNNING
    sup._ever_started = True
    computer_mod._default_supervisor = sup
    try:
        status = sup.status()
        assert status["state"] == "running", status
        assert status["orphaned_pids"] == [ostub.pid], status
        assert status["needs_manual_restart"] is True, status
        health = sidecar_health_check()
        assert health["status"] == "degraded", health
        assert health["needs_manual_restart"] is True, health
    finally:
        stub.alive = False
        ostub.alive = False
        computer_mod._default_supervisor = None


def test_start_running_dead_child_refuses_not_silent_ok():
    """Regression (15B): start() in the window where the child is
    dead but the monitor has not flipped RUNNING->RESTARTING yet
    silently returned ok with pid=None (12B fixed the RESTARTING
    state; this is its narrow-window twin). Only RUNNING with a
    live child is a no-op success; ensure still waits/recovers."""
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, backoff_base_s=0.5, backoff_max_s=1.0)
    sup = SidecarSupervisor(config)
    sup.start()
    try:
        child = sup._child
        os.kill(child.proc.pid, signal.SIGKILL)
        while child.proc.poll() is None:
            pass
        # Monitor poll cycle is 50ms; death is observed here within
        # ~1ms, so the internal state is still RUNNING over a
        # corpse -- the public state already derives RESTARTING
        # (50B, same truth as status()).
        assert sup.state is SupervisorState.RESTARTING
        assert sup.pid is None
        with pytest.raises(SidecarError) as exc:
            sup.start()
        assert exc.value.code is ErrorCode.SIDECAR_UNAVAILABLE
        assert exc.value.retryable is True
        assert "restarting" in exc.value.message
        sup.ensure_running(allow_start=False, wait_s=20.0)
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid is not None
        sup.start()  # RUNNING + live child: idempotent no-op
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_restart_latch_landing_during_health_not_reported_ok():
    """Regression (15B): an emergency stop whose latch landed
    after restart()'s health handshake but before restart
    returned still got an ok health dict back — the settings
    endpoint reported a successful restart under the stop. The
    latch is re-checked before the result is delivered."""
    import threading

    sup = SidecarSupervisor(FAST)
    sup.start()
    real_health = sup.health

    def health_then_latch(*, cancel_event=None):
        result = real_health(cancel_event=cancel_event)
        threading.Thread(target=sup.emergency_stop).start()
        assert wait_until(lambda: sup.emergency_stopped, timeout_s=5.0)
        return result

    sup.health = health_then_latch
    try:
        with pytest.raises(SidecarError) as exc:
            sup.restart()
        assert "sidecar_emergency_stopped" in exc.value.message
        assert wait_until(
            lambda: sup.state is SupervisorState.STOPPED, timeout_s=10.0)
        assert sup.status()["needs_manual_restart"] is True
    finally:
        sup.health = real_health
    # Clear-then-manual-restart recovery order still works.
    assert sup.restart()["status"] == "ok"
    sup.stop()


def test_inflight_default_call_discarded_when_global_estop_latch_fails():
    """Regression (15B): when the global emergency stop triggered
    but latching the sidecar failed (reported honestly in the
    trigger report, health degraded), a default-path call already
    in flight still delivered its verdict ok and the caller would
    act on it under the stop. The default supervisor's call
    completion fence now also checks the global stop."""
    import threading

    from src.automation.estop import get_emergency_stop

    estop = get_emergency_stop()
    estop.reset()
    facade = get_default_sidecar_client()
    assert facade.health()["ok"] is True
    sup = default_supervisor()
    outcome: dict = {}

    def do_call():
        try:
            outcome["value"] = facade.call(
                "probe.echo",
                {"message": "x", "delay_ms": 2500},
                timeout_s=10.0)
            outcome["result"] = "ok"
        except SidecarUnavailable as exc:
            outcome["result"] = str(exc)

    thread = threading.Thread(target=do_call)
    thread.start()
    time.sleep(0.5)  # call in flight inside the child
    real_emergency_stop = sup.emergency_stop

    def latch_boom():
        raise RuntimeError("latch boom")

    sup.emergency_stop = latch_boom
    try:
        report = estop.trigger("test")
    finally:
        sup.emergency_stop = real_emergency_stop
    try:
        assert report["sidecar"]["latched"] is False
        assert "latch boom" in report["sidecar"]["error"]
        assert estop.active is True
        thread.join(timeout=15)
        assert outcome["result"] != "ok", outcome
        assert "sidecar_emergency_stopped" in outcome["result"]
        health = sidecar_health_check()
        assert health["status"] == "degraded", health
        assert health["global_emergency_stop"] is True
    finally:
        estop.reset()
    # After the stop clears the still-running sidecar serves again
    # (latch never landed, so no manual restart is owed).
    assert facade.call("probe.echo", {"message": "y"})["message"] == "y"


def test_running_with_orphan_health_message_not_claim_paused():
    """Regression (15B): running beside a kill survivor, health
    said decisions were paused while the new child actually
    served them normally — message contradicted the real state.
    Degraded stays; since 29B the monitor owns the orphan reap,
    so no manual-restart surface is owed and the wording says
    the old process is being ended automatically."""
    import subprocess

    from src.dual_engine.supervisor import _Child

    sup = ensure_default_supervisor()
    sleeper = subprocess.Popen(["sleep", "30"])
    sup._survivors.append(_Child(proc=sleeper, token="x"))
    try:
        health = sidecar_health_check()
        assert health["status"] == "degraded", health
        assert health["needs_manual_restart"] is False, health
        assert health["survivor_auto_recovery"] is True, health
        assert "自动结束" in health["user_message"], health
        assert "已暂停" not in health["user_message"], health
        facade = get_default_sidecar_client()
        assert facade.call(
            "probe.echo", {"message": "y"})["message"] == "y"
    finally:
        sleeper.kill()
        sleeper.wait()
        sup._survivors.clear()


def test_restart_crash_after_health_not_reported_ok():
    """Regression (16B): a child that crashed after restart()'s
    health handshake but before restart returned still got an ok
    health dict back (state=running, pid=None) — the settings
    endpoint reported a successful restart over a corpse while
    the monitor was still in backoff. The 15B latch fence twin:
    restart's result is delivered only for the same live child
    still RUNNING; otherwise fail closed retryable and let
    ensure wait out the monitor's bounded recovery."""
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, backoff_base_s=5.0,
        backoff_max_s=10.0)
    sup = SidecarSupervisor(config)
    sup.start()
    real_health = sup.health

    def health_then_kill(*, cancel_event=None):
        result = real_health(cancel_event=cancel_event)
        child = sup._child
        os.kill(child.proc.pid, signal.SIGKILL)
        while child.proc.poll() is None:
            pass
        return result

    sup.health = health_then_kill
    try:
        with pytest.raises(SidecarError) as exc:
            sup.restart()
        assert exc.value.retryable is True
        assert "superseded" in exc.value.message
    finally:
        sup.health = real_health
    sup.ensure_running(allow_start=False, wait_s=20.0)
    assert sup.state is SupervisorState.RUNNING
    assert sup.pid is not None
    assert sup.health()["status"] == "ok"
    sup.stop()


def test_emergency_stop_preserves_failed_cause():
    """Regression (16B): emergency-stopping an already-FAILED
    supervisor overwrote last_error (the true cause: budget
    exhausted / unpinned runtime / entry gone) with the canned
    'emergency stop latched', so health/settings lost why it
    failed. The latch still lands; the FAILED cause stands."""
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=0,
        backoff_base_s=0.1, backoff_max_s=1.0)
    sup = SidecarSupervisor(config)
    sup.start()
    sup.kill_child_for_test()
    assert wait_until(
        lambda: sup.state is SupervisorState.FAILED, timeout_s=10.0)
    cause = sup.status()["last_error"]
    assert "budget exhausted" in cause
    sup.emergency_stop()
    status = sup.status()
    assert status["emergency_stopped"] is True
    assert status["needs_manual_restart"] is True
    assert status["last_error"] == cause
    assert sup.restart()["status"] == "ok"
    sup.stop()


def test_health_display_emergency_and_orphan_probe_wording():
    """Regression (16B): (1) RUNNING with the emergency latch
    landed (stop queued behind a restart) displayed
    '双引擎运行中' beside a degraded status and a paused
    message; (2) running beside a kill survivor while health
    probes were failing claimed the new child was '正常提供判定'
    while decisions were erroring. Display/message must match
    the real state in both windows."""
    import subprocess

    from src.dual_engine.supervisor import _Child

    sup = ensure_default_supervisor()
    sup._emergency_stopped = True
    try:
        health = sidecar_health_check()
        assert health["status"] == "degraded", health
        assert health["display_status"] == "双引擎急停中", health
    finally:
        sup._emergency_stopped = False
    sleeper = subprocess.Popen(["sleep", "30"])
    sup._survivors.append(_Child(proc=sleeper, token="x"))
    sup._health_probe_failures = 2
    try:
        health = sidecar_health_check()
        assert health["status"] == "degraded", health
        assert "正常提供判定" not in health["user_message"], health
        assert "探针" in health["user_message"], health
        # 29B: the monitor owns the orphan reap, so the manual
        # restart surface is not owed for the orphan itself.
        assert health["needs_manual_restart"] is False, health
        assert health["survivor_auto_recovery"] is True, health
    finally:
        sup._health_probe_failures = 0
        sleeper.kill()
        sleeper.wait()
        sup._survivors.clear()


def test_spawn_handshake_bounded_by_startup_deadline(
        tmp_path, monkeypatch):
    """Regression (16B): startup_timeout_s bounded only the
    ready-line wait; the handshake then got a fresh full
    startup_timeout, so one spawn could take ~2x the configured
    startup bound (and blow the restart endpoint / ensure wait
    budgets built on it). The spawn deadline is overall: the
    handshake gets only the time remaining after ready."""
    from src.dual_engine.client import SidecarClient

    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    slow = tmp_path / "slow.ts"
    slow.write_text(
        "await new Promise(r=>setTimeout(r,3000));\n"
        f'await import("file://{real_entry}");\n',
        encoding="utf-8")
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, server_entry=slow,
        backoff_base_s=0.1, backoff_max_s=1.0)
    captured: dict = {}
    real_handshake = SidecarClient.handshake

    def capturing_handshake(self, *, timeout_s=None):
        captured["timeout_s"] = timeout_s
        return real_handshake(self, timeout_s=timeout_s)

    monkeypatch.setattr(
        SidecarClient, "handshake", capturing_handshake)
    sup = SidecarSupervisor(config)
    sup.start()
    try:
        assert captured["timeout_s"] is not None
        assert captured["timeout_s"] < 7.0, captured
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_start_crash_or_latch_at_running_not_reported_ok():
    """Regression (17B): start() returned ok when the child
    crashed — or the emergency latch landed — after RUNNING was
    set but before start returned (state=restarting/pid=None, or
    running+live pid under the latch). The restart() 15B/16B
    completion fence twin: start delivers success only for the
    same live child still RUNNING and unlatched; a crash fails
    closed retryable while the monitor recovers, a latch
    latch-stops whatever came up."""
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, backoff_base_s=3.0,
        backoff_max_s=3.0)
    sup = SidecarSupervisor(config)
    real_set_state = sup._set_state

    def set_state_then_kill(state):
        real_set_state(state)
        if state is SupervisorState.RUNNING and sup._child is not None:
            os.kill(sup._child.proc.pid, signal.SIGKILL)
            while sup._child.proc.poll() is None:
                pass

    sup._set_state = set_state_then_kill
    try:
        with pytest.raises(SidecarError) as exc:
            sup.start()
        assert exc.value.retryable is True
        assert "superseded" in exc.value.message
    finally:
        sup._set_state = real_set_state
    sup.ensure_running(allow_start=False, wait_s=20.0)
    assert sup.state is SupervisorState.RUNNING
    assert sup.pid is not None
    assert sup.health()["status"] == "ok"
    sup.stop()

    sup = SidecarSupervisor(config)
    real_set_state = sup._set_state

    def set_state_then_latch(state):
        real_set_state(state)
        if state is SupervisorState.RUNNING:
            sup._emergency_stopped = True

    sup._set_state = set_state_then_latch
    try:
        with pytest.raises(SidecarError) as exc:
            sup.start()
        assert "sidecar_emergency_stopped" in exc.value.message
        assert sup.state is SupervisorState.STOPPED
        assert sup.pid is None
        assert sup.status()["needs_manual_restart"] is True
    finally:
        sup._set_state = real_set_state
    assert sup.restart()["status"] == "ok"
    sup.stop()


def test_restart_surfaces_not_ok_over_corpse_or_orphan():
    """Regression (17B): the two restart surfaces above
    supervisor.restart() reported success over an unclean
    result — restart_default_sidecar returned a restarting/
    pid=None status (the settings endpoint wraps it as
    ok:true) when the child crashed after the restart, and
    the facade restart returned ok:true beside a live kill
    survivor. Both now share one clean-result fence: running
    same live child, unlatched, no orphan, no probe failures,
    or fail closed with the honest state."""
    import subprocess

    from src.dual_engine.supervisor import _Child

    sup = ensure_default_supervisor()
    real_restart = sup.restart

    def restart_then_kill(*, cancel_event=None):
        result = real_restart(cancel_event=cancel_event)
        os.kill(sup._child.proc.pid, signal.SIGKILL)
        while sup._child.proc.poll() is None:
            pass
        return result

    sup.restart = restart_then_kill
    try:
        with pytest.raises(SidecarUnavailableError):
            restart_default_sidecar()
    finally:
        sup.restart = real_restart
    assert wait_until(
        lambda: sup.state is SupervisorState.RUNNING
        and sup.pid is not None, timeout_s=20.0)
    assert sup.health()["status"] == "ok"

    facade = get_default_sidecar_client()
    sleeper = None

    def restart_then_orphan(*, cancel_event=None):
        nonlocal sleeper
        result = real_restart(cancel_event=cancel_event)
        sleeper = subprocess.Popen(["sleep", "30"])
        sup._survivors.append(_Child(proc=sleeper, token="x"))
        return result

    sup.restart = restart_then_orphan
    try:
        with pytest.raises(SidecarUnavailable):
            facade.restart()
        # The monitor may already have reaped that orphan (29B
        # auto-recovery); plant a fresh one under the lock so
        # the degraded surface is asserted without racing it.
        if sleeper is not None:
            sleeper.kill()
            sleeper.wait()
        sleeper = subprocess.Popen(["sleep", "30"])
        with sup._lock:
            sup._survivors.clear()
            sup._survivors.append(_Child(proc=sleeper, token="orphan"))
            health = sidecar_health_check()
            assert health["status"] == "degraded", health
            assert health["orphaned_pids"] == [sleeper.pid], health
            # 29B: the monitor owns the reap beside the running
            # child, so no manual-restart surface is promised.
            assert health["needs_manual_restart"] is False, health
            assert health["survivor_auto_recovery"] is True, health
    finally:
        sup.restart = real_restart
        if sleeper is not None:
            sleeper.kill()
            sleeper.wait()
        sup._survivors.clear()
    assert facade.restart()["ok"] is True


def test_health_global_estop_transient_wording_no_missing_button():
    """Regression (17B): global emergency stop during
    starting/restarting (latch-failed window) told the user to
    click the settings restart button, but
    needs_manual_restart=False there so the button never
    appears — and recovery is automatic once the stop clears.
    The wording now matches the surface that actually exists."""
    from src.automation.estop import get_emergency_stop

    estop = get_emergency_stop()
    estop.reset()
    sup = ensure_default_supervisor()
    real_emergency_stop = sup.emergency_stop

    def latch_boom():
        raise RuntimeError("latch boom")

    sup.emergency_stop = latch_boom
    try:
        report = estop.trigger("test")
    finally:
        sup.emergency_stop = real_emergency_stop
    try:
        assert report["sidecar"]["latched"] is False
        for state in (SupervisorState.STARTING,
                      SupervisorState.RESTARTING):
            sup._state = state
            health = sidecar_health_check()
            assert health["status"] == "degraded", health
            assert health["needs_manual_restart"] is False, health
            assert "重启双引擎" not in health["user_message"], health
            assert "先解除急停" in health["user_message"], health
            assert "自动" in health["user_message"], health
        sup._state = SupervisorState.STOPPING
        health = sidecar_health_check()
        assert "停止完成后" in health["user_message"], health
    finally:
        sup._state = SupervisorState.RUNNING
        estop.reset()
    assert sup.health()["status"] == "ok"


def test_call_zero_timeout_not_masked_by_default():
    """Regression (17B): supervisor.call(timeout_s=0) silently
    substituted the configured default timeout and delivered
    the verdict, discarding the caller's explicit zero
    deadline. The client is the one timeout authority and
    refuses <= 0; the supervisor must not mask it with ``or``."""
    sup = SidecarSupervisor(FAST)
    sup.start()
    try:
        for bad in (0, -1):
            with pytest.raises(ValueError, match="timeout_s must be positive"):
                sup.call("health", {}, timeout_s=bad)
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_nonfinite_timeouts_and_config_refused_not_hung():
    """Regression (18B): NaN/inf timeouts and config values were
    accepted (``nan <= 0`` is False) — ensure_running(wait_s=nan)
    waited forever in RESTARTING, client call(timeout_s=nan)
    leaked a raw socket ValueError, inf deadlines hung past
    every budget, and a fractional/bool restart budget was
    silently taken. Non-finite or mistyped bounds refuse at
    the one validation surface instead."""
    import math

    from src.dual_engine.client import SidecarClient

    for kwargs in (
        {"startup_timeout_s": math.nan},
        {"startup_timeout_s": math.inf},
        {"health_probe_interval_s": math.inf},
        {"backoff_base_s": math.nan},
        {"request_timeout_s": True},
        {"max_restarts": 2.5},
        {"health_probe_max_failures": 1.5},
    ):
        with pytest.raises(ValueError):
            SidecarConfig(**kwargs)
    with pytest.raises(ValueError):
        SidecarClient("127.0.0.1", 9, "x" * 40,
                      default_timeout_s=math.nan)
    sup = SidecarSupervisor(FAST)
    sup.start()
    try:
        for bad in (math.nan, math.inf):
            with pytest.raises(ValueError, match="timeout_s"):
                sup.call("health", {}, timeout_s=bad)
            with pytest.raises(ValueError, match="wait_s"):
                sup.ensure_running(allow_start=False, wait_s=bad)
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_ensure_running_latch_at_return_not_reported_ok():
    """Regression (18B): ensure_running checked the emergency
    latch, then returned ok for a RUNNING live child even when
    the latch landed between the check and the return — the
    start()/restart() completion-fence twin on the one
    recovery判定 every caller shares. It must re-check latch/
    state/child at delivery and fail closed."""
    sup = SidecarSupervisor(FAST)
    sup.start()
    try:
        child = sup._child
        real_poll = child.proc.poll
        fired = []

        def poll_then_latch(*args, **kwargs):
            result = real_poll(*args, **kwargs)
            if not fired:
                fired.append(True)
                with sup._lock:
                    sup._emergency_stopped = True
            return result

        child.proc.poll = poll_then_latch
        try:
            with pytest.raises(SidecarError) as exc:
                sup.ensure_running(allow_start=False)
            assert "sidecar_emergency_stopped" in exc.value.message
        finally:
            child.proc.poll = real_poll
            with sup._lock:
                sup._emergency_stopped = False
        sup.ensure_running(allow_start=False)
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_facade_health_not_ok_beside_orphan_or_probe_failures():
    """Regression (18B): ComputerSidecarClient.health()
    returned ok:true beside a live kill survivor and during
    consecutive health-probe failures — the restart clean
    fence (17B) twin on the health surface. Health delivers
    ok only for the same clean running truth status reports;
    otherwise it fails closed with the honest state."""
    import subprocess

    from src.dual_engine.supervisor import _Child

    sup = SidecarSupervisor(FAST)
    sup.start()
    facade = ComputerSidecarClient(supervisor=sup)
    sleeper = subprocess.Popen(["sleep", "30"])
    try:
        assert facade.health()["ok"] is True
        with sup._lock:
            sup._survivors.append(
                _Child(proc=sleeper, token="<redacted>"))
        # 29B: monitor auto-reaps killable survivor beside
        # running child; health ok only once it is gone.
        assert wait_until(
            lambda: sleeper.poll() is not None
            and not sup.status()["orphaned_pids"], timeout_s=20.0)
        assert facade.health()["ok"] is True
        with sup._lock:
            sup._survivors.clear()
            sup._health_probe_failures = 2
        with pytest.raises(SidecarUnavailable):
            facade.health()
        with sup._lock:
            sup._health_probe_failures = 0
        assert facade.health()["ok"] is True
    finally:
        sleeper.kill()
        sleeper.wait()
        with sup._lock:
            sup._survivors.clear()
            sup._health_probe_failures = 0
        sup.stop()


def test_stdout_flood_does_not_bury_ready_line(tmp_path):
    """Regression (18B): a child flooding stdout before its
    ready line buried the ready line behind tens of thousands
    of queued noise lines (every stdout line was queued for
    JSON parsing in _await_ready), so startup timed out and
    killed a child that had in fact printed ready. Only
    ready-candidate lines enter the ready queue now; noise is
    diagnostic-only (truncated, token-redacted)."""
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import * as readline from "node:readline";\n'
        'const rl = readline.createInterface({input: process.stdin});\n'
        'rl.once("line", () => {\n'
        '  for (let i = 0; i < 60000; i++)\n'
        '    console.log("flood line " + i + " x".repeat(20));\n'
        '  console.log(JSON.stringify({event:"ready",'
        'host:"127.0.0.1",port:0,pid:process.pid,'
        'protocol:"x",sidecar_version:"y",'
        'node_version:process.version}));\n'
        '});\n'
        'setTimeout(()=>{}, 30000);\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=8.0,
        shutdown_grace_s=1.0))
    started = time.monotonic()
    try:
        with pytest.raises(SidecarError) as exc:
            sup.start()
        # The ready line was received and judged (malformed
        # port), not lost behind the flood until timeout.
        assert "malformed" in exc.value.message, exc.value.message
        assert time.monotonic() - started < 8.0
    finally:
        sup.stop()


def test_ready_shaped_flood_does_not_bury_ready_line(tmp_path):
    """Regression (19B): the 18B flood fix queued only lines
    containing '"ready"', but a flood of ready-SHAPED JSON
    ({"x":"ready"}) still filled the bounded ready queue and
    the child's real ready line was dropped (queue Full
    suppressed), so startup timed out and killed a child that
    had printed ready. Only lines that parse as an actual
    ready event enter the queue now."""
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import * as readline from "node:readline";\n'
        'const rl = readline.createInterface({input: process.stdin});\n'
        'rl.once("line", () => {\n'
        '  for (let i = 0; i < 60000; i++)\n'
        '    console.log(JSON.stringify({x:"ready",i}));\n'
        '  console.log(JSON.stringify({event:"ready",'
        'host:"127.0.0.1",port:0,pid:process.pid,'
        'protocol:"x",sidecar_version:"y",'
        'node_version:process.version}));\n'
        '});\n'
        'setTimeout(()=>{}, 30000);\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=8.0,
        shutdown_grace_s=1.0))
    started = time.monotonic()
    try:
        with pytest.raises(SidecarError) as exc:
            sup.start()
        assert "malformed" in exc.value.message, exc.value.message
        assert time.monotonic() - started < 8.0
    finally:
        sup.stop()


def test_startup_deadline_covers_verify_and_spawn(tmp_path):
    """Regression (19B): startup_timeout_s bounded only the
    spawn (ready+handshake, 16B); _verify_node ran before it
    with its own up-to-startup_timeout budget, so one start
    could take ~2x the configured bound and blow the
    ensure/restart budgets built on it. Verify and spawn now
    share the one startup deadline. Timeout-class failures
    retry boundedly (2026-12-23 ruling: two retries, 1s/3s
    backoff, fresh shared deadline per attempt), so the whole
    start is three bounded attempts plus backoff, never one
    attempt at ~2x the bound."""
    import shutil as _shutil

    node = _shutil.which("node")
    wrapper = tmp_path / "slownode.sh"
    wrapper.write_text(
        '#!/bin/sh\n'
        'if [ "$1" = "--version" ]; then sleep 0.8; fi\n'
        f'exec {node} "$@"\n',
        encoding="utf-8")
    wrapper.chmod(0o755)
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import * as readline from "node:readline";\n'
        'const rl = readline.createInterface({input: process.stdin});\n'
        'rl.once("line", () => setTimeout(() => {\n'
        '  console.log(JSON.stringify({event:"ready",'
        'host:"127.0.0.1",port:0,pid:process.pid,'
        'protocol:"x",sidecar_version:"y",'
        'node_version:process.version}));\n'
        '}, 800));\n'
        'setTimeout(()=>{}, 30000);\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        node_executable=str(wrapper), server_entry=entry,
        startup_timeout_s=1.0, shutdown_grace_s=1.0))
    started = time.monotonic()
    try:
        with pytest.raises(SidecarError) as exc:
            sup.start()
        # The shared deadline expires during the delayed ready
        # (or, under load, inside verify itself); the malformed
        # ready at ~1.6s is never reached, on any of the three
        # bounded attempts.
        assert "did not become ready" in exc.value.message \
            or "--version timed out" in exc.value.message, \
            exc.value.message
        assert exc.value.code is ErrorCode.SIDECAR_STARTUP_TIMEOUT
        elapsed = time.monotonic() - started
        # 1s + 3s retry backoff stand between the attempts; the
        # total stays three 1s deadlines + backoff + containment,
        # not three ~1.6s verify+spawn double budgets.
        assert 4.0 < elapsed < 10.0, elapsed
    finally:
        sup.stop()


def test_ensure_lazy_start_latch_after_start_not_reported_ok():
    """Regression (19B): ensure_running's STOPPED lazy-start
    path returned ok immediately after start(), so an
    emergency latch landing right after the start completed
    was reported as a successful ensure under the stop (the
    18B RUNNING completion-fence twin). It loops back through
    the same delivery fence instead."""
    sup = SidecarSupervisor(FAST)
    real_start = sup.start

    def start_then_latch(*, cancel_event=None):
        real_start(cancel_event=cancel_event)
        with sup._lock:
            sup._emergency_stopped = True

    sup.start = start_then_latch
    try:
        with pytest.raises(SidecarError) as exc:
            sup.ensure_running(allow_start=True)
        assert "sidecar_emergency_stopped" in exc.value.message
    finally:
        sup.start = real_start
        sup.emergency_stop()
    # Manual recovery order still works after the refusal.
    assert sup.restart()["status"] == "ok"
    sup.stop()


def test_cold_start_ms_and_huge_line_diagnostics_honest(tmp_path):
    """Regression (19B): (a) cold_start_ms kept reporting the
    first child's value after a monitor respawn installed a
    new child; (b) one huge newline-less stdout line was read
    whole into memory before diagnostic truncation. Respawn
    re-times cold start; pumps read bounded chunks."""
    sup = SidecarSupervisor(FAST)
    sup.start()
    try:
        first_pid = sup.pid
        sup.cold_start_ms = -1.0
        sup.kill_child_for_test()
        assert wait_until(
            lambda: sup.state is SupervisorState.RUNNING
            and sup.pid not in (None, first_pid))
        assert sup.cold_start_ms is not None
        assert sup.cold_start_ms > 0
    finally:
        sup.stop()

    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import * as readline from "node:readline";\n'
        'const rl = readline.createInterface({input: process.stdin});\n'
        'rl.once("line", () => {\n'
        '  process.stdout.write("x".repeat(5 * 1024 * 1024) + "\\n");\n'
        '  console.log(JSON.stringify({event:"ready",'
        'host:"127.0.0.1",port:0,pid:process.pid,'
        'protocol:"x",sidecar_version:"y",'
        'node_version:process.version}));\n'
        '});\n'
        'setTimeout(()=>{}, 30000);\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=8.0,
        shutdown_grace_s=1.0))
    try:
        with pytest.raises(SidecarError) as exc:
            sup.start()
        assert "malformed" in exc.value.message, exc.value.message
        # Chunked reads: the 5MiB line arrives as many bounded
        # diagnostic entries, not one whole-line read.
        assert len(sup.diagnostics()) > 10
        assert all(len(d) <= 1014 for d in sup.diagnostics())
    finally:
        sup.stop()


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except (ProcessLookupError, PermissionError):
        return False
    return True


@pytest.mark.skipif(os.name != "posix", reason="process groups are POSIX")
def test_spawn_failure_kill_sweeps_grandchild_process_group(tmp_path):
    """Regression (20B): the child runs in its own session, but the
    kill path signalled only the child pid — a grandchild the
    sidecar spawned survived a spawn-failure kill (and likewise a
    graceful shutdown / emergency stop) as an orphan outside
    supervision. Kill/shutdown now sweep the whole process group."""
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import {spawn} from "node:child_process";\n'
        'import * as fs from "node:fs";\n'
        'const gc = spawn(process.execPath,'
        ' ["-e", "setTimeout(()=>{},60000)"], {stdio: "ignore"});\n'
        'fs.writeFileSync(new URL("./gc.pid", import.meta.url),'
        ' String(gc.pid));\n'
        'import * as readline from "node:readline";\n'
        'const rl = readline.createInterface({input: process.stdin});\n'
        'rl.once("line", () => {\n'
        '  console.log(JSON.stringify({event: "ready",'
        'host: "127.0.0.1", port: 9, pid: process.pid,'
        'protocol: "x", sidecar_version: "y",'
        'node_version: process.version}));\n'
        '});\n'
        'setTimeout(()=>{}, 60000);\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=8.0,
        shutdown_grace_s=1.0))
    gc_pid = None
    try:
        with pytest.raises(SidecarError):
            sup.start()
        gc_pid = int((entry_dir / "gc.pid").read_text(encoding="utf-8"))
        assert wait_until(lambda: not _pid_alive(gc_pid),
                          timeout_s=5.0), "grandchild orphan survived kill"
    finally:
        sup.stop()
        if gc_pid is not None and _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)


@pytest.mark.skipif(os.name != "posix", reason="process groups are POSIX")
def test_graceful_shutdown_sweeps_grandchild_process_group(tmp_path):
    """Regression (20B) shutdown twin: the child exits gracefully
    on stdin EOF while its grandchild keeps running — shutdown
    reported success and left the grandchild orphaned."""
    import subprocess as sp

    from src.dual_engine.supervisor import _Child

    pid_file = tmp_path / "gc.pid"
    proc = sp.Popen(
        ["/bin/sh", "-c",
         f"sleep 60 & echo $! > {pid_file}; cat > /dev/null; exit 0"],
        stdin=sp.PIPE, stdout=sp.DEVNULL, stderr=sp.DEVNULL,
        start_new_session=True)
    assert wait_until(lambda: pid_file.exists(), timeout_s=5.0)
    gc_pid = int(pid_file.read_text(encoding="utf-8"))
    sup = SidecarSupervisor(SidecarConfig(shutdown_grace_s=2.0))
    try:
        assert sup._shutdown_child(_Child(proc=proc, token="t" * 64))
        assert wait_until(lambda: not _pid_alive(gc_pid),
                          timeout_s=5.0), "grandchild orphan survived"
    finally:
        if proc.poll() is None:
            proc.kill()
        if _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)


def test_verify_node_output_bounded_not_captured_whole(tmp_path):
    """Regression (20B): _verify_node captured --version output
    unbounded; a corrupt/fake runtime flooding stdout was read
    whole into memory before any version check. The verify read
    is now capped and the flooding runtime is refused fast."""
    fake = tmp_path / "fakenode"
    fake.write_text(
        "#!/bin/sh\n"
        "i=0; while [ $i -lt 200000 ]; do "
        "echo 'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'; i=$((i+1)); done\n"
        "echo v24.24.0\n",
        encoding="utf-8")
    fake.chmod(0o755)
    sup = SidecarSupervisor(SidecarConfig(
        node_executable=str(fake), startup_timeout_s=10.0,
        shutdown_grace_s=1.0))
    started = time.monotonic()
    with pytest.raises(SidecarError) as exc:
        sup.start()
    assert time.monotonic() - started < 8.0
    assert "output" in exc.value.message, exc.value.message
    assert sup.state is SupervisorState.FAILED


def test_diagnostic_token_fragment_across_chunks_redacted():
    """Regression (20B): 64KiB chunked pumps split a token the
    child echoes across chunk boundaries; whole-string redaction
    missed both halves and the second half landed verbatim in
    diagnostics (and from there in last_error/status)."""
    from src.dual_engine.supervisor import _Child

    sup = SidecarSupervisor(FAST)
    token = "a" * 32 + "b" * 32
    child = _Child(proc=None, token=token)  # type: ignore[arg-type]
    sup._record_diagnostic(child, "x" * 100 + token[:32])
    sup._record_diagnostic(child, token[32:] + "y" * 10)
    joined = "\n".join(sup.diagnostics())
    assert token[:32] not in joined
    assert token[32:] not in joined
    assert "[redacted]" in joined


def test_failed_restart_clears_stale_cold_start(tmp_path):
    """Regression (20B): cold_start_ms kept describing the previous
    child after a manual restart failed and no child was running
    (the 19B respawn re-measure twin on the start path)."""
    sup = SidecarSupervisor(FAST)
    sup.start()
    try:
        assert sup.cold_start_ms is not None
        assert sup.cold_start_ms > 0
        sup._config = SidecarConfig(
            server_entry=tmp_path / "nope.ts",
            startup_timeout_s=3.0, shutdown_grace_s=1.0)
        with pytest.raises(SidecarError):
            sup.restart()
        status = sup.status()
        assert status["state"] == "failed"
        assert status["cold_start_ms"] is None, status
    finally:
        sup.stop()


def test_verify_node_env_allowlist_no_parent_secret(tmp_path, monkeypatch):
    """Regression (20B): _verify_node inherited the full parent
    environment while spawn used the allowlist — a fake/corrupt
    runtime could read parent credentials at --version time."""
    fake = tmp_path / "fakenode"
    fake.write_text(
        "#!/bin/sh\n"
        "if [ -n \"$JARVIS_TEST_SECRET\" ]; then echo leaked; "
        "else echo v24.24.0; fi\n",
        encoding="utf-8")
    fake.chmod(0o755)
    monkeypatch.setenv("JARVIS_TEST_SECRET", "s3cret")
    sup = SidecarSupervisor(SidecarConfig(
        node_executable=str(fake), startup_timeout_s=5.0,
        shutdown_grace_s=1.0))
    sup._verify_node()  # must see the allowlist env, not the secret
    assert sup.node_version == "v24.24.0"


def test_ready_line_token_echo_not_leaked_into_error_or_status(tmp_path):
    """Regression (21B): diagnostics redact the per-process token,
    but ready-line validation errors repr()ed untrusted fields the
    child itself supplied — a corrupt/compromised entry echoing the
    boot token in a ready field landed it verbatim in the raised
    error, last_error and the health/status surface."""
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import * as fs from "node:fs";\n'
        'import * as readline from "node:readline";\n'
        'const rl = readline.createInterface({input: process.stdin});\n'
        'rl.once("line", (line) => {\n'
        '  const token = JSON.parse(line).token;\n'
        '  fs.writeFileSync(new URL("./token.txt", import.meta.url),'
        ' token);\n'
        '  console.log(JSON.stringify({event: "ready",'
        'host: "127.0.0.1", port: token, pid: process.pid,'
        'protocol: token, sidecar_version: token,'
        'node_version: token}));\n'
        '});\n'
        'setTimeout(()=>{}, 60000);\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=8.0,
        shutdown_grace_s=1.0))
    try:
        with pytest.raises(SidecarError) as exc:
            sup.start()
        token = (entry_dir / "token.txt").read_text(encoding="utf-8")
        assert len(token) >= 32
        assert token not in exc.value.message, exc.value.message
        status = sup.status()
        assert token not in str(status["last_error"]), status
        assert token not in "\n".join(sup.diagnostics())
        assert status["state"] == "failed"
    finally:
        sup.stop()


def test_signed_error_message_token_not_propagated():
    """Regression (21B) twin: parse_response raised the sidecar's
    signed error message verbatim — the one process that knows the
    token could embed it and have it propagate to callers, logs,
    the restart endpoint detail and probe-failure last_error.
    validate() already never echoes values for this reason."""
    import json as _json

    from src.dual_engine.protocol import (
        PROTOCOL_VERSION,
        parse_response,
        sign_response,
    )

    token = "t" * 64
    body = _json.dumps({
        "protocol": PROTOCOL_VERSION,
        "id": "req-1",
        "ok": False,
        "error": {
            "code": "INTERNAL",
            "message": f"boom {token} boom",
            "retryable": True,
        },
    }).encode("utf-8")
    with pytest.raises(SidecarError) as exc:
        parse_response(
            body, expected_id="req-1", token=token,
            signature_header=sign_response(token, "req-1", body),
            status=500, method="health")
    assert token not in exc.value.message, exc.value.message
    assert "[redacted]" in exc.value.message


@pytest.mark.skipif(os.name != "posix", reason="process groups are POSIX")
def test_zombie_only_process_group_is_dead_not_survivor(tmp_path):
    """Regression (21B): _process_group_alive used killpg(pid, 0),
    which succeeds for a zombie-only group. When the gateway is
    PID 1 (container) or a subreaper, an orphaned grandchild zombie
    is never reaped, so kill/shutdown reported a survivor forever:
    honest FAILED that manual restart could never clear, although
    no live process remained. A group whose members are all
    zombies is dead."""
    import ctypes
    import subprocess as sp

    from src.dual_engine.supervisor import _Child

    # Become a child subreaper so the orphaned zombie reparents to
    # this test process and stays unreaped until we waitpid it —
    # the container-PID1 condition, deterministically.
    libc = ctypes.CDLL("libc.so.6", use_errno=True)
    PR_SET_CHILD_SUBREAPER = 36
    PR_GET_CHILD_SUBREAPER = 37
    previous = ctypes.c_int(0)
    if libc.prctl(PR_GET_CHILD_SUBREAPER,
                  ctypes.byref(previous), 0, 0, 0) != 0:
        pytest.skip("prctl subreaper unavailable")
    if libc.prctl(PR_SET_CHILD_SUBREAPER, 1, 0, 0, 0) != 0:
        pytest.skip("prctl subreaper unavailable")
    pid_file = tmp_path / "gc.pid"
    # Leader forks a grandchild that exits at once (zombie: leader
    # never waits), then the leader exits too without waiting.
    # A shell leader would reap its background job; fork does not.
    import sys

    leader_code = (
        "import os, time\n"
        "gc = os.fork()\n"
        "if gc == 0:\n"
        "    os._exit(0)\n"
        f"open({str(pid_file)!r}, 'w').write(str(gc))\n"
        "time.sleep(0.6)\n")
    proc = sp.Popen(
        [sys.executable, "-c", leader_code],
        stdin=sp.PIPE, stdout=sp.DEVNULL, stderr=sp.DEVNULL,
        start_new_session=True)
    gc_pid = None
    try:
        assert wait_until(lambda: pid_file.exists(), timeout_s=5.0)
        gc_pid = int(pid_file.read_text(encoding="utf-8"))
        proc.wait(timeout=5)
        # Grandchild is now our zombie child, still in the group.
        def _is_zombie(pid):
            try:
                stat = Path(f"/proc/{pid}/stat").read_text(
                    encoding="utf-8")
            except OSError:
                return False
            return stat.rsplit(")", 1)[1].split()[0] == "Z"

        assert wait_until(lambda: _is_zombie(gc_pid), timeout_s=5.0), \
            "grandchild did not become an unreaped zombie"
        sup = SidecarSupervisor(SidecarConfig(shutdown_grace_s=1.0))
        assert sup._kill_child(
            _Child(proc=proc, token="x" * 64)), \
            "zombie-only group reported as kill survivor"
        assert sup._shutdown_child(
            _Child(proc=proc, token="x" * 64))
    finally:
        if gc_pid is not None:
            import contextlib

            with contextlib.suppress(ChildProcessError, OSError):
                os.waitpid(gc_pid, os.WNOHANG)
        libc.prctl(PR_SET_CHILD_SUBREAPER, previous.value, 0, 0, 0)


def test_monitor_thread_failure_clears_cold_start(monkeypatch):
    """Regression (21B): cold_start_ms was set right after spawn,
    before the monitor thread started; a monitor-start failure
    landed honest FAILED with no child running yet still reported
    the dead child's cold-start beside it (20B stale-value twin)."""
    import threading

    real_thread = threading.Thread

    class BoomThread(real_thread):
        def start(self):
            if self.name == "dual-engine-sidecar-monitor":
                raise RuntimeError("thread boom")
            return super().start()

    sup = SidecarSupervisor(FAST)
    monkeypatch.setattr(threading, "Thread", BoomThread)
    try:
        with pytest.raises(SidecarError):
            sup.start()
    finally:
        monkeypatch.setattr(threading, "Thread", real_thread)
    try:
        status = sup.status()
        assert status["state"] == "failed", status
        assert status["pid"] is None, status
        assert status["cold_start_ms"] is None, status
    finally:
        sup.stop()


def _spawn_raw_sidecar():
    """Real sidecar process with a known token (server-surface tests)."""
    import json
    import subprocess

    token = "a" * 64
    entry = (Path(__file__).resolve().parents[1]
             / "sidecar" / "src" / "server.ts")
    proc = subprocess.Popen(
        [shutil.which("node"), str(entry)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True)
    proc.stdin.write(json.dumps(
        {"token": token, "host": "127.0.0.1", "port": 0}) + "\n")
    proc.stdin.flush()
    ready = json.loads(proc.stdout.readline())
    return proc, token, ready["port"]


def _raw_rpc(port, body, headers):
    import socket

    with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
        lines = [b"POST /rpc HTTP/1.1", b"Host: 127.0.0.1",
                 b"Connection: close",
                 b"Content-Length: " + str(len(body)).encode()]
        lines += [f"{k}: {v}".encode() for k, v in headers.items()]
        sock.sendall(b"\r\n".join(lines) + b"\r\n\r\n" + body)
        chunks = []
        while True:
            chunk = sock.recv(65536)
            if not chunk:
                break
            chunks.append(chunk)
    return b"".join(chunks)


def test_boot_null_config_fatal_json_not_stack_trace():
    """Boot line `null` used to crash parseBootConfig with an
    uncaught TypeError stack (exit 1) instead of the one fatal
    JSON diagnostic (exit 2) every other malformed boot gets."""
    import json
    import subprocess

    entry = (Path(__file__).resolve().parents[1]
             / "sidecar" / "src" / "server.ts")
    proc = subprocess.Popen(
        [shutil.which("node"), str(entry)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True)
    out, err = proc.communicate("null\n", timeout=15)
    assert proc.returncode == 2, (proc.returncode, out, err)
    assert "TypeError" not in err and "at parseBootConfig" not in err
    fatal = json.loads(err.strip().splitlines()[-1])
    assert fatal["event"] == "fatal"
    assert fatal["code"] == "CONTRACT_INVALID"


def test_unauthenticated_error_surface_no_huge_id_echo_exact_ctype():
    """Pre-auth error surface: an attacker-chosen 5000-char envelope
    id was adopted before validation and echoed whole in the signed
    error response; Content-Type `application/jsonx` passed the
    prefix check. Ids outside the schema bound stay `unknown` and
    the media type must be exactly application/json."""
    import json

    from src.dual_engine.protocol import PROTOCOL_VERSION

    proc, _token, port = _spawn_raw_sidecar()
    try:
        body = json.dumps({
            "protocol": PROTOCOL_VERSION, "id": "X" * 5000,
            "method": "health", "params": {},
            "timestamp_ms": int(time.time() * 1000),
            "nonce": "n" * 32}).encode()
        resp = _raw_rpc(port, body,
                        {"Content-Type": "application/jsonx"})
        assert resp.startswith(b"HTTP/1.1 415"), resp[:200]
        assert b"X" * 100 not in resp
        resp = _raw_rpc(port, body,
                        {"Content-Type": "application/json"})
        assert resp.startswith(b"HTTP/1.1 400"), resp[:200]
        assert b"X" * 100 not in resp
        assert len(resp) < 2000, len(resp)
        payload = json.loads(resp.split(b"\r\n\r\n", 1)[1])
        assert payload["id"] == "unknown"
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)


def test_prototype_chain_method_is_unknown_not_internal():
    """METHOD_SCHEMAS['constructor'] resolved through the prototype
    chain to a truthy non-schema, so a signed unknown method
    crashed the handler into 500 INTERNAL instead of the honest
    404 METHOD_UNKNOWN (validate() had the same `in` twin for
    unknown fields named constructor/__proto__)."""
    import json

    from src.dual_engine.protocol import (
        PROTOCOL_VERSION,
        SIGNATURE_HEADER,
        sign_request,
    )

    proc, token, port = _spawn_raw_sidecar()
    try:
        for method in ("constructor", "__proto__", "toString"):
            timestamp_ms = int(time.time() * 1000)
            nonce = (method.replace("_", "x") + "p" * 32)[:32]
            body = json.dumps({
                "protocol": PROTOCOL_VERSION, "id": "proto-probe",
                "method": method, "params": {},
                "timestamp_ms": timestamp_ms, "nonce": nonce},
                separators=(",", ":")).encode()
            resp = _raw_rpc(port, body, {
                "Content-Type": "application/json",
                SIGNATURE_HEADER: sign_request(
                    token, body, timestamp_ms, nonce)})
            assert resp.startswith(b"HTTP/1.1 404"), (method, resp[:200])
            payload = json.loads(resp.split(b"\r\n\r\n", 1)[1])
            assert payload["error"]["code"] == "METHOD_UNKNOWN", payload
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)


def test_startup_failure_diagnostics_only_current_child(tmp_path):
    """_await_ready quoted diagnostics()[-5:] from the shared deque:
    a respawn that died silently reported the previous child's
    lines as its own startup cause. The error must quote only the
    failing child's lines; history stays in diagnostics()."""
    from src.dual_engine.supervisor import _Child

    entry = tmp_path / "dies.ts"
    entry.write_text(
        "process.stdin.resume();\n"
        "console.error('NEW-CHILD-LINE');\n"
        "setTimeout(() => process.exit(3), 500);\n")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=5.0,
        shutdown_grace_s=1.0))
    sup._record_diagnostic(
        _Child(proc=None, token="o" * 64), "OLD-CHILD-LINE")  # type: ignore[arg-type]
    with pytest.raises(SidecarError) as exc:
        sup.start()
    assert "NEW-CHILD-LINE" in exc.value.message, exc.value.message
    assert "OLD-CHILD-LINE" not in exc.value.message, exc.value.message
    assert "OLD-CHILD-LINE" in sup.diagnostics()
    sup.stop()


def test_null_envelope_is_contract_invalid_not_internal():
    """Regression (23B): a JSON `null` request body crashed the
    handler on envelope.id (TypeError -> signed 500 INTERNAL
    retryable) instead of the honest 400 CONTRACT_INVALID every
    other non-object body gets — the boot-null twin on the
    unauthenticated request surface."""
    import json

    proc, _token, port = _spawn_raw_sidecar()
    try:
        resp = _raw_rpc(port, b"null",
                        {"Content-Type": "application/json"})
        assert resp.startswith(b"HTTP/1.1 400"), resp[:200]
        payload = json.loads(resp.split(b"\r\n\r\n", 1)[1])
        assert payload["error"]["code"] == "CONTRACT_INVALID", payload
        assert payload["error"]["retryable"] is False, payload
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)


def test_concurrent_calls_queue_instead_of_connection_reset():
    """Regression (23B): the sidecar's maxConnections=64 destroyed
    every legitimate call past 64 concurrent (80 parallel
    probe.echo -> exactly 64 ok, 16 connection-reset). The
    supervisor now bounds its own call concurrency below the
    server cap and queues the excess inside the call deadline;
    health/probe/shutdown keep headroom on direct connections."""
    import threading

    sup = SidecarSupervisor(SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=10.0, backoff_base_s=0.1,
        backoff_max_s=1.0))
    sup.start()
    results: list[str] = []
    try:
        def worker(index: int) -> None:
            try:
                sup.call("probe.echo",
                         {"message": f"m{index}", "delay_ms": 1200},
                         timeout_s=10.0)
                results.append("ok")
            except Exception as exc:  # noqa: BLE001 - recorded below
                results.append(
                    f"{type(exc).__name__}: "
                    f"{getattr(exc, 'message', exc)}")

        threads = [threading.Thread(target=worker, args=(i,))
                   for i in range(80)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=20)
        assert results.count("ok") == 80, results
    finally:
        sup.stop()


def test_boot_stdin_line_bounded_not_buffered_whole():
    """Regression (23B): the boot line was read with readline and
    no bound — a newline-less stdin flood buffered whole in
    memory (30MB -> ~148MB RSS, never fatal), and a post-boot
    flood line buffered the same way beside the running server.
    Boot input is now capped (fatal JSON, exit 2) and post-boot
    stdin is discarded, only EOF matters."""
    import json
    import subprocess

    entry = (Path(__file__).resolve().parents[1]
             / "sidecar" / "src" / "server.ts")
    proc = subprocess.Popen(
        [shutil.which("node"), str(entry)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True)
    try:
        try:
            proc.stdin.write("B" * 2_000_000)
            proc.stdin.flush()
        except BrokenPipeError:
            pass
        # Stdin stays open: EOF would fatal the buffered line
        # anyway; the bound must trip on size alone.
        if not wait_until(lambda: proc.poll() is not None,
                          timeout_s=10.0):
            proc.kill()
            proc.wait(timeout=10)
            raise AssertionError(
                "newline-less boot flood never hit a bound")
        _out, err = proc.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=10)
        raise
    assert proc.returncode == 2, (proc.returncode, err[-500:])
    fatal = json.loads(err.strip().splitlines()[-1])
    assert fatal["event"] == "fatal", fatal
    assert fatal["code"] == "CONTRACT_INVALID", fatal

    proc, token, port = _spawn_raw_sidecar()
    try:
        proc.stdin.write("A" * 5_000_000)
        proc.stdin.flush()
        from src.dual_engine.protocol import (
            PROTOCOL_VERSION,
            SIGNATURE_HEADER,
            sign_request,
        )
        timestamp_ms = int(time.time() * 1000)
        nonce = "p" * 32
        body = json.dumps({
            "protocol": PROTOCOL_VERSION, "id": "post-flood",
            "method": "health", "params": {},
            "timestamp_ms": timestamp_ms, "nonce": nonce},
            separators=(",", ":")).encode()
        resp = _raw_rpc(port, body, {
            "Content-Type": "application/json",
            SIGNATURE_HEADER: sign_request(
                token, body, timestamp_ms, nonce)})
        assert resp.startswith(b"HTTP/1.1 200"), resp[:200]
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)


@pytest.mark.skipif(os.name != "posix", reason="setsid is POSIX")
def test_spawn_failure_kill_sweeps_setsid_grandchild(tmp_path):
    """Regression (23B): the 20B process-group sweep missed a
    grandchild that called setsid (detached spawn) — it escaped
    the child's group, survived the spawn-failure kill, and the
    kill still reported clean. Descendants are now captured via
    the ppid tree before signalling and swept individually."""
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import {spawn} from "node:child_process";\n'
        'import * as fs from "node:fs";\n'
        'const gc = spawn(process.execPath,'
        ' ["-e", "setTimeout(()=>{},60000)"],'
        ' {stdio: "ignore", detached: true});\n'
        'gc.unref();\n'
        'fs.writeFileSync(new URL("./gc.pid", import.meta.url),'
        ' String(gc.pid));\n'
        'import * as readline from "node:readline";\n'
        'const rl = readline.createInterface({input: process.stdin});\n'
        'rl.once("line", () => {\n'
        '  console.log(JSON.stringify({event: "ready",'
        'host: "127.0.0.1", port: 9, pid: process.pid,'
        'protocol: "x", sidecar_version: "y",'
        'node_version: process.version}));\n'
        '});\n'
        'setTimeout(()=>{}, 60000);\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=8.0,
        shutdown_grace_s=1.0))
    gc_pid = None
    try:
        with pytest.raises(SidecarError):
            sup.start()
        gc_pid = int((entry_dir / "gc.pid").read_text(encoding="utf-8"))
        assert wait_until(lambda: not _pid_alive(gc_pid),
                          timeout_s=5.0), \
            "setsid grandchild orphan survived kill"
    finally:
        sup.stop()
        if gc_pid is not None and _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)


@pytest.mark.skipif(os.name != "posix", reason="setsid is POSIX")
def test_crash_respawn_sweeps_setsid_grandchild_of_dead_child(tmp_path):
    """Regression (23B) crash twin: a setsid grandchild of a
    crashed child was reparented before any kill could capture
    it, so respawn ran beside the orphan and shutdown left the
    replacement's grandchild too. The monitor captures the
    descendant tree while the child lives; crash recovery sweeps
    the dead child's descendants before respawning."""
    import json as _json

    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import {spawn} from "node:child_process";\n'
        'import * as fs from "node:fs";\n'
        'const gc = spawn(process.execPath,'
        ' ["-e", "setTimeout(()=>{},60000)"],'
        ' {stdio: "ignore", detached: true});\n'
        'gc.unref();\n'
        'fs.appendFileSync(new URL("./gc.pids", import.meta.url),'
        ' String(gc.pid) + "\\n");\n'
        f'await import({_json.dumps(real_entry.as_uri())});\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=10.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        backoff_base_s=0.1, backoff_max_s=1.0,
        health_probe_interval_s=0.2, health_probe_timeout_s=2.0))
    gc_pids: list[int] = []
    try:
        sup.start()
        # Let the monitor capture the descendant tree while the
        # child lives, then crash it.
        time.sleep(1.0)
        sup.kill_child_for_test()
        sup.ensure_running(wait_s=15.0)
        gc_pids = [int(line) for line in
                   (entry_dir / "gc.pids").read_text(
                       encoding="utf-8").splitlines() if line.strip()]
        assert len(gc_pids) == 2, gc_pids
        assert wait_until(lambda: not _pid_alive(gc_pids[0]),
                          timeout_s=5.0), \
            "crashed child's setsid grandchild orphaned beside respawn"
        sup.stop()
        assert wait_until(lambda: not _pid_alive(gc_pids[1]),
                          timeout_s=5.0), \
            "shutdown left the replacement's setsid grandchild"
    finally:
        sup.stop()
        for gc_pid in gc_pids:
            if _pid_alive(gc_pid):
                os.kill(gc_pid, signal.SIGKILL)


def _signed_rpc_resp(port, token, method, params, request_id):
    import json

    from src.dual_engine.protocol import (
        PROTOCOL_VERSION,
        SIGNATURE_HEADER,
        sign_request,
    )
    timestamp_ms = int(time.time() * 1000)
    nonce = "n" * 24 + request_id[-8:].rjust(8, "0")
    body = json.dumps({
        "protocol": PROTOCOL_VERSION, "id": request_id,
        "method": method, "params": params,
        "timestamp_ms": timestamp_ms, "nonce": nonce},
        separators=(",", ":")).encode()
    return _raw_rpc(port, body, {
        "Content-Type": "application/json",
        SIGNATURE_HEADER: sign_request(
            token, body, timestamp_ms, nonce)})


def test_unauthenticated_sockets_cannot_starve_health():
    """Regression (24B): maxConnections=64 destroyed the newcomer,
    so 64 unauthenticated idle (or slow-body) loopback sockets
    starved the signed health probe: the watchdog killed the
    healthy sidecar, respawned into the same flood, and exhausted
    the restart budget into FAILED. Connections past the cap now
    evict the oldest unauthenticated socket instead of destroying
    the newcomer; authenticated in-flight work is never evicted."""
    import socket
    import threading

    proc, token, port = _spawn_raw_sidecar()
    idle = []
    slow = []
    echo_result = []
    try:
        def long_echo():
            echo_result.append(_signed_rpc_resp(
                port, token, "probe.echo",
                {"message": "keep", "delay_ms": 1500}, "echo-keep-1"))

        echo_thread = threading.Thread(target=long_echo)
        echo_thread.start()
        time.sleep(0.4)  # echo authenticated and in flight
        for _ in range(64):
            idle.append(socket.create_connection(
                ("127.0.0.1", port), timeout=5))
        resp = _signed_rpc_resp(port, token, "health", {}, "health-idle")
        assert resp.startswith(b"HTTP/1.1 200"), resp[:200]
        for sock in idle:
            sock.close()
        idle.clear()
        for _ in range(64):
            sock = socket.create_connection(("127.0.0.1", port), timeout=5)
            sock.sendall(
                b"POST /rpc HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                b"Content-Type: application/json\r\n"
                b"Content-Length: 1000\r\n\r\n{")
            slow.append(sock)
        resp = _signed_rpc_resp(port, token, "health", {}, "health-slow")
        assert resp.startswith(b"HTTP/1.1 200"), resp[:200]
        echo_thread.join(timeout=10)
        assert echo_result, "authenticated echo never answered"
        assert echo_result[0].startswith(b"HTTP/1.1 200"), echo_result
        assert b'"keep"' in echo_result[0], echo_result[0][:300]
    finally:
        for sock in idle + slow:
            sock.close()
        proc.stdin.close()
        proc.wait(timeout=10)


def test_oversize_body_gets_honest_413_not_reset():
    """Regression (24B): readBody destroyed the request on
    overflow before the handler could answer, so an oversize
    body got a connection reset / empty response instead of the
    contracted signed 413 REQUEST_TOO_LARGE (declared-length and
    chunked alike)."""
    import json
    import socket

    from src.dual_engine.protocol import MAX_BODY_BYTES

    proc, _token, port = _spawn_raw_sidecar()
    try:
        resp = _raw_rpc(port, b"x" * (MAX_BODY_BYTES + 100),
                        {"Content-Type": "application/json"})
        assert resp.startswith(b"HTTP/1.1 413"), resp[:200]
        payload = json.loads(resp.split(b"\r\n\r\n", 1)[1])
        assert payload["error"]["code"] == "REQUEST_TOO_LARGE", payload

        chunk = b"y" * 65536
        with socket.create_connection(
                ("127.0.0.1", port), timeout=5) as sock:
            sock.sendall(
                b"POST /rpc HTTP/1.1\r\nHost: 127.0.0.1\r\n"
                b"Content-Type: application/json\r\n"
                b"Transfer-Encoding: chunked\r\n"
                b"Connection: close\r\n\r\n")
            try:
                for _ in range(MAX_BODY_BYTES // len(chunk) + 2):
                    sock.sendall(
                        b"%x\r\n" % len(chunk) + chunk + b"\r\n")
            except OSError:
                pass  # server may cut the stream after answering
            chunks = []
            try:
                while True:
                    data = sock.recv(65536)
                    if not data:
                        break
                    chunks.append(data)
            except OSError:
                pass
        resp = b"".join(chunks)
        assert resp.startswith(b"HTTP/1.1 413"), resp[:200]
        payload = json.loads(resp.split(b"\r\n\r\n", 1)[1])
        assert payload["error"]["code"] == "REQUEST_TOO_LARGE", payload
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)


def test_early_error_with_unread_body_still_delivered():
    """Regression (24B): an early contract error (415) thrown
    before the body was read raced the client's still-arriving
    body: the socket reset could swallow the signed error. The
    error is now flushed before the unread-body socket closes."""
    import json

    proc, _token, port = _spawn_raw_sidecar()
    try:
        resp = _raw_rpc(port, b"z" * 500_000,
                        {"Content-Type": "text/plain"})
        assert resp.startswith(b"HTTP/1.1 415"), resp[:200]
        payload = json.loads(resp.split(b"\r\n\r\n", 1)[1])
        assert payload["error"]["code"] == "CONTRACT_INVALID", payload
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)


def test_legitimate_load_cannot_saturate_replay_cache_or_starve_health():
    """Regression (25B): the replay cache capped at 10_000 nonces
    retained for 60s, so legitimate signed load inside the
    supervisor's own 48 call slots (~870 calls/s measured) filled
    it in ~12s; every later call -- health included -- got 503
    AUTH_REPLAY for ~45s until entries expired, and the watchdog
    killed the healthy sidecar into the same load, burning the
    restart budget (the legitimate-load twin of the 24B
    unauthenticated-socket health starvation). The cache is now
    sized past the maximum legitimate rate x retention, entries
    expire exactly when their timestamp leaves the acceptance
    window, and the idempotent control reads (health/handshake)
    are never recorded or saturation-rejected, so the watchdog
    can never be starved by decision traffic. Decision-call
    replay protection is unchanged."""
    import threading

    # Control reads are idempotent: the same signed health
    # request twice is two 200s, never a replay rejection.
    proc, token, port = _spawn_raw_sidecar()
    try:
        for _ in range(2):
            resp = _signed_rpc_resp(
                port, token, "health", {}, "health-replay-exempt")
            assert resp.startswith(b"HTTP/1.1 200"), resp[:200]
        # A decision call replayed verbatim is still refused.
        resp = _signed_rpc_resp(
            port, token, "probe.echo", {"message": "once"},
            "echo-replay-guard")
        assert resp.startswith(b"HTTP/1.1 200"), resp[:200]
        resp = _signed_rpc_resp(
            port, token, "probe.echo", {"message": "once"},
            "echo-replay-guard")
        assert resp.startswith(b"HTTP/1.1 409"), resp[:200]
        assert b"AUTH_REPLAY" in resp, resp[:300]
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)

    sup = SidecarSupervisor(SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=10.0, health_probe_interval_s=30.0))
    sup.start()
    try:
        client = sup._child.client
        target = 10_500  # past the old 10_000 cap
        lock = threading.Lock()
        counts = {"ok": 0, "saturated": 0, "other": []}
        deadline = time.monotonic() + 90.0

        def worker():
            while time.monotonic() < deadline:
                with lock:
                    if counts["ok"] >= target or counts["saturated"]:
                        return
                try:
                    client.call(
                        "probe.echo", {"message": "x"}, timeout_s=10.0)
                    with lock:
                        counts["ok"] += 1
                except SidecarError as exc:
                    with lock:
                        if "replay cache saturated" in exc.message:
                            counts["saturated"] += 1
                        elif len(counts["other"]) < 5:
                            counts["other"].append(
                                f"{exc.code}: {exc.message}")

        threads = [threading.Thread(target=worker) for _ in range(32)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=100)
        assert counts["saturated"] == 0, counts
        assert counts["ok"] >= target, counts
        # The watchdog surface answers immediately after the burst.
        assert sup.health()["status"] == "ok"
        assert sup.status()["state"] == "running"
    finally:
        sup.stop()



@pytest.mark.skipif(os.name != "posix", reason="setsid is POSIX")
def test_startup_self_exit_sweeps_setsid_grandchild(tmp_path):
    """Regression (26B): descendant capture ran only at install,
    on the monitor cadence, and at kill entry. A child that
    spawned a setsid grandchild and then exited on its own
    during startup (before ready, never installed) left the
    grandchild reparented before the spawn-failure kill could
    capture it: the orphan survived the failed start and stop()
    while status reported no orphans. Capture now runs during
    the spawn wait itself."""
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import {spawn} from "node:child_process";\n'
        'import * as fs from "node:fs";\n'
        'const gc = spawn(process.execPath,'
        ' ["-e", "setTimeout(()=>{},60000)"],'
        ' {stdio: "ignore", detached: true});\n'
        'gc.unref();\n'
        'fs.writeFileSync(new URL("./gc.pid", import.meta.url),'
        ' String(gc.pid));\n'
        'setTimeout(() => process.exit(3), 600);\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=8.0,
        shutdown_grace_s=1.0))
    gc_pid = None
    try:
        with pytest.raises(SidecarError):
            sup.start()
        gc_pid = int((entry_dir / "gc.pid").read_text(encoding="utf-8"))
        assert wait_until(lambda: not _pid_alive(gc_pid),
                          timeout_s=5.0), \
            "setsid grandchild orphan survived startup self-exit"
        sup.stop()
        assert not _pid_alive(gc_pid)
    finally:
        sup.stop()
        if gc_pid is not None and _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)


@pytest.mark.skipif(os.name != "posix", reason="setsid is POSIX")
def test_verify_node_sweeps_setsid_grandchild(tmp_path):
    """Regression (26B): _verify_node never captured descendants,
    so a fake/corrupt runtime that spawned a setsid grandchild
    during --version and then exited cleanly with a valid
    version line passed verify and left the grandchild orphaned
    outside supervision. Capture now runs during the verify
    wait and the post-exit sweep reaps it; the version verdict
    itself is unchanged."""
    import shutil as _shutil

    node = _shutil.which("node")
    assert node is not None
    gc_pid_file = tmp_path / "gc.pid"
    fake = tmp_path / "fakenode"
    fake.write_text(
        f"#!{node}\n"
        'const {spawn} = require("node:child_process");\n'
        'const fs = require("node:fs");\n'
        'const gc = spawn(process.execPath,'
        ' ["-e", "setTimeout(()=>{},60000)"],'
        ' {stdio: "ignore", detached: true});\n'
        'gc.unref();\n'
        f'fs.writeFileSync({str(gc_pid_file)!r}, String(gc.pid));\n'
        'console.log("v24.24.0");\n'
        'setTimeout(() => process.exit(0), 600);\n',
        encoding="utf-8")
    fake.chmod(0o755)
    sup = SidecarSupervisor(SidecarConfig(
        node_executable=str(fake), startup_timeout_s=5.0,
        shutdown_grace_s=1.0))
    gc_pid = None
    try:
        sup._verify_node()
        assert sup.node_version == "v24.24.0"
        gc_pid = int(gc_pid_file.read_text(encoding="utf-8"))
        assert wait_until(lambda: not _pid_alive(gc_pid),
                          timeout_s=5.0), \
            "setsid grandchild orphan survived node verify"
    finally:
        if gc_pid is not None and _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)



def test_absurd_finite_bounds_refused_not_overflow_or_watchdog_kill():
    """Regression (27B): 18B refused NaN/inf bounds, but absurd
    finite values (1e308) were still accepted and overflowed
    platform time_t downstream — a huge health-probe timeout
    made every probe raise OverflowError, so the watchdog
    killed the healthy child, respawned into the same config,
    and burned the restart budget; a huge shutdown grace made
    stop() leak a raw OverflowError and stick in STOPPING; a
    huge call timeout leaked OverflowError instead of the
    ValueError every other invalid timeout gets. Bounds now
    refuse past a generous one-hour cap at the same surfaces,
    and compute_backoff no longer overflows on large attempts."""
    from src.dual_engine.supervisor import compute_backoff

    for kwargs in (
        {"startup_timeout_s": 1e308},
        {"shutdown_grace_s": 1e308},
        {"request_timeout_s": 1e308},
        {"restart_window_s": 1e308},
        {"backoff_base_s": 1e308, "backoff_max_s": 1e308},
        {"health_probe_interval_s": 1e308},
        {"health_probe_timeout_s": 1e308},
    ):
        with pytest.raises(ValueError, match="finite positive"):
            SidecarConfig(**kwargs)
    assert compute_backoff(10_000, 0.5, 30.0) == 30.0
    assert compute_backoff(1, 5e-324, 3600.0) == 5e-324
    assert compute_backoff(2000, 5e-324, 3600.0) == 3600.0
    with pytest.raises(ValueError, match="finite positive"):
        compute_backoff(2, 1e308, 1e308)
    sup = SidecarSupervisor(FAST)
    sup.start()
    try:
        with pytest.raises(ValueError, match="timeout_s"):
            sup.call("health", {}, timeout_s=1e308)
        with pytest.raises(ValueError, match="wait_s"):
            sup.ensure_running(allow_start=False, wait_s=1e308)
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()
    assert sup.state is SupervisorState.STOPPED


@pytest.mark.skipif(os.name != "posix", reason="SIGSTOP is POSIX")
def test_emergency_stop_kills_immediately_not_graceful_drain():
    """Regression (27B): emergency_stop documented "kill the
    child" but routed through the graceful shutdown path — an
    in-flight call drained for the server's full 3s force-close
    timer before the stop returned, and a wedged (SIGSTOP)
    child took shutdown-RPC timeout + grace + SIGTERM wait
    (~7s) while the lifecycle lock blocked manual recovery.
    The sidecar is stateless with nothing to flush and the
    in-flight verdict is fenced off anyway, so the emergency
    path now force-kills the process group; the in-flight
    caller still gets the emergency-stop reason, not a bare
    connection-closed error."""
    import threading

    sup = SidecarSupervisor(SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=10.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=30.0))
    sup.start()
    outcome: dict = {}

    def do_call():
        try:
            outcome["value"] = sup.call(
                "probe.echo", {"message": "x", "delay_ms": 8000},
                timeout_s=10.0)
            outcome["result"] = "ok"
        except SidecarError as exc:
            outcome["result"] = exc.message

    thread = threading.Thread(target=do_call)
    thread.start()
    time.sleep(0.5)  # call in flight inside the child
    started = time.monotonic()
    sup.emergency_stop()
    elapsed = time.monotonic() - started
    thread.join(timeout=10)
    try:
        assert elapsed < 2.0, f"emergency stop drained {elapsed:.2f}s"
        assert outcome["result"] != "ok", outcome
        assert "sidecar_emergency_stopped" in outcome["result"], outcome
        assert sup.state is SupervisorState.STOPPED
        assert sup.restart()["status"] == "ok"
        # Wedged child: SIGKILL needs no cooperation from it.
        os.kill(sup.pid, signal.SIGSTOP)
        time.sleep(0.2)
        started = time.monotonic()
        sup.emergency_stop()
        elapsed = time.monotonic() - started
        assert elapsed < 2.0, f"wedged emergency stop took {elapsed:.2f}s"
        assert sup.state is SupervisorState.STOPPED
        assert sup.pid is None
        assert sup.restart()["status"] == "ok"
    finally:
        sup.stop()


def test_authenticated_idle_sockets_cannot_starve_health():
    """Regression (27B): 24B eviction only reaped unauthenticated
    sockets, so 128 authenticated keep-alive sockets that had
    each completed a signed health call and then sat idle filled
    the hard cap and the next signed health probe was
    connection-reset — the watchdog would kill the healthy
    sidecar (the authenticated-idle twin of the 24B flood).
    Past the soft cap the oldest socket with no request in
    flight is now evicted (unauthenticated first); authenticated
    in-flight work is still never evicted."""
    import socket
    import threading

    from src.dual_engine.protocol import build_request

    proc, token, port = _spawn_raw_sidecar()
    idle = []
    echo_result = []
    try:
        def long_echo():
            echo_result.append(_signed_rpc_resp(
                port, token, "probe.echo",
                {"message": "keep", "delay_ms": 2500}, "echo-keep-2"))

        echo_thread = threading.Thread(target=long_echo)
        echo_thread.start()
        time.sleep(0.4)  # echo authenticated and in flight
        for _ in range(130):
            signed = build_request("health", {}, token)
            sock = socket.create_connection(
                ("127.0.0.1", port), timeout=5)
            lines = [b"POST /rpc HTTP/1.1", b"Host: 127.0.0.1",
                     b"Connection: keep-alive"]
            lines += [f"{k}: {v}".encode()
                      for k, v in signed.headers.items()]
            sock.sendall(
                b"\r\n".join(lines) + b"\r\n\r\n" + signed.body)
            data = b""
            while b"\r\n\r\n" not in data:
                chunk = sock.recv(65536)
                assert chunk, "authenticated health socket reset"
                data += chunk
            head, rest = data.split(b"\r\n\r\n", 1)
            assert head.startswith(b"HTTP/1.1 200"), head[:200]
            length = int(next(
                line.split(b":", 1)[1] for line in head.split(b"\r\n")
                if line.lower().startswith(b"content-length")))
            while len(rest) < length:
                rest += sock.recv(65536)
            idle.append(sock)  # completed, now idle keep-alive
        resp = _signed_rpc_resp(port, token, "health", {}, "health-auth")
        assert resp.startswith(b"HTTP/1.1 200"), resp[:200]
        echo_thread.join(timeout=10)
        assert echo_result, "authenticated echo never answered"
        assert echo_result[0].startswith(b"HTTP/1.1 200"), echo_result
        assert b'"keep"' in echo_result[0], echo_result[0][:300]
    finally:
        for sock in idle:
            sock.close()
        proc.stdin.close()
        proc.wait(timeout=10)


def test_shutdown_rpc_refused_on_public_call_surface():
    """Regression (28B): "shutdown" is a lifecycle method, but the
    public supervisor.call surface (and the facade's raw-IPC
    passthrough above it) happily delivered it: each call killed
    the child, the monitor respawned it against the restart
    budget, and a handful of calls exhausted the budget into
    FAILED/manual-restart -- a decision-path caller could pause
    every判定 with no emergency stop involved. Lifecycle belongs
    to stop()/restart()/emergency_stop() only; the supervisor's
    own graceful shutdown uses the client directly, unaffected."""
    sup = SidecarSupervisor(FAST)
    sup.start()
    try:
        pid = sup.pid
        for _ in range(3):
            with pytest.raises(SidecarError) as exc:
                sup.call("shutdown", {})
            assert exc.value.code is ErrorCode.METHOD_UNKNOWN
            assert "shutdown" in exc.value.message
        facade = ComputerSidecarClient(supervisor=sup)
        with pytest.raises(SidecarUnavailable):
            facade.call("shutdown", {})
        # Same child, still serving, no budget burned.
        assert sup.pid == pid
        assert sup.health()["status"] == "ok"
        assert sup.status()["restarts_in_window"] == 0
        assert sup.status()["state"] == "running"
    finally:
        sup.stop()


def test_orphan_survivor_beside_running_auto_reaped():
    """Regression (29B): a kill survivor beside a healthy running
    child stayed orphaned forever until a manual restart killed
    the healthy child too. The monitor (the one recovery
    authority) must retry the survivor's kill on its probe tick
    and clear the orphan without touching the serving child."""
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=2.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=0.2,
        health_probe_timeout_s=0.5, health_probe_max_failures=3)
    sup = SidecarSupervisor(config)
    sup.start()
    sleeper = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    try:
        main_pid = sup.pid
        sup._survivors.append(
            _Child(proc=sleeper, token="x" * 32))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == []
            and sleeper.poll() is not None, timeout_s=10.0), \
            sup.status()
        # The serving child was never restarted to clear the orphan.
        assert sup.pid == main_pid
        assert sup.status()["needs_manual_restart"] is False
        assert sup.health()["status"] == "ok"
    finally:
        if sleeper.poll() is None:
            sleeper.kill()
            sleeper.wait(timeout=5)
        sup.stop()


def test_wedged_survivor_auto_recovers_when_killable():
    """Regression (29B): the watchdog's kill survivor landed FAILED
    and the monitor exited, so even after the survivor became
    killable/died nothing recovered without a manual restart. The
    monitor must keep retrying the kill and, once the survivor is
    gone, resume the same bounded restart-budget recovery."""
    import subprocess
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=0.2,
        request_timeout_s=2.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=0.1,
        health_probe_timeout_s=0.1, health_probe_max_failures=1)
    sup = SidecarSupervisor(config)

    class StubProc:
        pid = 999990
        stdin = None
        returncode = None

        def __init__(self):
            self.alive = True
            self.kill_calls = 0

        def poll(self):
            return None if self.alive else 0

        def wait(self, timeout=None):
            if self.alive:
                raise subprocess.TimeoutExpired("node", timeout)
            return 0

        def terminate(self):
            pass

        def kill(self):
            # Unkillable for the watchdog's first kill and the
            # first reap retry; killable after that (D-state
            # clearing, modelled deterministically).
            self.kill_calls += 1
            if self.kill_calls >= 3:
                self.alive = False

    class WedgedClient:
        def health(self, timeout_s=None):
            raise SidecarError(
                ErrorCode.SIDECAR_UNAVAILABLE, "wedged")

    stub = StubProc()
    child = _Child(proc=stub, token="x" * 32)  # type: ignore[arg-type]
    child.client = WedgedClient()  # type: ignore[assignment]
    sup._child = child
    sup._state = SupervisorState.RUNNING
    sup._ever_started = True
    sup._monitor = threading.Thread(
        target=sup._monitor_loop, args=(sup._generation,),
        daemon=True)
    sup._monitor.start()
    try:
        assert wait_until(
            lambda: sup.state is SupervisorState.RUNNING
            and sup.pid not in (None, stub.pid), timeout_s=20.0), \
            sup.status()
        assert sup.health()["status"] == "ok"
        assert sup.status()["needs_manual_restart"] is False
        assert sup.status()["restarts_in_window"] >= 1
    finally:
        stub.alive = False
        sup.stop()


def test_health_probe_call_hang_watchdog_still_recovers():
    """Regression (29B): the watchdog probe ran on the monitor
    thread itself, so a health call that hung past its own
    timeout (client/socket layer wedged) froze the monitor: no
    failure was ever counted, the wedged child was never killed,
    and status stayed running forever. The probe must be
    hard-bounded off the monitor thread; an overrunning probe
    counts as a failure and the bounded recovery proceeds."""
    import subprocess
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=0.2,
        request_timeout_s=2.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=0.1,
        health_probe_timeout_s=0.2, health_probe_max_failures=2)
    sup = SidecarSupervisor(config)
    release = threading.Event()

    class StubProc:
        pid = 999989
        stdin = None
        returncode = None

        def __init__(self):
            self.alive = True

        def poll(self):
            return None if self.alive else 0

        def wait(self, timeout=None):
            if self.alive:
                raise subprocess.TimeoutExpired("node", timeout)
            return 0

        def terminate(self):
            pass

        def kill(self):
            self.alive = False

    class HungClient:
        def health(self, timeout_s=None):
            release.wait(timeout=30)
            raise SidecarError(
                ErrorCode.SIDECAR_UNAVAILABLE, "hung health")

    stub = StubProc()
    child = _Child(proc=stub, token="x" * 32)  # type: ignore[arg-type]
    child.client = HungClient()  # type: ignore[assignment]
    sup._child = child
    sup._state = SupervisorState.RUNNING
    sup._ever_started = True
    sup._monitor = threading.Thread(
        target=sup._monitor_loop, args=(sup._generation,),
        daemon=True)
    sup._monitor.start()
    try:
        assert wait_until(
            lambda: sup.state is SupervisorState.RUNNING
            and sup.pid not in (None, stub.pid), timeout_s=15.0), \
            sup.status()
        assert sup.health()["status"] == "ok"
    finally:
        release.set()
        stub.alive = False
        sup.stop()


def test_public_health_hang_hard_deadline_circuit_breaker():
    """Regression (29B): supervisor.health() trusted the client
    deadline alone; a health call hung past it blocked the caller
    (restart() holds the lifecycle lock across health(), so even
    emergency-stop cleanup queued behind the hang) and every
    retry spawned another hung call. health() must return a
    timeout at its hard deadline and fail fast while the
    abandoned call is still stuck (one stuck thread, not many)."""
    import threading

    from src.dual_engine.client import SidecarTimeout

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=0.3, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=60.0,
        health_probe_timeout_s=0.5, health_probe_max_failures=3)
    sup = SidecarSupervisor(config)
    sup.start()
    release = threading.Event()
    calls = []

    class HungClient:
        def call(self, method, params=None, timeout_s=None,
                 cancel_event=None, space_id=None):
            calls.append(method)
            release.wait(timeout=30)
            return {"status": "ok"}

        def health(self, timeout_s=None):
            return self.call("health", {}, timeout_s=timeout_s)

    real_client = sup._child.client
    sup._child.client = HungClient()  # type: ignore[assignment]
    outcome = {}

    def call_health():
        try:
            outcome["result"] = sup.health()
        except BaseException as exc:  # noqa: BLE001 - asserted below
            outcome["error"] = exc

    thread = threading.Thread(target=call_health, daemon=True)
    try:
        started = time.monotonic()
        thread.start()
        thread.join(timeout=3.0)
        assert not thread.is_alive(), "health() hung past its deadline"
        assert time.monotonic() - started < 3.0
        assert isinstance(outcome.get("error"), SidecarTimeout), outcome
        # Circuit breaker: a second health() fails fast instead of
        # piling up another hung call behind the stuck one.
        started = time.monotonic()
        with pytest.raises(SidecarTimeout):
            sup.health()
        assert time.monotonic() - started < 1.0
        assert calls == ["health"]
    finally:
        release.set()
        thread.join(timeout=5)
        sup._child.client = real_client
        sup.stop()


def test_stop_survivor_auto_cleanup_when_killable():
    """Regression (29B): a stop/emergency kill survivor landed
    FAILED with no thread left to retry: the process could die
    minutes later and status still reported FAILED + live pid
    until a manual restart. Cleanup must continue automatically
    (without respawning: stop intent stands) until the survivor
    is actually gone, then report honest STOPPED."""
    import subprocess

    from src.dual_engine.supervisor import _Child

    sup = SidecarSupervisor(SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=0.01,
        request_timeout_s=2.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=0.1,
        health_probe_timeout_s=0.1, health_probe_max_failures=1))

    class StubProc:
        pid = 999988
        stdin = None
        returncode = None

        def __init__(self):
            self.alive = True
            self.kill_calls = 0

        def poll(self):
            return None if self.alive else 0

        def wait(self, timeout=None):
            if self.alive:
                raise subprocess.TimeoutExpired("node", timeout)
            return 0

        def terminate(self):
            pass

        def kill(self):
            self.kill_calls += 1
            if self.kill_calls >= 3:
                self.alive = False

    stub = StubProc()
    sup._child = _Child(proc=stub, token="x" * 32)  # type: ignore[arg-type]
    sup._state = SupervisorState.RUNNING
    sup._ever_started = True
    try:
        sup.stop()
        assert sup.state is SupervisorState.FAILED, sup.status()
        assert wait_until(
            lambda: sup.state is SupervisorState.STOPPED
            and sup.pid is None and sup.is_fully_stopped(),
            timeout_s=15.0), sup.status()
        # Stop intent stands: no silent respawn after cleanup.
        assert sup.status()["state"] == "stopped"
    finally:
        stub.alive = False
        sup.stop()


def test_emergency_survivor_auto_cleanup_latch_stands():
    """Regression (29B): cleanup reaping must continue under the
    emergency latch (killing the survivor is the stop's intent)
    and land STOPPED+latched once it dies — never respawn, and
    manual restart remains the only recovery."""
    import subprocess

    from src.dual_engine.supervisor import _Child

    sup = SidecarSupervisor(SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=0.01,
        request_timeout_s=2.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=0.1,
        health_probe_timeout_s=0.1, health_probe_max_failures=1))

    class StubProc:
        pid = 999987
        stdin = None
        returncode = None

        def __init__(self):
            self.alive = True
            self.kill_calls = 0

        def poll(self):
            return None if self.alive else 0

        def wait(self, timeout=None):
            if self.alive:
                raise subprocess.TimeoutExpired("node", timeout)
            return 0

        def terminate(self):
            pass

        def kill(self):
            self.kill_calls += 1
            if self.kill_calls >= 3:
                self.alive = False

    stub = StubProc()
    sup._child = _Child(proc=stub, token="x" * 32)  # type: ignore[arg-type]
    sup._state = SupervisorState.RUNNING
    sup._ever_started = True
    try:
        sup.emergency_stop()
        assert sup.emergency_stopped is True
        assert wait_until(
            lambda: sup.state is SupervisorState.STOPPED
            and sup.pid is None and sup.is_fully_stopped(),
            timeout_s=15.0), sup.status()
        status = sup.status()
        assert status["emergency_stopped"] is True
        assert status["needs_manual_restart"] is True
        with pytest.raises(SidecarError):
            sup.ensure_running(allow_start=True)
    finally:
        stub.alive = False
        sup.stop()


def test_public_handshake_hang_hard_deadline_circuit_breaker():
    """Regression (thirtieth B): handshake() was the health()
    twin left unbounded at method level (29B bounded health
    only); a wedged handshake hung its caller indefinitely and
    retries piled up hung calls. It must time out at its hard
    deadline and fail fast while the abandoned call is stuck."""
    import threading

    from src.dual_engine.client import SidecarTimeout

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=0.3, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=60.0,
        health_probe_timeout_s=0.5, health_probe_max_failures=3)
    sup = SidecarSupervisor(config)
    sup.start()
    release = threading.Event()
    calls = []

    class HungClient:
        def call(self, method, params=None, timeout_s=None,
                 cancel_event=None, space_id=None):
            calls.append(method)
            release.wait(timeout=30)
            return {"status": "ok"}

    real_client = sup._child.client
    sup._child.client = HungClient()  # type: ignore[assignment]
    outcome = {}

    def call_handshake():
        try:
            outcome["result"] = sup.handshake()
        except BaseException as exc:  # noqa: BLE001 - asserted below
            outcome["error"] = exc

    thread = threading.Thread(target=call_handshake, daemon=True)
    try:
        started = time.monotonic()
        thread.start()
        thread.join(timeout=3.0)
        assert not thread.is_alive(), "handshake() hung past deadline"
        assert time.monotonic() - started < 3.0
        assert isinstance(outcome.get("error"), SidecarTimeout), outcome
        started = time.monotonic()
        with pytest.raises(SidecarTimeout):
            sup.handshake()
        assert time.monotonic() - started < 1.0
        assert calls == ["handshake"]
    finally:
        release.set()
        thread.join(timeout=5)
        sup._child.client = real_client
        sup.stop()


def test_public_call_hang_hard_deadline_releases_slot():
    """Regression (31B): health()/handshake() abandon a wedged
    client call at a hard deadline (29B/30B), but the decision
    surface trusted the client deadline alone: a client hung
    past it blocked its caller forever and held its call slot,
    so 48 such hangs wedged every judgement behind the queue.
    call() must abandon at timeout + grace with SidecarTimeout,
    release the slot, and leave the sidecar usable."""
    import threading

    from src.dual_engine.client import SidecarTimeout

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=0.3, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=60.0,
        health_probe_timeout_s=0.5, health_probe_max_failures=3)
    sup = SidecarSupervisor(config)
    sup.start()
    release = threading.Event()
    real_client = sup._child.client

    class HungClient:
        def call(self, method, params=None, timeout_s=None,
                 cancel_event=None, space_id=None):
            release.wait(timeout=30)
            return {"status": "ok"}

    sup._child.client = HungClient()  # type: ignore[assignment]
    try:
        started = time.monotonic()
        with pytest.raises(SidecarTimeout):
            sup.call("probe.echo", {}, timeout_s=0.3)
        assert time.monotonic() - started < 3.0
    finally:
        release.set()
        sup._child.client = real_client
    try:
        # Slot released and sidecar still serving after abandon.
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_public_call_cancel_event_abandons_promptly():
    """Regression (32B): call() queueing honoured cancel_event, but
    the hard-deadline wait in _call_client_bounded joined for the
    full timeout + grace ignoring it -- a cancelled judgement
    still blocked its caller (and held its call slot) until the
    deadline, so cancellation could not free a wedged slot."""
    import threading

    from src.dual_engine.client import SidecarCancelled

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=30.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=60.0,
        health_probe_timeout_s=0.5, health_probe_max_failures=3)
    sup = SidecarSupervisor(config)
    sup.start()
    release = threading.Event()
    real_client = sup._child.client

    class HungClient:
        def call(self, method, params=None, timeout_s=None,
                 cancel_event=None, space_id=None):
            release.wait(timeout=30)
            return {"status": "ok"}

    sup._child.client = HungClient()  # type: ignore[assignment]
    cancel = threading.Event()
    threading.Timer(0.3, cancel.set).start()
    try:
        started = time.monotonic()
        with pytest.raises(SidecarCancelled):
            sup.call("probe.echo", {}, timeout_s=30.0,
                     cancel_event=cancel)
        assert time.monotonic() - started < 3.0
    finally:
        release.set()
        sup._child.client = real_client
    try:
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_facade_call_cancel_event_threaded_and_not_mapped():
    """Regression (33B): supervisor call() honours cancel_event
    (32B), but the computer facade -- the surface every judgement
    core actually calls through -- neither accepted nor forwarded
    it, and its error mapping would have dressed a cancellation
    up as retryable SidecarUnavailable. A cancelled facade call
    must abandon promptly as SidecarCancelled, and a caller
    cancelled while ensure_running waits out recovery (or before
    lazy first start) must not start/wait for the sidecar."""
    import threading

    from src.dual_engine.client import SidecarCancelled

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=30.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=60.0,
        health_probe_timeout_s=0.5, health_probe_max_failures=3)
    sup = SidecarSupervisor(config)
    facade = ComputerSidecarClient(supervisor=sup)
    # Cancelled before lazy first start: no spawn, prompt cancel.
    pre = threading.Event()
    pre.set()
    with pytest.raises(SidecarCancelled):
        facade.call("probe.echo", {}, cancel_event=pre)
    assert not sup.ever_started

    sup.start()
    release = threading.Event()
    real_client = sup._child.client

    class HungClient:
        def call(self, method, params=None, timeout_s=None,
                 cancel_event=None, space_id=None):
            release.wait(timeout=30)
            return {"status": "ok"}

    sup._child.client = HungClient()  # type: ignore[assignment]
    cancel = threading.Event()
    threading.Timer(0.3, cancel.set).start()
    try:
        started = time.monotonic()
        with pytest.raises(SidecarCancelled):
            facade.call("probe.echo", {}, timeout_s=30.0,
                        cancel_event=cancel)
        assert time.monotonic() - started < 3.0
    finally:
        release.set()
        sup._child.client = real_client
    try:
        assert sup.health()["status"] == "ok"
        # ensure_running wait itself honours cancellation.
        with sup._lock:
            sup._state = SupervisorState.RESTARTING
        cancel2 = threading.Event()
        threading.Timer(0.3, cancel2.set).start()
        started = time.monotonic()
        with pytest.raises(SidecarCancelled):
            sup.ensure_running(wait_s=30.0, cancel_event=cancel2)
        assert time.monotonic() - started < 3.0
        with sup._lock:
            sup._state = SupervisorState.RUNNING
    finally:
        sup.stop()


def test_facade_health_and_restart_cancel_event():
    """Regression (34B): facade call() honours cancel_event (33B),
    but health()/restart() -- and call("sidecar.health") routing
    into health() -- neither accepted nor forwarded it, so a
    cancelled health/restart caller still spawned/waited and a
    restart queued on the lifecycle lock respawned after its
    caller had already cancelled."""
    import threading

    from src.dual_engine.client import SidecarCancelled

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=30.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=60.0,
        health_probe_timeout_s=0.5, health_probe_max_failures=3)
    sup = SidecarSupervisor(config)
    facade = ComputerSidecarClient(supervisor=sup)
    pre = threading.Event()
    pre.set()
    with pytest.raises(SidecarCancelled):
        facade.health(cancel_event=pre)
    assert not sup.ever_started
    with pytest.raises(SidecarCancelled):
        facade.call("sidecar.health", {}, cancel_event=pre)
    assert not sup.ever_started
    with pytest.raises(SidecarCancelled):
        facade.restart(cancel_event=pre)
    assert not sup.ever_started

    sup.start()
    try:
        child = sup._child
        # Restart queued behind the lifecycle lock: cancelling
        # while queued must abandon promptly and never respawn.
        cancel = threading.Event()
        outcome = {}

        def queued_restart():
            try:
                sup.restart(cancel_event=cancel)
                outcome["result"] = "restarted"
            except SidecarCancelled:
                outcome["result"] = "cancelled"
            except Exception as exc:  # noqa: BLE001
                outcome["result"] = f"error:{exc}"

        with sup._lifecycle_lock:
            worker = threading.Thread(target=queued_restart)
            worker.start()
            threading.Timer(0.3, cancel.set).start()
            worker.join(timeout=5)
            assert not worker.is_alive(), "queued restart ignored cancel"
        assert outcome["result"] == "cancelled"
        assert sup._child is child
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()



def test_ensure_default_supervisor_cancel_event(monkeypatch):
    """Regression (35B): supervisor.ensure_running honours
    cancel_event (33B) and restart_default_sidecar forwards it
    (34B), but ensure_default_supervisor -- the lazy-first-start
    surface every judgement core transport goes through -- neither
    accepted nor forwarded it, and would have mapped a
    SidecarCancelled into SidecarUnavailableError. A caller that
    already cancelled must abandon promptly, never spawn, and
    cancellation stays a cancellation."""
    import threading

    import src.dual_engine.computer as computer_mod
    from src.dual_engine.client import SidecarCancelled

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=30.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=60.0,
        health_probe_timeout_s=0.5, health_probe_max_failures=3)
    sup = SidecarSupervisor(config)
    monkeypatch.setattr(computer_mod, "_default_supervisor", sup)
    pre = threading.Event()
    pre.set()
    with pytest.raises(SidecarCancelled):
        ensure_default_supervisor(cancel_event=pre)
    assert not sup.ever_started


def test_supervisor_health_handshake_cancel_event():
    """Regression (36B): facade health forwards cancel_event
    (34B), but its handshake segment called supervisor.handshake()
    which neither accepted nor forwarded it, and supervisor.health()
    likewise -- a cancelled control-plane caller waited out the
    full request_timeout + grace hard deadline behind a wedged
    client. Cancel must abandon promptly as SidecarCancelled,
    pre-cancelled must not call at all, and the circuit breaker
    must not be tripped by a cancellation."""
    import threading

    from src.dual_engine.client import SidecarCancelled

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=30.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=60.0,
        health_probe_timeout_s=0.5, health_probe_max_failures=3)
    sup = SidecarSupervisor(config)
    sup.start()
    release = threading.Event()
    real_client = sup._child.client

    class HungClient:
        def call(self, method, params=None, timeout_s=None,
                 cancel_event=None, space_id=None):
            release.wait(timeout=30)
            return {"status": "ok"}

    try:
        pre = threading.Event()
        pre.set()
        with pytest.raises(SidecarCancelled):
            sup.health(cancel_event=pre)
        with pytest.raises(SidecarCancelled):
            sup.handshake(cancel_event=pre)
        sup._child.client = HungClient()  # type: ignore[assignment]
        for surface in (sup.health, sup.handshake):
            cancel = threading.Event()
            threading.Timer(0.3, cancel.set).start()
            started = time.monotonic()
            with pytest.raises(SidecarCancelled):
                surface(cancel_event=cancel)
            assert time.monotonic() - started < 3.0
    finally:
        release.set()
        sup._child.client = real_client
    try:
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_supervisor_restart_health_segment_cancel_event():
    """Regression (37B): restart() accepted cancel_event (34B) and
    honoured it while queued, but its post-respawn health segment
    called self.health() without forwarding it (36B threaded
    health itself) -- a caller cancelled during respawn still
    waited out the health hard deadline and could be reported a
    successful restart. Cancel must reach the health segment and
    surface as SidecarCancelled, never as restart ok."""
    import threading

    from src.dual_engine.client import SidecarCancelled

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=30.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=60.0,
        health_probe_timeout_s=0.5, health_probe_max_failures=3)
    sup = SidecarSupervisor(config)
    sup.start()
    cancel = threading.Event()
    real_start = sup._start_locked

    def start_then_cancel():
        real_start()
        cancel.set()

    sup._start_locked = start_then_cancel  # type: ignore[method-assign]
    try:
        with pytest.raises(SidecarCancelled):
            sup.restart(cancel_event=cancel)
    finally:
        sup._start_locked = real_start  # type: ignore[method-assign]
        sup.stop()


def test_supervisor_restart_delivery_cancel_event():
    """Regression (38B): 37B threaded cancel into restart()'s
    health segment, but a cancel landing AFTER health returned
    and before restart delivered its result was never re-checked
    -- the cancelled caller was still reported a successful
    restart. The delivery fence must raise SidecarCancelled
    (the respawned child itself stays up; only the caller's
    result is abandoned)."""
    import threading

    from src.dual_engine.client import SidecarCancelled

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=30.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=60.0,
        health_probe_timeout_s=0.5, health_probe_max_failures=3)
    sup = SidecarSupervisor(config)
    sup.start()
    cancel = threading.Event()
    real_health = sup.health

    def health_then_cancel(*, cancel_event=None):
        result = real_health(cancel_event=cancel_event)
        cancel.set()
        return result

    sup.health = health_then_cancel  # type: ignore[method-assign]
    try:
        with pytest.raises(SidecarCancelled):
            sup.restart(cancel_event=cancel)
        # Child stays legitimately running; only delivery abandoned.
        assert sup.state.value == "running"
    finally:
        sup.health = real_health  # type: ignore[method-assign]
        sup.stop()


def test_facade_restart_delivery_cancel_event(monkeypatch):
    """Regression (40B): supervisor.restart fences cancel before
    its own delivery (38B), but the facade above it
    (restart_default_sidecar) then runs estop/reset/clean checks
    with no cancel re-check -- a cancel landing in that segment
    was still reported a successful restart. The facade delivery
    fence must raise SidecarCancelled (estop post-check first)."""
    import threading

    import src.dual_engine.computer as computer
    from src.dual_engine.client import SidecarCancelled

    cancel = threading.Event()

    class _FakeSupervisor:
        ever_started = True

        def restart(self, *, cancel_event=None):
            return {"state": "running"}

        def stop(self):
            return None

        def is_fully_stopped(self):
            return True

        def status(self):
            cancel.set()  # cancel lands during the clean check
            return {"state": "running", "pid": 123,
                    "emergency_stopped": False, "orphaned_pids": [],
                    "health_probe_failures": 0}

    fake = _FakeSupervisor()
    monkeypatch.setattr(computer, "_default_supervisor", fake)
    monkeypatch.setattr(computer, "default_supervisor", lambda: fake)
    monkeypatch.setattr(computer, "_global_estop_active", lambda: False)
    with pytest.raises(SidecarCancelled):
        restart_default_sidecar(cancel_event=cancel)


def test_facade_ensure_delivery_cancel_event(monkeypatch):
    """Regression (40B): ensure_default_supervisor checks cancel
    before its final reset check, so a cancel landing during
    that check was still delivered a running supervisor. A final
    delivery fence after the reset check must raise
    SidecarCancelled."""
    import threading

    import src.dual_engine.computer as computer
    from src.dual_engine.client import SidecarCancelled

    cancel = threading.Event()

    class _FakeSupervisor:
        ever_started = True

        def ensure_running(self, *, allow_start, cancel_event=None):
            return None

        def stop(self):
            return None

        def is_fully_stopped(self):
            return True

    fake = _FakeSupervisor()
    peeks = {"n": 0}

    def peek():
        peeks["n"] += 1
        if peeks["n"] >= 2:
            cancel.set()  # cancel lands during the final reset check
        return fake

    monkeypatch.setattr(computer, "_default_supervisor", fake)
    monkeypatch.setattr(computer, "default_supervisor", lambda: fake)
    monkeypatch.setattr(computer, "peek_default_supervisor", peek)
    monkeypatch.setattr(computer, "_global_estop_active", lambda: False)
    with pytest.raises(SidecarCancelled):
        ensure_default_supervisor(cancel_event=cancel)


def test_facade_health_delivery_cancel_event(monkeypatch):
    """Regression (41B): facade health() fences cancel after the
    handshake (34B), but a cancel landing during the policy call
    / clean check segment was never re-checked before delivery
    -- the cancelled caller was still reported ok:true. The
    delivery fence must raise SidecarCancelled."""
    import threading

    import src.dual_engine.computer as computer
    from src.dual_engine.client import SidecarCancelled

    cancel = threading.Event()

    class _FakeSupervisor:
        def handshake(self, *, cancel_event=None):
            return {"node_version": "24.24.0"}

        def status(self):
            cancel.set()  # cancel lands during the clean check
            return {"state": "running", "pid": 123,
                    "emergency_stopped": False, "orphaned_pids": [],
                    "health_probe_failures": 0}

    client = computer.ComputerSidecarClient(_FakeSupervisor())
    monkeypatch.setattr(client, "_ensure_started",
                        lambda *, cancel_event=None: None)
    outcomes = {
        "approval.face": {"outcome": {"safetyFloorOn": True}},
        "computer.lifecycle": {"outcome": {"executionLeaseMs": 1000}},
    }
    monkeypatch.setattr(
        client, "call",
        lambda method, params, *, cancel_event=None: outcomes[method])
    with pytest.raises(SidecarCancelled):
        client.health(cancel_event=cancel)


def test_facade_client_restart_delivery_cancel_event(monkeypatch):
    """Regression (41B): facade restart() returns health()'s
    result directly, so a cancel landing after health returned
    and before restart delivered was still reported a
    successful restart to a direct client caller (40B fenced
    only restart_default_sidecar above it). The delivery fence
    must raise SidecarCancelled."""
    import threading

    import src.dual_engine.computer as computer
    from src.dual_engine.client import SidecarCancelled

    cancel = threading.Event()

    class _FakeSupervisor:
        def restart(self, *, cancel_event=None):
            return {"state": "running"}

        def status(self):
            return {"state": "running", "pid": 123,
                    "emergency_stopped": False, "orphaned_pids": [],
                    "health_probe_failures": 0}

    client = computer.ComputerSidecarClient(_FakeSupervisor())

    def health_then_cancel(*, cancel_event=None):
        cancel.set()  # cancel lands as health returns
        return {"ok": True}

    monkeypatch.setattr(client, "health", health_then_cancel)
    with pytest.raises(SidecarCancelled):
        client.restart(cancel_event=cancel)


def test_supervisor_call_delivery_cancel_event(monkeypatch):
    """Regression (42B): supervisor.call() fences estop/superseded
    after the client returns, but a cancel landing during that
    superseded check segment was never re-checked before delivery
    -- the cancelled caller was still handed the verdict. The
    delivery fence (estop/superseded first) must raise
    SidecarCancelled."""
    import threading

    from src.dual_engine.client import SidecarCancelled
    from src.dual_engine.supervisor import _Child

    cancel = threading.Event()
    sup = SidecarSupervisor(SidecarConfig(request_timeout_s=2.0))

    class StubProc:
        pid = 999998

        def poll(self):
            return None

    class FakeClient:
        def call(self, method, params, *, timeout_s=None,
                 cancel_event=None, space_id=None):
            return {"outcome": {"ok": True}}

    child = _Child(proc=StubProc(), token="t")  # type: ignore[arg-type]
    child.client = FakeClient()  # type: ignore[assignment]
    sup._child = child
    sup._state = SupervisorState.RUNNING
    monkeypatch.setattr(sup, "_global_estop_active", lambda: False)

    def superseded_then_cancel(_child):
        cancel.set()  # cancel lands during the superseded check

    monkeypatch.setattr(
        sup, "_raise_if_call_superseded", superseded_then_cancel)
    with pytest.raises(SidecarCancelled):
        sup.call("budget.policy", {}, cancel_event=cancel)


def test_facade_call_delivery_cancel_event(monkeypatch):
    """Regression (42B): facade client.call() returns the
    supervisor verdict (raw or lifecycle outcome) directly, so a
    cancel landing after the supervisor returned and before the
    facade delivered was still reported as a successful decision
    to a direct client caller. The delivery fence must raise
    SidecarCancelled on both legs."""
    import threading

    import src.dual_engine.computer as computer
    from src.dual_engine.client import SidecarCancelled

    cancel = threading.Event()

    class _FakeSupervisor:
        def call(self, method, params, *, space_id=None,
                 timeout_s=None, cancel_event=None):
            cancel.set()  # cancel lands as the supervisor returns
            return {"outcome": {"ok": True}}

    client = computer.ComputerSidecarClient(_FakeSupervisor())
    monkeypatch.setattr(client, "_ensure_started",
                        lambda *, cancel_event=None: None)
    with pytest.raises(SidecarCancelled):
        client.call("budget.policy", {}, cancel_event=cancel)
    cancel.clear()
    lifecycle = next(iter(computer._LIFECYCLE_METHODS))
    with pytest.raises(SidecarCancelled):
        client.call(lifecycle, {}, cancel_event=cancel)


def test_supervisor_health_handshake_delivery_cancel_event(monkeypatch):
    """Regression (43B): health()/handshake() thread cancel into
    the bounded call (36B), but a cancel landing during the
    _run_bounded return segment was never re-checked before
    delivery -- the cancelled caller was still handed a healthy
    verdict. The delivery fence must raise SidecarCancelled on
    both control-plane surfaces."""
    import threading

    from src.dual_engine.client import SidecarCancelled
    from src.dual_engine.supervisor import _Child

    cancel = threading.Event()
    sup = SidecarSupervisor(SidecarConfig(request_timeout_s=2.0))

    class StubProc:
        pid = 999997

        def poll(self):
            return None

    child = _Child(proc=StubProc(), token="<redacted>")  # type: ignore[arg-type]
    sup._child = child

    def bounded_then_cancel(*args, **kwargs):
        cancel.set()  # cancel lands as the bounded call returns
        return {"ok": True}

    monkeypatch.setattr(sup, "_run_bounded", bounded_then_cancel)
    with pytest.raises(SidecarCancelled):
        sup.health(cancel_event=cancel)
    cancel.clear()
    with pytest.raises(SidecarCancelled):
        sup.handshake(cancel_event=cancel)


def test_supervisor_restart_final_delivery_fences(monkeypatch):
    """Regression (43B): restart() fences estop then cancel after
    health (38B), but the superseded check segment after those
    fences was never re-fenced -- a cancel (or an emergency-stop
    latch, whose stop queues behind the lifecycle lock) landing
    during that segment was still reported a successful restart.
    A final fence after the superseded check must abandon as
    cancelled / latch-stop and fail closed."""
    import threading

    from src.dual_engine.client import SidecarCancelled, SidecarError
    from src.dual_engine.supervisor import _Child

    cancel = threading.Event()
    sup = SidecarSupervisor(SidecarConfig(request_timeout_s=2.0))
    monkeypatch.setattr(sup, "_global_estop_active", lambda: False)
    monkeypatch.setattr(sup, "_stop_locked", lambda **kw: None)
    monkeypatch.setattr(
        sup, "health", lambda *, cancel_event=None: {"ok": True})

    class CancelProc:
        pid = 999996

        def poll(self):
            cancel.set()  # cancel lands in the superseded segment
            return None

    def start_cancel_child():
        sup._child = _Child(proc=CancelProc(), token="<redacted>")  # type: ignore[arg-type]
        sup._state = SupervisorState.RUNNING

    monkeypatch.setattr(sup, "_start_locked", start_cancel_child)
    with pytest.raises(SidecarCancelled):
        sup.restart(cancel_event=cancel)

    cancel.clear()
    stops = []
    monkeypatch.setattr(
        sup, "emergency_stop", lambda: stops.append(True))

    class EstopProc:
        pid = 999995

        def poll(self):
            # Estop latch lands in the superseded segment; the
            # stop itself queues behind the lifecycle lock.
            sup._emergency_stopped = True
            return None

    def start_estop_child():
        sup._child = _Child(proc=EstopProc(), token="<redacted>")  # type: ignore[arg-type]
        sup._state = SupervisorState.RUNNING

    monkeypatch.setattr(sup, "_start_locked", start_estop_child)
    with pytest.raises(SidecarError):
        sup.restart(cancel_event=cancel)
    assert stops == [True]


def test_supervisor_ensure_running_delivery_cancel_event(monkeypatch):
    """Regression (44B): ensure_running() checks cancel at the loop
    top (33B) and fences estop/latch/child at RUNNING delivery, but
    a cancel landing during that delivery segment (after the
    loop-top check) was never re-checked -- the cancelled caller
    was still handed a running supervisor. The delivery fence must
    raise SidecarCancelled (estop first, so a stop in the same
    window still reports its true reason)."""
    import threading

    from src.dual_engine.client import SidecarCancelled
    from src.dual_engine.supervisor import _Child

    cancel = threading.Event()
    sup = SidecarSupervisor(SidecarConfig(request_timeout_s=2.0))

    class StubProc:
        pid = 999994

        def poll(self):
            return None

    sup._child = _Child(proc=StubProc(), token="x")  # type: ignore[arg-type]
    sup._state = SupervisorState.RUNNING

    def estop_check_then_cancel():
        cancel.set()  # cancel lands in the delivery segment
        return False

    monkeypatch.setattr(
        sup, "_global_estop_active", estop_check_then_cancel)
    with pytest.raises(SidecarCancelled):
        sup.ensure_running(allow_start=False, cancel_event=cancel)


def test_client_ensure_started_delivery_cancel_event(monkeypatch):
    """Regression (45B): ComputerSidecarClient._ensure_started
    threads cancel into supervisor.ensure_running (which fences
    its own delivery, 44B), but a cancel landing during the
    post-start estop/reset segment was never re-checked -- the
    cancelled caller was handed a started client (the
    ensure_default_supervisor twin fences this segment since
    38B/40B). The delivery fence must raise SidecarCancelled,
    estop first so a stop in the same window still latch-stops
    and reports its true reason."""
    import threading

    import src.dual_engine.computer as computer
    from src.dual_engine.client import SidecarCancelled

    cancel = threading.Event()

    class StubSupervisor:
        ever_started = True

        def ensure_running(self, *, allow_start, cancel_event=None):
            return None

    stub = StubSupervisor()
    client = computer.ComputerSidecarClient(
        supervisor=stub, obey_global_estop=True)
    monkeypatch.setattr(computer, "_global_estop_active", lambda: False)
    monkeypatch.setattr(
        computer, "peek_default_supervisor", lambda: stub)

    def estop_fence_then_cancel(supervisor):
        cancel.set()  # cancel lands in the delivery segment

    monkeypatch.setattr(
        computer, "_raise_if_global_estop_after_start",
        estop_fence_then_cancel)
    monkeypatch.setattr(
        computer, "_raise_if_supervisor_reset", lambda supervisor: None)
    with pytest.raises(SidecarCancelled):
        client._ensure_started(cancel_event=cancel)


def test_raw_client_call_delivery_cancel_fence(monkeypatch):
    """Regression (46B): the raw SidecarClient.call honours cancel
    while connecting/sending/reading (remaining()), but a cancel
    landing during the final parse_response segment was never
    re-checked -- the cancelled caller was still delivered the
    verdict (supervisor/facade surfaces fence their delivery
    since 42B-45B; the raw client surface was the漏段). The
    delivery fence must raise SidecarCancelled. handshake/health
    likewise took no cancel_event at all."""
    import threading

    import src.dual_engine.client as client_mod
    from src.dual_engine.client import SidecarCancelled, SidecarClient

    cancel = threading.Event()
    raw = SidecarClient("127.0.0.1", 9, "x" * 32)

    class FakeSock:
        def settimeout(self, value):
            pass

        def connect(self, addr):
            pass

        def sendall(self, payload):
            pass

        def close(self):
            pass

    monkeypatch.setattr(
        client_mod.socket, "socket", lambda *a, **k: FakeSock())
    monkeypatch.setattr(
        SidecarClient, "_read_response",
        lambda self, sock, remaining, exchange: (200, {}, b"{}"))

    def parse_then_cancel(*args, **kwargs):
        cancel.set()  # cancel lands in the delivery segment
        return {"ok": True}

    monkeypatch.setattr(client_mod, "parse_response", parse_then_cancel)
    with pytest.raises(SidecarCancelled):
        raw.call("health", {}, cancel_event=cancel)

    # handshake/health thread cancel like call: a pre-set cancel
    # raises before any socket work.
    preset = threading.Event()
    preset.set()
    with pytest.raises(SidecarCancelled):
        raw.handshake(cancel_event=preset)
    with pytest.raises(SidecarCancelled):
        raw.health(cancel_event=preset)


def test_facade_call_health_leg_delivery_cancel_fence(monkeypatch):
    """Regression (47B): facade client.call() fences delivery on
    the lifecycle and raw legs (42B), but the sidecar.health leg
    returned self.health() directly -- a cancel landing after
    health's own delivery fence (41B) returned, in the call()
    return segment, was still delivered ok:true to a caller that
    already cancelled. The health leg must fence delivery too."""
    import threading

    import src.dual_engine.computer as computer
    from src.dual_engine.client import SidecarCancelled

    cancel = threading.Event()

    class _FakeSupervisor:
        pass

    client = computer.ComputerSidecarClient(_FakeSupervisor())
    monkeypatch.setattr(client, "_ensure_started",
                        lambda *, cancel_event=None: None)

    def health_then_cancel(*, cancel_event=None):
        cancel.set()  # cancel lands after health delivered
        return {"ok": True}

    monkeypatch.setattr(client, "health", health_then_cancel)
    with pytest.raises(SidecarCancelled):
        client.call("sidecar.health", {}, cancel_event=cancel)



def test_stop_and_emergency_stop_clear_stale_child_metrics():
    """Regression (48B): stop/emergency_stop cleared the child
    but kept cold_start_ms/node_version describing it, so a
    stopped status still reported the dead child's metrics as
    current (20B recovery-clear twin, stop face)."""
    for stop in ("stop", "emergency_stop"):
        sup = SidecarSupervisor(FAST)
        sup.start()
        try:
            assert sup.cold_start_ms is not None
            assert sup.node_version is not None
            getattr(sup, stop)()
            status = sup.status()
            assert status["pid"] is None, status
            assert status["cold_start_ms"] is None, status
            assert status["node_version"] is None, status
            assert sup.cold_start_ms is None
            assert sup.node_version is None
        finally:
            sup.stop()


def test_status_crash_window_clears_stale_child_metrics(monkeypatch):
    """Regression (49B): between the child dying and the monitor
    entering _restart (which clears the dead child's metrics),
    status() derived RESTARTING with pid None yet still reported
    the corpse's cold_start_ms/node_version as current (48B
    stop-clear twin, crash-window face)."""
    import threading

    sup = SidecarSupervisor(FAST)
    sup.start()
    release = threading.Event()
    entered = threading.Event()
    try:
        assert sup.cold_start_ms is not None
        assert sup.node_version is not None

        def blocked_restart(dead, generation):
            entered.set()
            release.wait(timeout=10)
            return False

        monkeypatch.setattr(sup, "_restart", blocked_restart)
        sup.kill_child_for_test()
        assert wait_until(lambda: sup.status()["pid"] is None)
        status = sup.status()
        assert status["state"] == "restarting", status
        assert status["cold_start_ms"] is None, status
        assert status["node_version"] is None, status
    finally:
        release.set()
        sup.stop()



def test_public_properties_match_status_in_crash_window(monkeypatch):
    """Regression (50B): 49B fixed status() in the crash window,
    but the public property face still dressed the corpse up --
    state reported RUNNING, node_version/cold_start_ms reported
    the dead child's values (facade cold_start_ms reads the
    property directly), contradicting status() restarting/pid
    None. Properties and status share one truth; a STOPPED
    supervisor likewise reports no stale node_version (cleanup-
    monitor stop path never passes _stop_locked's clear)."""
    import threading

    sup = SidecarSupervisor(FAST)
    sup.start()
    release = threading.Event()
    entered = threading.Event()
    try:
        assert sup.state is SupervisorState.RUNNING
        assert sup.cold_start_ms is not None
        assert sup.node_version is not None

        def blocked_restart(dead, generation):
            entered.set()
            release.wait(timeout=10)
            return False

        monkeypatch.setattr(sup, "_restart", blocked_restart)
        sup.kill_child_for_test()
        assert wait_until(lambda: sup.status()["pid"] is None)
        assert sup.status()["state"] == "restarting"
        assert sup.state is SupervisorState.RESTARTING
        assert sup.node_version is None
        assert sup.cold_start_ms is None
        assert "restarting" in repr(sup)
    finally:
        release.set()
        sup.stop()
    assert sup.state is SupervisorState.STOPPED
    assert sup.node_version is None
    assert sup.cold_start_ms is None
    # Stale value left by a stop path that bypasses the clear
    # (cleanup monitor) must not surface beside STOPPED.
    sup._node_version = "v0.0.0-stale"
    assert sup.status()["node_version"] is None
    assert sup.node_version is None


def test_supervisor_start_restart_entry_global_estop_fence(monkeypatch):
    """Regression (51B): facade ensure/restart and supervisor
    call/ensure all fence a pre-active global emergency stop at
    entry, but the direct supervisor lifecycle surface did not --
    start() on a running child returned ok under the stop,
    start() on a never-started supervisor spawned a real child
    only for the completion fence to kill+latch it (poisoning
    lazy first start after the stop clears), and restart()
    stopped+respawned a fresh child under the stop before its
    health fence latch-killed it. Entry fence: no spawn under a
    pre-active stop, running child reported honestly (not ok,
    not killed -- clear-then-serve twin of ensure), restart
    latch-stops what exists without respawning."""
    active = [True]
    sup = SidecarSupervisor(
        FAST, global_estop_check=lambda: active[0])
    spawns = []
    real_spawn = sup._spawn_and_handshake

    def counting_spawn():
        spawns.append(1)
        return real_spawn()

    monkeypatch.setattr(sup, "_spawn_and_handshake", counting_spawn)
    try:
        # Never-started start under the stop: refuse, no spawn,
        # no latch poisoning lazy first start.
        with pytest.raises(SidecarError) as exc:
            sup.start()
        assert "sidecar_emergency_stopped" in exc.value.message
        assert spawns == []
        assert sup.ever_started is False
        assert sup.emergency_stopped is False
        assert sup.status()["state"] == "not_started"
        # Never-started restart under the stop: same, no spawn.
        with pytest.raises(SidecarError) as exc:
            sup.restart()
        assert "sidecar_emergency_stopped" in exc.value.message
        assert spawns == []
        assert sup.emergency_stopped is False
        # Stop clears: lazy start works, one real spawn.
        active[0] = False
        sup.start()
        assert sup.state is SupervisorState.RUNNING
        assert len(spawns) == 1
        pid = sup.pid
        # Running start() under a newly active stop must not
        # report ok; the child stays (ensure/call twin: clear
        # the stop and it serves again, no manual restart).
        active[0] = True
        with pytest.raises(SidecarError) as exc:
            sup.start()
        assert "sidecar_emergency_stopped" in exc.value.message
        assert sup.pid == pid
        assert len(spawns) == 1
        # Restart under the stop: latch-stop what exists, never
        # respawn a fresh child under the stop first.
        with pytest.raises(SidecarError) as exc:
            sup.restart()
        assert "sidecar_emergency_stopped" in exc.value.message
        assert len(spawns) == 1
        assert sup.emergency_stopped is True
        assert sup.pid is None
        assert sup.status()["needs_manual_restart"] is True
        # One recovery order: clear, then explicit restart.
        active[0] = False
        assert sup.restart()["status"] == "ok"
        assert len(spawns) == 2
        assert sup.state is SupervisorState.RUNNING
    finally:
        active[0] = False
        sup.stop()


def test_monitor_respawn_pauses_under_global_estop(monkeypatch):
    """Regression (52B): 51B fenced direct start/restart entry
    under a pre-active global emergency stop, but the monitor's
    crash respawn had no such fence -- with the local latch
    failed/unlanded, a crashed child was respawned as a fresh
    process under the stop (state running beside it), and
    ensure_running waited out its whole deadline in RESTARTING
    before a generic timeout instead of the true estop reason.
    Recovery must pause without consuming restart budget, a
    stop landing mid-spawn must not install the fresh child,
    and clearing the stop resumes the same bounded recovery."""
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=30.0)
    active = [False]
    sup = SidecarSupervisor(
        config, global_estop_check=lambda: active[0])
    spawns = []
    real_spawn = sup._spawn_and_handshake

    def counting_spawn():
        spawns.append(1)
        return real_spawn()

    monkeypatch.setattr(sup, "_spawn_and_handshake", counting_spawn)
    try:
        sup.start()
        old_pid = sup.pid
        assert len(spawns) == 1
        # Crash under a pre-active global stop (latch unlanded):
        # no fresh process, no budget consumed, honest restarting.
        active[0] = True
        os.kill(old_pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.status()["state"] == "restarting")
        time.sleep(1.0)
        assert sup.pid is None
        assert len(spawns) == 1
        assert sup.status()["restarts_in_window"] == 0
        assert sup.status()["needs_manual_restart"] is False
        # ensure fails fast with the true reason, not after its
        # full wait with a generic recovery timeout.
        started = time.monotonic()
        with pytest.raises(SidecarError) as exc:
            sup.ensure_running(allow_start=False, wait_s=10.0)
        assert time.monotonic() - started < 5.0
        assert "sidecar_emergency_stopped" in exc.value.message
        # Clearing the stop resumes bounded auto-recovery.
        active[0] = False
        sup.ensure_running(allow_start=False, wait_s=15.0)
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid not in (None, old_pid)
        assert len(spawns) == 2
        assert sup.health()["status"] == "ok"
        # Stop landing mid-respawn-spawn: the fresh child must
        # not be installed running under the stop.
        second_pid = sup.pid
        arm = [True]

        def estop_mid_spawn():
            spawns.append(1)
            if arm[0]:
                arm[0] = False
                active[0] = True
            return real_spawn()

        monkeypatch.setattr(
            sup, "_spawn_and_handshake", estop_mid_spawn)
        os.kill(second_pid, signal.SIGKILL)
        assert wait_until(lambda: len(spawns) == 3)
        time.sleep(1.0)
        assert sup.pid is None
        assert sup.status()["state"] == "restarting"
        with pytest.raises(SidecarError) as exc:
            sup.ensure_running(allow_start=False, wait_s=10.0)
        assert "sidecar_emergency_stopped" in exc.value.message
        active[0] = False
        sup.ensure_running(allow_start=False, wait_s=15.0)
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid not in (None, second_pid)
        assert sup.health()["status"] == "ok"
        # Manual restart while recovery is paused under the
        # stop: entry fence latch-stops, the paused monitor
        # must not block that stop, and clear-then-restart is
        # still the one recovery order.
        third_pid = sup.pid
        active[0] = True
        os.kill(third_pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.status()["state"] == "restarting")
        time.sleep(0.5)
        assert sup.pid is None
        with pytest.raises(SidecarError) as exc:
            sup.restart()
        assert "sidecar_emergency_stopped" in exc.value.message
        assert sup.emergency_stopped is True
        assert sup.pid is None
        assert sup.status()["needs_manual_restart"] is True
        active[0] = False
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid not in (None, third_pid)
    finally:
        active[0] = False
        sup.stop()


def test_queued_call_and_restart_global_estop_fence(monkeypatch):
    """Regression (53B): 51B/52B fenced start/restart entry and
    monitor respawn under a pre-active global emergency stop, but
    the two queueing surfaces checked it only before queueing.
    A call queued behind the 48 call slots waited out its whole
    deadline under the stop and was then still sent to the
    sidecar when a slot freed (only its delivery was fenced);
    a restart queued behind the lifecycle lock respawned a fresh
    child under the stop, which the health fence then
    latch-killed, poisoning recovery after the stop cleared.
    Both must refuse with the true estop reason once the stop
    lands while they queue, without sending or spawning."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    active = [False]
    sup = SidecarSupervisor(
        config, global_estop_check=lambda: active[0])
    spawns = []
    real_spawn = sup._spawn_and_handshake

    def counting_spawn():
        spawns.append(1)
        return real_spawn()

    monkeypatch.setattr(sup, "_spawn_and_handshake", counting_spawn)
    try:
        sup.start()
        old_pid = sup.pid
        assert len(spawns) == 1
        # Queued call: saturate every call slot, queue one call,
        # then land the global stop while it waits.
        real_client = sup._child.client
        sends = []

        class CountingClient:
            def call(self, method, params=None, timeout_s=None,
                     cancel_event=None, space_id=None):
                sends.append(method)
                return real_client.call(
                    method, params, timeout_s=timeout_s,
                    cancel_event=cancel_event, space_id=space_id)

            def health(self, timeout_s=None):
                return real_client.health(timeout_s=timeout_s)

        sup._child.client = CountingClient()  # type: ignore[assignment]
        slot_tokens = []
        while True:
            token = object()
            if not sup._acquire_call_slot(token, 0):
                break
            slot_tokens.append(token)
        acquired = len(slot_tokens)
        assert acquired > 0
        box = {}

        def queued_call():
            started = time.monotonic()
            try:
                box["result"] = sup.call(
                    "health", {}, timeout_s=10.0)
            except BaseException as exc:  # noqa: BLE001
                box["error"] = exc
            box["elapsed"] = time.monotonic() - started

        thread = threading.Thread(target=queued_call)
        try:
            thread.start()
            time.sleep(0.5)  # queued behind the saturated slots
            active[0] = True
            thread.join(timeout=5.0)
            assert not thread.is_alive()
            assert box["elapsed"] < 5.0
            assert isinstance(box["error"], SidecarError)
            assert "sidecar_emergency_stopped" in (
                box["error"].message)
            # Never sent under the stop, child left in place.
            assert sends == []
            assert sup.pid == old_pid
        finally:
            active[0] = False
            for token in slot_tokens:
                sup._release_call_slot(token)
            thread.join(timeout=5.0)
            sup._child.client = real_client
        assert sup.health()["status"] == "ok"
        # Queued restart: hold the lifecycle lock so restart()
        # passes its entry fence and queues, then land the stop.
        box.clear()
        sup._lifecycle_lock.acquire()

        def queued_restart():
            try:
                box["result"] = sup.restart()
            except BaseException as exc:  # noqa: BLE001
                box["error"] = exc

        thread = threading.Thread(target=queued_restart)
        thread.start()
        time.sleep(0.5)  # queued behind the lifecycle lock
        active[0] = True
        sup._lifecycle_lock.release()
        thread.join(timeout=10.0)
        assert not thread.is_alive()
        assert isinstance(box["error"], SidecarError)
        assert "sidecar_emergency_stopped" in box["error"].message
        # No fresh child spawned under the stop; the entry
        # fence's latch-stop semantics apply to the queued twin.
        assert len(spawns) == 1
        assert sup.pid is None
        assert sup.emergency_stopped is True
        active[0] = False
        assert sup.restart()["status"] == "ok"
        assert sup.pid not in (None, old_pid)
        assert len(spawns) == 2
    finally:
        active[0] = False
        sup.stop()


def test_ensure_lazy_start_queued_cancel_never_spawns():
    """Regression (54B): ensure_running checks cancel at its loop
    top, but the STOPPED lazy-first-start path then blocked in
    start() on the lifecycle lock with no cancel polling -- a
    caller cancelled while queued behind a concurrent lifecycle
    action stayed blocked, and once the lock freed the sidecar
    spawned anyway for the departed caller (only the delivery
    fence then reported cancelled, over a running child). The
    queued-restart twin was fixed in 34B; queued lazy start must
    abandon promptly and never spawn."""
    import threading

    from src.dual_engine.client import SidecarCancelled

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=60.0,
        health_probe_timeout_s=0.5, health_probe_max_failures=3)
    sup = SidecarSupervisor(config)
    cancel = threading.Event()
    outcome = {}

    def queued_ensure():
        try:
            sup.ensure_running(wait_s=30.0, cancel_event=cancel)
            outcome["result"] = "ok"
        except SidecarCancelled:
            outcome["result"] = "cancelled"
        except Exception as exc:  # noqa: BLE001
            outcome["result"] = f"error:{exc}"

    with sup._lifecycle_lock:
        worker = threading.Thread(target=queued_ensure)
        worker.start()
        time.sleep(0.5)  # queued behind the lifecycle lock
        cancel.set()
        worker.join(timeout=5)
        assert not worker.is_alive(), "queued lazy start ignored cancel"
    assert outcome["result"] == "cancelled"
    # Never spawned for the departed caller: lazy truth preserved,
    # so a later uncancelled ensure still performs first start.
    assert not sup.ever_started
    assert sup.pid is None
    try:
        sup.ensure_running(wait_s=15.0)
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_queued_start_and_restart_global_estop_refuses_promptly(
        monkeypatch):
    """Regression (55B): the call-slot queue polls cancel and the
    global emergency stop (53B), but the lifecycle queue polled
    cancel only (34B/54B) -- a global stop landing while start()
    or restart() queued behind a concurrent lifecycle action
    (spawn + health, up to the startup/request bounds) was
    ignored until the holder finished, and only then refused.
    Both must refuse promptly with the true estop reason while
    still queued, never spawning: start leaves the running
    child in place (51B entry semantics, clear the stop and it
    serves again); restart sets the latch at once (51B/53B
    fence semantics, the holder's completion fence or the
    next manual restart performs the kill)."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    active = [False]
    sup = SidecarSupervisor(
        config, global_estop_check=lambda: active[0])
    spawns = []
    real_spawn = sup._spawn_and_handshake

    def counting_spawn():
        spawns.append(1)
        return real_spawn()

    monkeypatch.setattr(sup, "_spawn_and_handshake", counting_spawn)
    try:
        sup.start()
        old_pid = sup.pid
        assert len(spawns) == 1

        def queued_refusal(fn):
            box = {}

            def queued():
                try:
                    box["result"] = fn()
                except BaseException as exc:  # noqa: BLE001
                    box["error"] = exc

            sup._lifecycle_lock.acquire()
            worker = threading.Thread(target=queued)
            try:
                worker.start()
                time.sleep(0.5)  # queued behind the lifecycle lock
                active[0] = True  # global stop lands while queued
                worker.join(timeout=5.0)
                # Refused while the lock is still held: prompt,
                # not after the holder's spawn/health bounds.
                assert not worker.is_alive(), (
                    "queued lifecycle entry ignored global estop")
            finally:
                sup._lifecycle_lock.release()
                worker.join(timeout=10.0)
                active[0] = False
            assert isinstance(box["error"], SidecarError)
            assert "sidecar_emergency_stopped" in (
                box["error"].message)
            assert len(spawns) == 1  # never spawned under the stop

        # Queued start: no latch, child left in place, and once
        # the stop clears the same child serves again.
        queued_refusal(sup.start)
        assert sup.emergency_stopped is False
        assert sup.pid == old_pid
        assert sup.health()["status"] == "ok"

        # Queued restart: latch lands at once; manual restart
        # after the clear is the one recovery and respawns.
        queued_refusal(sup.restart)
        assert sup.emergency_stopped is True
        assert sup.restart()["status"] == "ok"
        assert sup.pid not in (None, old_pid)
        assert len(spawns) == 2
    finally:
        active[0] = False
        sup.stop()



def test_inflight_call_and_control_global_estop_refuses_promptly():
    """Regression (56B): queued callers refuse promptly under a
    global emergency stop (53B call-slot queue, 55B lifecycle
    queue), but a caller already in flight did not -- the
    bounded waits in _call_client_bounded (decision call) and
    _run_bounded (health/handshake) polled cancel only
    (32B/36B), so a stop landing behind a wedged client held
    the caller for the whole timeout + grace (request timeout
    alone defaults to 5s and may be far larger) before the
    delivery fence finally refused with the estop reason.
    emergency_stop() promises latch-first fail-closed
    immediately; in-flight waits must abandon promptly with
    the true estop reason, estop before cancel as at every
    delivery fence, the abandoned thread's late result
    discarded exactly as at cancel. A global stop abandon
    neither latches nor kills: clear it and the same child
    serves again (51B entry semantics). A local latch landing
    while the kill queues behind the lifecycle lock likewise
    frees the in-flight caller at once; the queued stop then
    kills and manual restart is the one recovery."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=30.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=60.0,
        health_probe_timeout_s=0.5, health_probe_max_failures=3)
    active = [False]
    sup = SidecarSupervisor(
        config, global_estop_check=lambda: active[0])
    sup.start()
    old_pid = sup.pid
    release = threading.Event()
    real_client = sup._child.client

    class HungClient:
        def call(self, method, params=None, timeout_s=None,
                 cancel_event=None, space_id=None):
            release.wait(timeout=30)
            return {"status": "ok"}

    def inflight_refusal(fn, land_stop):
        box = {}

        def caller():
            try:
                box["result"] = fn()
            except BaseException as exc:  # noqa: BLE001
                box["error"] = exc

        release.clear()
        sup._child.client = HungClient()  # type: ignore[assignment]
        worker = threading.Thread(target=caller)
        worker.start()
        try:
            time.sleep(0.5)  # caller in flight behind wedged client
            started = time.monotonic()
            land_stop()
            worker.join(timeout=5.0)
            assert not worker.is_alive(), (
                "in-flight caller ignored emergency stop")
            assert time.monotonic() - started < 3.0
        finally:
            release.set()
            worker.join(timeout=10.0)
            time.sleep(0.3)  # abandoned inner thread drains
            if sup._child is not None:
                sup._child.client = real_client
        assert isinstance(box.get("error"), SidecarError), box
        assert "sidecar_emergency_stopped" in box["error"].message
        return box["error"]

    try:
        # Decision call in flight, global stop lands.
        inflight_refusal(
            lambda: sup.call("probe.echo", {}, timeout_s=30.0),
            lambda: active.__setitem__(0, True))
        active[0] = False
        assert sup.emergency_stopped is False
        assert sup.pid == old_pid
        assert sup.health()["status"] == "ok"

        # Control-plane health/handshake in flight, same stop.
        for fn in (sup.health, sup.handshake):
            inflight_refusal(
                fn, lambda: active.__setitem__(0, True))
            active[0] = False
            assert sup.emergency_stopped is False
            assert sup.pid == old_pid
            assert sup.health()["status"] == "ok"

        # Local latch: emergency_stop() queues its kill behind
        # the lifecycle lock (held here as a concurrent holder);
        # the in-flight caller must still fail closed at once.
        sup._lifecycle_lock.acquire()
        stopper = threading.Thread(target=sup.emergency_stop)
        try:
            inflight_refusal(
                lambda: sup.call("probe.echo", {}, timeout_s=30.0),
                stopper.start)
            assert sup.emergency_stopped is True
        finally:
            sup._lifecycle_lock.release()
            stopper.join(timeout=10.0)
        assert not stopper.is_alive()
        assert sup.state is SupervisorState.STOPPED
        # Manual restart is the one recovery, fresh child.
        assert sup.restart()["status"] == "ok"
        assert sup.pid not in (None, old_pid)
    finally:
        active[0] = False
        release.set()
        sup.stop()


def test_inflight_spawn_estop_aborts_promptly_kills_fresh_child(tmp_path):
    """Regression (57B): queued callers (53B/55B) and in-flight
    call/control waits (56B) refuse promptly under an emergency
    stop, but an in-flight spawn did not -- _verify_node's wait,
    _await_ready and the spawn handshake never polled the stop,
    so a start/restart holding the lifecycle lock behind a slow
    pre-ready child (startup timeout defaults to 10s) kept the
    fresh process alive under the stop for the whole window and
    emergency_stop's kill queued behind it; a monitor respawn
    likewise left its fresh process alive under a global stop
    until ready, only then killing + refunding (52B). The spawn
    must abort promptly with the true estop reason and kill the
    fresh child: manual start/restart land latched STOPPED
    (completion-fence semantics, clear-then-restart recovers),
    monitor recovery refunds the attempt and pauses (52B,
    clear resumes the same bounded recovery)."""
    import threading

    count_file = tmp_path / "spawns.txt"
    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    entry = tmp_path / "slow-spawn-entry.mjs"
    entry.write_text(
        "import fs from 'node:fs';\n"
        f"const countFile = {str(count_file)!r};\n"
        f"const dir = {str(tmp_path)!r};\n"
        "let count = 0;\n"
        "try { count = Number(fs.readFileSync(countFile, 'utf8')); }"
        " catch {}\n"
        "count += 1;\n"
        "fs.writeFileSync(countFile, String(count));\n"
        "fs.writeFileSync(dir + '/pid-' + count + '.txt',"
        " String(process.pid));\n"
        "if ([1, 3, 5].includes(count)) {\n"
        "  await new Promise((r) => setTimeout(r, 12000));\n"
        "}\n"
        f"await import({real_entry.as_uri()!r});\n",
        encoding="utf-8")
    config = SidecarConfig(
        server_entry=entry, startup_timeout_s=20.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        max_restarts=5, restart_window_s=60.0,
        backoff_base_s=0.05, backoff_max_s=0.2,
        health_probe_interval_s=60.0)
    active = [False]
    sup = SidecarSupervisor(
        config, global_estop_check=lambda: active[0])

    def spawn_pid(count):
        pid_file = tmp_path / f"pid-{count}.txt"
        assert wait_until(lambda: pid_file.exists(), timeout_s=15.0)
        return int(pid_file.read_text(encoding="utf-8"))

    def run_async(fn):
        box = {}

        def caller():
            try:
                box["result"] = fn()
            except BaseException as exc:  # noqa: BLE001
                box["error"] = exc

        worker = threading.Thread(target=caller)
        worker.start()
        return worker, box

    try:
        # Face 1: global stop lands during slow first start.
        worker, box = run_async(sup.start)
        slow_pid = spawn_pid(1)
        assert _pid_alive(slow_pid)
        started = time.monotonic()
        active[0] = True
        worker.join(timeout=5.0)
        assert not worker.is_alive(), (
            "in-flight spawn ignored global emergency stop")
        assert time.monotonic() - started < 4.0
        assert isinstance(box.get("error"), SidecarError), box
        assert "sidecar_emergency_stopped" in box["error"].message
        assert wait_until(lambda: not _pid_alive(slow_pid),
                          timeout_s=5.0)
        assert sup.state is SupervisorState.STOPPED
        assert sup.emergency_stopped is True
        assert sup.status()["needs_manual_restart"] is True
        active[0] = False
        assert sup.restart()["status"] == "ok"  # spawn 2, fast
        assert sup.pid not in (None, slow_pid)

        # Face 2: local emergency_stop during slow restart spawn;
        # its kill must not queue behind the whole spawn window.
        worker, box = run_async(sup.restart)
        slow_pid = spawn_pid(3)
        assert _pid_alive(slow_pid)
        started = time.monotonic()
        stopper, _stop_box = run_async(sup.emergency_stop)
        worker.join(timeout=5.0)
        stopper.join(timeout=5.0)
        assert not worker.is_alive(), (
            "in-flight restart spawn ignored emergency stop")
        assert not stopper.is_alive(), (
            "emergency_stop kill queued behind slow spawn")
        assert time.monotonic() - started < 4.0
        assert isinstance(box.get("error"), SidecarError), box
        assert "sidecar_emergency_stopped" in box["error"].message
        assert wait_until(lambda: not _pid_alive(slow_pid),
                          timeout_s=5.0)
        assert sup.state is SupervisorState.STOPPED
        assert sup.restart()["status"] == "ok"  # spawn 4, fast

        # Face 3: global stop lands during slow monitor respawn;
        # fresh process dies promptly, no budget consumed, clear
        # resumes the same bounded recovery.
        os.kill(sup.pid, signal.SIGKILL)
        slow_pid = spawn_pid(5)
        assert _pid_alive(slow_pid)
        active[0] = True
        assert wait_until(lambda: not _pid_alive(slow_pid),
                          timeout_s=5.0), (
            "monitor respawn process stayed alive under global "
            "emergency stop")
        assert sup.status()["state"] == "restarting"
        # 退款是 monitor 线程在 spawn 中止后的异步记账：fresh
        # child 被杀（pid 已死）到 attempt 退款之间存在窗口，
        # 负载下即时断言会读到尚未退款的 1（CI 实证，日志
        # restart attempt 1 failed 后退款）。等退款落地（有界
        # 条件等待，非固定 sleep）；预算真被消耗则超时变红。
        assert wait_until(
            lambda: sup.status()["restarts_in_window"] == 0,
            timeout_s=5.0), (
            "estop-aborted respawn consumed restart budget: "
            f"{sup.status()}")
        assert sup.status()["state"] == "restarting"
        assert sup.emergency_stopped is False
        active[0] = False
        sup.ensure_running(allow_start=False, wait_s=15.0)
        assert sup.state is SupervisorState.RUNNING  # spawn 6
        assert sup.health()["status"] == "ok"
    finally:
        active[0] = False
        sup.stop()


def test_inflight_spawn_plain_stop_aborts_promptly_kills_fresh_child(
        tmp_path):
    """Regression (58B): an in-flight spawn aborts promptly under
    an emergency stop (57B), but a plain stop() recorded no
    intent at all -- a start/restart holding the lifecycle lock
    behind a slow pre-ready child never polled it, so the fresh
    process stayed alive for the whole startup window after the
    stop was requested and stop()'s kill queued behind the
    spawn, only then gracefully stopping the just-started
    child. The spawn must abort promptly with the true stopped
    reason and kill the fresh child, landing STOPPED without
    the emergency latch; ensure_running must not lazily
    resurrect it (the explicit stop stands), and a later
    explicit restart recovers. Monitor respawn needs no twin:
    it holds no lifecycle lock, so _stop_locked already kills
    its spawning child directly."""
    import threading

    count_file = tmp_path / "spawns.txt"
    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    entry = tmp_path / "slow-spawn-entry.mjs"
    entry.write_text(
        "import fs from 'node:fs';\n"
        f"const countFile = {str(count_file)!r};\n"
        f"const dir = {str(tmp_path)!r};\n"
        "let count = 0;\n"
        "try { count = Number(fs.readFileSync(countFile, 'utf8')); }"
        " catch {}\n"
        "count += 1;\n"
        "fs.writeFileSync(countFile, String(count));\n"
        "fs.writeFileSync(dir + '/pid-' + count + '.txt',"
        " String(process.pid));\n"
        "if ([1, 3].includes(count)) {\n"
        "  await new Promise((r) => setTimeout(r, 12000));\n"
        "}\n"
        f"await import({real_entry.as_uri()!r});\n",
        encoding="utf-8")
    config = SidecarConfig(
        server_entry=entry, startup_timeout_s=20.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        max_restarts=5, restart_window_s=60.0,
        backoff_base_s=0.05, backoff_max_s=0.2,
        health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)

    def spawn_pid(count):
        pid_file = tmp_path / f"pid-{count}.txt"
        assert wait_until(lambda: pid_file.exists(), timeout_s=15.0)
        return int(pid_file.read_text(encoding="utf-8"))

    def run_async(fn):
        box = {}

        def caller():
            try:
                box["result"] = fn()
            except BaseException as exc:  # noqa: BLE001
                box["error"] = exc

        worker = threading.Thread(target=caller)
        worker.start()
        return worker, box

    try:
        # Face 1: plain stop lands during slow first start.
        worker, box = run_async(sup.start)
        slow_pid = spawn_pid(1)
        assert _pid_alive(slow_pid)
        started = time.monotonic()
        stopper, _stop_box = run_async(sup.stop)
        worker.join(timeout=5.0)
        stopper.join(timeout=5.0)
        assert not worker.is_alive(), (
            "in-flight spawn ignored plain stop")
        assert not stopper.is_alive(), (
            "plain stop kill queued behind slow spawn")
        assert time.monotonic() - started < 4.0
        assert isinstance(box.get("error"), SidecarError), box
        assert "sidecar_stopped" in box["error"].message
        assert wait_until(lambda: not _pid_alive(slow_pid),
                          timeout_s=5.0)
        assert sup.state is SupervisorState.STOPPED
        assert sup.emergency_stopped is False
        assert sup.status()["needs_manual_restart"] is True
        # The explicit stop stands: lazy ensure must not
        # resurrect the aborted first start.
        with pytest.raises(SidecarError, match="stopped"):
            sup.ensure_running(allow_start=True, wait_s=5.0)
        assert count_file.read_text(encoding="utf-8") == "1"
        assert sup.restart()["status"] == "ok"  # spawn 2, fast
        assert sup.pid not in (None, slow_pid)

        # Face 2: plain stop during slow restart spawn; its
        # kill must not queue behind the whole spawn window,
        # and no emergency latch is left behind.
        worker, box = run_async(sup.restart)
        slow_pid = spawn_pid(3)
        assert _pid_alive(slow_pid)
        started = time.monotonic()
        stopper, _stop_box = run_async(sup.stop)
        worker.join(timeout=5.0)
        stopper.join(timeout=5.0)
        assert not worker.is_alive(), (
            "in-flight restart spawn ignored plain stop")
        assert not stopper.is_alive(), (
            "plain stop kill queued behind slow restart spawn")
        assert time.monotonic() - started < 4.0
        assert isinstance(box.get("error"), SidecarError), box
        assert "sidecar_stopped" in box["error"].message
        assert wait_until(lambda: not _pid_alive(slow_pid),
                          timeout_s=5.0)
        assert sup.state is SupervisorState.STOPPED
        assert sup.emergency_stopped is False
        assert sup.restart()["status"] == "ok"  # spawn 4, fast
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_emergency_stop_escalates_inflight_graceful_stop():
    """Regression (59B): emergency_stop force-kills instead of
    draining (27B) and an in-flight spawn aborts under it (57B),
    but a plain stop()/restart stop-first segment already holding
    the lifecycle lock inside the graceful shutdown never polled
    the latch: emergency_stop latched first, then its kill queued
    behind the whole shutdown grace (default 5s, configurable to
    3600s) plus SIGTERM wait while the wedged child stayed alive
    under the emergency stop. The graceful wait must escalate to
    the force kill as soon as the latch (or a global stop) lands;
    the queued emergency_stop then re-asserts over STOPPED and a
    later explicit restart recovers."""
    import threading

    sup = SidecarSupervisor(SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=20.0,
        request_timeout_s=5.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0))
    sup.start()
    wedged_pid = sup.pid
    try:
        # Wedged child: the shutdown RPC times out and the
        # graceful wait would sit out the full grace.
        os.kill(wedged_pid, signal.SIGSTOP)
        time.sleep(0.2)
        stopper = threading.Thread(target=sup.stop)
        stopper.start()
        time.sleep(0.5)  # plain stop inside graceful shutdown
        started = time.monotonic()
        emergency = threading.Thread(target=sup.emergency_stop)
        emergency.start()
        emergency.join(timeout=6.0)
        stopper.join(timeout=6.0)
        assert not emergency.is_alive(), (
            "emergency_stop kill queued behind graceful stop")
        assert not stopper.is_alive(), (
            "graceful stop ignored emergency escalation")
        assert time.monotonic() - started < 5.0
        assert not _pid_alive(wedged_pid)
        assert sup.state is SupervisorState.STOPPED
        assert sup.emergency_stopped is True
        assert sup.status()["needs_manual_restart"] is True
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
    finally:
        if sup.pid is not None:
            with __import__("contextlib").suppress(OSError):
                os.kill(sup.pid, signal.SIGCONT)
        sup.stop()


def test_plain_stop_refuses_queued_and_inflight_calls_promptly():
    """Regression (60B): the emergency stop refuses queued calls
    (53B) and abandons in-flight bounded calls (56B) promptly,
    but a plain stop() recorded intent only for spawn callers
    (58B). A decision call queued behind the saturated call
    slots waited out its whole deadline after the stop landed
    (then timed out, never sent), and an in-flight call behind
    a wedged client held its caller and slot for timeout+grace
    even though the delivery fence would refuse its verdict as
    superseded either way. Plain stop is the later action for
    both: refuse promptly with the sidecar_stopped reason,
    never send the queued call, and leave manual restart as
    the recovery path."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)
    release = threading.Event()
    try:
        sup.start()
        # Queued segment: saturate every call slot, queue one
        # call, then land a plain stop while it waits.
        real_client = sup._child.client
        sends = []

        class CountingClient:
            def call(self, method, params=None, timeout_s=None,
                     cancel_event=None, space_id=None):
                sends.append(method)
                return real_client.call(
                    method, params, timeout_s=timeout_s,
                    cancel_event=cancel_event, space_id=space_id)

            def health(self, timeout_s=None):
                return real_client.health(timeout_s=timeout_s)

        sup._child.client = CountingClient()  # type: ignore[assignment]
        slot_tokens = []
        while True:
            token = object()
            if not sup._acquire_call_slot(token, 0):
                break
            slot_tokens.append(token)
        acquired = len(slot_tokens)
        assert acquired > 0
        box = {}

        def queued_call():
            started = time.monotonic()
            try:
                box["result"] = sup.call(
                    "health", {}, timeout_s=10.0)
            except BaseException as exc:  # noqa: BLE001
                box["error"] = exc
            box["elapsed"] = time.monotonic() - started

        thread = threading.Thread(target=queued_call)
        try:
            thread.start()
            time.sleep(0.5)  # queued behind the saturated slots
            sup.stop()
            thread.join(timeout=5.0)
            assert not thread.is_alive(), (
                "queued call ignored plain stop")
            assert box["elapsed"] < 5.0
            assert isinstance(box["error"], SidecarError)
            assert "sidecar_stopped" in box["error"].message
            # Queued health never sent; only stop's own
            # shutdown RPC went over the counting client.
            assert sends == ["shutdown"]
            assert sup.state is SupervisorState.STOPPED
        finally:
            for token in slot_tokens:
                sup._release_call_slot(token)
            thread.join(timeout=12.0)
        assert sup.restart()["status"] == "ok"
        # In-flight segment: wedged client, plain stop lands
        # mid-call; the caller abandons promptly instead of
        # holding its slot for the whole timeout + grace.
        real_client = sup._child.client

        class WedgedClient:
            def call(self, method, params=None, timeout_s=None,
                     cancel_event=None, space_id=None):
                if method == "shutdown":
                    return real_client.call(
                        method, params, timeout_s=timeout_s,
                        cancel_event=cancel_event,
                        space_id=space_id)
                release.wait(timeout=30.0)
                return {"status": "ok"}

            def health(self, timeout_s=None):
                return real_client.health(timeout_s=timeout_s)

        sup._child.client = WedgedClient()  # type: ignore[assignment]
        box.clear()

        def inflight_call():
            started = time.monotonic()
            try:
                box["result"] = sup.call(
                    "health", {}, timeout_s=10.0)
            except BaseException as exc:  # noqa: BLE001
                box["error"] = exc
            box["elapsed"] = time.monotonic() - started

        thread = threading.Thread(target=inflight_call)
        thread.start()
        time.sleep(0.5)  # in flight behind the wedged client
        sup.stop()
        thread.join(timeout=5.0)
        assert not thread.is_alive(), (
            "in-flight call ignored plain stop")
        assert box["elapsed"] < 5.0
        assert isinstance(box["error"], SidecarError)
        assert "sidecar_stopped" in box["error"].message
        assert sup.state is SupervisorState.STOPPED
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
    finally:
        release.set()
        sup.stop()


def test_plain_stop_refuses_queued_lifecycle_and_inflight_control(
        monkeypatch):
    """Regression (61B): plain stop refuses queued calls and
    abandons in-flight decision calls promptly (60B), and the
    emergency stop refuses queued lifecycle entries (55B) and
    abandons in-flight control waits (56B) -- but plain stop
    still did neither twin. A start()/restart() queued behind
    a concurrent lifecycle holder ignored the stop intent
    until the holder finished (spawn/health/drain bounds),
    only then refusing at the post-acquire fence; a health()/
    handshake() in flight behind a wedged client held its
    caller for request_timeout + grace even though the
    delivery fence would refuse its verdict as superseded
    once the queued stop landed. Plain stop is the later
    action for both: refuse promptly with the sidecar_stopped
    reason, never spawn, and leave manual restart as the
    recovery path. The watchdog probe does not opt in, as
    with the 56B estop abandon."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=30.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)
    spawns = []
    real_spawn = sup._spawn_and_handshake

    def counting_spawn():
        spawns.append(1)
        return real_spawn()

    monkeypatch.setattr(sup, "_spawn_and_handshake", counting_spawn)
    release = threading.Event()

    def run_async(fn):
        box = {}

        def caller():
            try:
                box["result"] = fn()
            except BaseException as exc:  # noqa: BLE001
                box["error"] = exc

        worker = threading.Thread(target=caller)
        worker.start()
        return worker, box

    try:
        sup.start()
        assert len(spawns) == 1

        # Queued lifecycle faces: holder keeps the lock, the
        # entry queues, plain stop lands (its own kill queues
        # behind the holder too); the queued entry must refuse
        # while the lock is still held, never spawning.
        for fn in (sup.start, sup.restart):
            sup._lifecycle_lock.acquire()
            worker, box = run_async(fn)
            stopper = None
            try:
                time.sleep(0.5)  # queued behind the holder
                started = time.monotonic()
                stopper, _stop_box = run_async(sup.stop)
                worker.join(timeout=5.0)
                assert not worker.is_alive(), (
                    "queued lifecycle entry ignored plain stop")
                assert time.monotonic() - started < 4.0
            finally:
                sup._lifecycle_lock.release()
                worker.join(timeout=10.0)
                if stopper is not None:
                    stopper.join(timeout=10.0)
            assert isinstance(box.get("error"), SidecarError), box
            assert "sidecar_stopped" in box["error"].message
            assert sup.state is SupervisorState.STOPPED
            spawns_before = len(spawns)
            assert sup.restart()["status"] == "ok"
            assert len(spawns) == spawns_before + 1

        # In-flight control faces: wedged client, plain stop
        # lands mid-health/handshake; the caller abandons
        # promptly instead of holding for timeout + grace.
        for fn in (sup.health, sup.handshake):
            real_client = sup._child.client

            class WedgedClient:
                def call(self, method, params=None, timeout_s=None,
                         cancel_event=None, space_id=None,
                         real_client=real_client):
                    if method == "shutdown":
                        return real_client.call(
                            method, params, timeout_s=timeout_s,
                            cancel_event=cancel_event,
                            space_id=space_id)
                    release.wait(timeout=30.0)
                    return {"status": "ok"}

                def health(self, timeout_s=None,
                           real_client=real_client):
                    return real_client.health(timeout_s=timeout_s)

            release.clear()
            sup._child.client = WedgedClient()  # type: ignore[assignment]
            worker, box = run_async(fn)
            try:
                time.sleep(0.5)  # in flight behind wedged client
                started = time.monotonic()
                sup.stop()
                worker.join(timeout=5.0)
                assert not worker.is_alive(), (
                    "in-flight control call ignored plain stop")
                assert time.monotonic() - started < 4.0
            finally:
                release.set()
                worker.join(timeout=10.0)
                time.sleep(0.3)  # abandoned inner thread drains
            assert isinstance(box.get("error"), SidecarError), box
            assert "sidecar_stopped" in box["error"].message
            assert sup.state is SupervisorState.STOPPED
            assert sup.restart()["status"] == "ok"
            assert sup.health()["status"] == "ok"
    finally:
        release.set()
        sup.stop()


def test_plain_stop_refuses_ensure_running_wait_and_delivery(
        monkeypatch):
    """Regression (62B): plain stop refuses queued/in-flight
    calls (60B), queued lifecycle entries and in-flight
    control waits (61B) promptly -- but ensure_running, the
    shared recovery wait, still ignored the stop intent. A
    caller waiting out STARTING/RESTARTING/STOPPING (or a
    dead-child / survivor-recovery wait) held for its whole
    wait_s and then reported a generic recovery timeout even
    though the queued stop was the blocker; and a stop
    landing in the RUNNING delivery segment was handed a
    successful ensure over a sidecar already being stopped,
    only for the following call to refuse. Plain stop is
    the later action for both faces: refuse promptly with
    the sidecar_stopped reason, manual restart recovers.
    Estop keeps precedence, as at the other fences."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)

    def run_async(fn):
        box = {}

        def caller():
            try:
                box["result"] = fn()
            except BaseException as exc:  # noqa: BLE001
                box["error"] = exc

        worker = threading.Thread(target=caller)
        worker.start()
        return worker, box

    try:
        sup.start()

        # Waiting face: recovery wait in flight, plain stop
        # lands (its kill queues behind the lifecycle holder);
        # ensure must refuse while the lock is still held.
        with sup._lock:
            sup._state = SupervisorState.RESTARTING
        sup._lifecycle_lock.acquire()
        worker, box = run_async(
            lambda: sup.ensure_running(
                allow_start=False, wait_s=30.0))
        stopper = None
        try:
            time.sleep(0.5)  # waiting out recovery
            started = time.monotonic()
            stopper, _stop_box = run_async(sup.stop)
            worker.join(timeout=5.0)
            assert not worker.is_alive(), (
                "ensure_running wait ignored plain stop")
            assert time.monotonic() - started < 4.0
        finally:
            sup._lifecycle_lock.release()
            worker.join(timeout=10.0)
            if stopper is not None:
                stopper.join(timeout=10.0)
        assert isinstance(box.get("error"), SidecarError), box
        assert "sidecar_stopped" in box["error"].message
        assert sup.state is SupervisorState.STOPPED
        assert sup.restart()["status"] == "ok"

        # Delivery face: stop intent lands during the RUNNING
        # delivery segment (kill still queued, child alive);
        # ensure must not report ok past it.
        real_global = sup._global_estop_active
        calls = []

        def global_then_stop_intent():
            calls.append(1)
            if len(calls) == 2:
                with sup._lock:
                    sup._stop_generation += 1
            return real_global()

        monkeypatch.setattr(
            sup, "_global_estop_active", global_then_stop_intent)
        with pytest.raises(SidecarError) as exc:
            sup.ensure_running(allow_start=False, wait_s=5.0)
        assert "sidecar_stopped" in exc.value.message
        monkeypatch.undo()
        sup.stop()
        assert sup.state is SupervisorState.STOPPED
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_plain_stop_intent_refuses_calls_entered_after_it():
    """Regression (63B): plain stop refuses callers already
    queued/in flight when it lands (60B-62B), but a caller
    entering AFTER the stop intent landed -- while its kill
    still queues behind a lifecycle holder and the child
    still reads RUNNING -- captured the new stop generation
    at entry and was served a decision / healthy verdict /
    successful ensure past the stop. The stop is already
    the standing intent for the installed child: entry
    must refuse promptly with sidecar_stopped, exactly as
    the emergency latch refuses later callers. A manual
    restart entered after the stop still recovers (later
    lifecycle action wins)."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)
    try:
        sup.start()
        assert sup.health()["status"] == "ok"
        with sup._lock:
            generation_before = sup._stop_generation
        # Hold the lifecycle lock so stop() records its
        # intent but its kill queues; child stays RUNNING.
        sup._lifecycle_lock.acquire()
        stopper = threading.Thread(target=sup.stop)
        try:
            stopper.start()
            assert wait_until(
                lambda: sup._stop_generation
                != generation_before), "stop intent never landed"
            assert sup.state is SupervisorState.RUNNING
            for enter in (
                    lambda: sup.call("health", {}),
                    sup.health,
                    sup.handshake,
                    lambda: sup.ensure_running(
                        allow_start=False, wait_s=5.0)):
                with pytest.raises(SidecarError) as exc:
                    enter()
                assert "sidecar_stopped" in exc.value.message
        finally:
            sup._lifecycle_lock.release()
            stopper.join(timeout=10.0)
        assert not stopper.is_alive()
        assert sup.state is SupervisorState.STOPPED
        # Later lifecycle action still wins: manual restart
        # entered after the stop recovers and serves again.
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        assert sup.call("health", {})["status"] == "ok"
    finally:
        sup.stop()


def test_plain_stop_intent_status_and_start_entered_after_it():
    """Regression (64B): 63B refuses call/health/handshake/
    ensure entered after a plain stop intent whose kill
    still queues, but two surfaces still lied in that
    window: status() reported running +
    needs_manual_restart=False (so the health surface read
    healthy while every caller was refused), and start()
    entered after the intent was not refused -- queued
    behind the stop it respawned a fresh child over the
    completed stop, resurrecting a sidecar the explicit
    stop had just shut down (or, winning the lock first,
    returned ok over the condemned child). Status must
    read stopping + manual-restart, start must refuse
    promptly with sidecar_stopped; restart entered after
    the stop remains the manual recovery."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)
    try:
        sup.start()
        assert sup.status()["state"] == "running"
        with sup._lock:
            generation_before = sup._stop_generation
        sup._lifecycle_lock.acquire()
        stopper = threading.Thread(target=sup.stop)
        try:
            stopper.start()
            assert wait_until(
                lambda: sup._stop_generation
                != generation_before), "stop intent never landed"
            status = sup.status()
            assert status["state"] == "stopping", status
            assert status["needs_manual_restart"] is True, status
            started = time.monotonic()
            with pytest.raises(SidecarError) as exc:
                sup.start()
            assert "sidecar_stopped" in exc.value.message
            assert time.monotonic() - started < 4.0, (
                "start entered after stop intent queued "
                "instead of refusing promptly")
        finally:
            sup._lifecycle_lock.release()
            stopper.join(timeout=10.0)
        assert not stopper.is_alive()
        assert sup.state is SupervisorState.STOPPED
        assert sup.status()["state"] == "stopped"
        assert sup.restart()["status"] == "ok"
        assert sup.status()["state"] == "running"
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_plain_stop_intent_pauses_monitor_respawn_after_crash():
    """Regression (65B): 52B pauses the monitor respawn under
    an emergency/global stop and 58B aborts an in-flight
    manual spawn under a plain stop, but the monitor respawn
    itself never consulted plain stop intent -- the monitor
    thread captures no spawn-stop generation, so a child
    crashing while a plain stop's kill still queued behind
    a lifecycle holder was respawned and installed RUNNING
    under the explicit stop (fresh pid beside status
    stopping, restart budget burned), resurrecting the
    sidecar the stop had condemned until the queued kill
    finally landed. The respawn must pause under the intent
    exactly as under an estop; the queued stop then lands
    STOPPED and restart entered after it recovers."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)
    try:
        sup.start()
        assert sup.status()["state"] == "running"
        pid_before = sup.pid
        assert pid_before is not None
        with sup._lock:
            generation_before = sup._stop_generation
        sup._lifecycle_lock.acquire()
        stopper = threading.Thread(target=sup.stop)
        try:
            stopper.start()
            assert wait_until(
                lambda: sup._stop_generation
                != generation_before), "stop intent never landed"
            assert sup.status()["state"] == "stopping"
            sup.kill_child_for_test()
            # Bounded respawn would land well inside this
            # window (backoff 0.1s): no fresh child may be
            # installed under the pending stop.
            deadline = time.monotonic() + 3.0
            while time.monotonic() < deadline:
                assert sup.pid in (None, pid_before), (
                    "monitor respawned a fresh child under "
                    "a pending plain stop")
                assert sup.status()["state"] == "stopping", (
                    sup.status())
                time.sleep(0.05)
        finally:
            sup._lifecycle_lock.release()
            stopper.join(timeout=15.0)
        assert not stopper.is_alive()
        assert sup.state is SupervisorState.STOPPED
        assert sup.pid is None
        assert sup.status()["state"] == "stopped"
        assert sup.restart()["status"] == "ok"
        assert sup.status()["state"] == "running"
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_plain_stop_intent_failed_survivor_recovery_not_promised():
    """Regression (66B): 63B-65B refuse/pause call, ensure,
    health, start, status and the monitor respawn under a
    plain stop intent whose kill still queues, but the
    FAILED survivor-blocked auto-recovery state was in none
    of their stop-pending state tables. In that window
    status still promised survivor_auto_recovery with
    needs_manual_restart=False (health said recovery would
    resume, while 65B pauses the respawn and the queued
    stop lands instead), ensure_running entered after the
    intent waited out its whole wait_s in the FAILED
    auto-recovery wait and reported a generic timeout, and
    start() entered after it queued behind the stop instead
    of refusing promptly. The standing stop must win on
    every surface; restart entered after it recovers."""
    import subprocess
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=0.2,
        request_timeout_s=2.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=0.1,
        health_probe_timeout_s=0.1)
    sup = SidecarSupervisor(config)

    class StubProc:
        pid = 999991
        stdin = None
        returncode = None

        def __init__(self):
            self.alive = True

        def poll(self):
            return None if self.alive else 0

        def wait(self, timeout=None):
            if self.alive:
                raise subprocess.TimeoutExpired("node", timeout)
            return 0

        def terminate(self):
            pass

        def kill(self):
            pass  # unkillable survivor (D-state model)

    stub = StubProc()
    child = _Child(proc=stub, token="x" * 32)  # type: ignore[arg-type]
    with sup._lock:
        sup._child = child
        sup._state = SupervisorState.FAILED
        sup._ever_started = True
        sup._recovery_blocked_by_survivor = True
        sup._child_stop_generation = sup._stop_generation
        sup._last_error = (
            f"sidecar child pid={stub.pid} did not die "
            "after kill; manual restart required")
        generation_before = sup._stop_generation
    sup._monitor = threading.Thread(
        target=sup._monitor_loop, args=(sup._generation,),
        daemon=True)
    sup._monitor.start()
    try:
        # Auto recovery is genuinely owned before the stop.
        assert wait_until(
            lambda: sup.status()["survivor_auto_recovery"])
        sup._lifecycle_lock.acquire()
        stopper = threading.Thread(target=sup.stop)
        try:
            stopper.start()
            assert wait_until(
                lambda: sup._stop_generation
                != generation_before), "stop intent never landed"
            status = sup.status()
            assert status["state"] == "stopping", status
            assert status["survivor_auto_recovery"] is False, status
            assert status["needs_manual_restart"] is True, status
            started = time.monotonic()
            with pytest.raises(SidecarError) as exc:
                sup.ensure_running(allow_start=False, wait_s=3.0)
            assert "sidecar_stopped" in exc.value.message
            assert time.monotonic() - started < 1.5, (
                "ensure entered after stop intent waited out "
                "the FAILED auto-recovery wait")
            started = time.monotonic()
            with pytest.raises(SidecarError) as exc:
                sup.start()
            assert "sidecar_stopped" in exc.value.message
            assert time.monotonic() - started < 1.5, (
                "start entered after stop intent queued "
                "instead of refusing promptly")
        finally:
            sup._lifecycle_lock.release()
            stopper.join(timeout=20.0)
        assert not stopper.is_alive()
        # Queued stop landed over the survivor: honest FAILED
        # cleanup truth, never a respawn beside it.
        assert sup.state is SupervisorState.FAILED
        stub.alive = False
        assert wait_until(
            lambda: sup._child is None, timeout_s=10.0), \
            sup.status()
        # Later lifecycle action still wins.
        assert sup.restart()["status"] == "ok"
        assert sup.status()["state"] == "running"
        assert sup.health()["status"] == "ok"
    finally:
        stub.alive = False
        sup.stop()


def test_plain_stop_queued_before_restart_does_not_kill_recovery():
    """Regression (67B): 63B-66B refuse callers entered after a
    plain stop intent whose kill still queues and status
    invites a manual restart (stopping +
    needs_manual_restart), but that restart -- entered after
    the intent, the later lifecycle action -- could win the
    lifecycle lock ahead of the queued stop, respawn, and
    report ok, only for the earlier queued stop to land
    next and kill the recovered child. Later action wins
    everywhere else (a stop landing while a restart is
    queued/spawning aborts it, 58B/61B); the queued stop
    must likewise stand down when a manual install blessed
    under its own stop generation already recovered. A
    fresh stop entered after the recovery still stops."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)
    release_queued_stop = threading.Event()

    class GatedLifecycleLock:
        """Real RLock, except the queued-stop thread's first
        acquire waits until the recovery restart completed:
        forces the restart-wins-the-lock ordering."""

        def __init__(self):
            self._inner = threading.RLock()
            self._gated = False

        def acquire(self, timeout=-1):
            if (threading.current_thread().name == "queued-stop"
                    and not self._gated):
                self._gated = True
                release_queued_stop.wait(timeout=15.0)
            if timeout == -1:
                return self._inner.acquire()
            return self._inner.acquire(timeout=timeout)

        def release(self):
            self._inner.release()

        def __enter__(self):
            self.acquire()
            return self

        def __exit__(self, *exc):
            self.release()

    try:
        sup.start()
        assert sup.health()["status"] == "ok"
        pid_before = sup.pid
        with sup._lock:
            generation_before = sup._stop_generation
        sup._lifecycle_lock = GatedLifecycleLock()  # type: ignore[assignment]
        stopper = threading.Thread(
            target=sup.stop, name="queued-stop")
        try:
            stopper.start()
            assert wait_until(
                lambda: sup._stop_generation
                != generation_before), "stop intent never landed"
            assert sup.status()["state"] == "stopping"
            # Manual recovery entered after the intent wins
            # the lock ahead of the queued kill.
            assert sup.restart()["status"] == "ok"
            pid_recovered = sup.pid
            assert pid_recovered not in (None, pid_before)
            assert sup.health()["status"] == "ok"
        finally:
            release_queued_stop.set()
            stopper.join(timeout=15.0)
        assert not stopper.is_alive()
        # The earlier queued stop must not kill the recovery
        # it predates.
        assert sup.state is SupervisorState.RUNNING, sup.status()
        assert sup.pid == pid_recovered
        assert sup.health()["status"] == "ok"
        assert sup.call("health", {})["status"] == "ok"
        # A fresh stop entered after the recovery still stops.
        sup.stop()
        assert sup.state is SupervisorState.STOPPED
    finally:
        release_queued_stop.set()
        sup.stop()


def test_emergency_stop_queued_before_restart_does_not_kill_recovery():
    """Regression (68B): 67B made a queued plain stop stand
    down when a manual restart entered after its intent won
    the lifecycle lock and recovered first, but the emergency
    twin still killed the recovery: emergency_stop latches
    first and its kill queues, status invites a manual
    restart, and a restart entered after the latch (the one
    caller allowed to clear it) could win the lock ahead of
    the queued kill, respawn, and report ok, only for the
    earlier queued emergency_stop to re-assert the latch and
    kill the recovered child. Later action wins everywhere
    else; the queued emergency stop must likewise stand
    down when a manual install blessed under its own latch
    generation already recovered. A fresh emergency stop
    entered after the recovery still latches and stops."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)
    release_queued_estop = threading.Event()

    class GatedLifecycleLock:
        """Real RLock, except the queued-estop thread's first
        acquire waits until the recovery restart completed:
        forces the restart-wins-the-lock ordering."""

        def __init__(self):
            self._inner = threading.RLock()
            self._gated = False

        def acquire(self, timeout=-1):
            if (threading.current_thread().name == "queued-estop"
                    and not self._gated):
                self._gated = True
                release_queued_estop.wait(timeout=15.0)
            if timeout == -1:
                return self._inner.acquire()
            return self._inner.acquire(timeout=timeout)

        def release(self):
            self._inner.release()

        def __enter__(self):
            self.acquire()
            return self

        def __exit__(self, *exc):
            self.release()

    try:
        sup.start()
        assert sup.health()["status"] == "ok"
        pid_before = sup.pid
        with sup._lock:
            generation_before = sup._emergency_generation
        sup._lifecycle_lock = GatedLifecycleLock()  # type: ignore[assignment]
        stopper = threading.Thread(
            target=sup.emergency_stop, name="queued-estop")
        try:
            stopper.start()
            assert wait_until(
                lambda: sup._emergency_generation
                != generation_before), "latch never landed"
            assert sup.emergency_stopped
            assert sup.status()["needs_manual_restart"]
            # Manual recovery entered after the latch wins
            # the lock ahead of the queued kill.
            assert sup.restart()["status"] == "ok"
            pid_recovered = sup.pid
            assert pid_recovered not in (None, pid_before)
            assert sup.health()["status"] == "ok"
        finally:
            release_queued_estop.set()
            stopper.join(timeout=15.0)
        assert not stopper.is_alive()
        # The earlier queued emergency stop must not latch
        # or kill the recovery it predates.
        assert not sup.emergency_stopped, sup.status()
        assert sup.state is SupervisorState.RUNNING, sup.status()
        assert sup.pid == pid_recovered
        assert sup.health()["status"] == "ok"
        assert sup.call("health", {})["status"] == "ok"
        # A fresh emergency stop entered after the recovery
        # still latches and stops.
        sup.emergency_stop()
        assert sup.emergency_stopped
        assert sup.state is SupervisorState.STOPPED
    finally:
        release_queued_estop.set()
        sup.stop()


def test_facade_queued_emergency_stop_stand_down_reports_not_latched(
        monkeypatch):
    """Regression (69B): 68B made a queued emergency stop stand
    down when a manual restart entered after its latch won the
    lifecycle lock and recovered first, but the facade report
    was not updated: emergency_stop_default_sidecar still
    returned latched=True beside state=running for a recovery
    it never latched or killed -- the global-stop trigger
    report claimed the sidecar was latched stopped while it
    was in fact running unlatched. The stand-down must report
    latched=False with the true running state; a fresh facade
    emergency stop entered after the recovery still latches
    and reports latched=True."""
    import threading

    from src.dual_engine import computer as computer_mod

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)
    monkeypatch.setattr(computer_mod, "_default_supervisor", sup)
    release_queued_estop = threading.Event()
    result: dict = {}

    class GatedLifecycleLock:
        """Real RLock, except the queued-estop thread's first
        acquire waits until the recovery restart completed:
        forces the restart-wins-the-lock ordering."""

        def __init__(self):
            self._inner = threading.RLock()
            self._gated = False

        def acquire(self, timeout=-1):
            if (threading.current_thread().name
                    == "queued-estop-facade"
                    and not self._gated):
                self._gated = True
                release_queued_estop.wait(timeout=15.0)
            if timeout == -1:
                return self._inner.acquire()
            return self._inner.acquire(timeout=timeout)

        def release(self):
            self._inner.release()

        def __enter__(self):
            self.acquire()
            return self

        def __exit__(self, *exc):
            self.release()

    def run_facade_estop():
        result.update(emergency_stop_default_sidecar())

    try:
        sup.start()
        assert sup.health()["status"] == "ok"
        pid_before = sup.pid
        with sup._lock:
            generation_before = sup._emergency_generation
        sup._lifecycle_lock = GatedLifecycleLock()  # type: ignore[assignment]
        stopper = threading.Thread(
            target=run_facade_estop, name="queued-estop-facade")
        try:
            stopper.start()
            assert wait_until(
                lambda: sup._emergency_generation
                != generation_before), "latch never landed"
            assert sup.emergency_stopped
            # Manual recovery entered after the latch wins
            # the lock ahead of the queued kill.
            assert sup.restart()["status"] == "ok"
            pid_recovered = sup.pid
            assert pid_recovered not in (None, pid_before)
            assert sup.health()["status"] == "ok"
        finally:
            release_queued_estop.set()
            stopper.join(timeout=15.0)
        assert not stopper.is_alive()
        # The queued facade stop stood down (68B): its report
        # must not claim a latch that never landed.
        assert not sup.emergency_stopped, sup.status()
        assert sup.state is SupervisorState.RUNNING, sup.status()
        assert sup.pid == pid_recovered
        assert result == {"latched": False, "state": "running"}, result
        # A fresh facade emergency stop entered after the
        # recovery still latches, stops, and reports so.
        assert emergency_stop_default_sidecar() == {
            "latched": True, "state": "stopped"}
        assert sup.emergency_stopped
        assert sup.state is SupervisorState.STOPPED
    finally:
        release_queued_estop.set()
        sup.stop()


def test_plain_stop_queued_before_first_start_not_resurrected():
    """Regression (70B): 64B refuses start() entered after a
    plain stop intent whose kill still queues, but only when
    a child was already installed (the fence keys on the
    installed child's stop blessing). Before the first
    install there is no blessing, so a stop queued ahead of
    the first start was invisible: start() entered after the
    intent queued, won the lifecycle lock ahead of the stop,
    spawned RUNNING, and the queued stop then stood down
    (67B blessing) -- the explicit stop was defeated and the
    sidecar resurrected past it, while status meanwhile read
    not_started + needs_manual_restart=False. The standing
    stop intent must refuse the later start (and ensure's
    lazy start) promptly and read stopping/manual-restart
    until the queued stop lands; a start after the stop has
    completed stays an explicit action."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)
    release_queued_stop = threading.Event()

    class GatedLifecycleLock:
        """Real RLock, except the queued-stop thread's first
        acquire waits until released: forces the later start
        to win the lock ahead of the queued stop."""

        def __init__(self):
            self._inner = threading.RLock()
            self._gated = False

        def acquire(self, timeout=-1):
            if (threading.current_thread().name
                    == "queued-stop-first"
                    and not self._gated):
                self._gated = True
                release_queued_stop.wait(timeout=15.0)
            if timeout == -1:
                return self._inner.acquire()
            return self._inner.acquire(timeout=timeout)

        def release(self):
            self._inner.release()

        def __enter__(self):
            self.acquire()
            return self

        def __exit__(self, *exc):
            self.release()

    try:
        assert sup.status()["state"] == "not_started"
        with sup._lock:
            generation_before = sup._stop_generation
        sup._lifecycle_lock = GatedLifecycleLock()  # type: ignore[assignment]
        stopper = threading.Thread(
            target=sup.stop, name="queued-stop-first")
        try:
            stopper.start()
            assert wait_until(
                lambda: sup._stop_generation
                != generation_before), "stop intent never landed"
            status = sup.status()
            assert status["state"] == "stopping", status
            assert status["needs_manual_restart"] is True, status
            started = time.monotonic()
            with pytest.raises(SidecarError) as exc:
                sup.start()
            assert "sidecar_stopped" in exc.value.message
            assert time.monotonic() - started < 4.0, (
                "start entered after stop intent queued "
                "instead of refusing promptly")
            with pytest.raises(SidecarError) as exc:
                sup.ensure_running(allow_start=True, wait_s=5.0)
            assert "sidecar_stopped" in exc.value.message
            assert sup.pid is None
        finally:
            release_queued_stop.set()
            stopper.join(timeout=15.0)
        assert not stopper.is_alive()
        assert sup.state is SupervisorState.STOPPED
        assert sup.pid is None
        # A start after the stop has completed stays an
        # explicit action; a fresh stop still stops.
        sup.start()
        assert sup.status()["state"] == "running"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert sup.state is SupervisorState.STOPPED
    finally:
        release_queued_stop.set()
        sup.stop()


def test_plain_stop_landed_before_first_start_not_lazy_resurrected():
    """Regression (71B): 70B fences a plain stop still queued
    before the first start, and 58B marks a spawn the stop
    aborted so ensure cannot lazily resurrect it -- but a plain
    stop that simply lands before any start was erased: status
    read not_started + needs_manual_restart=False again and
    ensure_running's lazy first start spawned RUNNING past the
    explicit stop, exactly the resurrection both fences exist
    to prevent. The landed stop must stand as stopped/manual-
    restart until an explicit start()/restart() recovers; a
    fresh stop after that recovery still stops."""
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)
    try:
        assert sup.status()["state"] == "not_started"
        sup.stop()
        status = sup.status()
        assert status["state"] == "stopped", status
        assert status["needs_manual_restart"] is True, status
        assert status["pid"] is None, status
        with pytest.raises(SidecarError) as exc:
            sup.ensure_running(allow_start=True, wait_s=5.0)
        assert "sidecar_stopped" in exc.value.message
        assert sup.pid is None
        # Explicit start is the manual recovery; a fresh stop
        # after it still stops and ensure stays refused.
        sup.start()
        assert sup.status()["state"] == "running"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert sup.state is SupervisorState.STOPPED
        with pytest.raises(SidecarError) as exc:
            sup.ensure_running(allow_start=True, wait_s=5.0)
        assert "sidecar_stopped" in exc.value.message
    finally:
        sup.stop()


def test_emergency_latch_refuses_queued_lifecycle_promptly():
    """Regression (72B): the lifecycle queue polls cancel, the
    global emergency stop (55B) and the plain-stop intent
    (61B) while start()/restart() wait behind a holder -- but
    not the local emergency latch. A latch landing while an
    entry queued (its kill queued behind the same holder)
    was ignored until the holder finished, only then
    refusing at the post-acquire fence; and a start()
    entered after the latch queued behind the kill instead
    of refusing at entry like call/ensure, so a manual
    restart winning the lock race could hand it ok over the
    recovered child. The latch is the later action for an
    entry queued before it, and start() is never the
    recovery from a standing latch: refuse promptly with
    the emergency reason, never spawn. A restart() entered
    after the latch stays the manual recovery."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)

    def run_async(fn):
        box = {}

        def caller():
            try:
                box["result"] = fn()
            except BaseException as exc:  # noqa: BLE001
                box["error"] = exc

        worker = threading.Thread(target=caller)
        worker.start()
        return worker, box

    try:
        sup.start()
        assert sup.health()["status"] == "ok"

        # Queued before the latch: holder keeps the lock, the
        # entry queues, emergency stop latches (its kill
        # queues behind the holder too); the queued entry
        # must refuse while the lock is still held.
        for fn in (sup.start, sup.restart):
            sup._lifecycle_lock.acquire()
            worker, box = run_async(fn)
            stopper = None
            try:
                time.sleep(0.5)  # queued behind the holder
                started = time.monotonic()
                stopper, _stop_box = run_async(
                    sup.emergency_stop)
                worker.join(timeout=5.0)
                assert not worker.is_alive(), (
                    "queued lifecycle entry ignored the "
                    "emergency latch")
                assert time.monotonic() - started < 4.0
            finally:
                sup._lifecycle_lock.release()
                worker.join(timeout=10.0)
                if stopper is not None:
                    stopper.join(timeout=10.0)
            assert isinstance(box.get("error"), SidecarError), box
            assert "sidecar_emergency_stopped" in (
                box["error"].message)
            assert sup.state is SupervisorState.STOPPED
            assert sup.emergency_stopped is True
            # Restart entered after the latch is the manual
            # recovery and still recovers.
            assert sup.restart()["status"] == "ok"
            assert sup.health()["status"] == "ok"

        # Start entered after the latch: refuse at entry,
        # never queue behind the kill.
        sup._lifecycle_lock.acquire()
        stopper, _stop_box = run_async(sup.emergency_stop)
        worker = None
        try:
            assert wait_until(lambda: sup.emergency_stopped), (
                "latch never landed")
            started = time.monotonic()
            worker, box = run_async(sup.start)
            worker.join(timeout=5.0)
            assert not worker.is_alive(), (
                "start entered after the latch queued "
                "instead of refusing at entry")
            assert time.monotonic() - started < 4.0
        finally:
            sup._lifecycle_lock.release()
            if worker is not None:
                worker.join(timeout=10.0)
            stopper.join(timeout=10.0)
        assert isinstance(box.get("error"), SidecarError), box
        assert "sidecar_emergency_stopped" in (
            box["error"].message)
        assert sup.state is SupervisorState.STOPPED
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        # A fresh emergency stop still latches and stops.
        assert sup.emergency_stop() is True
        assert sup.state is SupervisorState.STOPPED
        assert sup.emergency_stopped is True
    finally:
        sup.stop()


def test_plain_stop_queued_in_failed_refuses_start_entered_after_it():
    """Regression (73B): 64B refuses start() entered after a
    plain stop intent whose kill still queues, and 66B added
    the FAILED survivor-blocked face -- but plain FAILED
    (restart budget exhausted / failed first start, no
    survivor blocking) was in neither stop-pending state
    table. Status already read failed/manual-restart and
    ensure/call already refused promptly there, yet start()
    entered after the intent queued behind the holder
    instead of refusing: a restart entered after the same
    intent winning the lock race recovered RUNNING, the
    queued stop stood down (67B blessing), and the queued
    start then returned ok over the recovered child -- the
    exact hand-ok-past-a-standing-stop 72B closed for the
    emergency latch. A queued (not yet landed) stop intent
    must refuse the later start promptly in FAILED too;
    restart entered after the intent stays the recovery,
    and a start after the stop has landed keeps FAILED's
    own manual-restart truth."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=0,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=60.0)
    sup = SidecarSupervisor(config)
    release_stop = threading.Event()
    release_restart = threading.Event()

    class GatedLifecycleLock:
        """Real RLock, except the queued stop's acquire waits
        for release_stop and the queued restart's acquires
        wait for release_restart: forces the restart entered
        after the stop intent to win the lock ahead of the
        queued stop once the holder releases."""

        def __init__(self):
            self._inner = threading.RLock()

        def acquire(self, timeout=-1):
            name = threading.current_thread().name
            if name == "queued-stop-failed":
                release_stop.wait(timeout=15.0)
            elif name == "queued-restart-failed":
                release_restart.wait(timeout=15.0)
            if timeout == -1:
                return self._inner.acquire()
            return self._inner.acquire(timeout=timeout)

        def release(self):
            self._inner.release()

        def __enter__(self):
            self.acquire()
            return self

        def __exit__(self, *exc):
            self.release()

    def run_async(fn, name):
        box = {}

        def caller():
            try:
                box["result"] = fn()
            except BaseException as exc:  # noqa: BLE001
                box["error"] = exc

        worker = threading.Thread(target=caller, name=name)
        worker.start()
        return worker, box

    try:
        sup.start()
        assert sup.health()["status"] == "ok"
        sup.kill_child_for_test()
        assert wait_until(
            lambda: sup.state is SupervisorState.FAILED), (
            sup.status())
        assert "budget exhausted" in (
            sup.status()["last_error"] or "")

        sup._lifecycle_lock = GatedLifecycleLock()  # type: ignore[assignment]
        with sup._lock:
            generation_before = sup._stop_generation
        # Holder keeps the lifecycle lock; the plain stop
        # intent lands and its kill queues behind it.
        sup._lifecycle_lock.acquire()
        stopper = starter = restarter = None
        starter_box = restart_box = {}
        try:
            stopper, _stop_box = run_async(
                sup.stop, "queued-stop-failed")
            assert wait_until(
                lambda: sup._stop_generation
                != generation_before), "stop intent never landed"
            status = sup.status()
            assert status["state"] == "failed", status
            assert status["needs_manual_restart"] is True, status
            # Start entered after the queued intent: refuse
            # promptly while the holder still holds the lock,
            # never queue for an ok over a later recovery.
            started = time.monotonic()
            starter, starter_box = run_async(
                sup.start, "queued-start-failed")
            starter.join(timeout=5.0)
            assert not starter.is_alive(), (
                "start entered after queued stop intent in "
                "FAILED queued instead of refusing promptly")
            assert time.monotonic() - started < 4.0
            # Restart entered after the same intent is the
            # manual recovery: it queues, then wins ahead of
            # the queued stop once the holder releases.
            restarter, restart_box = run_async(
                sup.restart, "queued-restart-failed")
            time.sleep(0.5)  # queued behind the holder
        finally:
            release_restart.set()
            sup._lifecycle_lock.release()
            if restarter is not None:
                restarter.join(timeout=15.0)
            release_stop.set()
            if stopper is not None:
                stopper.join(timeout=15.0)
            if starter is not None:
                starter.join(timeout=10.0)
        assert isinstance(
            starter_box.get("error"), SidecarError), starter_box
        assert "sidecar_stopped" in starter_box["error"].message
        assert restart_box.get("result", {}).get(
            "status") == "ok", restart_box
        # The queued stop stood down to the later recovery
        # (67B); the recovered child serves.
        assert sup.status()["state"] == "running", sup.status()
        assert sup.health()["status"] == "ok"
        # A fresh stop still stops.
        sup.stop()
        assert sup.state is SupervisorState.STOPPED
    finally:
        release_restart.set()
        release_stop.set()
        sup.stop()


def test_health_handshake_delivery_estop_fence(monkeypatch):
    """Regression (74B): health()/handshake() abandon their
    bounded wait promptly under an emergency stop (56B/61B)
    and fence plain stop then cancel at delivery (61B/43B),
    but the delivery segment itself never re-checked the
    emergency latch or the global stop. A latch landing as
    the bounded call returned (its kill still queued behind
    a lifecycle holder, child still RUNNING) was still
    handed a healthy verdict, and a global stop landing in
    the same segment likewise -- while call()'s superseded
    fence, ensure_running's delivery fence and restart()'s
    final fence all re-check the estop before delivering.
    The control-plane delivery fence must refuse with the
    emergency reason (global first, then latch, then plain
    stop, then cancel, as everywhere)."""
    from src.dual_engine.supervisor import _Child

    global_active = [False]
    sup = SidecarSupervisor(
        SidecarConfig(request_timeout_s=2.0),
        global_estop_check=lambda: global_active[0])

    class StubProc:
        pid = 999996

        def poll(self):
            return None

    child = _Child(proc=StubProc(), token="<redacted>")  # type: ignore[arg-type]
    sup._child = child
    sup._state = SupervisorState.RUNNING

    def bounded_then_latch(*args, **kwargs):
        # Latch lands as the bounded call returns; its kill
        # still queues, so the child stands RUNNING.
        sup._latch_emergency_stop()
        return {"status": "ok"}

    monkeypatch.setattr(sup, "_run_bounded", bounded_then_latch)
    with pytest.raises(SidecarError) as health_exc:
        sup.health()
    assert "sidecar_emergency_stopped" in health_exc.value.message
    with sup._lock:
        sup._emergency_stopped = False
    with pytest.raises(SidecarError) as handshake_exc:
        sup.handshake()
    assert "sidecar_emergency_stopped" in (
        handshake_exc.value.message)
    with sup._lock:
        sup._emergency_stopped = False

    def bounded_then_global(*args, **kwargs):
        # Global stop lands in the same return segment; it
        # neither latches nor kills here, so clearing it
        # serves again (call/ensure twin).
        global_active[0] = True
        return {"status": "ok"}

    monkeypatch.setattr(sup, "_run_bounded", bounded_then_global)
    with pytest.raises(SidecarError) as global_exc:
        sup.health()
    assert "global emergency stop" in global_exc.value.message
    global_active[0] = False
    assert sup.emergency_stopped is False

    def bounded_clean(*args, **kwargs):
        return {"status": "ok"}

    monkeypatch.setattr(sup, "_run_bounded", bounded_clean)
    assert sup.health() == {"status": "ok"}
    assert sup.handshake() == {"status": "ok"}


def test_start_delivery_fence_cancel_estop_plain_stop():
    """Regression (75B): start() fences cancel/global/plain stop
    while queued (54B/55B/58B) and _start_locked fences estop/
    plain stop at its completion segment, but start() itself
    delivered ok with no delivery fence after _start_locked
    returned. A cancel landing during the spawn (the queued
    fence's own comment promises delivery is abandoned, child
    stays up) was still reported a successful start, and an
    emergency latch / plain-stop intent landing in the return
    segment (kill still queued behind this lifecycle holder,
    child RUNNING) likewise -- restart()'s final fence (43B)
    and health/handshake delivery (74B) already re-check all
    three. Estop first (latch-stop here), then plain stop
    (stop here), then cancel (only delivery abandoned)."""
    import threading

    from src.dual_engine.client import SidecarCancelled

    # Cancel during spawn: delivery abandoned, child stays up.
    sup = SidecarSupervisor(FAST)
    cancel = threading.Event()
    real_start_locked = sup._start_locked

    def start_then_cancel():
        real_start_locked()
        cancel.set()

    sup._start_locked = start_then_cancel  # type: ignore[method-assign]
    try:
        with pytest.raises(SidecarCancelled):
            sup.start(cancel_event=cancel)
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()

    # Emergency latch in the return segment: latch-stop here,
    # never deliver ok over the condemned child.
    sup = SidecarSupervisor(FAST)
    real_start_locked = sup._start_locked

    def start_then_latch():
        real_start_locked()
        sup._latch_emergency_stop()

    sup._start_locked = start_then_latch  # type: ignore[method-assign]
    try:
        with pytest.raises(SidecarError) as estop_exc:
            sup.start()
        assert "sidecar_emergency_stopped" in estop_exc.value.message
        assert sup.emergency_stopped is True
        assert sup.state is SupervisorState.STOPPED
    finally:
        sup.stop()

    # Plain-stop intent in the return segment: stop here,
    # without the emergency latch.
    sup = SidecarSupervisor(FAST)
    real_start_locked = sup._start_locked

    def start_then_stop_intent():
        real_start_locked()
        with sup._lock:
            sup._stop_generation += 1
            sup._queued_stop_generation = sup._stop_generation

    sup._start_locked = start_then_stop_intent  # type: ignore[method-assign]
    try:
        with pytest.raises(SidecarError) as stop_exc:
            sup.start()
        assert "sidecar_stopped" in stop_exc.value.message
        assert sup.emergency_stopped is False
        assert sup.state is SupervisorState.STOPPED
    finally:
        sup.stop()


def test_monitor_respawn_install_stop_not_overwritten():
    """Regression (76B): the monitor respawn computed its stale
    verdict, installed the fresh child, captured descendants and
    only then set RUNNING -- all outside one atomic segment, and
    the monitor holds no lifecycle lock. A plain stop completing
    in that install segment (kill snapshot already taken, fresh
    child killed, STOPPED landed, stop() returned) was then
    overwritten by the monitor's RUNNING: internal state running
    over no child, monitor exited, status stopping forever,
    ensure/start refusing a recovery nobody owned. The install
    decision, child install and RUNNING must land atomically
    under the lock (stale rechecked there), so a stop landing
    in the segment either fences the install (fresh child
    killed, never installed) or stops the installed child --
    never gets overwritten after it returned."""
    sup = SidecarSupervisor(FAST)
    sup.start()
    armed = [False]
    fired = [False]
    real_capture = sup._capture_descendants

    def capture_then_stop(proc):
        real_capture(proc)
        if armed[0] and not fired[0]:
            fired[0] = True
            # Explicit stop completes inside the respawn
            # install segment, as a concurrent stop thread
            # (which needs no lock the monitor holds) can.
            sup.stop()
            assert sup._state is SupervisorState.STOPPED

    sup._capture_descendants = capture_then_stop  # type: ignore[method-assign]
    try:
        armed[0] = True
        sup.kill_child_for_test()
        assert wait_until(lambda: fired[0], timeout_s=15.0)
        # Give the monitor its chance to overwrite the stop.
        time.sleep(0.5)
        assert sup._state is SupervisorState.STOPPED
        status = sup.status()
        assert status["state"] == "stopped"
        assert status["pid"] is None
        assert sup.is_fully_stopped()
        # Explicit start is the manual recovery and serves.
        sup.start()
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


def test_monitor_respawn_install_global_estop_fence():
    """Regression (77B): 52B pauses monitor respawn under a
    global emergency stop landing before/during the spawn
    (global_stale rechecked before install) and 76B made the
    install atomic against a plain stop / local latch landing
    in the install segment -- both of those have a queued kill
    actor that stops the installed child. A global stop is
    only a flag: landing in the post-install segment
    (notify/capture, after the global_stale verdict) it left
    the fresh respawn child RUNNING under the stop forever,
    the monitor's health probe calling the client directly
    with no global fence. The respawn must fence the global
    stop after install too: kill/uninstall the fresh child,
    refund the budget and pause the same bounded recovery
    until the stop clears, exactly as the pre-install
    global_stale branch does."""
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=30.0)
    active = [False]
    sup = SidecarSupervisor(
        config, global_estop_check=lambda: active[0])
    sup.start()
    old_pid = sup.pid
    armed = [False]
    fired = [False]
    real_capture = sup._capture_descendants

    def capture_then_global_estop(proc):
        real_capture(proc)
        child = sup._child
        if (armed[0] and not fired[0] and child is not None
                and proc is child.proc and proc.pid != old_pid):
            fired[0] = True
            # Global stop lands in the respawn post-install
            # segment, after the pre-install global verdict.
            active[0] = True

    sup._capture_descendants = capture_then_global_estop  # type: ignore[method-assign]
    try:
        armed[0] = True
        sup.kill_child_for_test()
        assert wait_until(lambda: fired[0], timeout_s=15.0)
        # Give the monitor its chance to fence the install.
        time.sleep(0.5)
        assert sup.pid is None
        assert sup.status()["state"] == "restarting"
        assert sup.status()["restarts_in_window"] == 0
        assert sup.status()["needs_manual_restart"] is False
        with pytest.raises(SidecarError) as exc:
            sup.ensure_running(allow_start=False, wait_s=10.0)
        assert "sidecar_emergency_stopped" in exc.value.message
        # Clearing the stop resumes the same bounded recovery.
        active[0] = False
        sup.ensure_running(allow_start=False, wait_s=15.0)
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid not in (None, old_pid)
        assert sup.health()["status"] == "ok"
    finally:
        active[0] = False
        sup.stop()


def test_delivery_crash_fence_start_restart_ensure():
    """Regression (78B): start()/restart() fence a crash at
    their completion/superseded segment and ensure_running
    polls the child in its RUNNING delivery lock segment --
    but all three then run the estop/plain-stop/cancel
    delivery segment and deliver ok with no final live-child
    recheck. A crash landing in that segment was reported a
    successful start/restart/ensure over a corpse (health
    failing immediately after, monitor still in backoff),
    exactly what the completion fences exist to refuse.
    Delivery must recheck the live child last: start/restart
    fail closed retryable, ensure keeps waiting out the
    monitor's bounded recovery instead of returning."""
    # start(): crash in the delivery segment after
    # _start_locked's completion fence already passed.
    sup = SidecarSupervisor(FAST)
    real_start_locked = sup._start_locked
    armed = [False]
    real_spawn_stop = sup._spawn_stop_requested

    def start_then_arm():
        real_start_locked()
        armed[0] = True

    def spawn_stop_then_crash():
        result = real_spawn_stop()
        if armed[0]:
            armed[0] = False
            sup.kill_child_for_test()
        return result

    sup._start_locked = start_then_arm  # type: ignore[method-assign]
    sup._spawn_stop_requested = spawn_stop_then_crash  # type: ignore[method-assign]
    try:
        with pytest.raises(SidecarError) as start_exc:
            sup.start()
        assert "superseded" in start_exc.value.message
        # Monitor recovery still owns the crash: ensure waits
        # it out and the recovered child serves.
        sup._spawn_stop_requested = real_spawn_stop  # type: ignore[method-assign]
        sup.ensure_running(allow_start=False, wait_s=15.0)
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()

    # restart(): crash in the final fence segment after the
    # superseded check already passed.
    sup = SidecarSupervisor(FAST)
    sup.start()
    real_health = sup.health
    armed = [False]
    real_spawn_stop = sup._spawn_stop_requested

    def health_then_arm(cancel_event=None):
        result = real_health(cancel_event=cancel_event)
        armed[0] = True
        return result

    def spawn_stop_then_crash_restart():
        result = real_spawn_stop()
        if armed[0]:
            armed[0] = False
            sup.kill_child_for_test()
        return result

    sup.health = health_then_arm  # type: ignore[method-assign]
    sup._spawn_stop_requested = spawn_stop_then_crash_restart  # type: ignore[method-assign]
    try:
        with pytest.raises(SidecarError) as restart_exc:
            sup.restart()
        assert "superseded" in restart_exc.value.message
        sup.health = real_health  # type: ignore[method-assign]
        sup._spawn_stop_requested = real_spawn_stop  # type: ignore[method-assign]
        sup.ensure_running(allow_start=False, wait_s=15.0)
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()

    # ensure_running(): crash in the delivery lock segment
    # after the child poll already passed; ensure must keep
    # waiting for the respawn, not return over the corpse.
    sup = SidecarSupervisor(FAST)
    sup.start()
    old_pid = sup.pid
    real_raise_ensure = sup._raise_if_ensure_stop
    fired = [False]
    ensure_calls = [0]

    def ensure_stop_then_crash(captured_generation):
        real_raise_ensure(captured_generation)
        ensure_calls[0] += 1
        # First call is the loop-top fence; the second is the
        # RUNNING delivery segment, after the child poll.
        if ensure_calls[0] == 2 and not fired[0]:
            fired[0] = True
            sup.kill_child_for_test()

    sup._raise_if_ensure_stop = ensure_stop_then_crash  # type: ignore[method-assign]
    try:
        sup.ensure_running(allow_start=False, wait_s=15.0)
        assert fired[0] is True
        assert sup.pid not in (None, old_pid)
        assert sup.state is SupervisorState.RUNNING
        sup._raise_if_ensure_stop = real_raise_ensure  # type: ignore[method-assign]
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()


@pytest.mark.skipif(os.name != "posix", reason="descendant capture is POSIX")
def test_descendant_capture_prunes_dead_keeps_live_setsid(tmp_path):
    """Regression (79B): _capture_descendants only ever added to
    proc._descendants. A long-lived sidecar that spawns short-lived
    descendants (computer actions) accumulated every dead
    (pid, starttime) forever, and every kill/shutdown/reap
    aliveness check re-read /proc for the whole dead set. Capture
    must prune entries proven dead by its own /proc scan (gone,
    zombie, or starttime mismatch = pid reused) while keeping a
    live setsid grandchild captured for the shutdown sweep."""
    import json as _json

    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import {spawn} from "node:child_process";\n'
        'import * as fs from "node:fs";\n'
        'const short = spawn(process.execPath,'
        ' ["-e", "setTimeout(()=>{},1500)"],'
        ' {stdio: "ignore"});\n'
        'const long = spawn(process.execPath,'
        ' ["-e", "setTimeout(()=>{},60000)"],'
        ' {stdio: "ignore", detached: true});\n'
        'long.unref();\n'
        'fs.writeFileSync(new URL("./gc.pids", import.meta.url),'
        ' "short " + short.pid + "\\nlong " + long.pid + "\\n");\n'
        f'await import({_json.dumps(real_entry.as_uri())});\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=10.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        backoff_base_s=0.1, backoff_max_s=1.0,
        health_probe_interval_s=0.2, health_probe_timeout_s=2.0))
    pids: dict[str, int] = {}
    try:
        sup.start()
        assert sup.health()["status"] == "ok"
        pids = {
            name: int(pid)
            for name, pid in (
                line.split()
                for line in (entry_dir / "gc.pids").read_text(
                    encoding="utf-8").splitlines() if line.strip())
        }
        assert set(pids) == {"short", "long"}, pids

        def captured_pids() -> set[int]:
            with sup._lock:
                child = sup._child
            assert child is not None
            return {pid for pid, _start in
                    sup._descendant_snapshot(child.proc)}

        # Both descendants are captured while they live.
        assert wait_until(
            lambda: {pids["short"], pids["long"]} <= captured_pids(),
            timeout_s=5.0), captured_pids()
        # The short-lived grandchild exits; later monitor captures
        # prune its dead entry instead of accumulating it forever,
        # while the live setsid grandchild stays captured.
        assert wait_until(
            lambda: not _pid_alive(pids["short"]), timeout_s=5.0)
        assert wait_until(
            lambda: captured_pids() == {pids["long"]},
            timeout_s=5.0), captured_pids()
        assert sup.health()["status"] == "ok"
        # The kept live setsid grandchild is still swept on stop.
        sup.stop()
        assert wait_until(
            lambda: not _pid_alive(pids["long"]), timeout_s=5.0), \
            "shutdown left the live setsid grandchild"
    finally:
        sup.stop()
        for gc_pid in pids.values():
            if _pid_alive(gc_pid):
                os.kill(gc_pid, signal.SIGKILL)


def test_shutdown_rpc_hang_hard_bounded_stop_and_estop_escalate():
    """Regression (80B): health/handshake/decision calls and
    the spawn handshake all abandon a client hung past its
    deadline (29B/30B/57B), but _shutdown_child called the
    client directly and trusted the socket deadline alone.
    A wedged shutdown RPC held the lifecycle lock forever:
    plain stop never returned, the queued emergency kill
    behind it never ran, and the 59B escalation poll after
    the RPC was unreachable. The RPC must be hard-bounded
    (rpc_timeout + grace, circuit-broken per child) and
    abandon promptly under the emergency latch, falling
    through to the pipe-close / signal sweep that kills
    the real child."""
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=1.0,
        request_timeout_s=5.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=30.0)
    sup = SidecarSupervisor(config)
    sup.start()
    release = threading.Event()
    entered = threading.Event()
    stop_done = threading.Event()
    estop_done = threading.Event()
    try:
        assert sup.health()["status"] == "ok"
        child = sup._child
        assert child is not None
        assert child.client is not None

        def hung_shutdown(method, params, timeout_s=None, **kwargs):
            entered.set()
            release.wait(30.0)
            return {}

        child.client.call = hung_shutdown  # type: ignore[method-assign]

        def do_stop():
            sup.stop()
            stop_done.set()

        def do_estop():
            sup.emergency_stop()
            estop_done.set()

        stop_thread = threading.Thread(target=do_stop, daemon=True)
        stop_thread.start()
        assert entered.wait(5.0), "shutdown RPC never entered"
        # Emergency stop latches first, its kill queues behind
        # the lifecycle holder stuck in the hung RPC.
        estop_thread = threading.Thread(target=do_estop, daemon=True)
        estop_thread.start()
        assert stop_done.wait(8.0), (
            "stop held forever by a hung shutdown RPC")
        assert estop_done.wait(8.0), (
            "emergency stop never landed behind the hung RPC")
        assert sup.emergency_stopped is True
        assert sup.state is SupervisorState.STOPPED
        # 90B truth: the abandoned shutdown-RPC thread still
        # holds the dead child, so not fully stopped until it
        # actually finishes.
        assert not sup.is_fully_stopped()
        # The lifecycle is not wedged: manual restart recovers.
        release.set()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
    finally:
        release.set()
        sup.stop()


@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_dead_survivor_live_grandchild_not_hidden_or_dropped(tmp_path):
    """Regression (81B): survivor aliveness had two truths. The
    reap paths and is_fully_stopped are process-group/descendant
    aware, but status() orphaned_pids and _stop_locked's
    early-return / survivor retention were poll-only. A kill
    survivor whose own process died while its captured setsid
    grandchild still lived was hidden from status (running,
    orphaned=[], needs_manual_restart=False beside a live
    orphan), dropped from _survivors by a failed stop (the
    cleanup monitor then landed STOPPED over it), and a plain
    stop() in STOPPED returned success without sweeping it.
    One group-aware truth everywhere."""
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    class StubProc:
        pid = 999990
        stdin = None
        returncode = None

        def __init__(self):
            self.alive = True

        def poll(self):
            return None if self.alive else 0

        def wait(self, timeout=None):
            if self.alive:
                raise subprocess.TimeoutExpired("node", timeout)
            return 0

        def terminate(self):
            pass

        def kill(self):
            pass  # unkillable main survivor (D-state model)

    def make_dead_survivor(tag):
        pid_file = tmp_path / f"gc-{tag}.pid"
        script = (
            "import subprocess, sys, time\n"
            "gc = subprocess.Popen(\n"
            "    [sys.executable, '-c', 'import time; time.sleep(60)'],\n"
            "    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,\n"
            "    stderr=subprocess.DEVNULL, start_new_session=True)\n"
            f"open({str(pid_file)!r}, 'w').write(str(gc.pid))\n"
            "time.sleep(60)\n"
        )
        proc = subprocess.Popen(
            [sys.executable, "-c", script],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True)
        assert wait_until(pid_file.exists, timeout_s=5.0)
        gc_pid = int(pid_file.read_text(encoding="utf-8"))
        sup._capture_descendants(proc)
        assert gc_pid in {
            pid for pid, _start in sup._descendant_snapshot(proc)}
        # The survivor's own process dies; the setsid grandchild
        # it spawned is still alive and captured.
        proc.kill()
        proc.wait(timeout=5)
        assert proc.poll() is not None
        assert _pid_alive(gc_pid)
        assert sup._process_group_alive(proc)
        return proc, gc_pid

    sup = SidecarSupervisor(SidecarConfig(
        shutdown_grace_s=0.01, health_probe_interval_s=0.2))
    stub = StubProc()
    gc_pids = []
    try:
        survivor, gc_pid = make_dead_survivor("a")
        gc_pids.append(gc_pid)
        sup._child = _Child(proc=stub, token="x" * 64)  # type: ignore[arg-type]
        sup._survivors = [_Child(proc=survivor, token="y" * 64)]
        sup._state = SupervisorState.RUNNING
        sup._ever_started = True
        # Status must not dress the live orphan up as healthy.
        status = sup.status()
        assert status["orphaned_pids"] == [survivor.pid], status
        assert status["needs_manual_restart"] is True, status
        assert status["survivor_auto_recovery"] is False, status
        # A failed emergency stop (unkillable main child, modelled
        # as in the D-state tests) must retain the dead-proc /
        # live-grandchild survivor for the cleanup monitor, not
        # drop it from _survivors by poll alone.
        sup._kill_child = lambda *args, **kwargs: False  # type: ignore[method-assign]
        try:
            assert sup.emergency_stop() is True
        finally:
            del sup._kill_child
        assert sup.state is SupervisorState.FAILED, sup.status()
        assert [c.proc.pid for c in sup._survivors] == [survivor.pid]
        assert sup.status()["orphaned_pids"] == [survivor.pid]
        # Once the main survivor dies, the cleanup monitor sweeps
        # the retained grandchild and lands honest STOPPED.
        stub.alive = False
        assert wait_until(
            lambda: sup.state is SupervisorState.STOPPED
            and not _pid_alive(gc_pid) and sup.is_fully_stopped(),
            timeout_s=10.0), sup.status()
        assert sup._survivors == []
        # Plain stop in STOPPED beside a dead-proc / live-
        # grandchild survivor must sweep it, not return success
        # over the orphan.
        survivor2, gc2_pid = make_dead_survivor("b")
        gc_pids.append(gc2_pid)
        sup._survivors = [_Child(proc=survivor2, token="z" * 64)]
        sup.stop()
        # Zombie is proven dead to the supervisor (85B capture
        # refresh returns as soon as the sweep lands); give
        # init a bounded moment to reap it before kill(pid, 0)
        # can tell gone from zombie.
        assert wait_until(
            lambda: not _pid_alive(gc2_pid), timeout_s=5.0), (
            "stop() left the grandchild")
        assert sup._survivors == []
        assert sup.status()["orphaned_pids"] == []
        assert sup.is_fully_stopped()
    finally:
        stub.alive = False
        for gc_pid in gc_pids:
            if _pid_alive(gc_pid):
                os.kill(gc_pid, signal.SIGKILL)


@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_shutdown_grace_captures_descendant_spawned_during_drain(tmp_path):
    """Regression (82B): descendant capture runs throughout the
    spawn and node-verify bounded waits, because a setsid
    grandchild can only be recorded while the ppid chain exists.
    The graceful shutdown wait was the remaining bounded wait
    without it: _shutdown_child captured once at entry, so a
    descendant spawned during the drain grace (an in-flight
    computer action) and left behind when the child exited was
    never captured, the group sweep could not see it, and
    shutdown reported clean over a live orphan. Capture must
    run throughout the shutdown wait, like the spawn/verify
    waits, and the sweep must kill what it recorded."""
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    pid_file = tmp_path / "gc.pid"
    script = (
        "import subprocess, sys, time\n"
        "time.sleep(0.6)\n"
        "gc = subprocess.Popen(\n"
        "    [sys.executable, '-c', 'import time; time.sleep(60)'],\n"
        "    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,\n"
        "    stderr=subprocess.DEVNULL, start_new_session=True)\n"
        f"open({str(pid_file)!r}, 'w').write(str(gc.pid))\n"
        "time.sleep(1.2)\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", script],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, start_new_session=True)
    sup = SidecarSupervisor(SidecarConfig(
        shutdown_grace_s=5.0, health_probe_interval_s=30.0))
    gc_pid = None
    try:
        # Shutdown starts before the grandchild exists, so the
        # entry capture cannot record it; only capture during
        # the drain grace can.
        assert sup._shutdown_child(
            _Child(proc=proc, token="x" * 64)) is True
        assert proc.poll() is not None
        gc_pid = int(pid_file.read_text(encoding="utf-8"))
        assert wait_until(
            lambda: not _pid_alive(gc_pid), timeout_s=5.0), (
            "shutdown reported clean over a setsid grandchild "
            "spawned during the drain grace")
    finally:
        if gc_pid is None and pid_file.exists():
            gc_pid = int(pid_file.read_text(encoding="utf-8"))
        if gc_pid is not None and _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)


@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_respawn_spawn_failure_dead_child_live_grandchild_blocks(tmp_path):
    """Regression (83B): survivor aliveness is group/descendant
    aware everywhere since 81B (status, stop, reap), but the
    monitor respawn's spawn-failure verdict was still poll-only.
    A respawn that failed after spawning a setsid grandchild --
    the failed child itself dead, the captured grandchild
    surviving the containment kill (unkillable/D-state model) --
    read as no survivor, so the monitor kept respawning beside
    the live orphan (and an estop/stop abort would refund and
    pause, then respawn beside it after the clear) instead of
    landing survivor-blocked FAILED for the monitor reap. The
    spawn containment's install-vs-append choice was poll-only
    the same way, overwriting a dead-proc / live-grandchild
    reported survivor instead of tracking the new one beside it.
    One group-aware truth on the spawn-failure path too."""
    import json as _json

    count_file = tmp_path / "spawns.txt"
    pid_file = tmp_path / "gc-pids.txt"
    fake_entry = tmp_path / "fake-entry.js"
    fake_entry.write_text(
        "const {spawn} = require('child_process');\n"
        "const fs = require('fs');\n"
        f"fs.appendFileSync({_json.dumps(str(count_file))}, 'x');\n"
        "const gc = spawn(process.execPath,\n"
        "  ['-e', 'setTimeout(() => {}, 60000)'],\n"
        "  {detached: true, stdio: 'ignore'});\n"
        "gc.unref();\n"
        f"fs.appendFileSync({_json.dumps(str(pid_file))},"
        "  String(gc.pid) + '\\n');\n"
        "setTimeout(() => process.exit(1), 400);\n",
        encoding="utf-8")
    base = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.05,
        backoff_max_s=0.2, health_probe_interval_s=0.2,
        health_probe_timeout_s=2.0)
    sup = SidecarSupervisor(base)
    sup.start()
    gc_pids = []
    try:
        old_pid = sup.pid
        assert old_pid is not None
        # Respawn attempts run the failing entry; its containment
        # kill cannot kill the setsid grandchild (D-state model:
        # the kill is attempted, the grandchild survives it).
        sup._config = SidecarConfig(
            startup_timeout_s=10.0, shutdown_grace_s=3.0,
            request_timeout_s=5.0, max_restarts=5,
            restart_window_s=30.0, backoff_base_s=0.05,
            backoff_max_s=0.2, health_probe_interval_s=0.2,
            health_probe_timeout_s=2.0, server_entry=fake_entry)

        def unkillable_grandchild(child, wait_s=5.0):
            if child.proc.poll() is None:
                child.proc.kill()
                child.proc.wait(timeout=5)
            return False

        sup._kill_child = unkillable_grandchild  # type: ignore[method-assign]
        os.kill(old_pid, signal.SIGKILL)
        assert wait_until(
            lambda: count_file.exists()
            and len(count_file.read_text(encoding="utf-8")) >= 1,
            timeout_s=15.0), sup.status()
        # Give an erroneous retry loop room to respawn beside the
        # orphan; a survivor-blocked recovery spawns no more.
        time.sleep(1.5)
        spawns = len(count_file.read_text(encoding="utf-8"))
        gc_pids = [int(line) for line in
                   pid_file.read_text(encoding="utf-8").splitlines()
                   if line.strip()]
        assert spawns == 1, (
            f"monitor respawned {spawns} times beside a live "
            f"setsid grandchild of the failed respawn: "
            f"{sup.status()}")
        assert sup.state is SupervisorState.FAILED, sup.status()
        assert gc_pids
        assert _pid_alive(gc_pids[0])
        status = sup.status()
        assert status["survivor_auto_recovery"] is True, status
        assert status["needs_manual_restart"] is False, status
        assert "did not die" in (status["last_error"] or ""), status
        # Once the grandchild is killable again the monitor reaps
        # it and resumes the same bounded recovery to a healthy
        # real child; no orphan is left beside it.
        sup._config = base
        del sup._kill_child
        assert wait_until(
            lambda: sup.state is SupervisorState.RUNNING
            and not _pid_alive(gc_pids[0]),
            timeout_s=20.0), sup.status()
        assert sup.health()["status"] == "ok"
        assert sup.pid not in (None, old_pid)
    finally:
        if "_kill_child" in sup.__dict__:
            del sup._kill_child
        sup._config = base
        sup.stop()
        if pid_file.exists():
            gc_pids = [int(line) for line in
                       pid_file.read_text(
                           encoding="utf-8").splitlines()
                       if line.strip()]
        for gc_pid in gc_pids:
            if _pid_alive(gc_pid):
                os.kill(gc_pid, signal.SIGKILL)


@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_verify_survivor_grandchild_blocks_spawn_and_is_reaped(tmp_path):
    """Regression (84B): every _verify_node kill path ignored the
    kill result and never registered a survivor, unlike the
    spawn containment (83B). A fake runtime that spawned a
    setsid grandchild and exited cleanly with a valid version
    line passed verify when the post-exit sweep could not kill
    the grandchild (unkillable/D-state model): start() then
    spawned the real child beside the live orphan, which stood
    in neither _child nor _survivors, so status/is_fully_stopped
    reported clean and no cleanup monitor could ever reap it.
    The verify survivor must be tracked like any kill survivor
    and verify must fail closed instead of spawning beside it;
    once killable again the cleanup monitor reaps it and a
    manual restart recovers to a healthy real child."""
    node = shutil.which("node")
    assert node is not None
    gc_pid_file = tmp_path / "gc-pids.txt"
    fake = tmp_path / "fakenode"
    fake.write_text(
        f"#!{node}\n"
        'const {spawn} = require("node:child_process");\n'
        'const fs = require("node:fs");\n'
        'const gc = spawn(process.execPath,'
        ' ["-e", "setTimeout(()=>{},60000)"],'
        ' {stdio: "ignore", detached: true});\n'
        'gc.unref();\n'
        f'fs.appendFileSync({str(gc_pid_file)!r},'
        ' String(gc.pid) + "\\n");\n'
        'console.log("v24.24.0");\n'
        'setTimeout(() => process.exit(0), 800);\n',
        encoding="utf-8")
    fake.chmod(0o755)
    sup = SidecarSupervisor(SidecarConfig(
        node_executable=str(fake), startup_timeout_s=10.0,
        shutdown_grace_s=3.0, request_timeout_s=5.0,
        health_probe_interval_s=0.2,
        health_probe_timeout_s=2.0))
    gc_pids = []

    def unkillable_grandchild(child, wait_s=5.0):
        if child.proc.poll() is None:
            child.proc.kill()
            child.proc.wait(timeout=5)
        return False

    sup._kill_child = unkillable_grandchild  # type: ignore[method-assign]
    try:
        with pytest.raises(SidecarError) as exc:
            sup.start()
        assert "did not die" in exc.value.message, exc.value.message
        gc_pids = [int(line) for line in
                   gc_pid_file.read_text(
                       encoding="utf-8").splitlines()
                   if line.strip()]
        # Verify failed closed: no spawn ran beside the orphan
        # (a spawn would run the fake runtime a second time and
        # leave a second grandchild).
        assert len(gc_pids) == 1, gc_pids
        assert _pid_alive(gc_pids[0])
        assert sup.state is SupervisorState.FAILED, sup.status()
        assert not sup.is_fully_stopped(), sup.status()
        status = sup.status()
        assert status["needs_manual_restart"] is True, status
        assert "did not die" in (status["last_error"] or ""), status
        # Once the grandchild is killable again the cleanup
        # monitor reaps it on its own; no orphan is left and a
        # manual restart recovers to a healthy real child.
        del sup._kill_child
        sup._config = FAST
        assert wait_until(
            lambda: not _pid_alive(gc_pids[0])
            and sup.is_fully_stopped(),
            timeout_s=20.0), sup.status()
        sup.restart()
        assert sup.state is SupervisorState.RUNNING, sup.status()
        assert sup.health()["status"] == "ok"
    finally:
        if "_kill_child" in sup.__dict__:
            del sup._kill_child
        sup._config = FAST
        sup.stop()
        if gc_pid_file.exists():
            gc_pids = [int(line) for line in
                       gc_pid_file.read_text(
                           encoding="utf-8").splitlines()
                       if line.strip()]
        for gc_pid in gc_pids:
            if _pid_alive(gc_pid):
                os.kill(gc_pid, signal.SIGKILL)


@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_captured_grandchild_respawn_after_child_death_swept(tmp_path):
    """Regression (85B): descendant capture walked the ppid chain
    from the child pid only. A captured setsid grandchild that
    spawned its own setsid descendant after the child died --
    the crash-to-sweep window, the shutdown SIGTERM window, a
    survivor-reap interval -- was invisible to the kill-entry
    capture (the great-grandchild's ppid chain no longer runs
    through the dead child), so the sweep killed the grandchild,
    reported clean, and respawn / cleanup-STOPPED landed beside
    the live great-grandchild with status and is_fully_stopped
    showing no trace. Capture must also walk from every
    identity-verified captured descendant, and a dead child's
    aliveness verdict must refresh that tree before reporting
    clean."""
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    gc_pid_file = tmp_path / "gc.pid"
    ggc_pid_file = tmp_path / "ggc.pid"
    gc_script = (
        "import subprocess, sys, time\n"
        "time.sleep(1.2)\n"
        "ggc = subprocess.Popen(\n"
        "    [sys.executable, '-c', 'import time; time.sleep(60)'],\n"
        "    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,\n"
        "    stderr=subprocess.DEVNULL, start_new_session=True)\n"
        f"open({str(ggc_pid_file)!r}, 'w').write(str(ggc.pid))\n"
        "time.sleep(60)\n"
    )
    script = (
        "import subprocess, sys, time\n"
        f"gc = subprocess.Popen([sys.executable, '-c', {gc_script!r}],\n"
        "    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,\n"
        "    stderr=subprocess.DEVNULL, start_new_session=True)\n"
        f"open({str(gc_pid_file)!r}, 'w').write(str(gc.pid))\n"
        "time.sleep(60)\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", script],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, start_new_session=True)
    sup = SidecarSupervisor(SidecarConfig(
        shutdown_grace_s=0.01, health_probe_interval_s=0.2))
    gc_pid = ggc_pid = None
    try:
        assert wait_until(gc_pid_file.exists, timeout_s=5.0)
        gc_pid = int(gc_pid_file.read_text(encoding="utf-8"))
        sup._capture_descendants(proc)
        assert gc_pid in {
            pid for pid, _start in sup._descendant_snapshot(proc)}
        # The child crashes before the grandchild spawns its own
        # setsid descendant; only the captured grandchild's ppid
        # chain can still discover the great-grandchild.
        proc.kill()
        proc.wait(timeout=5)
        assert wait_until(ggc_pid_file.exists, timeout_s=5.0)
        ggc_pid = int(ggc_pid_file.read_text(encoding="utf-8"))
        assert _pid_alive(gc_pid)
        assert _pid_alive(ggc_pid)
        # The recovery sweep must kill both generations, not
        # report clean over the great-grandchild it never saw.
        assert sup._kill_child(_Child(proc=proc, token="x" * 64)) is True
        assert wait_until(
            lambda: not _pid_alive(gc_pid)
            and not _pid_alive(ggc_pid),
            timeout_s=5.0), (
            "kill sweep reported clean over a setsid "
            "great-grandchild spawned after the child died")
        assert not sup._process_group_alive(proc)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
        for pid in (gc_pid, ggc_pid):
            if pid is not None and _pid_alive(pid):
                os.kill(pid, signal.SIGKILL)


@pytest.mark.skipif(os.name != "posix", reason="setsid is POSIX")
def test_monitor_capture_cadence_not_bound_to_probe_interval(tmp_path):
    """Regression (86B): the monitor captured the descendant tree
    only on the health-probe cadence (default 5s, configurable to
    an hour), first capture one full interval after install. A
    setsid grandchild spawned after install (an in-flight computer
    action) whose child then crashed inside that window was never
    captured: after the crash it was reparented, the respawn sweep
    could not see it, and the replacement ran beside a live orphan
    with status showing no trace. Survivor trees had no periodic
    capture at all between reap ticks, so a captured grandchild
    that spawned its own descendant and then died inside the reap
    interval lost the next generation the same way (85B roots only
    help while the captured root still lives). Capture must run on
    its own short cadence for the child and every survivor,
    decoupled from the health-probe interval."""
    import json as _json

    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import {spawn} from "node:child_process";\n'
        'import * as fs from "node:fs";\n'
        # Spawn after install, so neither the spawn-wait capture
        # nor the install capture can record the grandchild; only
        # the monitor's periodic capture can.
        "setTimeout(() => {\n"
        '  const gc = spawn(process.execPath,'
        ' ["-e", "setTimeout(()=>{},60000)"],'
        ' {stdio: "ignore", detached: true});\n'
        "  gc.unref();\n"
        '  fs.appendFileSync(new URL("./gc.pids", import.meta.url),'
        ' String(gc.pid) + "\\n");\n'
        "}, 2500);\n"
        f'await import({_json.dumps(real_entry.as_uri())});\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=10.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        backoff_base_s=0.1, backoff_max_s=1.0,
        # A long probe interval is legitimate configuration; it
        # must not stretch the descendant-capture window with it.
        health_probe_interval_s=30.0, health_probe_timeout_s=2.0))
    gc_pids: list[int] = []
    try:
        sup.start()
        assert wait_until(
            lambda: (entry_dir / "gc.pids").exists(),
            timeout_s=10.0)
        # Room for several decoupled capture ticks, far inside
        # the 30s probe interval.
        time.sleep(1.0)
        sup.kill_child_for_test()
        sup.ensure_running(wait_s=15.0)
        gc_pids = [int(line) for line in
                   (entry_dir / "gc.pids").read_text(
                       encoding="utf-8").splitlines() if line.strip()]
        assert gc_pids
        assert wait_until(lambda: not _pid_alive(gc_pids[0]),
                          timeout_s=5.0), (
            "setsid grandchild spawned after install orphaned "
            "beside the respawn: monitor capture waited out the "
            "health-probe interval")
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert sup.is_fully_stopped(), sup.status()
    finally:
        sup.stop()
        if (entry_dir / "gc.pids").exists():
            gc_pids = [int(line) for line in
                       (entry_dir / "gc.pids").read_text(
                           encoding="utf-8").splitlines()
                       if line.strip()]
        for gc_pid in gc_pids:
            if _pid_alive(gc_pid):
                os.kill(gc_pid, signal.SIGKILL)


@pytest.mark.skipif(os.name != "posix", reason="pid reuse is POSIX")
def test_dead_root_pid_reuse_never_captures_or_kills_innocent(tmp_path):
    """Regression (87B): captured descendants are identity-pinned
    by (pid, starttime) against pid reuse, but the root was not.
    A dead-proc survivor (captured setsid grandchild still alive)
    is retained and re-captured/reaped on the monitor cadence
    (86B) for as long as the grandchild lives; once the root pid
    is reused by an unrelated session leader, capture walked the
    innocent leader's tree into _descendants, the reap killpg'd
    the innocent group and signalled its children individually,
    and _group_alive read the innocent group as our survivor
    forever after our grandchild died. The root identity must be
    pinned like every descendant: a reused root pid is never
    walked, group-signalled, or read as alive, while the real
    captured grandchild is still swept."""
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    gc_pid_file = tmp_path / "gc.pid"
    root_script = (
        "import subprocess, sys, time\n"
        "gc = subprocess.Popen(\n"
        "    [sys.executable, '-c', 'import time; time.sleep(60)'],\n"
        "    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,\n"
        "    stderr=subprocess.DEVNULL, start_new_session=True)\n"
        f"open({str(gc_pid_file)!r}, 'w').write(str(gc.pid))\n"
        "time.sleep(60)\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", root_script],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, start_new_session=True)
    innocent_child_file = tmp_path / "innocent-child.pid"
    innocent_script = (
        "import subprocess, sys, time\n"
        "kid = subprocess.Popen(\n"
        "    [sys.executable, '-c', 'import time; time.sleep(60)'],\n"
        "    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,\n"
        "    stderr=subprocess.DEVNULL)\n"
        f"open({str(innocent_child_file)!r}, 'w')"
        ".write(str(kid.pid))\n"
        "time.sleep(60)\n"
    )
    innocent = None
    sup = SidecarSupervisor(SidecarConfig(
        shutdown_grace_s=0.01, health_probe_interval_s=0.2))
    gc_pid = innocent_child_pid = None
    try:
        assert wait_until(gc_pid_file.exists, timeout_s=5.0)
        gc_pid = int(gc_pid_file.read_text(encoding="utf-8"))
        sup._capture_descendants(proc)
        assert gc_pid in {
            pid for pid, _start in sup._descendant_snapshot(proc)}
        # The survivor root dies; its captured setsid grandchild
        # lives on, so the dead proc stays retained for reaping.
        proc.kill()
        proc.wait(timeout=5)
        assert proc.poll() is not None
        assert _pid_alive(gc_pid)
        # Only now can the root pid be reused: the unrelated
        # session leader necessarily starts after the root died
        # (a leader spawned beside the root could share its
        # starttime tick and masquerade as the pinned identity,
        # which real reuse -- a full pid wrap later -- cannot).
        time.sleep(0.1)
        innocent = subprocess.Popen(
            [sys.executable, "-c", innocent_script],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, start_new_session=True)
        assert wait_until(innocent_child_file.exists, timeout_s=5.0)
        innocent_child_pid = int(
            innocent_child_file.read_text(encoding="utf-8"))
        # Model the root pid being reused by that leader: the
        # retained proc object now names a number that belongs
        # to the innocent tree (the numeric value itself is
        # irrelevant; identity is what matters).
        proc.pid = innocent.pid
        # Capture on the monitor cadence must not adopt the
        # innocent tree, and must keep our real grandchild.
        sup._capture_descendants(proc)
        captured = {
            pid for pid, _start in sup._descendant_snapshot(proc)}
        assert innocent_child_pid not in captured, (
            "capture adopted a reused root pid's innocent tree: "
            f"captured={captured} gc={gc_pid} "
            f"innocent={innocent.pid} kid={innocent_child_pid}")
        assert innocent.pid not in captured
        assert gc_pid in captured
        assert sup._process_group_alive(proc)
        # The reap kill sweeps our grandchild only: the innocent
        # leader and its child (same group number) stay alive.
        assert sup._kill_child(
            _Child(proc=proc, token="x" * 64)) is True
        assert wait_until(
            lambda: not _pid_alive(gc_pid), timeout_s=5.0), (
            "reap left our captured grandchild alive")
        assert _pid_alive(innocent.pid), (
            "reap killed the innocent reused-pid leader")
        assert _pid_alive(innocent_child_pid), (
            "reap killed the innocent reused-pid child")
        # With our grandchild gone the survivor is dead, even
        # though the innocent group with that number still lives.
        assert not sup._process_group_alive(proc), (
            "innocent reused group read as our live survivor")
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
        for pid in (gc_pid, innocent_child_pid):
            if pid is not None and _pid_alive(pid):
                os.kill(pid, signal.SIGKILL)
        if innocent is not None and innocent.poll() is None:
            innocent.kill()
            innocent.wait(timeout=5)


@pytest.mark.skipif(os.name != "posix", reason="process groups are POSIX")
def test_dead_root_in_group_grandchild_tree_never_orphaned(tmp_path):
    """Regression (88B): capture roots were the child pid plus
    already-captured descendants. An in-group grandchild spawned
    too late to be captured before the child died (or spawned by
    a captured tree after it) was invisible to capture once the
    root was dead -- the ppid chain is gone and the snapshot is
    empty -- so when that grandchild spawned a setsid descendant
    during the shutdown SIGTERM segment and then exited, the
    group emptied, shutdown reported clean, and the setsid
    great-grandchild lived on orphaned. Live members of the
    child's own process group are ours by construction (a foreign
    session cannot join it) and must root capture too, guarded by
    the 87B reused-root identity so an innocent reused group is
    never adopted."""
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    gc_pid_file = tmp_path / "gc.pid"
    ggc_pid_file = tmp_path / "ggc.pid"
    gc_script = (
        "import os, signal, subprocess, sys, time\n"
        "def handler(sig, frame):\n"
        "    ggc = subprocess.Popen(\n"
        "        [sys.executable, '-c',"
        " 'import time; time.sleep(60)'],\n"
        "        stdin=subprocess.DEVNULL,"
        " stdout=subprocess.DEVNULL,\n"
        "        stderr=subprocess.DEVNULL,"
        " start_new_session=True)\n"
        f"    open({str(ggc_pid_file)!r}, 'w')"
        ".write(str(ggc.pid))\n"
        "    time.sleep(0.3)\n"
        "    os._exit(0)\n"
        "signal.signal(signal.SIGTERM, handler)\n"
        f"open({str(gc_pid_file)!r}, 'w')"
        ".write(str(os.getpid()))\n"
        "time.sleep(60)\n"
    )
    root_script = (
        "import subprocess, sys, time\n"
        "subprocess.Popen(\n"
        f"    [sys.executable, '-c', {gc_script!r}],\n"
        "    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,\n"
        "    stderr=subprocess.DEVNULL)\n"
        "time.sleep(60)\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", root_script],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, start_new_session=True)
    sup = SidecarSupervisor(SidecarConfig(shutdown_grace_s=0.01))
    gc_pid = ggc_pid = None
    try:
        assert wait_until(gc_pid_file.exists, timeout_s=5.0)
        gc_pid = int(gc_pid_file.read_text(encoding="utf-8"))
        # The root dies before any capture recorded the in-group
        # grandchild: snapshot empty, ppid chain gone, only the
        # process group still names our tree.
        proc.kill()
        proc.wait(timeout=5)
        assert sup._descendant_snapshot(proc) == ()
        assert sup._process_group_alive(proc)
        assert sup._shutdown_child(
            _Child(proc=proc, token="<redacted>" * 64)) is True
        assert ggc_pid_file.exists(), (
            "grandchild never spawned its setsid descendant; "
            "the SIGTERM segment did not run")
        ggc_pid = int(ggc_pid_file.read_text(encoding="utf-8"))
        assert wait_until(
            lambda: not _pid_alive(ggc_pid), timeout_s=5.0), (
            "shutdown reported clean beside the live setsid "
            f"great-grandchild pid={ggc_pid}")
        assert not sup._process_group_alive(proc)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)
        for pid in (gc_pid, ggc_pid):
            if pid is not None and _pid_alive(pid):
                os.kill(pid, signal.SIGKILL)



def test_finished_bounded_calls_do_not_retain_dead_child():
    # 89B: a finished bounded-call entry was only pruned by the
    # next call in the same slot, so health/handshake/shutdown
    # entries retained the (dead) child -- its token and its
    # stdout/stderr pipe fds -- indefinitely after stop(), and
    # concurrent control calls accumulated finished entries
    # until some later same-slot call happened to prune them.
    # The entry must remove itself when its thread finishes;
    # the circuit breaker still holds while a thread is hung.
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, health_probe_interval_s=30.0,
    )
    sup = SidecarSupervisor(config)
    sup.start()
    try:
        callers = [
            threading.Thread(target=sup.health) for _ in range(8)]
        for caller in callers:
            caller.start()
        for caller in callers:
            caller.join(timeout=10.0)
        assert sup.handshake()["pid"] == sup.pid
        sup.restart()
        assert sup.health()["status"] == "ok"
    finally:
        sup.stop()
    assert sup.is_fully_stopped()
    retained = {
        slot: entries
        for slot, entries in sup._bounded_calls.items() if entries}
    assert retained == {}, (
        f"finished bounded calls retained dead child: {retained}")


def test_abandoned_decision_calls_bounded_and_not_fully_stopped():
    # 90B: health/handshake/probe/shutdown abandoned threads are
    # circuit-broken per child/slot (29B) and their registry
    # self-cleans (89B), but decision calls had no registry at
    # all: abandoning released the call slot, so sequential
    # calls against a client hung past its deadline spawned a
    # fresh hung thread every time, unbounded, and stop() then
    # reported is_fully_stopped over dozens of live abandoned
    # threads still holding the dead child. Abandoned decision
    # threads must be tracked, capped per child like the call
    # slots they escaped, and count against fully-stopped.
    import threading

    from src.dual_engine.client import SidecarTimeout

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, health_probe_interval_s=60.0,
    )
    sup = SidecarSupervisor(config)
    sup.start()
    release = threading.Event()
    real_client = sup._child.client
    invocations = []

    class HungClient:
        def call(self, method, params=None, timeout_s=None,
                 cancel_event=None, space_id=None):
            invocations.append(method)
            release.wait(timeout=30)
            return {"status": "ok"}

    sup._child.client = HungClient()  # type: ignore[assignment]
    try:
        def one():
            with pytest.raises(SidecarTimeout):
                sup.call("probe.echo", {}, timeout_s=0.2)

        callers = [threading.Thread(target=one) for _ in range(48)]
        for caller in callers:
            caller.start()
        for caller in callers:
            caller.join(timeout=10.0)
        assert len(invocations) == 48
        # The next call must fail fast on the breaker instead of
        # spawning a 49th hung thread past the slot bound.
        started = time.monotonic()
        with pytest.raises(SidecarTimeout):
            sup.call("probe.echo", {}, timeout_s=0.2)
        assert time.monotonic() - started < 0.3, (
            "call past the abandoned-thread cap did not fail fast")
        assert len(invocations) == 48, (
            f"abandoned decision threads piled past the cap: "
            f"{len(invocations)} client invocations")
    finally:
        sup._child.client = real_client
        sup.stop()
    # Abandoned threads still hold the dead child: not fully
    # stopped until they actually finish.
    assert not sup.is_fully_stopped(), (
        "is_fully_stopped reported clean over live abandoned "
        "decision-call threads")
    release.set()
    assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
        "abandoned registry never cleared after threads finished")


def test_concurrent_control_calls_bounded_not_thread_pileup():
    # 91B: decision calls queue at 48 slots below the server's
    # 64-connection soft cap, and abandoned decision threads are
    # capped per child (90B), but health/handshake bypass the
    # queue on the 16-connection headroom with no concurrency
    # bound at all: the _run_bounded circuit breaker only trips
    # once an earlier thread is past its hard deadline, so a
    # concurrent flood inside that window spawned one hung
    # thread + connection per caller, unbounded -- eating the
    # headroom, resetting legitimate calls at the server hard
    # cap, and starving the watchdog probe into killing the
    # healthy child. Concurrent control calls per child/slot
    # must be capped (half the headroom each for health and
    # handshake); excess callers fail fast like the breaker,
    # never pile up threads.
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=2.0, health_probe_interval_s=60.0,
    )
    sup = SidecarSupervisor(config)
    sup.start()
    release = threading.Event()
    real_client = sup._child.client
    invocations = []

    class HungClient:
        def call(self, method, params=None, timeout_s=None,
                 cancel_event=None, space_id=None):
            invocations.append(method)
            release.wait(timeout=30)
            return {"status": "ok", "pid": sup.pid}

    sup._child.client = HungClient()  # type: ignore[assignment]
    try:
        for surface in (sup.health, sup.handshake):
            invocations.clear()
            outcomes = []

            def one(surface=surface, outcomes=outcomes):
                try:
                    surface()
                    outcomes.append("ok")
                except SidecarError:
                    outcomes.append("error")

            callers = [
                threading.Thread(target=one) for _ in range(24)]
            for caller in callers:
                caller.start()
            # Inside the hard-deadline window (2.5s): admitted
            # calls are still hung, excess must already have
            # failed fast instead of spawning their own thread.
            time.sleep(1.0)
            assert len(invocations) <= 8, (
                f"concurrent control calls piled up unbounded: "
                f"{len(invocations)} client invocations for 24 "
                f"callers inside one deadline window")
            assert len(outcomes) >= 16, (
                f"excess control callers did not fail fast: "
                f"{len(outcomes)} of 24 finished inside 1s")
            release.set()
            for caller in callers:
                caller.join(timeout=10.0)
            release.clear()
    finally:
        release.set()
        sup._child.client = real_client
        sup.stop()
    assert sup.is_fully_stopped()


def test_abandoned_decision_cap_reserved_against_concurrent_wave():
    # 92B: the 90B abandoned-thread cap was only checked at
    # call entry, with no reservation for the calls already in
    # flight that may yet abandon. With 47 hung abandoned
    # threads standing, a fresh wave of 48 concurrent calls all
    # passed the entry check (47 < 48) and then abandoned
    # together -- 95 hung threads + connections, nearly twice
    # the cap, eating the server connection budget the cap
    # exists to protect (91B made the control-plane check and
    # registration one atomic lock segment; the decision plane
    # registered only at abandon time). In-flight calls must
    # reserve against the same bound: abandoned + in-flight
    # per child never exceeds the call-slot cap, excess callers
    # fail fast like the breaker.
    import threading

    from src.dual_engine.client import SidecarTimeout

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, health_probe_interval_s=60.0,
    )
    sup = SidecarSupervisor(config)
    sup.start()
    release = threading.Event()
    real_client = sup._child.client
    invocations = []

    class HungClient:
        def call(self, method, params=None, timeout_s=None,
                 cancel_event=None, space_id=None):
            invocations.append(method)
            release.wait(timeout=30)
            return {"status": "ok"}

    sup._child.client = HungClient()  # type: ignore[assignment]
    try:
        def wave(count):
            def one():
                with pytest.raises(SidecarTimeout):
                    sup.call("probe.echo", {}, timeout_s=0.2)

            callers = [
                threading.Thread(target=one) for _ in range(count)]
            for caller in callers:
                caller.start()
            for caller in callers:
                caller.join(timeout=10.0)

        # First wave: 47 calls abandon, hung threads stand.
        wave(47)
        assert len(invocations) == 47
        # Second wave: only one more hung thread fits under the
        # cap; the other 47 callers must fail fast instead of
        # each spawning a thread that abandons past the bound.
        wave(48)
        assert len(invocations) <= 48, (
            f"abandoned decision threads piled past the cap "
            f"under a concurrent wave: {len(invocations)} client "
            f"invocations (47 standing + 48 concurrent)")
    finally:
        release.set()
        sup._child.client = real_client
        sup.stop()
    assert wait_until(sup.is_fully_stopped, timeout_s=5.0)


def test_control_entry_without_child_cannot_bypass_concurrency_cap():
    # 93B: 91B capped concurrent health/handshake per child/slot,
    # but only on the path where a child was already installed at
    # entry. A caller entering while no child was installed (the
    # RESTARTING window) delegated straight to call(_control=True)
    # with no _run_bounded slot at all; if the respawn landed
    # between that capture and the delegation, the whole waiting
    # flood served on the new child unbounded -- one hung caller
    # thread + connection each, eating the control headroom the
    # 91B cap exists to protect. Entry without a child must fail
    # fast retryable (the same not-running verdict call() itself
    # gives in that state), never delegate unbounded.
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=2.0, health_probe_interval_s=60.0,
    )
    sup = SidecarSupervisor(config)
    sup.start()
    release = threading.Event()
    real_child = sup._child
    real_client = real_child.client
    invocations = []

    class HungClient:
        def call(self, method, params=None, timeout_s=None,
                 cancel_event=None, space_id=None):
            invocations.append(method)
            release.wait(timeout=30)
            return {"status": "ok", "pid": sup.pid}

    real_child.client = HungClient()  # type: ignore[assignment]
    real_call = sup.call

    entered_without_child = threading.Barrier(24)

    def call_after_respawn_lands(*args, **kwargs):
        # Every caller captured no child at entry (the restart
        # window); the respawn then installs before any of them
        # delegates to call().
        entered_without_child.wait(timeout=10)
        sup._child = real_child
        return real_call(*args, **kwargs)

    try:
        for surface in (sup.health, sup.handshake):
            invocations.clear()
            outcomes = []
            sup._child = None
            sup.call = call_after_respawn_lands  # type: ignore[method-assign]

            def one(surface=surface, outcomes=outcomes):
                try:
                    surface()
                    outcomes.append("ok")
                except SidecarError:
                    outcomes.append("error")

            callers = [
                threading.Thread(target=one) for _ in range(24)]
            for caller in callers:
                caller.start()
            time.sleep(1.0)
            assert len(invocations) <= 8, (
                f"control flood entering without a child bypassed "
                f"the concurrency cap: {len(invocations)} client "
                f"invocations for 24 callers")
            assert len(outcomes) >= 16, (
                f"excess control callers did not fail fast: "
                f"{len(outcomes)} of 24 finished inside 1s")
            release.set()
            for caller in callers:
                caller.join(timeout=10.0)
            release.clear()
            sup.call = real_call  # type: ignore[method-assign]
    finally:
        release.set()
        sup.call = real_call  # type: ignore[method-assign]
        sup._child = real_child
        real_child.client = real_client
        sup.stop()
    assert sup.is_fully_stopped()


def test_abandoned_spawn_handshake_and_inflight_call_not_fully_stopped(
        monkeypatch):
    # 94B: every hard-bounded wait tracks its abandoned thread
    # (89B bounded control, 90B abandoned decision) except two:
    # the spawn handshake thread abandoned at the startup
    # deadline / stop fence, and the in-flight decision-call
    # reservation (92B) before its caller abandons it. Both
    # still hold the (dead) child -- token, client, pipe fds --
    # yet is_fully_stopped reported clean, so reset/forget
    # could drop the supervisor over live threads still holding
    # the child they were meant to keep visible.
    import threading

    from src.dual_engine.client import SidecarClient

    config = SidecarConfig(
        startup_timeout_s=2.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, health_probe_interval_s=60.0,
    )
    sup = SidecarSupervisor(config)
    release = threading.Event()
    real_handshake = SidecarClient.handshake

    def hung_handshake(self, timeout_s=None):
        release.wait(timeout=30)
        return {}

    monkeypatch.setattr(SidecarClient, "handshake", hung_handshake)
    try:
        with pytest.raises(SidecarError):
            sup.start()
        # Spawn containment killed the fresh child and landed
        # FAILED, but the abandoned handshake thread is still
        # hung holding it: not fully stopped.
        assert sup.pid is None
        assert not sup.is_fully_stopped(), (
            "is_fully_stopped reported clean over the abandoned "
            "spawn-handshake thread")
        release.set()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
            "spawn-handshake registry never cleared after the "
            "thread finished")
    finally:
        release.set()
        monkeypatch.setattr(SidecarClient, "handshake", real_handshake)

    # Manual restart recovers for real once the thread is gone.
    assert sup.restart()["status"] == "ok"
    release.clear()
    entered = threading.Event()
    real_client = sup._child.client
    real_await = sup._await_call_thread

    class HungClient:
        def call(self, method, params=None, timeout_s=None,
                 cancel_event=None, space_id=None):
            entered.set()
            release.wait(timeout=30)
            return {"status": "ok"}

    def frozen_await(thread, deadline, cancel_event,
                     stop_generation_at_entry):
        # Model a caller descheduled inside its bounded wait
        # while stop() completes: the call is still in flight,
        # not yet abandoned, when fully-stopped is judged.
        release.wait(timeout=30)
        raise SidecarError(
            ErrorCode.SIDECAR_UNAVAILABLE, "abandoned by test")

    sup._child.client = HungClient()  # type: ignore[assignment]
    sup._await_call_thread = frozen_await  # type: ignore[method-assign]
    outcomes = []

    def one():
        try:
            sup.call("probe.echo", {}, timeout_s=5.0)
            outcomes.append("ok")
        except SidecarError:
            outcomes.append("error")

    caller = threading.Thread(target=one, daemon=True)
    try:
        caller.start()
        assert entered.wait(timeout=5.0)
        sup._child.client = real_client
        sup.stop()
        assert sup.pid is None
        assert not sup.is_fully_stopped(), (
            "is_fully_stopped reported clean over a live "
            "in-flight decision-call thread")
    finally:
        release.set()
        sup._await_call_thread = real_await  # type: ignore[method-assign]
        caller.join(timeout=10.0)
        sup.stop()
    assert outcomes == ["error"]
    assert wait_until(sup.is_fully_stopped, timeout_s=5.0)


@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_pipe_holding_grandchild_pump_threads_not_fully_stopped(
        tmp_path, monkeypatch):
    # 95B: 94B registered the abandoned spawn-handshake and
    # node-verify reader threads in _aux_threads, but the
    # stdout/stderr pump threads were tracked nowhere. A setsid
    # grandchild that capture missed (modelled below by
    # clearing the snapshot and disabling capture, the
    # scan-failure / spawn-in-the-window case) inherits the
    # child's pipe write ends: the child dies, the group sweep
    # sees an empty group, stop() lands STOPPED and
    # is_fully_stopped reported clean while both pumps stayed
    # blocked in readline holding the dead child (token, pipe
    # fds) and the grandchild itself stood in no registry --
    # reset/forget could drop the supervisor and the orphan
    # became invisible forever. The pumps are the only surface
    # that still knows something lives; they must stand in the
    # same ledger, and stop must not land clean over them.
    import json as _json

    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import {spawn} from "node:child_process";\n'
        'import * as fs from "node:fs";\n'
        'const gc = spawn(process.execPath,'
        ' ["-e", "setTimeout(()=>{},60000)"],'
        ' {stdio: "inherit", detached: true});\n'
        'gc.unref();\n'
        'fs.writeFileSync(new URL("./gc.pid", import.meta.url),'
        ' String(gc.pid));\n'
        f'await import({_json.dumps(real_entry.as_uri())});\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=10.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        backoff_base_s=0.1, backoff_max_s=1.0,
        health_probe_interval_s=60.0, health_probe_timeout_s=2.0))
    # Capture-miss model, disabled before start (E2): the
    # monitor recaptures descendants every 0.25s, so the old
    # clear-then-disable sequence raced a monitor tick that
    # re-recorded the grandchild between the two statements;
    # stop() then truthfully killed it and the model broke
    # ("grandchild died", Dual-Engine CI 50828269549). With
    # capture off from birth the grandchild is in no snapshot
    # and no scan ever records it.
    monkeypatch.setattr(
        SidecarSupervisor, "_capture_descendants",
        classmethod(lambda cls, proc: None))
    gc_pid = None
    try:
        sup.start()
        assert sup.health()["status"] == "ok"
        gc_pid = int((entry_dir / "gc.pid").read_text(
            encoding="utf-8"))
        assert _pid_alive(gc_pid)
        # Capture-miss model (disabled before start, above):
        # the shutdown sweep (group + captured descendants)
        # cannot see the grandchild; its inherited pipe write
        # ends are the only trace.
        sup.stop()
        assert sup.pid is None
        assert _pid_alive(gc_pid), "model broken: grandchild died"
        assert not sup.is_fully_stopped(), (
            "is_fully_stopped reported clean over pump threads "
            "blocked on pipes a live uncaptured grandchild "
            f"holds: {sup.status()}")
        status = sup.status()
        assert status["state"] == "failed", status
        assert status["needs_manual_restart"] is True, status
        # Once the pipe holder dies the pumps see EOF, leave
        # the ledger, and fully-stopped is honest again.
        os.kill(gc_pid, signal.SIGKILL)
        assert wait_until(
            lambda: not _pid_alive(gc_pid), timeout_s=5.0)
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
            "pump registry never cleared after pipe EOF")
    finally:
        if gc_pid is not None and _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)
        sup.stop()
    # Manual restart recovers for real once the pumps are gone
    # (the wrapper spawns a fresh pipe-holding grandchild;
    # capture is restored by monkeypatch teardown only after
    # the test, so stop through the same honest path and kill
    # the new grandchild by pid file).
    assert sup.restart()["status"] == "ok"
    gc_pid = int((entry_dir / "gc.pid").read_text(encoding="utf-8"))
    try:
        sup.stop()
        assert not sup.is_fully_stopped(), sup.status()
    finally:
        if _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)
        sup.stop()
    assert wait_until(sup.is_fully_stopped, timeout_s=5.0)


@pytest.mark.skipif(os.name != "posix",
                    reason="descendant capture is POSIX")
def test_descendant_capture_thread_not_fully_stopped(monkeypatch):
    # 96B: 94B registered the abandoned spawn-handshake and
    # node-verify reader threads, 95B the stdout/stderr pumps,
    # but the descendant-capture threads (spawn / shutdown /
    # verify waits) were tracked nowhere: spawn and shutdown
    # abandon theirs after a 2s join, and verify discards the
    # handle outright, so a capture loop blocked in its /proc
    # scan (or leaked beside an unkillable verify survivor,
    # rescanning every 50ms forever, one more per failed
    # verify) stood in no registry. stop() landed STOPPED and
    # is_fully_stopped reported clean over the live thread
    # still holding the dead child's proc, so reset/forget
    # could drop the supervisor over it. Same truth as the
    # pumps: a live thread holding the child must stand in
    # the aux ledger until it actually finishes.
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, health_probe_interval_s=60.0,
        health_probe_timeout_s=2.0,
    )
    sup = SidecarSupervisor(config)
    release = threading.Event()
    entered = threading.Event()
    real_capture = SidecarSupervisor._capture_descendants.__func__

    def blocked_capture(cls, proc):
        if threading.current_thread().name == (
                "dual-engine-descendant-capture"):
            entered.set()
            release.wait(timeout=30)
            return
        return real_capture(cls, proc)

    monkeypatch.setattr(
        SidecarSupervisor, "_capture_descendants",
        classmethod(blocked_capture))
    try:
        sup.start()
        assert sup.health()["status"] == "ok"
        assert entered.wait(timeout=5.0)
        sup.stop()
        assert sup.pid is None
        assert not sup.is_fully_stopped(), (
            "is_fully_stopped reported clean over a descendant-"
            "capture thread still blocked holding the dead "
            f"child: {sup.status()}")
        release.set()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
            "capture registry never cleared after the thread "
            "finished")
    finally:
        release.set()
        sup.stop()
    # Manual restart recovers for real once the capture
    # threads are gone (release stays set, so the fresh
    # capture loops exit through their stop events).
    assert sup.restart()["status"] == "ok"
    sup.stop()
    assert wait_until(sup.is_fully_stopped, timeout_s=5.0)


@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_crash_respawn_not_beside_pipe_holding_grandchild(
        tmp_path, monkeypatch):
    # 97B: 95B made a pump blocked on a held pipe the only
    # surface that knows an uncaptured setsid grandchild
    # lives, and stop / cleanup landings wait for pump EOF --
    # but automatic crash recovery never checked the pumps.
    # The child crashed, the group sweep saw an empty group
    # and an empty descendant snapshot, and the monitor
    # respawned a fresh child RUNNING beside the live orphan
    # (status orphaned=[], needs_manual_restart=False), the
    # old pumps standing only in the aux ledger with no
    # owner. A blocked pump means something lives: automatic
    # respawn must not start beside it. The monitor holds
    # recovery-blocked FAILED and resumes the same bounded
    # recovery once the pipe holder dies and the pumps EOF.
    import json as _json

    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import {spawn} from "node:child_process";\n'
        'import * as fs from "node:fs";\n'
        'const gc = spawn(process.execPath,'
        ' ["-e", "setTimeout(()=>{},60000)"],'
        ' {stdio: "inherit", detached: true});\n'
        'gc.unref();\n'
        'fs.writeFileSync(new URL("./gc.pid", import.meta.url),'
        ' String(gc.pid));\n'
        f'await import({_json.dumps(real_entry.as_uri())});\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=10.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        backoff_base_s=0.1, backoff_max_s=1.0,
        health_probe_interval_s=60.0, health_probe_timeout_s=2.0))
    # Capture-miss model, disabled before start (E2): the
    # monitor recaptures descendants every 0.25s, so the old
    # clear-then-disable sequence raced a monitor tick that
    # re-recorded the grandchild between the two statements;
    # stop() then truthfully killed it and the model broke
    # ("grandchild died", Dual-Engine CI 50828269549). With
    # capture off from birth the grandchild is in no snapshot
    # and no scan ever records it.
    monkeypatch.setattr(
        SidecarSupervisor, "_capture_descendants",
        classmethod(lambda cls, proc: None))
    gc_pid = None
    try:
        sup.start()
        assert sup.health()["status"] == "ok"
        old_pid = sup.pid
        gc_pid = int((entry_dir / "gc.pid").read_text(
            encoding="utf-8"))
        assert _pid_alive(gc_pid)
        # Capture-miss model (95B, disabled before start
        # above): its inherited pipe write ends are the only
        # trace.
        # Crash the child only; the setsid grandchild (own
        # group) survives holding both pipes.
        sup.kill_child_for_test()
        assert wait_until(
            lambda: sup.status()["state"] == "failed",
            timeout_s=10.0), (
            "monitor respawned beside a pipe-holding orphan "
            f"instead of holding recovery: {sup.status()}")
        status = sup.status()
        assert status["pid"] is None, status
        assert _pid_alive(gc_pid), "model broken: grandchild died"
        # No fresh child came up beside the orphan.
        assert sup.pid is None
        assert old_pid is not None
        # Once the pipe holder dies the pumps EOF and the
        # same bounded recovery resumes on its own (the
        # wrapper spawns a fresh grandchild; capture stays
        # disabled by monkeypatch, so stop through the same
        # honest pump path and kill it by pid file).
        os.kill(gc_pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.pid is not None
            and sup.status()["state"] == "running",
            timeout_s=15.0), (
            f"recovery never resumed after pipe EOF: "
            f"{sup.status()}")
        assert sup.health()["status"] == "ok"
        gc_pid = int((entry_dir / "gc.pid").read_text(
            encoding="utf-8"))
        sup.stop()
        assert not sup.is_fully_stopped(), sup.status()
    finally:
        if gc_pid is not None and _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)
        sup.stop()
    assert wait_until(sup.is_fully_stopped, timeout_s=5.0)


@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_spawn_failure_pipe_holder_blocks_manual_restart(
        tmp_path, monkeypatch):
    # 98B: 97B held automatic crash respawn beside a
    # pipe-holding orphan, but the manual spawn path never
    # learned the same truth. A spawn that failed after its
    # uncaptured setsid grandchild inherited the pipes was
    # contained kill-clean (empty group, empty snapshot),
    # so the dead child was retained nowhere, no cleanup
    # reaper started, and restart()'s stop joined the pumps
    # of children it still knew about -- not this one -- and
    # spawned a fresh child RUNNING beside the live orphan
    # (orphaned=[], needs_manual_restart=False). A blocked
    # pump means something lives (95B): the failed spawn
    # must stand as a survivor until pipe EOF, and manual
    # restart must refuse beside it exactly as the monitor
    # does.
    import json as _json

    from src.dual_engine.protocol import SidecarError as _SE

    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import {spawn} from "node:child_process";\n'
        'import * as fs from "node:fs";\n'
        'const flag = new URL("./failed-once", import.meta.url);\n'
        'if (!fs.existsSync(flag)) {\n'
        '  const gc = spawn(process.execPath,'
        ' ["-e", "setTimeout(()=>{},60000)"],'
        ' {stdio: "inherit", detached: true});\n'
        '  gc.unref();\n'
        '  fs.writeFileSync(new URL("./gc.pid", import.meta.url),'
        ' String(gc.pid));\n'
        '  fs.writeFileSync(flag, "1");\n'
        '  process.exit(1);\n'
        '}\n'
        f'await import({_json.dumps(real_entry.as_uri())});\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=10.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        backoff_base_s=0.1, backoff_max_s=1.0,
        health_probe_interval_s=60.0, health_probe_timeout_s=2.0))
    # Capture-miss model (95B/97B): the grandchild is in no
    # snapshot; its inherited pipe write ends are the only
    # trace.
    monkeypatch.setattr(
        SidecarSupervisor, "_capture_descendants",
        classmethod(lambda cls, proc: None))
    gc_pid = None
    try:
        with pytest.raises(_SE):
            sup.start()
        gc_pid = int((entry_dir / "gc.pid").read_text(
            encoding="utf-8"))
        assert _pid_alive(gc_pid), "model broken: grandchild died"
        status = sup.status()
        assert status["state"] == "failed", status
        assert status["pid"] is None, status
        assert not sup.is_fully_stopped(), status
        # Manual restart must not spawn beside the orphan.
        with pytest.raises(_SE):
            sup.restart()
        assert sup.pid is None, (
            "manual restart spawned beside a pipe-holding "
            f"orphan: {sup.status()}")
        assert _pid_alive(gc_pid)
        # Once the pipe holder dies the pumps EOF and manual
        # recovery works for real.
        os.kill(gc_pid, signal.SIGKILL)
        assert wait_until(
            lambda: not _pid_alive(gc_pid), timeout_s=5.0)
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
    finally:
        if gc_pid is not None and _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)
        sup.stop()


@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_verify_pipe_holder_blocks_spawn_and_manual_restart(
        tmp_path, monkeypatch):
    # 99B: 97B/98B taught crash respawn and the manual spawn
    # path that a dead child whose pumps still stand means an
    # uncaptured descendant holds its pipes, but node verify
    # never learned it. A fake runtime whose setsid grandchild
    # inherited the verify stdout pipe and which then exited
    # cleanly with a valid version line was contained
    # kill-clean (empty group, empty snapshot), the blocked
    # reader's bounded join result was discarded, verify
    # passed, and start() spawned the real child RUNNING
    # beside the live orphan (orphaned=[],
    # needs_manual_restart=False) with the reader ownerless in
    # the aux ledger. The blocked verify reader is the same
    # survivor truth: verify must fail closed, the dead verify
    # child must stand as the survivor until pipe EOF, and
    # manual restart must refuse beside it.
    node = shutil.which("node")
    assert node is not None
    gc_pid_file = tmp_path / "gc.pid"
    flag = tmp_path / "failed-once"
    fake = tmp_path / "fakenode"
    fake.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "--version" ]; then\n'
        f"  if [ ! -f {flag} ]; then\n"
        # gc.pid is written by the grandchild only after
        # setsid, and the fake waits for it before exiting:
        # without this sync the containment killpg could
        # land while the grandchild was still in the verify
        # group (setsid not yet executed), legitimately
        # killing it -- reader EOF, verify passing, and
        # start() spawning beside nobody (CI DID NOT RAISE
        # on the verify pipe-holder faces). The wait is on
        # the post-setsid readiness file, not a fixed sleep.
        f"    setsid sh -c 'echo $$ > {gc_pid_file}; "
        "exec sleep 60' >&1 &\n"
        f"    while [ ! -s {gc_pid_file} ]; do "
        "sleep 0.01; done\n"
        f"    touch {flag}\n"
        "  fi\n"
        "  echo v24.24.0\n"
        "  exit 0\n"
        "fi\n"
        f'exec {node} "$@"\n',
        encoding="utf-8")
    fake.chmod(0o755)
    sup = SidecarSupervisor(SidecarConfig(
        node_executable=str(fake), startup_timeout_s=10.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        health_probe_interval_s=0.2,
        health_probe_timeout_s=2.0))
    monkeypatch.setattr(
        SidecarSupervisor, "_capture_descendants",
        classmethod(lambda cls, proc: None))
    gc_pid = None
    try:
        with pytest.raises(SidecarError):
            sup.start()
        gc_pid = int(gc_pid_file.read_text(encoding="utf-8"))
        assert _pid_alive(gc_pid), "model broken: grandchild died"
        status = sup.status()
        assert status["state"] == "failed", status
        assert status["pid"] is None, status
        assert status["needs_manual_restart"] is True, status
        assert not sup.is_fully_stopped(), status
        with pytest.raises(SidecarError):
            sup.restart()
        assert sup.pid is None, (
            "manual restart spawned beside a verify pipe-holding "
            f"orphan: {sup.status()}")
        assert _pid_alive(gc_pid)
        os.kill(gc_pid, signal.SIGKILL)
        assert wait_until(
            lambda: not _pid_alive(gc_pid), timeout_s=5.0)
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
    finally:
        if gc_pid is not None and _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)
        sup.stop()


@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_verify_overflow_pipe_holder_blocks_spawn_and_manual_restart(
        tmp_path, monkeypatch):
    # 100B: 99B made the blocked verify reader the survivor
    # truth, but the reader itself defeated it on the one
    # exit where it stops reading before EOF: past the
    # 8192-byte cap it returned, so a fake runtime whose
    # uncaptured setsid grandchild inherited the verify
    # stdout pipe and which then flooded past the cap was
    # contained kill-clean (empty group, empty snapshot,
    # reader already exited) -- verify failed closed on the
    # overflow, yet the live orphan stood in no registry
    # (orphaned=[], is_fully_stopped clean, no cleanup
    # reaper) and manual restart spawned RUNNING beside it.
    # The reader must keep draining/discarding to EOF like
    # every spawn pump, so a pipe holder keeps it blocked
    # and the 99B survivor truth stands until EOF.
    node = shutil.which("node")
    assert node is not None
    gc_pid_file = tmp_path / "gc.pid"
    flag = tmp_path / "failed-once"
    fake = tmp_path / "fakenode"
    fake.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "--version" ]; then\n'
        f"  if [ ! -f {flag} ]; then\n"
        # gc.pid is written by the grandchild only after
        # setsid, and the fake waits for it before exiting:
        # without this sync the containment killpg could
        # land while the grandchild was still in the verify
        # group (setsid not yet executed), legitimately
        # killing it -- reader EOF, verify passing, and
        # start() spawning beside nobody (CI DID NOT RAISE
        # on the verify pipe-holder faces). The wait is on
        # the post-setsid readiness file, not a fixed sleep.
        f"    setsid sh -c 'echo $$ > {gc_pid_file}; "
        "exec sleep 60' >&1 &\n"
        f"    while [ ! -s {gc_pid_file} ]; do "
        "sleep 0.01; done\n"
        f"    touch {flag}\n"
        "    head -c 16384 /dev/zero | tr '\\0' 'x'\n"
        "    echo\n"
        "    exit 0\n"
        "  fi\n"
        "  echo v24.24.0\n"
        "  exit 0\n"
        "fi\n"
        f'exec {node} "$@"\n',
        encoding="utf-8")
    fake.chmod(0o755)
    sup = SidecarSupervisor(SidecarConfig(
        node_executable=str(fake), startup_timeout_s=10.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        health_probe_interval_s=0.2,
        health_probe_timeout_s=2.0))
    monkeypatch.setattr(
        SidecarSupervisor, "_capture_descendants",
        classmethod(lambda cls, proc: None))
    gc_pid = None
    try:
        with pytest.raises(SidecarError):
            sup.start()
        gc_pid = int(gc_pid_file.read_text(encoding="utf-8"))
        assert _pid_alive(gc_pid), "model broken: grandchild died"
        status = sup.status()
        assert status["state"] == "failed", status
        assert status["pid"] is None, status
        assert status["needs_manual_restart"] is True, status
        assert not sup.is_fully_stopped(), status
        with pytest.raises(SidecarError):
            sup.restart()
        assert sup.pid is None, (
            "manual restart spawned beside a verify-overflow "
            f"pipe-holding orphan: {sup.status()}")
        assert _pid_alive(gc_pid)
        os.kill(gc_pid, signal.SIGKILL)
        assert wait_until(
            lambda: not _pid_alive(gc_pid), timeout_s=5.0)
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
    finally:
        if gc_pid is not None and _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)
        sup.stop()


def test_interrupted_restart_stop_lands_failed_never_spawns_beside(
        monkeypatch):
    # 101B: every spawn/stop landing learned to leave an honest
    # resting truth, but _stop_locked itself had no exception
    # landing. A restart interrupted in its stop-first drain
    # (Ctrl-C / any BaseException) left the supervisor resting
    # in STOPPING with the old child alive and
    # needs_manual_restart=False -- no manual surface, ensure
    # only timing out -- and _start_locked had no STOPPING
    # branch, so a following start() fell through and spawned
    # a second child RUNNING beside the live old one
    # (orphaned=[], stop() then killed only the new child).
    # An interrupted stop must land honest FAILED with the
    # cleanup reaper owning the survivor, and STOPPING must
    # never be a spawn entry.
    sup = SidecarSupervisor(SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.2,
        health_probe_timeout_s=2.0))
    sup.start()
    old_pid = sup.pid
    assert old_pid is not None
    real_shutdown = SidecarSupervisor._shutdown_child
    calls = []

    def interrupted_shutdown(self, child):
        calls.append(child)
        if len(calls) == 1:
            raise KeyboardInterrupt()
        return real_shutdown(self, child)

    monkeypatch.setattr(
        SidecarSupervisor, "_shutdown_child",
        interrupted_shutdown)
    try:
        with pytest.raises(KeyboardInterrupt):
            sup.restart()
        # Honest resting truth, never STOPPING with no manual
        # surface: FAILED stands for manual restart, or the
        # cleanup reaper already reaped the survivor into
        # STOPPED (manual surface either way).
        assert wait_until(
            lambda: sup.status()["state"] in ("failed", "stopped")
            and sup.status()["needs_manual_restart"] is True,
            timeout_s=5.0), sup.status()
        assert not sup.is_fully_stopped() or not _pid_alive(
            old_pid), sup.status()
        # start() must never spawn beside the live old child:
        # it refuses while FAILED stands, and may only succeed
        # once the reaper has actually killed the old child.
        try:
            sup.start()
        except SidecarError:
            assert sup.pid in (old_pid, None), sup.status()
        else:
            assert not _pid_alive(old_pid), (
                "start spawned beside the interrupted stop's "
                f"live child: {sup.status()}")
            assert sup.pid not in (None, old_pid), sup.status()
        # Manual restart is the recovery either way: one child,
        # the old one gone.
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        assert sup.pid not in (None, old_pid), sup.status()
        assert wait_until(
            lambda: not _pid_alive(old_pid), timeout_s=5.0)
        status = sup.status()
        assert status["state"] == "running", status
        assert status["needs_manual_restart"] is False, status
        assert status["orphaned_pids"] == [], status
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
    finally:
        if _pid_alive(old_pid):
            os.kill(old_pid, signal.SIGKILL)
        sup.stop()


@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_interrupted_verify_contains_runtime_never_spawns_beside(
        tmp_path, monkeypatch):
    # 102B: 101B landed an interrupted stop honestly, and an
    # interrupted spawn already contains its child, but the
    # node-verify wait had no interruption landing at all: a
    # Ctrl-C (any BaseException) during the --version wait
    # propagated straight out, leaving the verify runtime
    # alive in no registry (pid=None, orphaned=[]) while
    # _start_locked landed FAILED -- and manual restart then
    # verified again and spawned the real child RUNNING
    # beside the live verify orphan. The interrupted verify
    # must contain its runtime (registering any survivor for
    # the cleanup reaper) before re-raising, exactly as the
    # estop/stop abort twin already does.
    node = shutil.which("node")
    assert node is not None
    verify_pid_file = tmp_path / "verify.pid"
    flag = tmp_path / "failed-once"
    fake = tmp_path / "fakenode"
    fake.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "--version" ]; then\n'
        f"  if [ ! -f {flag} ]; then\n"
        f"    echo $$ > {verify_pid_file}\n"
        f"    touch {flag}\n"
        "    exec sleep 60\n"
        "  fi\n"
        "  echo v24.24.0\n"
        "  exit 0\n"
        "fi\n"
        f'exec {node} "$@"\n',
        encoding="utf-8")
    fake.chmod(0o755)
    sup = SidecarSupervisor(SidecarConfig(
        node_executable=str(fake), startup_timeout_s=10.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        health_probe_interval_s=0.2,
        health_probe_timeout_s=2.0))
    real_raise_if_spawn_stop = (
        SidecarSupervisor._raise_if_spawn_stop)
    interrupted = []

    def interrupted_raise_if_spawn_stop(self):
        # The verify wait polls this fence every 10ms; land
        # the interruption there, once the verify runtime is
        # really up and sleeping.
        if not interrupted and verify_pid_file.exists() and (
                verify_pid_file.read_text(
                    encoding="utf-8").strip().isdigit()):
            interrupted.append(True)
            raise KeyboardInterrupt()
        return real_raise_if_spawn_stop(self)

    monkeypatch.setattr(
        SidecarSupervisor, "_raise_if_spawn_stop",
        interrupted_raise_if_spawn_stop)
    verify_pid = None
    try:
        with pytest.raises(KeyboardInterrupt):
            sup.start()
        verify_pid = int(
            verify_pid_file.read_text(encoding="utf-8"))
        # The verify runtime must not outlive the interruption
        # invisibly: contained dead, or registered as the
        # survivor the cleanup reaper/manual restart owns.
        assert wait_until(
            lambda: not _pid_alive(verify_pid)
            or sup.status()["orphaned_pids"]
            or sup.pid == verify_pid,
            timeout_s=5.0), sup.status()
        status = sup.status()
        assert status["state"] == "failed", status
        assert status["needs_manual_restart"] is True, status
        # Manual restart is the recovery, and it must never
        # spawn beside a still-live verify orphan.
        try:
            result = sup.restart()
        except SidecarError:
            # Refusal beside a registered survivor is honest;
            # a transient refusal with the orphan already
            # contained dead retries the manual recovery. The
            # invariant under test is only that no RUNNING
            # child ever stands beside the live orphan.
            assert sup.pid is None or not _pid_alive(
                verify_pid), sup.status()
            if _pid_alive(verify_pid):
                os.kill(verify_pid, signal.SIGKILL)
                assert wait_until(
                    lambda: not _pid_alive(verify_pid),
                    timeout_s=5.0)
            result = sup.restart()
        assert result["status"] == "ok"
        assert not _pid_alive(verify_pid), (
            "restart spawned beside the interrupted verify's "
            f"live runtime: {sup.status()}")
        assert sup.health()["status"] == "ok"
        assert sup.pid not in (None, verify_pid), sup.status()
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
    finally:
        if verify_pid is not None and _pid_alive(verify_pid):
            os.kill(verify_pid, signal.SIGKILL)
        sup.stop()


@pytest.mark.skipif(os.name != "posix", reason="SIGINT queue probe is POSIX")
def test_interrupted_queued_stop_and_estop_still_kill_child():
    # 103B: 101B landed a stop interrupted in its drain and
    # 102B contained an interrupted verify, but a stop /
    # emergency stop interrupted while still queued behind
    # the lifecycle lock (Ctrl-C during a concurrent spawn /
    # restart) lost its kill outright: the intent/latch
    # landed, callers refused, yet after the holder released
    # nobody ever killed the child -- it stood RUNNING
    # (emergency: RUNNING under the latch) indefinitely,
    # desktop actions outliving the emergency stop. The
    # queued kill must transfer to a tracked deferred owner
    # that lands or stands down under the same generation
    # fences (67B/68B), then re-raise the interruption.
    import threading

    def run_mode(mode: str) -> None:
        sup = SidecarSupervisor(SidecarConfig(
            startup_timeout_s=10.0, shutdown_grace_s=2.0,
            request_timeout_s=5.0, backoff_base_s=0.1,
            backoff_max_s=1.0, health_probe_interval_s=0.2,
            health_probe_timeout_s=2.0))
        sup.start()
        old_pid = sup.pid
        assert old_pid is not None
        held = threading.Event()
        release = threading.Event()

        def hold() -> None:
            sup._lifecycle_lock.acquire()
            held.set()
            release.wait(timeout=15.0)
            sup._lifecycle_lock.release()

        holder = threading.Thread(target=hold, daemon=True)
        holder.start()
        assert held.wait(timeout=5.0)
        timer = threading.Timer(
            0.5, lambda: os.kill(os.getpid(), signal.SIGINT))
        try:
            timer.start()
            action = (
                sup.stop if mode == "stop"
                else sup.emergency_stop)
            with pytest.raises(KeyboardInterrupt):
                action()
            timer.cancel()
            # Intent/latch landed before the interruption.
            if mode == "emergency":
                assert sup.emergency_stopped is True
            assert _pid_alive(old_pid), "model broken: child died"
            release.set()
            holder.join(timeout=5.0)
            assert not holder.is_alive()
            # The deferred owner performs the queued kill once
            # the holder releases: no live child beside the
            # stopped/latched truth, manual surface standing.
            assert wait_until(
                lambda: not _pid_alive(old_pid)
                and sup.state is SupervisorState.STOPPED,
                timeout_s=10.0), (mode, sup.status())
            status = sup.status()
            assert status["pid"] is None, (mode, status)
            assert status["needs_manual_restart"] is True, (
                mode, status)
            assert status["emergency_stopped"] is (
                mode == "emergency"), (mode, status)
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
                mode, sup.status())
            # Manual restart is the recovery either way.
            assert sup.restart()["status"] == "ok"
            assert sup.health()["status"] == "ok"
            assert sup.pid not in (None, old_pid), sup.status()
            assert sup.emergency_stopped is False
            sup.stop()
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
        finally:
            timer.cancel()
            release.set()
            holder.join(timeout=5.0)
            if _pid_alive(old_pid):
                os.kill(old_pid, signal.SIGKILL)
            sup.stop()

    for mode in ("stop", "emergency"):
        run_mode(mode)


def test_interrupted_post_spawn_install_lands_failed_no_orphan(
        monkeypatch):
    # 104B: 101B landed an interrupted stop, 102B contained an
    # interrupted verify and 103B transferred an interrupted
    # queued kill, but _start_locked's post-spawn install
    # segment (latched / plain-stop fence kill, descendant
    # capture, monitor start) sat outside every interruption
    # landing. A Ctrl-C in the latched fence kill left the
    # supervisor resting in STARTING with the fresh child
    # alive in no registry (pid=None, orphaned=[]) and manual
    # restart spawned RUNNING beside the orphan; a Ctrl-C in
    # the post-install capture rested in STARTING with
    # needs_manual_restart=False and no monitor. The install
    # segment must land honest FAILED with the child
    # registered for the cleanup reaper / manual restart,
    # then re-raise the interruption untouched.
    real_spawn = SidecarSupervisor._spawn_and_handshake
    real_kill = SidecarSupervisor._kill_child
    real_capture = SidecarSupervisor._capture_descendants

    def run_mode(mode: str) -> None:
        sup = SidecarSupervisor(SidecarConfig(
            startup_timeout_s=10.0, shutdown_grace_s=2.0,
            request_timeout_s=5.0, backoff_base_s=0.1,
            backoff_max_s=1.0, health_probe_interval_s=0.2,
            health_probe_timeout_s=2.0))
        spawned: dict[str, int] = {}
        armed: list[bool] = []

        def spawn_then_arm(self):
            child = real_spawn(self)
            if not spawned:  # first spawn only, not recovery
                spawned["pid"] = child.proc.pid
                if mode == "latched":
                    self._latch_emergency_stop()
                armed.append(True)
            return child

        def kill_interrupted(self, child, wait_s=5.0):
            if armed:
                armed.clear()
                raise KeyboardInterrupt()
            return real_kill(self, child, wait_s)

        def capture_interrupted(proc):
            if armed:
                armed.clear()
                raise KeyboardInterrupt()
            return real_capture(proc)

        monkeypatch.setattr(
            SidecarSupervisor, "_spawn_and_handshake",
            spawn_then_arm)
        monkeypatch.setattr(
            SidecarSupervisor, "_kill_child", kill_interrupted)
        monkeypatch.setattr(
            SidecarSupervisor, "_capture_descendants",
            staticmethod(capture_interrupted))
        orphan_pid = None
        try:
            with pytest.raises(KeyboardInterrupt):
                sup.start()
            orphan_pid = spawned["pid"]
            # Honest resting truth, never STARTING: FAILED
            # stands for manual restart, or the cleanup
            # reaper already reaped the child into STOPPED
            # (manual surface either way), and the fresh
            # child is registered -- reported pid or
            # orphaned -- never invisible while alive.
            assert wait_until(
                lambda: sup.status()["state"]
                in ("failed", "stopped")
                and sup.status()["needs_manual_restart"] is True,
                timeout_s=5.0), (mode, sup.status())
            assert wait_until(
                lambda: not _pid_alive(orphan_pid)
                or sup.pid == orphan_pid
                or orphan_pid in sup.status()["orphaned_pids"],
                timeout_s=5.0), (mode, sup.status())
            assert sup.status()["emergency_stopped"] is (
                mode == "latched"), (mode, sup.status())
            # Manual restart is the recovery and must never
            # spawn beside the still-live fresh child.
            assert sup.restart()["status"] == "ok"
            assert sup.health()["status"] == "ok"
            assert sup.pid not in (None, orphan_pid), (
                mode, sup.status())
            assert wait_until(
                lambda: not _pid_alive(orphan_pid),
                timeout_s=5.0), (mode, sup.status())
            status = sup.status()
            assert status["state"] == "running", (mode, status)
            assert status["needs_manual_restart"] is False, (
                mode, status)
            assert status["orphaned_pids"] == [], (mode, status)
            sup.stop()
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
        finally:
            monkeypatch.undo()
            if orphan_pid is not None and _pid_alive(orphan_pid):
                os.kill(orphan_pid, signal.SIGKILL)
            sup.stop()

    for mode in ("latched", "capture"):
        run_mode(mode)


def test_interrupted_call_slot_recheck_releases_slot(monkeypatch):
    # 105B: 101B-104B landed interrupted stop / verify /
    # queued kill / post-spawn install, but call()'s
    # post-acquire recheck segment sat between acquiring a
    # call slot and the try/finally that releases it. That
    # segment calls the user-supplied global-estop probe;
    # the probe raising (or a Ctrl-C landing there)
    # leaked the slot forever -- the semaphore is built
    # only in __init__ and neither stop() nor restart()
    # resets it, so no recovery path ever returned the
    # slot and 48 such interruptions wedged every decision
    # call behind the queue timeout beside a healthy
    # RUNNING child. The held slot must release on every
    # exit from the recheck segment, interruption
    # re-raised untouched.
    from src.dual_engine.supervisor import _MAX_CONCURRENT_CALLS

    def available_slots(sup) -> int:
        tokens = []
        while True:
            token = object()
            if not sup._acquire_call_slot(token, 0):
                break
            tokens.append(token)
        for token in tokens:
            sup._release_call_slot(token)
        return len(tokens)

    for mode in ("interrupt", "probe-error"):
        sup = SidecarSupervisor(SidecarConfig(
            startup_timeout_s=10.0, shutdown_grace_s=2.0,
            request_timeout_s=5.0, backoff_base_s=0.1,
            backoff_max_s=1.0, health_probe_interval_s=0.2,
            health_probe_timeout_s=2.0))
        sup.start()
        try:
            assert available_slots(sup) == _MAX_CONCURRENT_CALLS
            probe_calls: list[int] = []

            def flaky_probe(mode=mode,
                            probe_calls=probe_calls) -> bool:
                probe_calls.append(1)
                # Call 1 is call()'s entry fence; call 2 is
                # the post-acquire recheck, slot in hand.
                if len(probe_calls) == 2:
                    if mode == "interrupt":
                        raise KeyboardInterrupt()
                    raise RuntimeError("estop probe exploded")
                return False

            monkeypatch.setattr(
                sup, "_global_estop_active", flaky_probe)
            with pytest.raises(
                    KeyboardInterrupt if mode == "interrupt"
                    else RuntimeError):
                sup.call("probe.echo", {"message": "x"})
            monkeypatch.undo()
            # No slot leaked, the healthy child still
            # serves, and manual restart (which cannot
            # reset the semaphore) keeps the full bound.
            assert available_slots(sup) == _MAX_CONCURRENT_CALLS, (
                mode, sup.status())
            assert sup.call(
                "probe.echo", {"message": "y"})["message"] == "y"
            assert sup.restart()["status"] == "ok"
            assert available_slots(sup) == _MAX_CONCURRENT_CALLS, (
                mode, sup.status())
            assert sup.call(
                "probe.echo", {"message": "z"})["message"] == "z"
            sup.stop()
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
        finally:
            monkeypatch.undo()
            sup.stop()


def test_interrupted_thread_start_leaves_no_standing_registry_entry(
        monkeypatch):
    # 106B: every bounded/auxiliary thread is registered
    # before start, and a registered-but-unstarted thread
    # (ident None) deliberately counts as standing (94B) --
    # but the start-failure cleanup in _run_bounded,
    # _call_client_bounded, _start_aux_thread and the
    # cleanup monitor caught Exception only. A Ctrl-C
    # landing in Thread.start() left the unstarted entry
    # standing forever: the health slot's circuit breaker
    # wedged once its deadline passed, the decision-call
    # cap leaked a reservation, is_fully_stopped never
    # read clean again (reset/forget blocked over a
    # thread that never ran), and the cleanup monitor
    # pointer/flag pointed at a monitor that never
    # started. An interrupted start must remove its
    # registration (only when the thread truly never
    # started) and re-raise untouched.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    real_start = threading.Thread.start
    armed: list[str] = []

    def interrupted_start(self):
        if armed and self.name == armed[0]:
            armed.clear()
            raise KeyboardInterrupt()
        return real_start(self)

    monkeypatch.setattr(threading.Thread, "start", interrupted_start)
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.2,
        health_probe_timeout_s=2.0)
    sup = SidecarSupervisor(config)
    sup.start()
    try:
        # Bounded control slot (health): no unstarted
        # entry stands, the healthy child still serves.
        armed.append("dual-engine-health")
        with pytest.raises(KeyboardInterrupt):
            sup.health()
        assert not armed
        assert all(
            entry[1].ident is not None
            for entries in sup._bounded_calls.values()
            for entry in entries), sup._bounded_calls
        assert sup.health()["status"] == "ok"

        # Decision call: the in-flight reservation is
        # returned, later calls are not capped by a
        # thread that never ran.
        armed.append("dual-engine-call")
        with pytest.raises(KeyboardInterrupt):
            sup.call("probe.echo", {"message": "x"})
        assert not armed
        assert wait_until(
            lambda: not sup._inflight_calls, timeout_s=5.0), (
            sup._inflight_calls)
        assert sup.call(
            "probe.echo", {"message": "y"})["message"] == "y"

        # Auxiliary ledger: no unstarted aux entry stands.
        armed.append("dual-engine-test-aux")
        with pytest.raises(KeyboardInterrupt):
            sup._start_aux_thread(
                "dual-engine-test-aux", lambda: None)
        assert not armed
        assert all(
            thread.ident is not None
            for thread in sup._aux_threads), sup._aux_threads

        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
    finally:
        armed.clear()
        sup.stop()

    # Cleanup monitor: an interrupted start clears the
    # monitor pointer and cleanup flag, and a retry
    # really starts the reaper that kills the survivor.
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        start_new_session=True)
    reaper = SidecarSupervisor(config)
    reaper._survivors = [_Child(proc=proc, token="")]
    try:
        armed.append("dual-engine-sidecar-monitor")
        with pytest.raises(KeyboardInterrupt):
            reaper._maybe_start_cleanup_monitor(
                0, preserve_failed=False)
        assert not armed
        assert reaper._monitor is None
        assert reaper._cleanup_survivor_only is False
        assert reaper._maybe_start_cleanup_monitor(
            0, preserve_failed=False) is True
        assert wait_until(
            lambda: proc.poll() is not None, timeout_s=10.0)
        assert wait_until(
            reaper.is_fully_stopped, timeout_s=10.0), (
            reaper.status())
    finally:
        armed.clear()
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=5.0)
        reaper.stop()



def test_interrupted_post_popen_pin_segment_contains_child(
        tmp_path, monkeypatch):
    # 107B: 102B contained an interrupted verify wait and
    # 104B an interrupted post-spawn install, but the
    # segment between Popen and the containment try --
    # root-identity pin (a /proc read) in _verify_node, and
    # _Child registration + pin in _spawn_and_handshake --
    # sat outside every containment. A Ctrl-C landing
    # there left the just-spawned process alive in no
    # registry the cleanup reaper owns (verify: nowhere at
    # all, manual restart spawned beside it; spawn: only
    # _spawning_child, status pid=None orphaned=[] beside
    # the live orphan until a manual restart happened to
    # sweep it). Containment must cover everything after
    # Popen, interruption re-raised untouched.
    node = shutil.which("node")
    assert node is not None
    real_pin = SidecarSupervisor._pin_root_identity

    def run_mode(mode: str) -> None:
        config = dict(
            startup_timeout_s=10.0, shutdown_grace_s=2.0,
            request_timeout_s=5.0, backoff_base_s=0.1,
            backoff_max_s=1.0, health_probe_interval_s=0.2,
            health_probe_timeout_s=2.0)
        if mode == "verify":
            flag = tmp_path / "verify-slept-once"
            fake = tmp_path / "fakenode"
            fake.write_text(
                "#!/bin/sh\n"
                'if [ "$1" = "--version" ]; then\n'
                f"  if [ ! -f {flag} ]; then\n"
                f"    touch {flag}\n"
                "    exec sleep 60\n"
                "  fi\n"
                "  echo v24.24.0\n"
                "  exit 0\n"
                "fi\n"
                f'exec {node} "$@"\n',
                encoding="utf-8")
            fake.chmod(0o755)
            config["node_executable"] = str(fake)
        sup = SidecarSupervisor(SidecarConfig(**config))
        pinned: list = []
        interrupt_on = 1 if mode == "verify" else 2

        def interrupted_pin(cls, proc):
            pinned.append(proc)
            if len(pinned) == interrupt_on:
                if mode == "verify":
                    # 108B: the marker must be on disk before
                    # the pin interrupt kills the runtime --
                    # containment could win the race against
                    # the shell's touch, and restart's verify
                    # then slept again into the 5s verify
                    # timeout (the 107B flake). Waiting here
                    # also proves the runtime reached its
                    # long-lived sleep before containment.
                    assert wait_until(
                        flag.exists, timeout_s=5.0), (
                        mode, proc.pid)
                raise KeyboardInterrupt()
            return real_pin(proc)

        monkeypatch.setattr(
            SidecarSupervisor, "_pin_root_identity",
            classmethod(interrupted_pin))
        try:
            with pytest.raises(KeyboardInterrupt):
                sup.start()
            orphan = pinned[interrupt_on - 1]
            assert wait_until(
                lambda: orphan.poll() is not None,
                timeout_s=5.0), (
                mode, orphan.pid, sup.status())
            status = sup.status()
            assert status["state"] == "failed", (mode, status)
            assert status["pid"] is None, (mode, status)
            assert status["orphaned_pids"] == [], (mode, status)
            assert status["needs_manual_restart"] is True, (
                mode, status)
            monkeypatch.undo()
            assert sup.restart()["status"] == "ok", (
                mode, sup.status())
            assert sup.health()["status"] == "ok"
            assert orphan.poll() is not None
            sup.stop()
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
        finally:
            monkeypatch.undo()
            for proc in pinned:
                if proc.poll() is None:
                    proc.kill()
            sup.stop()

    for mode in ("verify", "spawn"):
        run_mode(mode)


def test_interrupted_containment_registers_survivor_before_kill(
        tmp_path, monkeypatch):
    # 108B: 107B contained the pin segment, but containment
    # itself registered a survivor only after its kill
    # returned -- a second Ctrl-C inside that kill (the
    # impatient double-interrupt, or any BaseException in
    # the kill wait) skipped registration in both faces:
    # spawn's except handler cleared _spawning_child in its
    # finally, verify's _contain_verify_proc never landed
    # the child anywhere. The start landing then found no
    # survivor for its cleanup reaper, status read FAILED
    # pid=None orphaned=[] beside the live orphan, and
    # manual restart spawned beside it. A live containment
    # target must stand in the survivor registry before
    # the kill starts, and leave it only on a clean kill.
    node = shutil.which("node")
    assert node is not None
    real_pin = SidecarSupervisor._pin_root_identity
    real_kill = SidecarSupervisor._kill_child

    def run_mode(mode: str) -> None:
        config = dict(
            startup_timeout_s=10.0, shutdown_grace_s=2.0,
            request_timeout_s=5.0, backoff_base_s=0.1,
            backoff_max_s=1.0, health_probe_interval_s=0.2,
            health_probe_timeout_s=2.0)
        flag = tmp_path / f"verify-slept-once-{mode}"
        if mode == "verify":
            fake = tmp_path / "fakenode108"
            fake.write_text(
                "#!/bin/sh\n"
                'if [ "$1" = "--version" ]; then\n'
                f"  if [ ! -f {flag} ]; then\n"
                f"    touch {flag}\n"
                "    exec sleep 60\n"
                "  fi\n"
                "  echo v24.24.0\n"
                "  exit 0\n"
                "fi\n"
                f'exec {node} "$@"\n',
                encoding="utf-8")
            fake.chmod(0o755)
            config["node_executable"] = str(fake)
        sup = SidecarSupervisor(SidecarConfig(**config))
        pinned: list = []
        interrupt_on = 1 if mode == "verify" else 2
        kill_interrupted: list = []

        def interrupted_pin(cls, proc):
            pinned.append(proc)
            if len(pinned) == interrupt_on:
                if mode == "verify":
                    assert wait_until(
                        flag.exists, timeout_s=5.0), (
                        mode, proc.pid)
                raise KeyboardInterrupt()
            return real_pin(proc)

        def interrupted_kill(self, child, wait_s=5.0):
            # One-shot, live targets only: the verify
            # success sweep kills an already-dead proc and
            # must pass through to the spawn containment.
            if not kill_interrupted \
                    and child.proc.poll() is None:
                kill_interrupted.append(child.proc)
                raise KeyboardInterrupt()
            return real_kill(self, child, wait_s=wait_s)

        monkeypatch.setattr(
            SidecarSupervisor, "_pin_root_identity",
            classmethod(interrupted_pin))
        monkeypatch.setattr(
            SidecarSupervisor, "_kill_child", interrupted_kill)
        try:
            with pytest.raises(KeyboardInterrupt):
                sup.start()
            orphan = pinned[interrupt_on - 1]
            assert kill_interrupted == [orphan], (
                mode, kill_interrupted, sup.status())
            # Registered before the kill, so the start
            # landing's cleanup reaper owns it: it dies
            # without a manual restart, never standing
            # invisible beside FAILED.
            assert wait_until(
                lambda: orphan.poll() is not None,
                timeout_s=5.0), (
                mode, orphan.pid, sup.status())
            status = sup.status()
            assert status["state"] == "failed", (mode, status)
            assert status["orphaned_pids"] == [], (mode, status)
            assert status["needs_manual_restart"] is True, (
                mode, status)
            monkeypatch.undo()
            assert sup.restart()["status"] == "ok", (
                mode, sup.status())
            assert sup.health()["status"] == "ok"
            assert orphan.poll() is not None
            sup.stop()
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
        finally:
            monkeypatch.undo()
            for proc in pinned:
                if proc.poll() is None:
                    proc.kill()
            sup.stop()

    for mode in ("verify", "spawn"):
        run_mode(mode)


def test_interrupted_starting_notify_lands_failed_never_wedges():
    # 109B: 102B/104B landed interruptions in the verify /
    # spawn / install segments, but _start_locked set
    # STARTING (and notified the state observer -- user
    # code that can block) before its try began. A Ctrl-C
    # in that notify propagated with no landing at all:
    # the supervisor rested in STARTING with no child, no
    # monitor and needs_manual_restart=False forever --
    # ensure_running only timed out, plain start refused
    # STARTING, and nothing owned recovery. The STARTING
    # set belongs inside the same landing as every later
    # segment: honest FAILED, interruption re-raised,
    # manual restart recovers. Restart face twin: its
    # stop-first already killed the old child and cleared
    # the latch, so the wedge stood beside no child at all.
    def run_mode(mode: str) -> None:
        armed: list[bool] = []

        def observer(state: SupervisorState) -> None:
            if armed and state is SupervisorState.STARTING:
                armed.clear()
                raise KeyboardInterrupt()

        sup = SidecarSupervisor(
            SidecarConfig(
                startup_timeout_s=10.0, shutdown_grace_s=2.0,
                request_timeout_s=5.0, backoff_base_s=0.1,
                backoff_max_s=1.0, health_probe_interval_s=0.2,
                health_probe_timeout_s=2.0),
            on_state_change=observer)
        try:
            if mode == "restart":
                sup.start()
                assert sup.health()["status"] == "ok"
            armed.append(True)
            action = sup.restart if mode == "restart" else sup.start
            with pytest.raises(KeyboardInterrupt):
                action()
            status = sup.status()
            assert status["state"] == "failed", (mode, status)
            assert status["pid"] is None, (mode, status)
            assert status["needs_manual_restart"] is True, (
                mode, status)
            assert sup.restart()["status"] == "ok", (
                mode, sup.status())
            assert sup.health()["status"] == "ok"
            sup.stop()
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
        finally:
            sup.stop()

    for mode in ("start", "restart"):
        run_mode(mode)


def test_interrupted_post_acquire_setup_releases_lifecycle_lock():
    # 110B: 105B released the call slot when the post-acquire
    # recheck segment was interrupted, but start()/restart()
    # acquired the lifecycle lock and only then set up the
    # spawn-stop thread-local before their try/finally began.
    # A Ctrl-C landing in that setup segment leaked the lock
    # forever: it is an RLock, so the interrupting thread
    # itself could still stop/restart, but every other
    # thread's stop / emergency-stop kill queued behind the
    # leaked level indefinitely -- the latch landed, callers
    # refused, and the child kept running under it. The
    # acquire belongs inside the same try/finally that
    # releases it, interruption re-raised untouched.
    import threading

    class _InterruptedLocal:
        lazy_first_start = False

        def __init__(self) -> None:
            self._generation = None
            self.armed = False

        @property
        def generation(self):
            return self._generation

        @generation.setter
        def generation(self, value) -> None:
            if self.armed:
                self.armed = False
                raise KeyboardInterrupt()
            self._generation = value

    def run_mode(mode: str) -> None:
        sup = SidecarSupervisor(
            SidecarConfig(
                startup_timeout_s=10.0, shutdown_grace_s=2.0,
                request_timeout_s=5.0, backoff_base_s=0.1,
                backoff_max_s=1.0, health_probe_interval_s=0.2,
                health_probe_timeout_s=2.0))
        local = _InterruptedLocal()
        sup._spawn_stop_local = local  # type: ignore[assignment]
        stopper = None
        try:
            if mode == "restart":
                sup.start()
                assert sup.health()["status"] == "ok"
            local.armed = True
            action = sup.restart if mode == "restart" else sup.start
            with pytest.raises(KeyboardInterrupt):
                action()
            # Another thread's stop must still land: a leaked
            # lifecycle level queues it forever.
            stopper = threading.Thread(target=sup.stop, daemon=True)
            stopper.start()
            stopper.join(timeout=10.0)
            assert not stopper.is_alive(), (mode, sup.status())
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
                mode, sup.status())
            assert sup.restart()["status"] == "ok", (
                mode, sup.status())
            assert sup.health()["status"] == "ok"
            sup.stop()
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
        finally:
            if stopper is not None and stopper.is_alive():
                # Red-run cleanup: drop the leaked level this
                # thread owns so the queued stop can land.
                sup._lifecycle_lock.release()
                stopper.join(timeout=10.0)
            sup.stop()

    for mode in ("start", "restart"):
        run_mode(mode)


def test_interrupted_stop_handoff_still_kills_child():
    # 111B: 103B transferred a stop / emergency stop
    # interrupted while queued behind the lifecycle lock,
    # but the segment one step earlier had no owner at
    # all: stop() lands its intent (emergency_stop() its
    # latch) and only then hands off to the queued kill
    # body. A Ctrl-C landing in that handoff propagated
    # with the intent/latch standing and nobody ever
    # performing the kill -- the child stood RUNNING
    # (emergency: RUNNING under the latch) indefinitely,
    # callers refusing past a stop that never landed, and
    # only a manual restart (which respawns, the opposite
    # of the stop) recovered. The handoff interruption
    # must transfer the kill to the same tracked deferred
    # owner under the original generation (67B/68B
    # stand-down fences unchanged), then re-raise.
    def run_mode(mode: str) -> None:
        sup = SidecarSupervisor(SidecarConfig(
            startup_timeout_s=10.0, shutdown_grace_s=2.0,
            request_timeout_s=5.0, backoff_base_s=0.1,
            backoff_max_s=1.0, health_probe_interval_s=0.2,
            health_probe_timeout_s=2.0))
        try:
            sup.start()
            assert sup.health()["status"] == "ok"
            old_pid = sup.pid
            assert old_pid is not None
            # Interrupt exactly at the handoff: intent/latch
            # already landed, queued body never entered.
            # The deferred owner re-enters the real body.
            if mode == "stop":
                real_queued = sup._stop_queued
                calls: list[int] = []

                def interrupted_stop_queued(*args, **kwargs):
                    calls.append(1)
                    if len(calls) == 1:
                        raise KeyboardInterrupt()
                    return real_queued(*args, **kwargs)

                sup._stop_queued = interrupted_stop_queued
                action = sup.stop
            else:
                real_queued = sup._emergency_stop_queued
                calls = []

                def interrupted_estop_queued(*args, **kwargs):
                    calls.append(1)
                    if len(calls) == 1:
                        raise KeyboardInterrupt()
                    return real_queued(*args, **kwargs)

                sup._emergency_stop_queued = (
                    interrupted_estop_queued)
                action = sup.emergency_stop
            with pytest.raises(KeyboardInterrupt):
                action()
            if mode == "emergency":
                assert sup.emergency_stopped is True
            # The deferred owner performs the kill: no live
            # child beside the stopped/latched truth.
            assert wait_until(
                lambda: not _pid_alive(old_pid)
                and sup.state is SupervisorState.STOPPED,
                timeout_s=10.0), (mode, sup.status())
            status = sup.status()
            assert status["pid"] is None, (mode, status)
            assert status["needs_manual_restart"] is True, (
                mode, status)
            assert status["emergency_stopped"] is (
                mode == "emergency"), (mode, status)
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
                mode, sup.status())
            # Manual restart is the recovery either way.
            assert sup.restart()["status"] == "ok", (
                mode, sup.status())
            assert sup.health()["status"] == "ok"
            assert sup.pid not in (None, old_pid), sup.status()
            assert sup.emergency_stopped is False
            sup.stop()
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
        finally:
            sup.stop()

    for mode in ("stop", "emergency"):
        run_mode(mode)


def test_interrupted_lifecycle_acquire_grant_releases_level():
    # 112B: 110B moved start()/restart()'s post-acquire setup
    # inside the releasing try/finally, and 103B/111B transfer
    # an interrupted queued stop/emergency kill to a deferred
    # owner -- but every lifecycle entry still records
    # ownership in a flag assigned only after acquire()
    # returns. A Ctrl-C delivered after the lock is granted
    # and before that flag lands (the grant/interrupt race)
    # leaks the RLock level forever: the finally sees
    # not-acquired and releases nothing, so another thread's
    # stop/emergency kill queues indefinitely (start/restart
    # face), and the deferred owner itself blocks behind the
    # leaked level while the child runs on past the landed
    # intent/latch (stop/emergency face). The entry must
    # release a level granted since its entry snapshot when
    # the flag never landed, never an outer level this same
    # thread already held, interruption re-raised untouched.
    import threading

    class GrantThenInterruptLock:
        """Real RLock, except the armed acquire grants the
        level and then raises, modelling a Ctrl-C delivered
        in the grant-to-flag segment."""

        def __init__(self) -> None:
            self._inner = threading.RLock()
            self.armed = False

        def acquire(self, timeout=-1):
            if timeout == -1:
                granted = self._inner.acquire()
            else:
                granted = self._inner.acquire(timeout=timeout)
            if granted and self.armed:
                self.armed = False
                raise KeyboardInterrupt()
            return granted

        def release(self):
            self._inner.release()

        def __enter__(self):
            self.acquire()
            return self

        def __exit__(self, *exc):
            self.release()

    def run_mode(mode: str) -> None:
        sup = SidecarSupervisor(SidecarConfig(
            startup_timeout_s=10.0, shutdown_grace_s=2.0,
            request_timeout_s=5.0, backoff_base_s=0.1,
            backoff_max_s=1.0, health_probe_interval_s=0.2,
            health_probe_timeout_s=2.0))
        lock = GrantThenInterruptLock()
        sup._lifecycle_lock = lock  # type: ignore[assignment]
        stopper = None
        old_pid = None
        try:
            if mode != "start":
                sup.start()
                assert sup.health()["status"] == "ok"
                old_pid = sup.pid
                assert old_pid is not None
            lock.armed = True
            action = {
                "start": sup.start,
                "restart": sup.restart,
                "stop": sup.stop,
                "emergency": sup.emergency_stop,
            }[mode]
            with pytest.raises(KeyboardInterrupt):
                action()
            if mode in ("stop", "emergency"):
                if mode == "emergency":
                    assert sup.emergency_stopped is True
                # The deferred owner performs the kill: it
                # must not block behind a leaked level while
                # the child runs past the intent/latch.
                assert wait_until(
                    lambda: not _pid_alive(old_pid)
                    and sup.state is SupervisorState.STOPPED,
                    timeout_s=10.0), (mode, sup.status())
                assert sup.status()["pid"] is None, (
                    mode, sup.status())
            else:
                # Another thread's stop must still land: a
                # leaked level queues it forever.
                stopper = threading.Thread(
                    target=sup.stop, daemon=True)
                stopper.start()
                stopper.join(timeout=10.0)
                assert not stopper.is_alive(), (
                    mode, sup.status())
                assert wait_until(
                    sup.is_fully_stopped, timeout_s=5.0), (
                    mode, sup.status())
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
                mode, sup.status())
            # Manual restart is the recovery either way.
            assert sup.restart()["status"] == "ok", (
                mode, sup.status())
            assert sup.health()["status"] == "ok"
            if old_pid is not None:
                assert sup.pid not in (None, old_pid), sup.status()
            assert sup.emergency_stopped is False
            sup.stop()
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
        finally:
            if stopper is not None and stopper.is_alive():
                # Red-run cleanup: drop the leaked level this
                # thread owns so the queued stop can land.
                with __import__("contextlib").suppress(Exception):
                    sup._lifecycle_lock.release()
                stopper.join(timeout=10.0)
            if mode in ("stop", "emergency") and old_pid is not None \
                    and _pid_alive(old_pid):
                # Red-run cleanup: unblock the deferred owner.
                with __import__("contextlib").suppress(Exception):
                    sup._lifecycle_lock.release()
                wait_until(
                    lambda: not _pid_alive(old_pid), timeout_s=10.0)
            sup.stop()

    for mode in ("start", "restart", "stop", "emergency"):
        run_mode(mode)


def test_interrupted_registration_to_start_leaves_no_standing_entry():
    # 113B: 106B cleaned up a Ctrl-C inside Thread.start()
    # itself, but every bounded/inflight/aux/cleanup-monitor
    # registration still lands in its ledger under the lock
    # and only then enters the try that starts the thread.
    # A Ctrl-C delivered between registration and that try
    # (modelled here as raising on the registration lock
    # segment's exit, entry standing, thread unstarted)
    # left the ident-None entry standing forever: the
    # health slot's breaker wedged once its deadline
    # passed, the decision-call cap leaked a reservation,
    # is_fully_stopped never read clean again, and the
    # cleanup monitor pointer/flag pointed at a monitor
    # that never started with no reaper owning the
    # survivor. Registration and start must share one
    # cleanup: an unstarted entry is removed (only when it
    # truly never started), interruption re-raised.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    class InterruptAfterRegistrationLock:
        """Real RLock; when armed, the lock segment that
        leaves a matching unstarted registration standing
        raises on exit -- a Ctrl-C in the
        registration-to-start segment."""

        def __init__(self, sup) -> None:
            self._inner = threading.RLock()
            self._sup = sup
            self.armed: str | None = None

        def _registered_unstarted(self) -> bool:
            sup = self._sup
            if self.armed == "health":
                return any(
                    entry[1].ident is None
                    and entry[1].name == "dual-engine-health"
                    for entries in sup._bounded_calls.values()
                    for entry in entries)
            if self.armed == "call":
                return any(
                    thread.ident is None
                    and thread.name == "dual-engine-call"
                    for _child, thread in sup._inflight_calls)
            if self.armed == "aux":
                return any(
                    thread.ident is None
                    and thread.name == "dual-engine-test-aux"
                    for thread in sup._aux_threads)
            if self.armed == "cleanup":
                return (
                    sup._monitor is not None
                    and sup._monitor.ident is None
                    and sup._cleanup_survivor_only)
            return False

        def acquire(self, timeout=-1):
            if timeout == -1:
                return self._inner.acquire()
            return self._inner.acquire(timeout=timeout)

        def release(self):
            self._inner.release()

        def __enter__(self):
            self.acquire()
            return self

        def __exit__(self, *exc):
            fire = (
                self.armed is not None
                and self._registered_unstarted())
            if fire:
                self.armed = None
            self.release()
            if fire:
                raise KeyboardInterrupt()

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.2,
        health_probe_timeout_s=2.0)
    sup = SidecarSupervisor(config)
    lock = InterruptAfterRegistrationLock(sup)
    sup._lock = lock  # type: ignore[assignment]
    sup.start()
    try:
        # Bounded control slot (health).
        lock.armed = "health"
        with pytest.raises(KeyboardInterrupt):
            sup.health()
        assert lock.armed is None
        assert all(
            entry[1].ident is not None
            for entries in sup._bounded_calls.values()
            for entry in entries), sup._bounded_calls
        assert sup.health()["status"] == "ok"

        # Decision call in-flight reservation.
        lock.armed = "call"
        with pytest.raises(KeyboardInterrupt):
            sup.call("probe.echo", {"message": "x"})
        assert lock.armed is None
        assert wait_until(
            lambda: not sup._inflight_calls, timeout_s=5.0), (
            sup._inflight_calls)
        assert sup.call(
            "probe.echo", {"message": "y"})["message"] == "y"

        # Auxiliary ledger.
        lock.armed = "aux"
        with pytest.raises(KeyboardInterrupt):
            sup._start_aux_thread(
                "dual-engine-test-aux", lambda: None)
        assert lock.armed is None
        assert all(
            thread.ident is not None
            for thread in sup._aux_threads), sup._aux_threads

        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
            sup.status())
    finally:
        lock.armed = None
        sup.stop()

    # Cleanup monitor: pointer and flag cleared, a retry
    # really starts the reaper that kills the survivor.
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        start_new_session=True)
    reaper = SidecarSupervisor(config)
    reaper_lock = InterruptAfterRegistrationLock(reaper)
    reaper._lock = reaper_lock  # type: ignore[assignment]
    reaper._survivors = [_Child(proc=proc, token="")]
    try:
        reaper_lock.armed = "cleanup"
        with pytest.raises(KeyboardInterrupt):
            reaper._maybe_start_cleanup_monitor(
                0, preserve_failed=False)
        assert reaper_lock.armed is None
        assert reaper._monitor is None
        assert reaper._cleanup_survivor_only is False
        assert reaper._maybe_start_cleanup_monitor(
            0, preserve_failed=False) is True
        assert wait_until(
            lambda: proc.poll() is not None, timeout_s=10.0)
        assert wait_until(
            reaper.is_fully_stopped, timeout_s=10.0), (
            reaper.status())
    finally:
        reaper_lock.armed = None
        if proc.poll() is None:
            proc.kill()
        reaper.stop()


def test_delivery_crash_fence_health_handshake_call():
    """Regression (114B): 78B fenced a crash landing in the
    delivery segment of start()/restart()/ensure_running(),
    but the control/decision surfaces never learned it.
    health()/handshake() fence estop/plain-stop/cancel after
    the bounded call returns and then deliver ok, and call()
    fences superseded then cancel and delivers the verdict --
    a crash landing in that return segment (after call()'s
    own superseded fence inside the bounded thread already
    passed) was handed a healthy verdict / decision over a
    corpse while the monitor was still in backoff, exactly
    what the 78B fences refuse one surface over. Delivery
    must recheck the live child last and fail closed
    retryable; the monitor's bounded recovery still owns
    the crash."""
    # health(): crash in the return segment after the
    # bounded call (and its internal superseded fence)
    # already passed.
    sup = SidecarSupervisor(FAST)
    sup.start()
    real_bounded = sup._run_bounded
    armed = [True]

    def bounded_then_crash(*args, **kwargs):
        result = real_bounded(*args, **kwargs)
        if armed[0]:
            armed[0] = False
            sup.kill_child_for_test()
        return result

    sup._run_bounded = bounded_then_crash  # type: ignore[method-assign]
    try:
        with pytest.raises(SidecarError) as health_exc:
            sup.health()
        assert "superseded" in health_exc.value.message
        sup._run_bounded = real_bounded  # type: ignore[method-assign]
        sup.ensure_running(allow_start=False, wait_s=15.0)
        assert sup.health()["status"] == "ok"

        # handshake(): same return segment, same fence.
        armed[0] = True
        sup._run_bounded = bounded_then_crash  # type: ignore[method-assign]
        with pytest.raises(SidecarError) as handshake_exc:
            sup.handshake()
        assert "superseded" in handshake_exc.value.message
        sup._run_bounded = real_bounded  # type: ignore[method-assign]
        sup.ensure_running(allow_start=False, wait_s=15.0)
        assert sup.health()["status"] == "ok"

        # call(): crash after the superseded fence passed,
        # in the cancel/delivery segment.
        real_superseded = sup._raise_if_call_superseded
        armed[0] = True

        def superseded_then_crash(child):
            real_superseded(child)
            if armed[0]:
                armed[0] = False
                sup.kill_child_for_test()

        sup._raise_if_call_superseded = (  # type: ignore[method-assign]
            superseded_then_crash)
        with pytest.raises(SidecarError) as call_exc:
            sup.call("probe.echo", {"message": "x"})
        assert "superseded" in call_exc.value.message
        sup._raise_if_call_superseded = (  # type: ignore[method-assign]
            real_superseded)
        sup.ensure_running(allow_start=False, wait_s=15.0)
        assert sup.call(
            "probe.echo", {"message": "y"})["message"] == "y"
    finally:
        sup.stop()


def test_is_fully_stopped_false_while_lifecycle_entry_in_flight():
    # 115B: is_fully_stopped counted the child, survivors,
    # spawning child, monitor and every abandoned/in-flight
    # thread ledger -- but not a lifecycle entry itself. A
    # start() blocked in its STARTING observer notify (user
    # code, 109B) has no child, no spawning child and no
    # monitor yet, and a restart() blocked in the STOPPED
    # notify of its stop-first segment has just cleared all
    # three: both read fully stopped while the entry was
    # still going to spawn, so reset/forget could drop the
    # supervisor and the child then came up RUNNING outside
    # supervision beside the replacement default (the
    # emergency-default face likewise read a first start in
    # flight as never-started and left it unlatched). A
    # lifecycle entry in flight on another thread is not
    # fully stopped; the entry's own thread still reads the
    # process truth (restart's global-estop fence).
    import threading

    entered = threading.Event()
    release = threading.Event()
    armed: list[SupervisorState] = []

    def observer(state: SupervisorState) -> None:
        if armed and state is armed[0]:
            armed.clear()
            entered.set()
            release.wait(timeout=15.0)

    sup = SidecarSupervisor(FAST, on_state_change=observer)
    errors: list[BaseException] = []

    def run(action) -> None:
        try:
            action()
        except BaseException as exc:  # noqa: BLE001 - re-raised below
            errors.append(exc)

    try:
        # Leg 1: first start blocked in the STARTING notify.
        armed.append(SupervisorState.STARTING)
        starter = threading.Thread(
            target=run, args=(sup.start,), daemon=True)
        starter.start()
        assert entered.wait(timeout=10.0), sup.status()
        assert sup.status()["state"] == "starting", sup.status()
        assert not sup.is_fully_stopped(), sup.status()
        release.set()
        starter.join(timeout=15.0)
        assert not starter.is_alive(), sup.status()
        assert not errors, errors
        assert sup.health()["status"] == "ok"

        # Leg 2: restart blocked in its stop-first STOPPED
        # notify -- old child and monitor already cleared,
        # respawn still ahead of it.
        entered.clear()
        release.clear()
        armed.append(SupervisorState.STOPPED)
        restarter = threading.Thread(
            target=run, args=(sup.restart,), daemon=True)
        restarter.start()
        assert entered.wait(timeout=10.0), sup.status()
        assert sup.status()["state"] == "stopped", sup.status()
        assert sup.pid is None, sup.status()
        assert not sup.is_fully_stopped(), sup.status()
        release.set()
        restarter.join(timeout=15.0)
        assert not restarter.is_alive(), sup.status()
        assert not errors, errors
        assert sup.health()["status"] == "ok"

        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
            sup.status())
    finally:
        release.set()
        sup.stop()


def test_interrupted_call_slot_grant_releases_only_granted_slot(
        monkeypatch):
    # 116B: 105B released the call slot on every exit from
    # the post-acquire recheck segment and 112B closed the
    # lifecycle lock's grant-to-flag segment, but call()'s
    # slot itself still leaked when the interruption landed
    # after BoundedSemaphore.acquire() granted the slot and
    # before slot_held=True landed (or inside acquire after
    # it decremented the value): the semaphore is built only
    # in __init__, neither stop() nor restart() resets it,
    # and 48 such interruptions wedged every decision call
    # behind the queue timeout beside a healthy RUNNING
    # child. The caller also cannot distinguish that from
    # an interruption while still queued (nothing granted):
    # releasing blindly there steals another caller's slot
    # and over-admits past the sidecar connection cap. The
    # grant must be recorded in a ledger the interruption
    # path can consult, releasing exactly the granted slot.
    from src.dual_engine.supervisor import _MAX_CONCURRENT_CALLS

    def available_slots(sup) -> int:
        tokens = []
        while True:
            token = object()
            if not sup._acquire_call_slot(token, 0):
                break
            tokens.append(token)
        for token in tokens:
            sup._release_call_slot(token)
        return len(tokens)

    sup = SidecarSupervisor(SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.2,
        health_probe_timeout_s=2.0))
    sup.start()
    try:
        assert available_slots(sup) == _MAX_CONCURRENT_CALLS
        real_acquire = sup._acquire_call_slot
        armed = [True]

        def grant_then_interrupt(token, timeout_s):
            granted = real_acquire(token, timeout_s)
            if granted and armed:
                armed.clear()
                raise KeyboardInterrupt()
            return granted

        monkeypatch.setattr(
            sup, "_acquire_call_slot", grant_then_interrupt)
        with pytest.raises(KeyboardInterrupt):
            sup.call("probe.echo", {"message": "x"})
        monkeypatch.undo()
        # The granted slot came back, the healthy child
        # still serves, and restart keeps the full bound.
        assert available_slots(sup) == _MAX_CONCURRENT_CALLS, (
            sup.status())
        assert sup.call(
            "probe.echo", {"message": "y"})["message"] == "y"
        assert sup.restart()["status"] == "ok"
        assert available_slots(sup) == _MAX_CONCURRENT_CALLS, (
            sup.status())
        # Queued twin: an interruption before any grant
        # must not release (steal) another caller's slot.
        held = []
        while True:
            token = object()
            if not sup._acquire_call_slot(token, 0):
                break
            held.append(token)
        assert len(held) == _MAX_CONCURRENT_CALLS

        def interrupt_while_queued(token, timeout_s):
            raise KeyboardInterrupt()

        monkeypatch.setattr(
            sup, "_acquire_call_slot", interrupt_while_queued)
        with pytest.raises(KeyboardInterrupt):
            sup.call("probe.echo", {"message": "x"})
        monkeypatch.undo()
        assert available_slots(sup) == 0, sup.status()
        for token in held:
            sup._release_call_slot(token)
        assert available_slots(sup) == _MAX_CONCURRENT_CALLS, (
            sup.status())
        assert sup.call(
            "probe.echo", {"message": "z"})["message"] == "z"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
    finally:
        monkeypatch.undo()
        sup.stop()


def test_monitor_base_exception_death_lands_failed_manual_restart():
    # 117B: the monitor loop lands honest FAILED when it dies
    # on an Exception ("monitor must never die silently"), but
    # a BaseException escaping it -- the state observer is
    # user code and _notify_state only guards Exception, so an
    # observer calling sys.exit() in the monitor thread, a
    # global-estop probe raising SystemExit, or a client
    # health call raising a BaseException subclass all escape
    # the Exception landing -- killed the one supervision
    # thread with no landing at all: state stayed RUNNING over
    # the respawned child, needs_manual_restart=False, and
    # the next crash rested in RUNNING over a corpse (status
    # "restarting" forever, ensure only timing out) with no
    # recovery surface. Monitor death must land the same
    # FAILED/manual-restart truth whatever it dies of, then
    # re-raise untouched; a terminal STOPPED/FAILED landing
    # already made (cleanup notify) must not be overwritten.
    class _MonitorKill(BaseException):
        pass

    armed: list[bool] = []

    # 131B superseded this test's original injection face:
    # an observer BaseException on the respawn RUNNING
    # notify no longer kills supervision (a successor
    # monitor stands before that notify, the 126B manual
    # face), covered by
    # test_monitor_respawn_running_notify_blocking_observer_
    # owner_stands. Inject the death on the health-probe
    # tick instead -- the client-health BaseException face
    # named above -- which still kills the owning monitor
    # over the live RUNNING child.
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    sup.start()
    try:
        old_pid = sup.pid
        assert sup.health()["status"] == "ok"
        real_probe = sup._probe_health

        def killing_probe(child, generation):
            if armed:
                armed.clear()
                raise _MonitorKill()
            return real_probe(child, generation)

        sup._probe_health = killing_probe  # type: ignore[method-assign]
        armed.append(True)
        assert wait_until(
            lambda: sup.status()["state"] == "failed"
            and sup.status()["needs_manual_restart"] is True,
            timeout_s=10.0), sup.status()
        assert sup._monitor is not None
        # The FAILED landing is published from inside the monitor
        # thread's BaseException handler, before it re-raises and
        # the thread actually exits -- so the state wait above can
        # pass while the thread is still unwinding (CI run
        # 50874636242: state=failed/needs_manual_restart=True with
        # is_alive() still True). Wait on the death itself, the
        # same condition the sibling survivor test waits on,
        # instead of sampling is_alive() once.
        monitor = sup._monitor
        assert wait_until(
            lambda: not monitor.is_alive(), timeout_s=10.0), (
            sup.status())
        assert sup.pid == old_pid, sup.status()
        assert "monitor failed" in (
            sup.status()["last_error"] or ""), sup.status()
        # Manual restart is the recovery surface and works:
        # stop-first joins the dead monitor, respawns fresh.
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        assert sup.status()["needs_manual_restart"] is False
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
            sup.status())
    finally:
        armed.clear()
        sup.stop()


def test_deeply_nested_ready_shaped_line_does_not_kill_stdout_pump(
        tmp_path):
    # 118B: the stdout pump queues only lines that parse as an
    # actual ready event (19B), guarding json.loads with
    # JSONDecodeError only -- but a ready-shaped line nested
    # deeper than the interpreter recursion limit (well inside
    # one 64KiB pump chunk) raises RecursionError instead and
    # killed the pump thread silently. During spawn the real
    # ready line behind it was never queued, so startup timed
    # out over a child that had in fact printed ready; after
    # RUNNING the same death leaves the stdout pipe undrained
    # (child blocks on write, watchdog burns the restart
    # budget) and defeats the 95B/97B pipe-holder truth -- a
    # dead pump reads clean beside an uncaptured descendant
    # still holding the pipe. A diagnostic line must never
    # kill the pump: the poison line is noise, the ready line
    # behind it is received and judged promptly.
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import * as readline from "node:readline";\n'
        'const rl = readline.createInterface({input: process.stdin});\n'
        'rl.once("line", () => {\n'
        '  console.log(\'{"event":"ready","x":\''
        ' + "[".repeat(20000) + "]".repeat(20000) + "}");\n'
        '  console.log(JSON.stringify({event:"ready",'
        'host:"127.0.0.1",port:0,pid:process.pid,'
        'protocol:"x",sidecar_version:"y",'
        'node_version:process.version}));\n'
        '});\n'
        'setTimeout(()=>{}, 30000);\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=5.0,
        shutdown_grace_s=1.0))
    started = time.monotonic()
    try:
        with pytest.raises(SidecarError) as exc:
            sup.start()
        # The ready line was received and judged (malformed
        # port), not buried behind a dead pump until timeout.
        assert "malformed" in exc.value.message, exc.value.message
        assert time.monotonic() - started < 5.0
    finally:
        sup.stop()


@pytest.mark.skipif(os.name != "posix", reason="descendant capture is POSIX")
def test_until_stopped_capture_never_outlives_lost_handle(monkeypatch):
    # 119B: the shutdown descendant capture (88B) is the one
    # capture loop that ignores the child's death -- it runs
    # until its stop event is set, so the sweep continues past
    # the exit while the group/tree lives. Its handle is lost
    # when the start segment is interrupted after the thread
    # actually started (106B pattern: Thread.start() raising
    # KeyboardInterrupt over a started thread), because
    # _shutdown_child guards the start with except Exception
    # only and the caller never receives the (stop, thread)
    # pair to stop. The loop then rescans /proc every 50ms
    # forever, even after the child and its whole tree are
    # dead: the aux ledger entry stands permanently and
    # is_fully_stopped never reads clean again. A capture loop
    # must never outlive its handle: an interrupted start sets
    # its own stop event, and an until_stopped loop whose
    # process group and captured tree are all dead has nothing
    # left to capture and exits on its own.
    import subprocess
    import sys

    sup = SidecarSupervisor(FAST)
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"],
        start_new_session=True)
    capture = None
    try:
        real_start_aux = sup._start_aux_thread

        def interrupting_start(name, target):
            real_start_aux(name, target)
            raise KeyboardInterrupt

        monkeypatch.setattr(
            sup, "_start_aux_thread", interrupting_start)
        with pytest.raises(KeyboardInterrupt):
            sup._start_descendant_capture(proc, until_stopped=True)
        monkeypatch.undo()
        assert wait_until(lambda: not sup._aux_threads, timeout_s=5.0), (
            "interrupted capture start left the until_stopped "
            "loop standing in the aux ledger with no handle "
            "anyone can stop")
        # Lost-handle face: nobody ever sets the stop event,
        # but once the child and its tree are dead the loop
        # must exit instead of rescanning forever.
        capture = sup._start_descendant_capture(
            proc, until_stopped=True)
        proc.kill()
        proc.wait(timeout=5)
        assert wait_until(
            lambda: not capture[1].is_alive(), timeout_s=5.0), (
            "until_stopped capture loop outlived the dead "
            "child and its whole tree")
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
    finally:
        if capture is not None:
            sup._stop_descendant_capture(capture)
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)


def test_monitor_death_over_survivor_starts_cleanup_reaper(monkeypatch):
    # 120B: 117B landed honest FAILED when the monitor dies of
    # a BaseException, but the landing cleared the blocked /
    # cleanup ownership flags and started no reaper -- so a
    # monitor death over a standing kill survivor dropped the
    # one actor that owned it. The respawn face is reachable
    # with the exact causes 117B named: the respawn handshake
    # client raises a BaseException (the spawn containment
    # registers the fresh child as a survivor when its kill
    # fails, exactly as the manual-start landing's cleanup
    # reaper expects, 102B/104B), _restart's spawn-failure
    # handling catches Exception only, and the monitor landing
    # then rested in FAILED/manual-restart with the fresh
    # child alive and unsupervised indefinitely -- no reap,
    # no resume, orphaned=[] beside it. Monitor death over a
    # survivor must hand it to the cleanup reaper (FAILED
    # truth preserved, never a respawn) before the thread
    # exits; a live RUNNING child (117B) keeps its manual
    # surface and is not reaped.
    from src.dual_engine.client import SidecarClient

    class _MonitorKill(BaseException):
        pass

    armed: list[bool] = []
    real_handshake = SidecarClient.handshake

    def killing_handshake(self, **kwargs):
        if armed:
            armed.clear()
            raise _MonitorKill()
        return real_handshake(self, **kwargs)

    sup = SidecarSupervisor(FAST)
    sup.start()
    try:
        old_pid = sup.pid
        assert sup.health()["status"] == "ok"
        monkeypatch.setattr(
            SidecarClient, "handshake", killing_handshake)

        def unkillable_once(child, wait_s=5.0):
            # The spawn containment's kill fails once, so the
            # fresh respawn child stands as a registered
            # survivor; every later kill (the reaper's, or
            # this test's cleanup stop) is the real one.
            del sup.__dict__["_kill_child"]
            return False

        sup._kill_child = unkillable_once  # type: ignore[method-assign]
        armed.append(True)
        sup.kill_child_for_test()
        assert wait_until(
            lambda: sup.status()["state"] == "failed"
            and sup.status()["needs_manual_restart"] is True,
            timeout_s=10.0), sup.status()
        # The survivor is reaped automatically and the FAILED
        # truth stands over no live process, instead of the
        # fresh child running on unsupervised beside it.
        assert wait_until(
            lambda: sup.pid is None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        assert sup.pid != old_pid
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["needs_manual_restart"] is True
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
            sup.status())
        # Manual restart is still the recovery surface.
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
            sup.status())
    finally:
        armed.clear()
        monkeypatch.undo()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        sup.stop()


def test_budget_exhausted_failed_still_reaps_standing_orphan():
    # 121B: an orphan beside the RUNNING child is owned by the
    # monitor's reap tick (29B, status survivor_auto_recovery),
    # but when the serving child then crashes and the restart
    # budget is already exhausted, _restart lands honest
    # FAILED (not survivor-blocked: the orphan never blocked
    # the respawn, the budget did) and the monitor simply
    # returned -- dropping the one actor that owned the
    # orphan. The FAILED/manual-restart truth is right for
    # the serving child, yet the orphan then stood alive and
    # unsupervised indefinitely beside it, where every other
    # FAILED landing over a standing survivor (stop, failed
    # start, monitor death 120B) hands it to a cleanup
    # reaper. The monitor must keep reaping the orphan under
    # the FAILED truth (never a respawn: the budget verdict
    # stands) until it is gone.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=0,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    try:
        assert sup.health()["status"] == "ok"
        real_kill = sup._kill_child
        held: list[bool] = [True]

        def held_kill(child, wait_s=5.0):
            # The orphan survives its reap ticks while held
            # (unkillable/D-state stand-in); every other kill
            # is the real one.
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(_Child(proc=orphan, token="x"))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # Crash the serving child: budget is zero, so recovery
        # lands FAILED/manual-restart without a respawn.
        sup.kill_child_for_test()
        assert wait_until(
            lambda: sup.status()["state"] == "failed"
            and sup.status()["needs_manual_restart"] is True,
            timeout_s=10.0), sup.status()
        assert orphan.poll() is None, sup.status()
        # The orphan becomes killable: it must be reaped
        # automatically under the standing FAILED truth, not
        # left for a manual restart to notice.
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=15.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["needs_manual_restart"] is True
        assert sup.pid is None, sup.status()
        # Manual restart is still the recovery surface.
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=10.0), (
            sup.status())
    finally:
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_monitor_death_beside_running_orphan_still_reaps_orphan():
    # 122B: an orphan beside the RUNNING child is owned by the
    # monitor's reap tick (29B), and 121B kept that reap going
    # when a crash landed budget-exhausted FAILED -- but a
    # monitor death over the same standing orphan dropped the
    # owner again. 120B hands a survivor to the cleanup reaper
    # only for blocked / cleanup ownership or a non-RUNNING
    # state, because that reaper kills the reported child too
    # and a live RUNNING child keeps its 117B manual surface;
    # the orphan beside it is not the serving child, though,
    # and after the FAILED landing it stood alive and
    # unsupervised indefinitely (survivor_auto_recovery=False),
    # where the only recovery -- manual restart -- kills the
    # healthy serving child along with it, exactly what 29B
    # removed. Monitor death must hand the orphan (never the
    # serving child) to an orphan-only reap under the FAILED
    # truth: no respawn, budget/manual verdict unchanged.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    class _MonitorKill(BaseException):
        pass

    armed: list[bool] = []

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    # 131B: the observer BaseException on the respawn
    # RUNNING notify no longer kills supervision (successor
    # stands before the notify); inject the monitor death
    # on its health-probe tick over the live RUNNING child
    # beside the orphan instead.
    sup = SidecarSupervisor(config)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    try:
        assert sup.health()["status"] == "ok"
        real_kill = sup._kill_child
        held: list[bool] = [True]

        def held_kill(child, wait_s=5.0):
            # The orphan survives its reap ticks while held
            # (unkillable/D-state stand-in); every other kill
            # is the real one.
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(_Child(proc=orphan, token="x"))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # Kill the monitor on its probe tick (117B face):
        # RUNNING + the live serving child, with the orphan
        # still standing beside it.
        real_probe = sup._probe_health

        def killing_probe(child, generation):
            if armed:
                armed.clear()
                raise _MonitorKill()
            return real_probe(child, generation)

        sup._probe_health = killing_probe  # type: ignore[method-assign]
        armed.append(True)
        assert wait_until(
            lambda: sup.status()["state"] == "failed"
            and sup.status()["needs_manual_restart"] is True,
            timeout_s=10.0), sup.status()
        serving_pid = sup.pid
        assert serving_pid is not None, sup.status()
        assert orphan.poll() is None, sup.status()
        # The orphan reaper dying in its turn (state already
        # FAILED over the same live child and orphan) must
        # hand the orphan to another orphan-only reap, not
        # escalate to the cleanup reaper that kills the
        # serving child the first landing preserved.
        real_reap = sup._reap_orphans
        reap_kill: list[bool] = [True]
        reap_died: list[bool] = []

        def killing_reap(generation):
            if reap_kill:
                reap_kill.clear()
                reap_died.append(True)
                raise _MonitorKill()
            return real_reap(generation)

        sup._reap_orphans = killing_reap  # type: ignore[method-assign]
        try:
            assert wait_until(
                lambda: bool(reap_died), timeout_s=10.0), \
                sup.status()
            # Give a wrongly-started cleanup reaper its tick:
            # it would kill the serving child while the
            # orphan is still held.
            time.sleep(1.5)
            assert sup.pid == serving_pid, sup.status()
            assert orphan.poll() is None, sup.status()
        finally:
            reap_kill.clear()
            if "_reap_orphans" in sup.__dict__:
                del sup.__dict__["_reap_orphans"]
        # The orphan becomes killable: it must be reaped
        # automatically under the standing FAILED truth,
        # without touching the live serving child.
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=15.0), sup.status()
        assert sup.pid == serving_pid, sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["needs_manual_restart"] is True
        # Manual restart is still the recovery surface.
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=10.0), (
            sup.status())
    finally:
        armed.clear()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_interrupted_install_after_monitor_started_still_reaps_child(
        monkeypatch):
    # 123B: 104B lands an interrupted post-spawn install in
    # FAILED with the cleanup reaper owning the fresh child,
    # and 106B cleans an interrupted Thread.start() that
    # never started -- but a Ctrl-C delivered just after the
    # install monitor really started (the signal lands at
    # the next bytecode boundary, start() already returned
    # internally) left a plain monitor standing: the 104B
    # landing set FAILED and its cleanup start stood down
    # because a monitor was alive, and that plain monitor
    # then read FAILED with no survivor and returned. The
    # fresh child stayed alive and unsupervised
    # indefinitely under FAILED/manual-restart, where every
    # other interrupted-install face is reaped
    # automatically. The started monitor must become the
    # cleanup reaper for the interrupted install (FAILED
    # truth preserved, never a respawn), interruption
    # re-raised untouched.
    import threading

    real_spawn = SidecarSupervisor._spawn_and_handshake
    real_start = threading.Thread.start
    spawned: dict[str, int] = {}
    armed: list[bool] = []

    def spawn_record(self):
        child = real_spawn(self)
        if not spawned:  # first spawn only, not recovery
            spawned["pid"] = child.proc.pid
            armed.append(True)
        return child

    def start_then_interrupt(self):
        result = real_start(self)
        if armed and self.name == "dual-engine-sidecar-monitor":
            armed.clear()
            raise KeyboardInterrupt()
        return result

    monkeypatch.setattr(
        SidecarSupervisor, "_spawn_and_handshake", spawn_record)
    monkeypatch.setattr(threading.Thread, "start", start_then_interrupt)
    sup = SidecarSupervisor(SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.2,
        health_probe_timeout_s=2.0))
    orphan_pid = None
    try:
        with pytest.raises(KeyboardInterrupt):
            sup.start()
        orphan_pid = spawned["pid"]
        # The cleanup ownership reaps the fresh child under
        # the honest FAILED/manual truth; it never stands
        # alive and unsupervised beside it.
        assert wait_until(
            lambda: not _pid_alive(orphan_pid), timeout_s=10.0), (
            sup.status())
        assert wait_until(
            lambda: sup.status()["state"] in ("failed", "stopped")
            and sup.status()["needs_manual_restart"] is True,
            timeout_s=5.0), sup.status()
        # Manual restart is the recovery and never spawns
        # beside the interrupted install's child.
        monkeypatch.undo()
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        assert sup.pid not in (None, orphan_pid), sup.status()
        assert not _pid_alive(orphan_pid)
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=10.0), (
            sup.status())
    finally:
        armed.clear()
        monkeypatch.undo()
        if orphan_pid is not None and _pid_alive(orphan_pid):
            os.kill(orphan_pid, signal.SIGKILL)
        sup.stop()


def test_failed_notify_base_exception_still_starts_cleanup_reaper(
        monkeypatch):
    # 124B: 120B put the monitor-death reaper start in the
    # FAILED notify's finally, because the state observer is
    # user code and _notify_state guards Exception only -- a
    # second BaseException there must not drop survivor
    # ownership. The manual-start FAILED landings never
    # learned it: spawn failure (Exception) and interrupted
    # containment (BaseException, the 120B respawn face on the
    # manual start) both set FAILED, notify the observer, and
    # only then start the cleanup reaper, so an observer
    # raising a BaseException (sys.exit in the callback) on
    # the FAILED notify left the registered kill survivor
    # alive and unsupervised indefinitely
    # (survivor_auto_recovery=False), where the same survivor
    # on every neighbouring face is reaped automatically
    # under the FAILED truth. (The stop/install survivor
    # faces are already backstopped by the 101B/104B outer
    # landings, whose FAILED re-set is a no-op notify.) The
    # reaper start belongs in the notify's finally on these
    # landings too; the observer's BaseException still
    # propagates untouched.
    from src.dual_engine.client import SidecarClient

    class _NotifyKill(BaseException):
        pass

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=1.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    armed: list[bool] = []

    def observer(state: SupervisorState) -> None:
        if armed and state is SupervisorState.FAILED:
            armed.clear()
            raise _NotifyKill()

    real_handshake = SidecarClient.handshake
    for handshake_exc in (RuntimeError("handshake boom"),
                          _NotifyKill()):
        # The handshake client fails (plain Exception leg,
        # then BaseException leg), the spawn containment kill
        # fails once so the fresh child stands as a registered
        # survivor, and the FAILED notify kills the landing in
        # its turn.
        handshake_armed: list[bool] = [True]

        def failing_handshake(
                self, _armed=handshake_armed,
                _exc=handshake_exc, **kwargs):
            if _armed:
                _armed.clear()
                raise _exc
            return real_handshake(self, **kwargs)

        sup = SidecarSupervisor(config, on_state_change=observer)
        fresh_pid = None
        try:
            monkeypatch.setattr(
                SidecarClient, "handshake", failing_handshake)
            real_kill = sup._kill_child

            def unkillable_once(
                    child, wait_s=5.0, _sup=sup,
                    _real_kill=real_kill):
                # Only the spawn containment kill fails; the
                # node-verify containment before it (diagnostic
                # seq 0) and every later kill are the real one.
                if child.diagnostic_seq == 0:
                    return _real_kill(child, wait_s=wait_s)
                del _sup.__dict__["_kill_child"]
                return False

            sup._kill_child = unkillable_once  # type: ignore[method-assign]
            armed.append(True)
            with pytest.raises(_NotifyKill):
                sup.start()
            assert sup.status()["state"] == "failed", sup.status()
            fresh_pid = sup.pid
            assert fresh_pid is not None, sup.status()
            assert _pid_alive(fresh_pid), sup.status()
            # The cleanup reaper owns the fresh child under the
            # preserved FAILED/manual truth; it never stands
            # alive and unsupervised beside it.
            assert wait_until(
                lambda _pid=fresh_pid: not _pid_alive(_pid),
                timeout_s=10.0), sup.status()
            assert sup.status()["state"] == "failed", sup.status()
            assert sup.status()["needs_manual_restart"] is True
            monkeypatch.undo()
            assert sup.restart()["status"] == "ok"
            assert sup.health()["status"] == "ok"
            assert sup.pid not in (None, fresh_pid), sup.status()
            sup.stop()
            assert wait_until(
                sup.is_fully_stopped, timeout_s=10.0), sup.status()
        finally:
            armed.clear()
            handshake_armed.clear()
            monkeypatch.undo()
            if "_kill_child" in sup.__dict__:
                del sup.__dict__["_kill_child"]
            if fresh_pid is not None and _pid_alive(fresh_pid):
                os.kill(fresh_pid, signal.SIGKILL)
            sup.stop()


def test_terminal_stopped_notify_base_exception_not_overwritten():
    # 125B: 124B put the cleanup-reaper start in the FAILED
    # notify's finally and 117B's monitor-death landing does
    # not overwrite a terminal STOPPED/FAILED landing already
    # made, but the main-thread clean stop never learned the
    # terminal half: the final STOPPED set lands under the
    # lock, then the state observer (user code, _notify_state
    # guards Exception only) raising a BaseException
    # (sys.exit in the callback) on that notify escaped into
    # the 101B interrupted-stop landing, which overwrote the
    # completed STOPPED with FAILED -- child dead, monitor
    # gone, is_fully_stopped=True, yet state=failed with a
    # "stop interrupted" last_error, plain start() refused
    # sidecar_failed, and only a manual restart could clear
    # a stop that had in fact finished cleanly. The emergency
    # face landed FAILED+latched instead of STOPPED+latched
    # the same way. An interruption after the terminal
    # landing (STOPPED, no survivor standing, no live
    # monitor) must re-raise untouched without overwriting
    # it; an interruption inside the drain keeps the 101B
    # FAILED + cleanup-reaper landing.
    class _NotifyKill(BaseException):
        pass

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    armed: list[bool] = []

    def observer(state: SupervisorState) -> None:
        if armed and state is SupervisorState.STOPPED:
            armed.clear()
            raise _NotifyKill()

    for emergency in (False, True):
        sup = SidecarSupervisor(config, on_state_change=observer)
        sup.start()
        try:
            assert sup.health()["status"] == "ok"
            armed.append(True)
            with pytest.raises(_NotifyKill):
                sup.emergency_stop() if emergency else sup.stop()
            # The stop itself finished cleanly before the
            # notify: the terminal truth stands, nothing is
            # dressed up as a failed stop.
            assert sup.status()["state"] == "stopped", sup.status()
            assert sup.pid is None, sup.status()
            assert sup.status()["orphaned_pids"] == [], sup.status()
            assert sup.status()["emergency_stopped"] is emergency, (
                sup.status())
            assert wait_until(
                sup.is_fully_stopped, timeout_s=10.0), sup.status()
            if emergency:
                # Latched STOPPED recovers by manual restart,
                # exactly as a clean emergency stop does.
                assert sup.restart()["status"] == "ok"
            else:
                assert sup.status()["last_error"] is None, (
                    sup.status())
                # A completed plain stop is an explicit-action
                # surface: plain start() respawns, it is not
                # refused as a failed supervisor.
                sup.start()
            assert sup.state is SupervisorState.RUNNING
            assert sup.health()["status"] == "ok"
            sup.stop()
            assert wait_until(
                sup.is_fully_stopped, timeout_s=10.0), sup.status()
        finally:
            armed.clear()
            sup.stop()


def test_install_running_notify_monitor_owns_recovery():
    # 126B: the post-spawn install set RUNNING and notified
    # the state observer (user code, _notify_state guards
    # Exception only) BEFORE creating/starting the monitor,
    # so the one supervision thread did not exist during
    # that notify. An observer blocking on RUNNING left a
    # reported-running child with no recovery owner: killed
    # in that window it rested in derived RESTARTING with
    # needs_manual_restart=False -- auto recovery promised,
    # nobody owning it until user code returned. An
    # observer raising a BaseException (sys.exit in the
    # callback) on RUNNING escaped into the 104B
    # interrupted-install landing, which landed FAILED and
    # handed the healthy, fully installed child to the
    # cleanup reaper to kill -- plain start() then refused
    # sidecar_failed over a start that had in fact
    # completed, where the respawn face preserves the
    # serving child (117B/122B) and the stop face preserves
    # its terminal landing (125B). The monitor must stand
    # before the RUNNING notify, and a completed install
    # (RUNNING, live child, live monitor) is terminal truth
    # the interrupted-install landing must not overwrite.
    import threading

    class _NotifyKill(BaseException):
        pass

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=2.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)

    # Leg A: BaseException on the RUNNING notify.
    armed: list[bool] = [True]

    def raising_observer(state: SupervisorState) -> None:
        if armed and state is SupervisorState.RUNNING:
            armed.clear()
            raise _NotifyKill()

    sup = SidecarSupervisor(config, on_state_change=raising_observer)
    try:
        with pytest.raises(_NotifyKill):
            sup.start()
        # The install had completed before the notify: the
        # healthy child stands supervised, not reaped into
        # FAILED/manual-restart.
        assert sup.state is SupervisorState.RUNNING, sup.status()
        assert sup.pid is not None, sup.status()
        assert sup.status()["needs_manual_restart"] is False, (
            sup.status())
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        armed.clear()
        sup.stop()

    # Leg B: observer blocks on the first RUNNING notify;
    # a crash in that window is the monitor's to recover.
    entered = threading.Event()
    release = threading.Event()
    blocked_once: list[bool] = []

    def blocking_observer(state: SupervisorState) -> None:
        if state is SupervisorState.RUNNING and not blocked_once:
            blocked_once.append(True)
            entered.set()
            release.wait(timeout=30.0)

    sup = SidecarSupervisor(config, on_state_change=blocking_observer)
    start_errors: list[BaseException] = []

    def do_start() -> None:
        try:
            sup.start()
        except BaseException as exc:  # noqa: BLE001 - asserted below
            start_errors.append(exc)

    thread = threading.Thread(target=do_start, daemon=True)
    try:
        thread.start()
        assert entered.wait(timeout=15.0), sup.status()
        old_pid = sup.pid
        assert old_pid is not None, sup.status()
        os.kill(old_pid, signal.SIGKILL)
        # Recovery completes while the observer is still
        # blocked in the first RUNNING notify.
        assert wait_until(
            lambda: sup.state is SupervisorState.RUNNING
            and sup.pid not in (None, old_pid),
            timeout_s=15.0), sup.status()
        assert sup.health()["status"] == "ok"
    finally:
        release.set()
        thread.join(timeout=15.0)
        sup.stop()
    assert not thread.is_alive()
    # The superseded first start may fail closed retryable
    # (its child was replaced under it); nothing else may
    # escape it, and the recovered child stood until stop.
    assert all(
        isinstance(exc, SidecarError) for exc in start_errors), (
        start_errors)
    assert wait_until(
        sup.is_fully_stopped, timeout_s=10.0), sup.status()

    # Leg C: the install fence's own terminal STOPPED
    # landing (emergency latch landed after the spawn
    # handshake, before install) notified to the same
    # observer: a BaseException there escaped into the
    # 104B landing and overwrote STOPPED+latched with
    # FAILED+latched, the 125B overwrite on the install
    # face. The landed terminal truth stands.
    armed_c: list[bool] = [True]

    def fence_observer(state: SupervisorState) -> None:
        if armed_c and state is SupervisorState.STOPPED:
            armed_c.clear()
            raise _NotifyKill()

    sup = SidecarSupervisor(config, on_state_change=fence_observer)
    real_spawn = sup._spawn_and_handshake

    def spawn_then_latch():
        child = real_spawn()
        threading.Thread(
            target=sup.emergency_stop, daemon=True).start()
        assert wait_until(
            lambda: sup.emergency_stopped, timeout_s=10.0)
        return child

    sup._spawn_and_handshake = spawn_then_latch  # type: ignore[method-assign]
    try:
        with pytest.raises(_NotifyKill):
            sup.start()
        assert wait_until(
            lambda: sup.status()["state"] == "stopped"
            and sup.is_fully_stopped(),
            timeout_s=10.0), sup.status()
        assert sup.status()["emergency_stopped"] is True, (
            sup.status())
        assert sup.pid is None, sup.status()
        # Latched STOPPED recovers by manual restart, exactly
        # as a clean emergency stop does.
        del sup.__dict__["_spawn_and_handshake"]
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        armed_c.clear()
        if "_spawn_and_handshake" in sup.__dict__:
            del sup.__dict__["_spawn_and_handshake"]
        sup.stop()


def test_failed_notify_blocking_observer_reaper_already_owns_survivor(
        monkeypatch):
    # 127B: 124B put the cleanup-reaper start in the FAILED
    # notify's finally and 120B did the same on the
    # monitor-death landing, so an observer raising a
    # BaseException there cannot drop survivor ownership --
    # but the observer is user code that can also block, and
    # a finally only runs when it returns. While it blocks
    # in the FAILED notify, the registered kill survivor
    # stands alive with no reaper owning it (the 126B
    # owner-before-notify gap on the FAILED face: install
    # learned monitor-before-RUNNING-notify, the FAILED
    # landings still notify before the reaper stands).
    # The reaper must stand before the FAILED notify runs,
    # on the manual-start landing and the monitor-death
    # landing alike; the observer's return / BaseException
    # semantics are unchanged.
    import threading

    from src.dual_engine.client import SidecarClient

    class _MonitorKill(BaseException):
        pass

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=1.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    armed: list[bool] = []
    entered = threading.Event()
    release = threading.Event()

    def observer(state: SupervisorState) -> None:
        if armed and state is SupervisorState.FAILED:
            armed.clear()
            entered.set()
            release.wait(timeout=30.0)

    real_handshake = SidecarClient.handshake

    # Leg 1: manual-start spawn failure, containment kill
    # fails once, fresh child stands as survivor, FAILED
    # notify blocks -- the reaper must reap it meanwhile.
    handshake_armed: list[bool] = [True]

    def failing_handshake(self, **kwargs):
        if handshake_armed:
            handshake_armed.clear()
            raise RuntimeError("handshake boom")
        return real_handshake(self, **kwargs)

    sup = SidecarSupervisor(config, on_state_change=observer)
    fresh_pid = None
    start_errors: list[BaseException] = []

    def run_start() -> None:
        try:
            sup.start()
        except BaseException as exc:  # noqa: BLE001
            start_errors.append(exc)

    try:
        monkeypatch.setattr(
            SidecarClient, "handshake", failing_handshake)
        real_kill = sup._kill_child

        def unkillable_once(child, wait_s=5.0):
            if child.diagnostic_seq == 0:
                return real_kill(child, wait_s=wait_s)
            del sup.__dict__["_kill_child"]
            return False

        sup._kill_child = unkillable_once  # type: ignore[method-assign]
        armed.append(True)
        starter = threading.Thread(target=run_start, daemon=True)
        starter.start()
        assert entered.wait(timeout=15.0), sup.status()
        fresh_pid = sup.pid
        assert fresh_pid is not None, sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        # Observer still blocked in the FAILED notify: the
        # survivor is already owned and reaped under the
        # preserved FAILED/manual truth.
        assert wait_until(
            lambda: not _pid_alive(fresh_pid),
            timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["needs_manual_restart"] is True
        release.set()
        starter.join(timeout=15.0)
        assert not starter.is_alive()
        assert len(start_errors) == 1
        assert isinstance(start_errors[0], SidecarError)
        monkeypatch.undo()
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        release.set()
        armed.clear()
        handshake_armed.clear()
        monkeypatch.undo()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if fresh_pid is not None and _pid_alive(fresh_pid):
            os.kill(fresh_pid, signal.SIGKILL)
        sup.stop()

    # Leg 2: monitor death over a standing survivor (120B
    # face), FAILED notify blocks in the dying monitor --
    # the cleanup reaper must already own the survivor.
    entered.clear()
    release.clear()
    handshake_armed.append(True)

    def killing_handshake(self, **kwargs):
        if handshake_armed:
            handshake_armed.clear()
            raise _MonitorKill()
        return real_handshake(self, **kwargs)

    sup = SidecarSupervisor(config, on_state_change=observer)
    sup.start()
    fresh_pid = None
    try:
        assert sup.health()["status"] == "ok"
        monkeypatch.setattr(
            SidecarClient, "handshake", killing_handshake)

        def unkillable_once2(child, wait_s=5.0):
            del sup.__dict__["_kill_child"]
            return False

        sup._kill_child = unkillable_once2  # type: ignore[method-assign]
        armed.append(True)
        sup.kill_child_for_test()
        assert entered.wait(timeout=15.0), sup.status()
        fresh_pid = sup.pid
        assert fresh_pid is not None, sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert wait_until(
            lambda: not _pid_alive(fresh_pid),
            timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["needs_manual_restart"] is True
        release.set()
        monkeypatch.undo()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        release.set()
        armed.clear()
        handshake_armed.clear()
        monkeypatch.undo()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if fresh_pid is not None and _pid_alive(fresh_pid):
            os.kill(fresh_pid, signal.SIGKILL)
        sup.stop()


def test_stopping_notify_blocking_observer_kill_already_owned():
    # 128B: 126B/127B put the recovery owner before the
    # RUNNING/FAILED notify, but _stop_locked_inner still
    # notified STOPPING (observer is user code that can
    # block) before setting the stop event or killing
    # anything: an observer blocking on STOPPING left the
    # serving child alive and answering beside a landed
    # stop intent, the queued emergency kill behind the
    # lifecycle lock the blocked stop held, for exactly as
    # long as user code chose. The kill work (and, on the
    # survivor face, the cleanup reaper) must stand before
    # the STOPPING notify runs; notification order
    # STOPPING -> terminal and the observer's
    # return/BaseException semantics are unchanged, and a
    # BaseException on the delayed STOPPING notify over a
    # completed clean stop preserves its STOPPED truth
    # (125B), never FAILED over a dead child.
    import threading

    class _NotifyKill(BaseException):
        pass

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=1.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)

    # Leg 1: observer blocks on STOPPING; the child is
    # already dead while it blocks, then stop completes.
    entered = threading.Event()
    release = threading.Event()
    armed: list[bool] = []
    seen: list[SupervisorState] = []

    def blocking_observer(state: SupervisorState) -> None:
        seen.append(state)
        if armed and state is SupervisorState.STOPPING:
            armed.clear()
            entered.set()
            release.wait(timeout=30.0)

    sup = SidecarSupervisor(config, on_state_change=blocking_observer)
    sup.start()
    stop_errors: list[BaseException] = []

    def run_stop() -> None:
        try:
            sup.stop()
        except BaseException as exc:  # noqa: BLE001
            stop_errors.append(exc)

    try:
        assert sup.health()["status"] == "ok"
        pid = sup.pid
        assert pid is not None, sup.status()
        armed.append(True)
        stopper = threading.Thread(target=run_stop, daemon=True)
        stopper.start()
        assert entered.wait(timeout=15.0), sup.status()
        assert wait_until(
            lambda: not _pid_alive(pid), timeout_s=10.0), (
            sup.status())
        release.set()
        stopper.join(timeout=15.0)
        assert not stopper.is_alive(), sup.status()
        assert not stop_errors, stop_errors
        assert sup.state is SupervisorState.STOPPED, sup.status()
        assert seen.index(SupervisorState.STOPPING) < seen.index(
            SupervisorState.STOPPED), seen
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        sup.start()
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        release.set()
        armed.clear()
        sup.stop()

    # Leg 2: BaseException on the STOPPING notify over a
    # completed clean stop: STOPPED stands, plain start
    # recovers (never FAILED/manual over a dead child).
    armed2: list[bool] = []

    def raising_observer(state: SupervisorState) -> None:
        if armed2 and state is SupervisorState.STOPPING:
            armed2.clear()
            raise _NotifyKill()

    sup = SidecarSupervisor(config, on_state_change=raising_observer)
    sup.start()
    try:
        pid = sup.pid
        assert pid is not None, sup.status()
        armed2.append(True)
        with pytest.raises(_NotifyKill):
            sup.stop()
        assert not _pid_alive(pid), sup.status()
        assert sup.state is SupervisorState.STOPPED, sup.status()
        sup.start()
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        armed2.clear()
        sup.stop()

    # Leg 3: survivor face -- the drain reports failure
    # once, observer blocks on STOPPING; the cleanup
    # reaper already owns and reaps the survivor while it
    # blocks, under the preserved FAILED truth.
    entered.clear()
    release.clear()
    armed.append(True)
    sup = SidecarSupervisor(config, on_state_change=blocking_observer)
    sup.start()
    try:
        assert sup.health()["status"] == "ok"
        pid = sup.pid
        assert pid is not None, sup.status()
        def failing_shutdown_once(child):
            del sup.__dict__["_shutdown_child"]
            return False

        sup._shutdown_child = failing_shutdown_once  # type: ignore[method-assign]
        def run_stop3() -> None:
            try:
                sup.stop()
            except BaseException as exc:  # noqa: BLE001
                stop_errors.append(exc)

        stopper = threading.Thread(target=run_stop3, daemon=True)
        stopper.start()
        assert entered.wait(timeout=15.0), sup.status()
        assert wait_until(
            lambda: not _pid_alive(pid), timeout_s=10.0), (
            sup.status())
        # The reaper may already have landed STOPPED over
        # the reaped survivor; either terminal truth is
        # honest, a live ownerless survivor is not.
        assert sup.state in (
            SupervisorState.FAILED, SupervisorState.STOPPED), (
            sup.status())
        release.set()
        stopper.join(timeout=15.0)
        assert not stopper.is_alive(), sup.status()
        assert not stop_errors, stop_errors
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        release.set()
        armed.clear()
        if "_shutdown_child" in sup.__dict__:
            del sup.__dict__["_shutdown_child"]
        sup.stop()


def test_monitor_failed_notify_blocking_observer_owner_already_stands(
        monkeypatch):
    # 129B: 127B stood the cleanup reaper before the FAILED
    # notify on the manual-start and monitor-death landings,
    # but the monitor's own FAILED landings still notify
    # first: budget-exhausted FAILED over a standing orphan
    # (121B reap ownership) and survivor-blocked FAILED
    # (reap + resume ownership) are owned by the monitor
    # loop itself, and _set_state(FAILED) runs the observer
    # (user code that can block) on that same thread before
    # the loop can reap anything. While the observer blocks,
    # the orphan / kill survivor stands alive with
    # survivor_auto_recovery=True promised by a monitor that
    # is stuck in user code -- the 126B/127B
    # owner-before-notify gap on the monitor face. A
    # successor monitor must own the reap (and the blocked
    # resume) before the FAILED notify runs; the blocked
    # thread then exits instead of double-owning recovery.
    import subprocess
    import sys
    import threading

    from src.dual_engine.client import SidecarClient
    from src.dual_engine.supervisor import _Child

    armed: list[bool] = []
    throw_after_release: list[bool] = []
    entered = threading.Event()
    release = threading.Event()

    class _ObserverKill(BaseException):
        pass

    def observer(state: SupervisorState) -> None:
        if armed and state is SupervisorState.FAILED:
            armed.clear()
            entered.set()
            release.wait(timeout=30.0)
            if throw_after_release:
                throw_after_release.clear()
                raise _ObserverKill()

    # Leg 1: budget-exhausted FAILED over a standing orphan
    # (121B face), FAILED notify blocks in the monitor.
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=0,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config, on_state_change=observer)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    try:
        assert sup.health()["status"] == "ok"
        real_kill = sup._kill_child
        held: list[bool] = [True]

        def held_kill(child, wait_s=5.0):
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(_Child(proc=orphan, token="x"))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        armed.append(True)
        sup.kill_child_for_test()
        assert entered.wait(timeout=15.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert orphan.poll() is None, sup.status()
        # Observer still blocked in the FAILED notify: the
        # orphan becomes killable and must be reaped under
        # the standing FAILED truth meanwhile.
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["needs_manual_restart"] is True
        release.set()
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        release.set()
        armed.clear()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()

    # Leg 2: survivor-blocked FAILED (respawn containment
    # kill fails once), FAILED notify blocks in the monitor
    # -- the survivor must be reaped and the bounded
    # recovery resumed meanwhile, never respawning beside it.
    entered.clear()
    release.clear()
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=1.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    real_handshake = SidecarClient.handshake
    handshake_armed: list[bool] = []

    def failing_handshake(self, **kwargs):
        if handshake_armed:
            handshake_armed.clear()
            raise RuntimeError("handshake boom")
        return real_handshake(self, **kwargs)

    sup = SidecarSupervisor(config, on_state_change=observer)
    sup.start()
    fresh_pid = None
    try:
        assert sup.health()["status"] == "ok"
        monkeypatch.setattr(
            SidecarClient, "handshake", failing_handshake)
        handshake_armed.append(True)

        def unkillable_once(child, wait_s=5.0):
            del sup.__dict__["_kill_child"]
            return False

        sup._kill_child = unkillable_once  # type: ignore[method-assign]
        armed.append(True)
        sup.kill_child_for_test()
        assert entered.wait(timeout=15.0), sup.status()
        fresh_pid = sup.pid
        assert fresh_pid is not None, sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert _pid_alive(fresh_pid), sup.status()
        # Observer still blocked: survivor reaped, recovery
        # resumed to a fresh RUNNING child.
        assert wait_until(
            lambda: not _pid_alive(fresh_pid)
            and sup.status()["state"] == "running"
            and sup.pid not in (None, fresh_pid),
            timeout_s=15.0), sup.status()
        assert sup.health()["status"] == "ok"
        # The observer then raises a BaseException out of
        # the blocked FAILED notify: the old monitor's death
        # landing must not overwrite the successor's resumed
        # RUNNING truth with FAILED over the healthy child.
        throw_after_release.append(True)
        release.set()
        assert wait_until(
            lambda: sup.status()["state"] == "running"
            and sup.health()["status"] == "ok",
            timeout_s=10.0), sup.status()
        monkeypatch.undo()
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        release.set()
        armed.clear()
        throw_after_release.clear()
        handshake_armed.clear()
        monkeypatch.undo()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if fresh_pid is not None and _pid_alive(fresh_pid):
            os.kill(fresh_pid, signal.SIGKILL)
        sup.stop()


def test_monitor_restarting_notify_blocking_observer_owner_already_stands():
    # 130B: 129B stood a successor monitor before the
    # monitor's own FAILED notify, but the monitor's
    # RESTARTING landing still notifies on the monitor
    # thread itself: _restart lands RESTARTING (crash
    # recovery, and the global-estop post-install refund
    # twin) and runs the observer -- user code that can
    # block -- before the attempt loop that respawns.
    # While it blocks, the dead child stands with the one
    # recovery owner stuck in user code: state honestly
    # RESTARTING, callers waiting, no respawn for exactly
    # as long as the observer blocks, where every other
    # monitor landing (FAILED 129B, RUNNING install 126B)
    # stands its owner first. A successor monitor must own
    # the same bounded recovery before the RESTARTING
    # notify runs; the blocked thread then exits instead
    # of double-owning the respawn.
    import threading

    armed: list[bool] = []
    throw_after_release: list[bool] = []
    entered = threading.Event()
    release = threading.Event()

    class _ObserverKill(BaseException):
        pass

    def observer(state: SupervisorState) -> None:
        if armed and state is SupervisorState.RESTARTING:
            armed.clear()
            entered.set()
            release.wait(timeout=30.0)
            if throw_after_release:
                throw_after_release.clear()
                raise _ObserverKill()

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)

    # Leg 1: crash recovery -- RESTARTING notify blocks in
    # the monitor; the respawn must still land meanwhile.
    sup = SidecarSupervisor(config, on_state_change=observer)
    sup.start()
    try:
        assert sup.health()["status"] == "ok"
        old_pid = sup.pid
        armed.append(True)
        sup.kill_child_for_test()
        assert entered.wait(timeout=15.0), sup.status()
        assert sup.status()["state"] == "restarting", sup.status()
        assert sup.pid is None, sup.status()
        # Observer still blocked in the RESTARTING notify:
        # bounded recovery respawns to a fresh RUNNING child.
        assert wait_until(
            lambda: sup.status()["state"] == "running"
            and sup.pid not in (None, old_pid),
            timeout_s=10.0), sup.status()
        assert sup.health()["status"] == "ok"
        # The observer then raises a BaseException out of
        # the blocked RESTARTING notify: the old monitor's
        # death landing must not overwrite the successor's
        # resumed RUNNING truth with FAILED.
        throw_after_release.append(True)
        release.set()
        time.sleep(0.5)
        assert sup.status()["state"] == "running", sup.status()
        assert sup.health()["status"] == "ok"
        # Exactly one owner remains: a second crash recovers
        # through the successor, no double respawn.
        second_pid = sup.pid
        sup.kill_child_for_test()
        assert wait_until(
            lambda: sup.status()["state"] == "running"
            and sup.pid not in (None, second_pid),
            timeout_s=15.0), sup.status()
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        release.set()
        armed.clear()
        throw_after_release.clear()
        sup.stop()

    # Leg 2: a plain stop landing while the RESTARTING
    # notify blocks still wins -- the successor pauses on
    # the stop intent and is fenced by it, never respawning
    # over the completed stop when the observer releases.
    entered.clear()
    release.clear()
    sup = SidecarSupervisor(config, on_state_change=observer)
    sup.start()
    try:
        assert sup.health()["status"] == "ok"
        armed.append(True)
        sup.kill_child_for_test()
        assert entered.wait(timeout=15.0), sup.status()
        sup.stop()
        # The stop lands over the successor, but the
        # predecessor still blocks in the RESTARTING notify:
        # a surviving monitor thread (132B), so fully-stopped
        # must not read clean until it actually exits.
        assert sup.status()["state"] == "stopped", sup.status()
        assert not sup.is_fully_stopped(), sup.status()
        throw_after_release.append(True)
        release.set()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "stopped", sup.status()
        assert sup.pid is None, sup.status()
        assert sup.is_fully_stopped(), sup.status()
    finally:
        release.set()
        armed.clear()
        throw_after_release.clear()
        sup.stop()


def test_monitor_respawn_running_notify_blocking_observer_owner_stands():
    # 131B: 130B stood a successor before the monitor's
    # RESTARTING notify and 126B stands the monitor before
    # the manual-install RUNNING notify, but the respawn
    # install still notifies RUNNING on the monitor thread
    # itself, with the post-install descendant capture and
    # the 77B global-estop fence after that notify. The
    # observer is user code that can block: while it blocks,
    # the one crash/probe owner is stuck in user code, so a
    # second crash of the respawned child rests RUNNING over
    # a corpse with no recovery, and a global stop landing
    # in the post-install segment is never fenced (the fresh
    # child stays RUNNING under it) for exactly as long.
    # Capture and the estop fence must run before the
    # notify, and a successor monitor must own the installed
    # child before the RUNNING notify runs; the blocked
    # thread then exits instead of double-owning recovery.
    import threading

    armed: list[bool] = []
    throw_after_release: list[bool] = []
    entered = threading.Event()
    release = threading.Event()

    class _ObserverKill(BaseException):
        pass

    def observer(state: SupervisorState) -> None:
        if armed and state is SupervisorState.RUNNING:
            armed.clear()
            entered.set()
            release.wait(timeout=30.0)
            if throw_after_release:
                throw_after_release.clear()
                raise _ObserverKill()

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)

    # Leg 1: respawn RUNNING notify blocks in the monitor;
    # a second crash meanwhile must still recover.
    sup = SidecarSupervisor(config, on_state_change=observer)
    sup.start()
    try:
        assert sup.health()["status"] == "ok"
        old_pid = sup.pid
        armed.append(True)
        sup.kill_child_for_test()
        assert entered.wait(timeout=15.0), sup.status()
        assert sup.status()["state"] == "running", sup.status()
        respawn_pid = sup.pid
        assert respawn_pid not in (None, old_pid), sup.status()
        # Observer still blocked in the RUNNING notify: the
        # respawned child crashes and bounded recovery must
        # land a fresh RUNNING child meanwhile.
        sup.kill_child_for_test()
        assert wait_until(
            lambda: sup.status()["state"] == "running"
            and sup.pid not in (None, old_pid, respawn_pid),
            timeout_s=10.0), sup.status()
        assert sup.health()["status"] == "ok"
        # The observer then raises a BaseException out of
        # the blocked RUNNING notify: the old monitor's
        # death landing must not overwrite the successor's
        # RUNNING truth with FAILED.
        throw_after_release.append(True)
        release.set()
        time.sleep(0.5)
        assert sup.status()["state"] == "running", sup.status()
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        release.set()
        armed.clear()
        throw_after_release.clear()
        sup.stop()

    # Leg 2: a global stop landing in the post-install
    # segment (the 77B capture hook) is fenced before the
    # RUNNING notify can block on it: the fresh child is
    # killed/uninstalled, the budget refunded and recovery
    # paused in RESTARTING, never RUNNING under the stop
    # behind a blocked observer.
    entered.clear()
    release.clear()
    active = [False]

    def estop_observer(state: SupervisorState) -> None:
        if (armed and active[0]
                and state is SupervisorState.RUNNING):
            armed.clear()
            entered.set()
            release.wait(timeout=30.0)

    sup = SidecarSupervisor(
        config, on_state_change=estop_observer,
        global_estop_check=lambda: active[0])
    sup.start()
    try:
        assert sup.health()["status"] == "ok"
        old_pid = sup.pid
        fired: list[bool] = []
        real_capture = sup._capture_descendants

        def capture_then_global_estop(proc):
            real_capture(proc)
            child = sup._child
            if (armed and not fired and child is not None
                    and proc is child.proc
                    and proc.pid != old_pid):
                fired.append(True)
                active[0] = True

        sup._capture_descendants = (  # type: ignore[method-assign]
            capture_then_global_estop)
        armed.append(True)
        sup.kill_child_for_test()
        assert wait_until(lambda: bool(fired), timeout_s=15.0)
        time.sleep(0.5)
        assert not entered.is_set(), sup.status()
        assert sup.pid is None, sup.status()
        assert sup.status()["state"] == "restarting", sup.status()
        assert sup.status()["restarts_in_window"] == 0
        # Clearing the stop resumes the same bounded
        # recovery to a fresh RUNNING child.
        active[0] = False
        armed.clear()
        assert wait_until(
            lambda: sup.status()["state"] == "running"
            and sup.pid not in (None, old_pid),
            timeout_s=15.0), sup.status()
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        release.set()
        armed.clear()
        active[0] = False
        sup.stop()


def test_successor_exited_predecessor_still_standing_and_cannot_overwrite():
    # 132B: 129B-131B stand a successor monitor before the
    # blocking notify, but the predecessor thread itself is
    # tracked nowhere once the pointer moves: _monitor_
    # superseded only reads a live successor, and
    # is_fully_stopped only counts the pointer. A successor
    # that finishes its whole ownership and exits while the
    # predecessor is still blocked in the observer (here:
    # budget-exhausted FAILED, orphan reaped, successor
    # returns) leaves the predecessor invisible --
    # is_fully_stopped reads clean over a surviving monitor
    # thread reset/forget may drop the supervisor over, and
    # an observer BaseException on release then runs the
    # monitor-death landing as if no handoff ever happened,
    # overwriting the budget-exhausted cause with a canned
    # monitor-failed error. The handed-off predecessor must
    # stand in a ledger until it actually exits: counted by
    # is_fully_stopped, and superseded for its whole life.
    import subprocess
    import sys
    import threading

    armed: list[bool] = []
    throw_after_release: list[bool] = []
    entered = threading.Event()
    release = threading.Event()

    class _ObserverKill(BaseException):
        pass

    def observer(state: SupervisorState) -> None:
        if armed and state is SupervisorState.FAILED:
            armed.clear()
            entered.set()
            release.wait(timeout=30.0)
            if throw_after_release:
                throw_after_release.clear()
                raise _ObserverKill()

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=0,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config, on_state_change=observer)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    try:
        assert sup.health()["status"] == "ok"
        real_kill = sup._kill_child
        held: list[bool] = [True]

        def held_kill(child, wait_s=5.0):
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        from src.dual_engine.supervisor import _Child
        with sup._lock:
            sup._survivors.append(_Child(proc=orphan, token="x"))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        armed.append(True)
        sup.kill_child_for_test()
        assert entered.wait(timeout=15.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        # Successor reaps the orphan and, its ownership
        # complete, exits -- predecessor still blocked.
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == []
            and (sup._monitor is None
                 or not sup._monitor.is_alive()),
            timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["needs_manual_restart"] is True
        budget_error = sup.status()["last_error"]
        assert budget_error, sup.status()
        assert "budget exhausted" in budget_error, sup.status()
        # The blocked predecessor is a surviving monitor
        # thread: fully-stopped must not read clean over it.
        assert not sup.is_fully_stopped(), sup.status()
        # Observer raises out of the blocked notify after
        # the successor already exited: the predecessor's
        # death landing must not overwrite the landed
        # budget truth, and it then actually exits.
        throw_after_release.append(True)
        release.set()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["last_error"] == budget_error, \
            sup.status()
        assert sup.status()["needs_manual_restart"] is True
        # Manual recovery still works over the landed truth.
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        release.set()
        armed.clear()
        throw_after_release.clear()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_cleanup_completion_stopped_notify_monitor_still_standing():
    # 133B: 132B stood a handed-off predecessor in a ledger
    # until it exits, but a monitor that clears its own
    # pointer before its terminal notify is tracked nowhere
    # while that notify runs: the cleanup reaper clears
    # _monitor/_child/_survivors and only then lands and
    # notifies STOPPED, so an observer blocking in that
    # notify (user code) left is_fully_stopped reading clean
    # over a surviving monitor thread reset/forget may drop
    # the supervisor over -- the 132B invisibility on the
    # cleanup-completion face (the monitor-death FAILED
    # notify after its reaper exits is the same shape).
    # Every monitor thread must stand in a live ledger from
    # entry until actual exit, counted by is_fully_stopped
    # (the caller's own entry ignored, 132B terms).
    import subprocess
    import sys
    import threading

    armed: list[bool] = []
    throw_after_release: list[bool] = []
    entered = threading.Event()
    release = threading.Event()

    class _ObserverKill(BaseException):
        pass

    def observer(state: SupervisorState) -> None:
        if armed and state is SupervisorState.STOPPED:
            armed.clear()
            entered.set()
            release.wait(timeout=30.0)
            if throw_after_release:
                throw_after_release.clear()
                raise _ObserverKill()

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config, on_state_change=observer)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    try:
        assert sup.health()["status"] == "ok"
        real_kill = sup._kill_child
        held: list[bool] = [True]

        def held_kill(child, wait_s=5.0):
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        from src.dual_engine.supervisor import _Child
        with sup._lock:
            sup._survivors.append(_Child(proc=orphan, token="x"))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid],
            timeout_s=10.0), sup.status()
        # Emergency stop force-kills: the held orphan survives
        # into FAILED with the cleanup reaper owning it.
        armed.append(True)
        assert sup.emergency_stop() is True
        assert sup.status()["state"] == "failed", sup.status()
        assert orphan.poll() is None
        # Release the kill: the reaper reaps the orphan and
        # lands STOPPED, whose notify blocks in the observer
        # with the monitor pointer already cleared.
        held.clear()
        assert entered.wait(timeout=15.0), sup.status()
        assert sup.status()["state"] == "stopped", sup.status()
        assert sup.pid is None, sup.status()
        assert orphan.poll() is not None
        # The blocked cleanup monitor is a surviving monitor
        # thread: fully-stopped must not read clean over it.
        assert not sup.is_fully_stopped(), sup.status()
        # Observer raises out of the blocked notify: the
        # landed STOPPED truth is not overwritten, and the
        # thread then actually exits.
        throw_after_release.append(True)
        release.set()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "stopped", sup.status()
        # Manual recovery still works over the landed truth.
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        release.set()
        armed.clear()
        throw_after_release.clear()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_interrupted_spawn_success_finally_no_unowned_live_child(
        monkeypatch):
    # 134B: the spawn containment stands a survivor on every
    # failure exit (107B/108B), but the success exit's finally
    # segment -- clear _spawning_child, stop the descendant
    # capture (a bounded join) -- stood nothing: spawned=True
    # skipped the stand, so a Ctrl-C (any BaseException) in
    # that segment propagated to the start landing with the
    # fresh live child neither installed nor registered. The
    # FAILED landing's cleanup reaper owns only _child /
    # _survivors, so the child stood alive and unsupervised
    # (status pid=None, orphaned=[]) for manual restart to
    # spawn beside -- the 107B orphan on the success-finally
    # face (the monitor-respawn twin dies into the same
    # unregistered child). An interrupted finally must stand
    # the child as a containment survivor before re-raising,
    # so the caller's FAILED + cleanup landing owns its reap.
    class _FinallyKill(BaseException):
        pass

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    pinned_pids: list[int] = []
    real_pin = SidecarSupervisor._pin_root_identity.__func__

    def recording_pin(cls, proc):
        pinned_pids.append(proc.pid)
        return real_pin(cls, proc)

    monkeypatch.setattr(
        SidecarSupervisor, "_pin_root_identity",
        classmethod(recording_pin))
    real_stop_capture = (
        SidecarSupervisor._stop_descendant_capture)
    capture_stops: list[int] = []

    def interrupting_stop_capture(capture):
        capture_stops.append(1)
        # First call is the node-verify finally; the second is
        # the spawn success finally under test.
        if len(capture_stops) == 2:
            raise _FinallyKill()
        return real_stop_capture(sup, capture)

    monkeypatch.setattr(
        SidecarSupervisor, "_stop_descendant_capture",
        staticmethod(interrupting_stop_capture))
    spawn_pid: int | None = None
    try:
        with pytest.raises(_FinallyKill):
            sup.start()
        # Verify proc pinned first, spawn child second.
        assert len(pinned_pids) >= 2, pinned_pids
        spawn_pid = pinned_pids[1]
        assert sup.status()["state"] == "failed", sup.status()
        # The interrupted start's fresh child is owned by the
        # FAILED landing's cleanup reaper: it dies, it does
        # not stand alive beside the FAILED truth.
        assert wait_until(
            lambda: not _pid_alive(spawn_pid),
            timeout_s=10.0), sup.status()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        # Manual recovery over the landed truth, no second
        # child beside a live orphan.
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        assert sup.pid != spawn_pid
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        if spawn_pid is not None and _pid_alive(spawn_pid):
            os.kill(spawn_pid, signal.SIGKILL)
        sup.stop()


def test_respawn_post_spawn_probe_death_no_unowned_live_child(
        monkeypatch):
    # 135B: the monitor respawn's fresh child stood in no
    # registry between spawn success and the atomic install
    # (134B stood the spawn-finally interruption, 120B the
    # handshake-client death inside containment, 104B the
    # manual install landing registers its child). A
    # BaseException in that segment -- the global-estop probe
    # is user code, a monitor death cause named in 117B, and
    # the global_stale verdict calls it there -- killed the
    # monitor with the fresh child only in a local: the death
    # landing found no standing survivor for its cleanup
    # reaper (candidates are _child / _survivors, the dead
    # child and nobody), so FAILED rested beside a live
    # unsupervised child (pid=None, orphaned=[],
    # survivor_auto_recovery=False) for manual restart to
    # spawn beside. The fresh child must stand as a
    # containment survivor from spawn success until the
    # install (or a clean stale/global kill) clears it, so
    # every exit from the segment leaves it owned.
    class _ProbeKill(BaseException):
        pass

    armed: list[bool] = []
    spawns: list[int] = []

    def probe() -> bool:
        if armed:
            raise _ProbeKill()
        return False

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=30.0)
    sup = SidecarSupervisor(config, global_estop_check=probe)
    pinned_pids: list[int] = []
    real_pin = SidecarSupervisor._pin_root_identity.__func__

    def recording_pin(cls, proc):
        pinned_pids.append(proc.pid)
        return real_pin(cls, proc)

    monkeypatch.setattr(
        SidecarSupervisor, "_pin_root_identity",
        classmethod(recording_pin))
    real_spawn = SidecarSupervisor._spawn_and_handshake

    def arming_spawn(self):
        child = real_spawn(self)
        spawns.append(child.proc.pid)
        if len(spawns) == 2:
            # Respawn spawn succeeded: the next probe call is
            # the post-spawn global_stale verdict.
            armed.append(True)
        return child

    monkeypatch.setattr(
        SidecarSupervisor, "_spawn_and_handshake", arming_spawn)
    respawn_pid: int | None = None
    try:
        sup.start()
        first_pid = sup.pid
        assert first_pid is not None
        os.kill(first_pid, signal.SIGKILL)
        # Monitor death lands FAILED (state property runs no
        # probe, so it is safe while armed).
        assert wait_until(
            lambda: sup.state is SupervisorState.FAILED,
            timeout_s=15.0), sup.state
        armed.clear()
        assert len(spawns) == 2, spawns
        respawn_pid = spawns[1]
        assert respawn_pid != first_pid
        assert sup.status()["state"] == "failed", sup.status()
        # The fresh respawn child is owned by the death
        # landing's cleanup reaper: it dies, it does not
        # stand alive beside the FAILED truth.
        assert wait_until(
            lambda: not _pid_alive(respawn_pid),
            timeout_s=10.0), sup.status()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        # Manual recovery over the landed truth, no second
        # child beside a live orphan.
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        assert sup.pid not in (None, respawn_pid)
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        armed.clear()
        if respawn_pid is not None and _pid_alive(respawn_pid):
            os.kill(respawn_pid, signal.SIGKILL)
        sup.stop()


def test_respawn_standing_child_status_auto_recovery_owned(
        monkeypatch):
    # 136B: 135B stands the monitor respawn's fresh child as a
    # containment survivor between spawn success and the atomic
    # install so no exit from that segment leaves it unowned,
    # but status() only counted survivor auto-recovery for a
    # blocked FAILED or an orphan beside RUNNING. In the
    # post-spawn segment the state is RESTARTING and the live
    # monitor owns the install (or the stale/global kill), yet
    # status reported orphaned=[fresh pid] with
    # survivor_auto_recovery=False and needs_manual_restart=True
    # -- health surfaces invited a manual restart click into a
    # respawn already recovering automatically, contradicting
    # ensure_running's wait. The standing child is owned
    # recovery, not a manual-restart surface.
    import threading

    armed: list[bool] = []
    spawns: list[int] = []
    release = threading.Event()
    probe_blocked = threading.Event()

    def probe() -> bool:
        # Block only the monitor thread's post-spawn verdict;
        # status() on the test thread runs the same probe and
        # must stay readable while the segment stands.
        if armed and threading.current_thread().name == (
                "dual-engine-sidecar-monitor"):
            probe_blocked.set()
            release.wait(timeout=15.0)
        return False

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=30.0)
    sup = SidecarSupervisor(config, global_estop_check=probe)
    real_spawn = SidecarSupervisor._spawn_and_handshake

    def arming_spawn(self):
        child = real_spawn(self)
        spawns.append(child.proc.pid)
        if len(spawns) == 2:
            # Respawn spawn succeeded: the next monitor probe
            # call is the post-spawn global_stale verdict, with
            # the fresh child standing as containment survivor.
            armed.append(True)
        return child

    monkeypatch.setattr(
        SidecarSupervisor, "_spawn_and_handshake", arming_spawn)
    respawn_pid: int | None = None
    try:
        sup.start()
        first_pid = sup.pid
        assert first_pid is not None
        os.kill(first_pid, signal.SIGKILL)
        assert probe_blocked.wait(timeout=15.0), sup.status()
        assert len(spawns) == 2, spawns
        respawn_pid = spawns[1]
        assert respawn_pid != first_pid
        status = sup.status()
        assert status["state"] == "restarting", status
        assert status["orphaned_pids"] == [respawn_pid], status
        # The live monitor owns this standing child: automatic
        # recovery, no manual-restart surface.
        assert status["survivor_auto_recovery"] is True, status
        assert status["needs_manual_restart"] is False, status
        release.set()
        armed.clear()
        assert wait_until(
            lambda: sup.state is SupervisorState.RUNNING
            and sup.pid == respawn_pid,
            timeout_s=15.0), sup.status()
        assert sup.health()["status"] == "ok"
        assert sup.status()["orphaned_pids"] == []
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        release.set()
        armed.clear()
        if respawn_pid is not None and _pid_alive(respawn_pid):
            os.kill(respawn_pid, signal.SIGKILL)
        sup.stop()


def test_estop_paused_respawn_still_reaps_standing_orphan():
    # 137B: respawn pauses under a global emergency stop
    # (52B) inside _restart's estop_paused wait, but the
    # orphan reap tick lives in the monitor loop the paused
    # monitor never returns to. An orphan standing beside
    # the crashed child therefore stayed alive and
    # unreaped for exactly as long as the global stop stood
    # -- unbounded, with no kill actor on the global face
    # (the flag neither latches nor kills this supervisor)
    # -- where every other face keeps reaping under a stop:
    # cleanup-only FAILED, survivor-blocked FAILED, the
    # orphan-only FAILED reap and the RUNNING reap tick all
    # kill the survivor under the latch/global stop, since
    # killing it is the stop's intent and never a respawn.
    # The paused respawn must reap the orphan on the same
    # tick while still spawning nothing and consuming no
    # restart budget; clearing the stop resumes the same
    # bounded recovery.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    active: list[bool] = []
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(
        config, global_estop_check=lambda: bool(active))
    held: list[bool] = [True]
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    try:
        assert sup.health()["status"] == "ok"
        first_pid = sup.pid
        assert first_pid is not None
        real_kill = sup._kill_child

        def held_kill(child, wait_s=5.0):
            # The orphan survives its reap ticks while held
            # (unkillable/D-state stand-in); every other kill
            # is the real one.
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token="<redacted>"))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # Crash under a pre-active global stop: respawn
        # pauses in RESTARTING, spawning nothing.
        active.append(True)
        os.kill(first_pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.status()["state"] == "restarting"
            and sup.pid is None,
            timeout_s=10.0), sup.status()
        # Let the monitor settle into the estop pause (its
        # one loop-top reap tick still runs held).
        time.sleep(1.0)
        assert sup.status()["restarts_in_window"] == 0, (
            sup.status())
        assert orphan.poll() is None, sup.status()
        # The orphan becomes killable while the global stop
        # still stands: the paused monitor must reap it
        # without respawning or consuming budget.
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        status = sup.status()
        assert status["state"] == "restarting", status
        assert sup.pid is None, status
        assert status["restarts_in_window"] == 0, status
        assert status["needs_manual_restart"] is False, status
        # Clearing the stop resumes the same bounded
        # recovery, no manual restart needed.
        active.clear()
        sup.ensure_running(allow_start=False, wait_s=15.0)
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid not in (None, first_pid, orphan.pid)
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        active.clear()
        held.clear()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_backoff_respawn_still_reaps_standing_orphan():
    # 138B: 137B kept the orphan reap tick running through
    # the estop-paused respawn wait, but the backoff wait in
    # the same _restart attempt loop is a single
    # _stop_event.wait(delay) on the monitor thread -- the
    # reap tick lives in the monitor loop this monitor never
    # returns to until the respawn lands. An orphan standing
    # beside the crashed child therefore stayed alive and
    # unreaped for the whole backoff (default up to 30s,
    # configurable to 3600s, and repeated across failed
    # attempts) while status already promised
    # survivor_auto_recovery with no manual-restart surface
    # (136B). Every other recovery face reaps on the probe
    # tick (RUNNING, orphan-only / blocked / cleanup FAILED,
    # estop-paused respawn); the backoff wait must reap on
    # the same tick without shortening the backoff, spawning
    # early, or consuming extra restart budget.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=6.0,
        backoff_max_s=6.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    held: list[bool] = [True]
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    try:
        assert sup.health()["status"] == "ok"
        first_pid = sup.pid
        assert first_pid is not None
        real_kill = sup._kill_child

        def held_kill(child, wait_s=5.0):
            # The orphan survives its reap ticks while held
            # (unkillable/D-state stand-in); every other kill
            # is the real one.
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token="orphan-test"))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # Crash: the monitor enters RESTARTING and sits in
        # the 6s+ backoff wait before respawning.
        os.kill(first_pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.status()["state"] == "restarting"
            and sup.pid is None
            and sup.status()["restarts_in_window"] == 1,
            timeout_s=10.0), sup.status()
        # Let the monitor settle into the backoff wait (its
        # one loop-top reap tick still runs held).
        time.sleep(1.0)
        assert sup.status()["state"] == "restarting", sup.status()
        assert orphan.poll() is None, sup.status()
        # The orphan becomes killable mid-backoff: the
        # waiting monitor must reap it on the probe tick,
        # well before the backoff ends, without respawning
        # early or consuming extra budget.
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=3.0), sup.status()
        status = sup.status()
        assert status["state"] == "restarting", status
        assert sup.pid is None, status
        assert status["restarts_in_window"] == 1, status
        assert status["needs_manual_restart"] is False, status
        # The same bounded recovery then respawns after the
        # backoff, no manual restart needed.
        sup.ensure_running(allow_start=False, wait_s=15.0)
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid not in (None, first_pid, orphan.pid)
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        held.clear()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_spawn_respawn_still_reaps_standing_orphan(tmp_path):
    # 139B: 137B kept the orphan reap tick running through
    # the estop-paused respawn wait and 138B through the
    # backoff wait, but the spawn/handshake segment of the
    # same _restart attempt loop still blocks the monitor
    # thread inside _spawn_and_handshake (_await_ready plus
    # the handshake join, startup_timeout_s default 10s and
    # configurable to 3600s) -- the reap tick lives in the
    # monitor loop this monitor never returns to until the
    # respawn installs. An orphan standing beside the
    # crashed child therefore stayed alive and unreaped for
    # the whole spawn while status already promised
    # survivor_auto_recovery with no manual-restart surface
    # (136B). Every other recovery face reaps on the probe
    # tick (RUNNING, orphan-only / blocked / cleanup FAILED,
    # estop-paused and backoff respawn); the spawn segment
    # must reap on the same tick without shortening the
    # startup bound, installing early, or consuming extra
    # restart budget.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    count_file = tmp_path / "spawns.txt"
    pid_file = tmp_path / "respawn-pid.txt"
    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    entry = tmp_path / "slow-respawn-entry.mjs"
    entry.write_text(
        "import fs from 'node:fs';\n"
        f"const countFile = {str(count_file)!r};\n"
        f"const pidFile = {str(pid_file)!r};\n"
        "let count = 0;\n"
        "try { count = Number(fs.readFileSync(countFile, 'utf8')); }"
        " catch {}\n"
        "count += 1;\n"
        "fs.writeFileSync(countFile, String(count));\n"
        "if (count === 2) {\n"
        "  fs.writeFileSync(pidFile, String(process.pid));\n"
        "  await new Promise((r) => setTimeout(r, 8000));\n"
        "}\n"
        f"await import({real_entry.as_uri()!r});\n",
        encoding="utf-8")
    config = SidecarConfig(
        server_entry=entry, startup_timeout_s=15.0,
        shutdown_grace_s=3.0, request_timeout_s=5.0,
        max_restarts=5, restart_window_s=30.0,
        backoff_base_s=0.1, backoff_max_s=0.2,
        health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    held: list[bool] = [True]
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    try:
        assert sup.health()["status"] == "ok"
        first_pid = sup.pid
        assert first_pid is not None
        real_kill = sup._kill_child

        def held_kill(child, wait_s=5.0):
            # The orphan survives its reap ticks while held
            # (unkillable/D-state stand-in); every other kill
            # is the real one.
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token="orphan-test"))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # Crash: the monitor respawns and sits in the slow
        # spawn's ready wait (8s before the real entry).
        os.kill(first_pid, signal.SIGKILL)
        assert wait_until(
            lambda: pid_file.exists()
            and sup.status()["state"] == "restarting"
            and sup.pid is None
            and sup.status()["restarts_in_window"] == 1,
            timeout_s=10.0), sup.status()
        # Let the monitor settle into the spawn wait (its
        # one loop-top reap tick still runs held).
        time.sleep(1.0)
        assert sup.status()["state"] == "restarting", sup.status()
        assert orphan.poll() is None, sup.status()
        # The orphan becomes killable mid-spawn: the
        # spawning monitor must reap it on the probe tick,
        # well before the respawn installs, without
        # consuming extra budget.
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=3.0), sup.status()
        status = sup.status()
        assert status["state"] == "restarting", status
        assert sup.pid is None, status
        assert status["restarts_in_window"] == 1, status
        assert status["needs_manual_restart"] is False, status
        # The same bounded recovery then installs after the
        # slow spawn, no manual restart needed.
        sup.ensure_running(allow_start=False, wait_s=20.0)
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid not in (None, first_pid, orphan.pid)
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        held.clear()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_health_probe_wait_still_reaps_standing_orphan():
    # 140B: 137B kept the orphan reap tick running through
    # the estop-paused respawn wait, 138B through the
    # backoff wait and 139B through the spawn/handshake
    # wait, but the RUNNING face's health-probe segment
    # still blocks the monitor thread inside _probe_health's
    # _run_bounded join (health_probe_timeout_s default 2s,
    # configurable to 3600s) -- the reap tick lives in the
    # monitor loop this monitor never returns to until the
    # probe returns. An orphan standing beside a child that
    # then wedges (SIGSTOP / hung event loop, exactly what
    # the probe exists to detect) therefore stayed alive
    # and unreaped for the whole probe while status already
    # promised survivor_auto_recovery with no
    # manual-restart surface (136B). Every other face reaps
    # on the probe tick (RUNNING loop, orphan-only /
    # blocked / cleanup FAILED, estop-paused, backoff and
    # spawn respawn); the probe wait must reap on the same
    # tick without shortening the probe bound or changing
    # its failure-count / wedged-kill semantics.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5,
        health_probe_timeout_s=8.0,
        health_probe_max_failures=10)
    sup = SidecarSupervisor(config)
    held: list[bool] = [True]
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    first_pid = sup.pid
    try:
        assert sup.health()["status"] == "ok"
        assert first_pid is not None
        real_kill = sup._kill_child

        def held_kill(child, wait_s=5.0):
            # The orphan survives its reap ticks while held
            # (unkillable/D-state stand-in); every other kill
            # is the real one.
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token="orphan-token"))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # Wedge the serving child: the next health probe
        # blocks in its bounded join for the full 8s probe
        # timeout while the orphan stands beside it.
        os.kill(first_pid, signal.SIGSTOP)

        def probe_in_flight() -> bool:
            with sup._lock:
                entries = sup._bounded_calls.get(
                    "health-probe", [])
            return any(
                thread.is_alive()
                for _child, thread, _deadline in entries)

        assert wait_until(probe_in_flight, timeout_s=10.0), (
            sup.status())
        # Let the monitor settle into the probe wait (its
        # one loop-top reap tick still runs held).
        time.sleep(1.0)
        assert probe_in_flight(), sup.status()
        assert sup.status()["state"] == "running", sup.status()
        assert orphan.poll() is None, sup.status()
        # The orphan becomes killable mid-probe: the probing
        # monitor must reap it on the probe tick, well
        # before the probe bound expires, without disturbing
        # the serving child or its probe accounting.
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=3.0), sup.status()
        status = sup.status()
        assert status["state"] == "running", status
        assert sup.pid == first_pid, status
        assert status["needs_manual_restart"] is False, status
        # Unwedge: the same child serves again, no restart
        # was consumed by the reap.
        os.kill(first_pid, signal.SIGCONT)
        assert wait_until(
            lambda: sup.health()["status"] == "ok",
            timeout_s=15.0), sup.status()
        assert sup.pid == first_pid, sup.status()
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        held.clear()
        if first_pid is not None:
            import contextlib

            with contextlib.suppress(
                    ProcessLookupError, PermissionError):
                os.kill(first_pid, signal.SIGCONT)
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_shutdown_drain_wait_still_reaps_standing_orphan():
    # 141B: 137B kept the orphan reap tick running through
    # the estop-paused respawn wait, 138B through backoff,
    # 139B through spawn/handshake and 140B through the
    # health-probe wait, but a plain stop still shuts the
    # serving child down first and only then touches the
    # survivors: the shutdown drain (shutdown RPC bound
    # plus shutdown_grace_s, default 5s and configurable
    # to 3600s, plus the SIGTERM/SIGKILL group sweep) runs
    # sequentially on the stop thread while the monitor is
    # generation-fenced and its reap tick excludes the
    # STOPPING state. An orphan standing beside a child
    # that then wedges (SIGSTOP / hung event loop, exactly
    # what makes the drain run its full grace) therefore
    # stayed alive and unreaped for the whole drain under
    # an explicit stop -- killing it is the stop's intent,
    # and every other stop face (cleanup-only FAILED, the
    # emergency force kill) already kills it without
    # waiting out a graceful drain first. The drain wait
    # must reap the orphan on the health-probe tick
    # without shortening the child's grace or force-
    # killing the serving child early.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=8.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5,
        health_probe_timeout_s=2.0,
        health_probe_max_failures=10)
    sup = SidecarSupervisor(config)
    held: list[bool] = [True]
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    first_pid = sup.pid
    stopper: threading.Thread | None = None
    try:
        assert sup.health()["status"] == "ok"
        assert first_pid is not None
        real_kill = sup._kill_child

        def held_kill(child, wait_s=5.0):
            # The orphan survives its reap ticks while held
            # (unkillable/D-state stand-in); every other kill
            # is the real one.
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token="<redacted>"))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # Wedge the serving child, then stop: the drain
        # runs its full RPC bound plus grace while the
        # orphan stands beside it.
        os.kill(first_pid, signal.SIGSTOP)
        stopper = threading.Thread(target=sup.stop, daemon=True)
        stopper.start()
        assert wait_until(
            lambda: sup.status()["state"] == "stopping",
            timeout_s=10.0), sup.status()
        # Let the stop settle into the drain (the monitor's
        # last loop-top reap tick still runs held).
        time.sleep(1.0)
        assert stopper.is_alive(), sup.status()
        assert orphan.poll() is None, sup.status()
        # The orphan becomes killable mid-drain: the
        # draining stop must reap it on the probe tick,
        # well before the grace expires, without force-
        # killing the wedged serving child early.
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=3.0), sup.status()
        assert stopper.is_alive(), sup.status()
        assert _pid_alive(first_pid), sup.status()
        assert sup.status()["state"] == "stopping", sup.status()
        # Unwedge: the same stop then completes cleanly.
        os.kill(first_pid, signal.SIGCONT)
        stopper.join(timeout=20.0)
        assert not stopper.is_alive(), sup.status()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "stopped", sup.status()
    finally:
        held.clear()
        if first_pid is not None:
            import contextlib

            with contextlib.suppress(
                    ProcessLookupError, PermissionError):
                os.kill(first_pid, signal.SIGCONT)
        if stopper is not None:
            stopper.join(timeout=20.0)
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_long_probe_interval_still_reaps_standing_orphan_promptly():
    # 142B: 137B-141B kept the orphan reap tick running
    # through every wait segment that used to block it
    # (estop pause, backoff, spawn/handshake, health probe,
    # shutdown drain), but the reap cadence itself is the
    # health-probe interval -- default 5s, configurable to
    # 3600s. An operator who lengthens the probe interval
    # (a wedged-child detection tuning knob) silently
    # lengthens orphan reaping with it: one held reap
    # attempt (unkillable/D-state orphan) schedules the
    # next tick a whole probe interval later, so an orphan
    # that becomes killable stands alive and unreaped for
    # up to an hour while status already promises
    # survivor_auto_recovery with no manual-restart surface
    # (136B). Descendant capture already decoupled its
    # cadence from the probe interval for exactly this
    # reason (86B, capped at 0.25s); the reap cadence must
    # decouple too, capped at the default probe interval
    # so default-config behaviour is unchanged.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=30.0,
        health_probe_timeout_s=2.0,
        health_probe_max_failures=10)
    sup = SidecarSupervisor(config)
    held: list[bool] = [True]
    attempts: list[int] = []
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    first_pid = sup.pid
    try:
        assert sup.health()["status"] == "ok"
        assert first_pid is not None
        real_kill = sup._kill_child

        def held_kill(child, wait_s=5.0):
            # The orphan survives its reap ticks while held
            # (unkillable/D-state stand-in); every other kill
            # is the real one.
            if child.proc is orphan:
                attempts.append(1)
                if held:
                    return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token=""))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # One held reap attempt lands; the next tick is a
        # whole 30s probe interval away on the old cadence.
        assert wait_until(
            lambda: len(attempts) >= 1,
            timeout_s=10.0), sup.status()
        assert orphan.poll() is None, sup.status()
        # The orphan becomes killable: the reap must retry
        # on its own bounded cadence, well before the 30s
        # probe interval expires, without disturbing the
        # serving child.
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=8.0), sup.status()
        status = sup.status()
        assert status["state"] == "running", status
        assert sup.pid == first_pid, status
        assert status["needs_manual_restart"] is False, status
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        held.clear()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


@pytest.mark.skipif(os.name != "posix",
                    reason="descendant capture is POSIX")
def test_backoff_wait_captures_orphan_descendant_before_orphan_dies(
        tmp_path):
    # 143B: 137B-142B kept the orphan reap tick running
    # through every wait segment that used to block it
    # (estop pause, backoff, spawn/handshake, health probe,
    # shutdown drain) and decoupled its cadence, but the
    # descendant-capture cadence 86B decoupled to 0.25s
    # runs only in the monitor loop those waits suspend.
    # A held orphan that spawns a setsid descendant during
    # a long wait and then dies on its own is therefore
    # never captured while its ppid chain exists: at the
    # next reap tick the orphan is dead, its group is
    # empty, the snapshot never recorded the descendant,
    # and the survivor is pruned beside the live
    # descendant -- status orphaned=[] while the respawn
    # runs beside it, the exact next-generation loss 86B
    # removed from the loop. Capture must keep its own
    # cadence through the waits, as the reap tick does.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    trigger = tmp_path / "spawn-grandchild.txt"
    gpid_file = tmp_path / "grandchild-pid.txt"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"gpid_file = {str(gpid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.05)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    start_new_session=True)\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(1.5)\n")
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=60.0, backoff_base_s=25.0,
        backoff_max_s=25.0, health_probe_interval_s=30.0)
    sup = SidecarSupervisor(config)
    held: list[bool] = [True]
    attempts: list[int] = []
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        start_new_session=True)
    grandchild_pid: int | None = None
    try:
        assert sup.health()["status"] == "ok"
        first_pid = sup.pid
        assert first_pid is not None
        real_kill = sup._kill_child

        def held_kill(child, wait_s=5.0):
            # The orphan survives its reap ticks while held
            # (unkillable/D-state stand-in); every other kill
            # is the real one.
            if child.proc is orphan:
                attempts.append(1)
                if held:
                    return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token=""))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # Crash: the monitor sits in the 25s+ backoff wait,
        # its loop-top capture cadence suspended with it.
        os.kill(first_pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.status()["state"] == "restarting"
            and sup.pid is None
            and sup.status()["restarts_in_window"] == 1,
            timeout_s=10.0), sup.status()
        # One held reap attempt lands inside the backoff;
        # the next tick is a reap interval (5s cap) away.
        seen = len(attempts)
        assert wait_until(
            lambda: len(attempts) > seen,
            timeout_s=10.0), sup.status()
        assert orphan.poll() is None, sup.status()
        # The held orphan spawns a setsid descendant and
        # dies on its own well before the next reap tick:
        # only a capture cadence running through the wait
        # records the descendant while the chain exists.
        trigger.write_text("go", encoding="utf-8")
        assert wait_until(
            lambda: gpid_file.exists()
            and orphan.poll() is not None,
            timeout_s=10.0), sup.status()
        grandchild_pid = int(
            gpid_file.read_text(encoding="utf-8"))
        assert _pid_alive(grandchild_pid), sup.status()
        # The orphan itself is gone; nothing is held any
        # more -- the reap tick's kill of the captured
        # descendant is the real one.
        held.clear()
        # The next reap tick must kill the captured
        # descendant and only then prune the survivor,
        # still inside the same backoff, no early respawn
        # and no extra budget consumed.
        assert wait_until(
            lambda: not _pid_alive(grandchild_pid)
            and sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        status = sup.status()
        assert status["state"] == "restarting", status
        assert status["pid"] is None, status
        assert status["restarts_in_window"] == 1, status
        assert status["needs_manual_restart"] is False, status
        # The same bounded recovery then respawns after the
        # backoff, no manual restart needed.
        held.clear()
        sup.ensure_running(allow_start=False, wait_s=40.0)
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid not in (None, first_pid, orphan.pid)
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        held.clear()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if grandchild_pid is not None and _pid_alive(
                grandchild_pid):
            import contextlib

            with contextlib.suppress(
                    ProcessLookupError, PermissionError):
                os.kill(grandchild_pid, signal.SIGKILL)
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


@pytest.mark.skipif(os.name != "posix",
                    reason="descendant capture is POSIX")
def test_restart_entry_sweep_captures_and_reaps_orphan_descendant(
        tmp_path):
    # 144B: 137B-143B kept the orphan reap tick and the
    # descendant-capture cadence running through the wait
    # segments that suspend the monitor loop (estop pause,
    # backoff, spawn/handshake, health probe, shutdown
    # drain), but _restart's own entry segment -- the dead
    # child's process-group sweep (a fixed 5s wait while a
    # captured grandchild is unkillable) plus the bounded
    # pump join behind it -- still blocks the one monitor
    # thread with no tick at all. An orphan standing beside
    # the crashed child that spawns a setsid descendant
    # during that sweep and then dies on its own is never
    # captured while its ppid chain exists: the sweep then
    # lands survivor-blocked FAILED, the successor's reap
    # prunes the dead orphan beside the live descendant,
    # and status reads orphaned=[] over it -- the exact
    # next-generation loss 143B removed from the backoff
    # wait, on the one _restart wait segment before it.
    # Capture and reap must keep their cadences through
    # the entry sweep too, without shortening it.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    trigger = tmp_path / "spawn-grandchild.txt"
    gpid_file = tmp_path / "grandchild-pid.txt"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"gpid_file = {str(gpid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.05)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    start_new_session=True)\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(1.5)\n")
    # The crashed child's stand-in: a root whose in-group
    # grandchild outlives it, so the entry sweep really
    # waits its full bound (the sweep signal is held, the
    # unkillable/D-state stand-in, as held_kill below).
    root_gpid_file = tmp_path / "root-grandchild-pid.txt"
    root_script = (
        "import subprocess, sys, time\n"
        f"gpid_file = {str(root_gpid_file)!r}\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'])\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(60)\n")

    class _FakeClient:
        def health(self, timeout_s=None):
            return {"status": "ok"}

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    held: list[bool] = [True]
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        start_new_session=True)
    root = subprocess.Popen(
        [sys.executable, "-c", root_script],
        start_new_session=True)
    grandchild_pid: int | None = None
    root_grandchild_pid: int | None = None
    try:
        assert sup.health()["status"] == "ok"
        first_pid = sup.pid
        assert first_pid is not None
        assert wait_until(
            root_gpid_file.exists, timeout_s=10.0)
        root_grandchild_pid = int(
            root_gpid_file.read_text(encoding="utf-8"))
        real_kill = sup._kill_child
        real_signal = sup._signal_process_group

        def held_kill(child, wait_s=5.0):
            # The orphan survives its reap ticks while held
            # (unkillable/D-state stand-in); every other
            # kill is the real one.
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        def held_signal(proc, sig):
            # The crashed child's grandchild survives the
            # entry sweep while held; every other signal
            # is the real one.
            if proc is root:
                return
            return real_signal(proc, sig)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        sup._signal_process_group = held_signal  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token=""))
            sup._child = _Child(
                proc=root, token="", client=_FakeClient())
        os.kill(first_pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True
            and sup.pid == root.pid,
            timeout_s=10.0), sup.status()
        # Crash the stand-in root: its in-group grandchild
        # keeps the group alive, so the monitor sits in the
        # entry sweep's 5s wait before any RESTARTING
        # landing or respawn attempt.
        os.kill(root.pid, signal.SIGKILL)
        assert wait_until(
            lambda: sup.status()["state"] == "restarting"
            and sup.pid is None,
            timeout_s=10.0), sup.status()
        time.sleep(1.0)
        assert sup.status()["restarts_in_window"] == 0, (
            sup.status())
        assert orphan.poll() is None, sup.status()
        assert _pid_alive(root_grandchild_pid), sup.status()
        # The held orphan spawns a setsid descendant and
        # dies on its own inside the sweep: only a capture
        # cadence running through the sweep records the
        # descendant while the chain exists.
        trigger.write_text("go", encoding="utf-8")
        assert wait_until(
            lambda: gpid_file.exists()
            and orphan.poll() is not None,
            timeout_s=10.0), sup.status()
        grandchild_pid = int(
            gpid_file.read_text(encoding="utf-8"))
        assert _pid_alive(grandchild_pid), sup.status()
        held.clear()
        # The reap tick through the sweep must kill the
        # captured descendant and only then prune the
        # survivor, still inside the same sweep: no
        # respawn attempt consumed, the sweep's own
        # grandchild untouched.
        assert wait_until(
            lambda: not _pid_alive(grandchild_pid)
            and sup.status()["orphaned_pids"] == [],
            timeout_s=3.0), sup.status()
        status = sup.status()
        assert status["restarts_in_window"] == 0, status
        assert _pid_alive(root_grandchild_pid), status
        # Release the held sweep signal so the explicit
        # stop can really kill the stand-in group.
        for name in ("_kill_child", "_signal_process_group"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=15.0), sup.status()
    finally:
        held.clear()
        for name in ("_kill_child", "_signal_process_group"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        for pid in (grandchild_pid, root_grandchild_pid):
            if pid is not None and _pid_alive(pid):
                import contextlib

                with contextlib.suppress(
                        ProcessLookupError, PermissionError):
                    os.kill(pid, signal.SIGKILL)
        for proc in (orphan, root):
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        sup.stop()


@pytest.mark.skipif(os.name != "posix",
                    reason="descendant capture is POSIX")
def test_wedged_probe_kill_wait_captures_and_reaps_orphan_descendant(
        tmp_path):
    # 145B: 137B-144B kept the orphan reap tick and the
    # descendant-capture cadence running through the wait
    # segments that suspend the monitor loop (estop pause,
    # backoff, spawn/handshake, the health-probe wait
    # itself, shutdown drain, the restart-entry sweep),
    # but the kill wait behind a wedged probe verdict --
    # _kill_child's fixed 5s process-group sweep while the
    # wedged child's group is unkillable -- still blocks
    # the one monitor thread with no tick at all
    # (_kill_child only reads the shutdown reap tick the
    # stop thread stands; the monitor never stands one).
    # An orphan standing beside the wedged child that
    # spawns a setsid descendant during that kill wait and
    # then dies on its own is never captured while its
    # ppid chain exists: the survivor-blocked FAILED
    # landing behind the kill then prunes the dead orphan
    # beside the live descendant and status reads
    # orphaned=[] over it -- the exact next-generation
    # loss 143B/144B removed from the backoff wait and
    # the restart-entry sweep, on the probe's own kill
    # segment. Capture and reap must keep their cadences
    # through the wedged kill too, without shortening it.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    trigger = tmp_path / "spawn-grandchild.txt"
    gpid_file = tmp_path / "grandchild-pid.txt"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"gpid_file = {str(gpid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.05)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    start_new_session=True)\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(1.5)\n")
    # The wedged child's stand-in: a root whose in-group
    # grandchild outlives the kill signal, so the wedged
    # kill really waits its full bound (the signal is
    # held, the unkillable/D-state stand-in).
    root_gpid_file = tmp_path / "root-grandchild-pid.txt"
    root_script = (
        "import subprocess, sys, time\n"
        f"gpid_file = {str(root_gpid_file)!r}\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'])\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(60)\n")

    class _WedgedClient:
        def health(self, timeout_s=None):
            raise RuntimeError("wedged event loop")

        def call(self, method, params, timeout_s=None):
            return {}

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5,
        health_probe_timeout_s=2.0,
        health_probe_max_failures=1)
    sup = SidecarSupervisor(config)
    held: list[bool] = [True]
    kill_wait_started = threading.Event()
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        start_new_session=True)
    root = subprocess.Popen(
        [sys.executable, "-c", root_script],
        start_new_session=True)
    grandchild_pid: int | None = None
    root_grandchild_pid: int | None = None
    try:
        assert sup.health()["status"] == "ok"
        first_pid = sup.pid
        assert first_pid is not None
        assert wait_until(
            root_gpid_file.exists, timeout_s=10.0)
        root_grandchild_pid = int(
            root_gpid_file.read_text(encoding="utf-8"))
        real_kill = sup._kill_child
        real_signal = sup._signal_process_group

        def held_kill(child, wait_s=5.0):
            # The orphan survives its reap ticks while held
            # (unkillable/D-state stand-in); every other
            # kill is the real one.
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        def held_signal(proc, sig):
            # The wedged child's group survives its kill
            # while held, so the kill wait runs its bound;
            # every other signal is the real one.
            if proc is root:
                kill_wait_started.set()
                return
            return real_signal(proc, sig)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        sup._signal_process_group = held_signal  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token=""))
            sup._child = _Child(
                proc=root, token="", client=_WedgedClient())
        os.kill(first_pid, signal.SIGKILL)
        # The probe verdict lands and the monitor enters
        # the wedged kill wait, orphan still standing held.
        assert kill_wait_started.wait(timeout=10.0), (
            sup.status())
        assert orphan.poll() is None, sup.status()
        assert _pid_alive(root_grandchild_pid), sup.status()
        # The held orphan spawns a setsid descendant and
        # dies on its own inside the kill wait: only a
        # capture cadence running through the wait records
        # the descendant while the chain exists.
        trigger.write_text("go", encoding="utf-8")
        assert wait_until(
            lambda: gpid_file.exists()
            and orphan.poll() is not None,
            timeout_s=10.0), sup.status()
        grandchild_pid = int(
            gpid_file.read_text(encoding="utf-8"))
        assert _pid_alive(grandchild_pid), sup.status()
        held.clear()
        # The reap tick through the kill wait must kill
        # the captured descendant and only then prune the
        # survivor, still inside the same kill wait: the
        # wedged child's own group untouched, no FAILED
        # landing yet.
        assert wait_until(
            lambda: not _pid_alive(grandchild_pid)
            and sup.status()["orphaned_pids"] == [],
            timeout_s=3.0), sup.status()
        status = sup.status()
        assert status["state"] == "running", status
        assert status["pid"] == root.pid, status
        assert _pid_alive(root_grandchild_pid), status
        # Release the held kill signal so the explicit
        # stop can really kill the stand-in group.
        for name in ("_kill_child", "_signal_process_group"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=15.0), sup.status()
    finally:
        held.clear()
        for name in ("_kill_child", "_signal_process_group"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        for pid in (grandchild_pid, root_grandchild_pid):
            if pid is not None and _pid_alive(pid):
                import contextlib

                with contextlib.suppress(
                        ProcessLookupError, PermissionError):
                    os.kill(pid, signal.SIGKILL)
        for proc in (orphan, root):
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        sup.stop()


@pytest.mark.skipif(os.name != "posix",
                    reason="descendant capture is POSIX")
def test_spawn_containment_kill_wait_captures_and_reaps_orphan_descendant(
        tmp_path):
    # 146B: 137B-145B kept the orphan reap tick and the
    # descendant-capture cadence running through the wait
    # segments that suspend the monitor loop (estop pause,
    # backoff, spawn ready/handshake, health probe, the
    # wedged-probe kill, shutdown drain, restart-entry
    # sweep), but a monitor respawn whose spawn itself
    # fails still blocks the one monitor thread in the
    # spawn containment's kill wait (the fixed 5s group
    # sweep while the failed spawn's group is unkillable)
    # plus the bounded pump join behind it, with no tick
    # at all -- the reap_tick _spawn_and_handshake already
    # built for its ready/handshake waits is never stood
    # for its own containment. An orphan standing beside
    # the crashed child that spawns a setsid descendant
    # during that containment wait and then dies on its
    # own is never captured while its ppid chain exists:
    # the survivor-blocked FAILED landing behind the
    # containment then prunes the dead orphan beside the
    # live descendant and status reads orphaned=[] over
    # it. Capture and reap must keep their cadences
    # through the containment kill too, without
    # shortening it and without reaping the containment
    # child itself (it stands as a survivor before its
    # kill, 108B).
    import json
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    trigger = tmp_path / "spawn-grandchild.txt"
    gpid_file = tmp_path / "grandchild-pid.txt"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"gpid_file = {str(gpid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.05)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    start_new_session=True)\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(1.5)\n")
    # The failing respawn entry: spawns an in-group
    # grandchild that outlives it, then exits without a
    # ready line, so the spawn containment really waits
    # its kill bound (the signal is held, the
    # unkillable/D-state stand-in).
    spawn_pid_file = tmp_path / "spawn-pids.json"
    entry = tmp_path / "failing-entry.js"
    entry.write_text(
        "const {spawn} = require('child_process');\n"
        "const fs = require('fs');\n"
        "const grandchild = spawn(process.execPath,\n"
        "  ['-e', 'setTimeout(() => {}, 60000)'],\n"
        "  {stdio: 'ignore'});\n"
        f"fs.writeFileSync({str(spawn_pid_file)!r},\n"
        "  JSON.stringify({pid: process.pid,\n"
        "                  grandchild: grandchild.pid}));\n"
        "setTimeout(() => process.exit(3), 300);\n",
        encoding="utf-8")

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    held: list[bool] = [True]
    kill_wait_started = threading.Event()
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        start_new_session=True)
    grandchild_pid: int | None = None
    spawn_pid: int | None = None
    spawn_grandchild_pid: int | None = None
    try:
        assert sup.health()["status"] == "ok"
        first_pid = sup.pid
        assert first_pid is not None
        real_kill = sup._kill_child
        real_signal = sup._signal_process_group

        def held_kill(child, wait_s=5.0):
            # The orphan survives its reap ticks while held
            # (unkillable/D-state stand-in); every other
            # kill is the real one.
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        def held_signal(proc, sig):
            # The failed spawn's group survives its
            # containment kill while held, so the kill
            # wait runs its bound; every other signal is
            # the real one.
            if spawn_pid_file.exists():
                pids = json.loads(spawn_pid_file.read_text(
                    encoding="utf-8"))
                if proc.pid == pids["pid"]:
                    kill_wait_started.set()
                    return
            return real_signal(proc, sig)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        sup._signal_process_group = held_signal  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token=""))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # Crash the serving child; the respawn entry now
        # fails, so the monitor sits in the spawn
        # containment kill wait with the orphan standing.
        object.__setattr__(sup._config, "server_entry", entry)
        os.kill(first_pid, signal.SIGKILL)
        assert kill_wait_started.wait(timeout=10.0), (
            sup.status())
        pids = json.loads(
            spawn_pid_file.read_text(encoding="utf-8"))
        spawn_pid = pids["pid"]
        spawn_grandchild_pid = pids["grandchild"]
        assert orphan.poll() is None, sup.status()
        assert _pid_alive(spawn_grandchild_pid), sup.status()
        # The held orphan spawns a setsid descendant and
        # dies on its own inside the containment wait:
        # only a capture cadence running through the wait
        # records the descendant while the chain exists.
        trigger.write_text("go", encoding="utf-8")
        assert wait_until(
            lambda: gpid_file.exists()
            and orphan.poll() is not None,
            timeout_s=10.0), sup.status()
        grandchild_pid = int(
            gpid_file.read_text(encoding="utf-8"))
        assert _pid_alive(grandchild_pid), sup.status()
        held.clear()
        # The reap tick through the containment wait must
        # kill the captured descendant and only then prune
        # the orphan, still inside the same containment:
        # the failed spawn's own group untouched and still
        # standing, no FAILED landing yet.
        assert wait_until(
            lambda: not _pid_alive(grandchild_pid)
            and orphan.pid
            not in sup.status()["orphaned_pids"],
            timeout_s=3.0), sup.status()
        status = sup.status()
        assert status["state"] == "restarting", status
        assert status["restarts_in_window"] == 1, status
        assert spawn_pid in status["orphaned_pids"], status
        assert _pid_alive(spawn_grandchild_pid), status
        # Release the held containment signal so the
        # explicit stop can really kill every group.
        for name in ("_kill_child", "_signal_process_group"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=15.0), sup.status()
    finally:
        held.clear()
        for name in ("_kill_child", "_signal_process_group"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        for pid in (grandchild_pid, spawn_grandchild_pid):
            if pid is not None and _pid_alive(pid):
                import contextlib

                with contextlib.suppress(
                        ProcessLookupError, PermissionError):
                    os.kill(pid, signal.SIGKILL)
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_global_stale_kill_wait_captures_and_reaps_orphan_descendant(
        tmp_path):
    # 147B: 137B-146B kept the orphan reap tick and the
    # descendant-capture cadence running through the wait
    # segments that suspend the monitor loop (estop pause,
    # backoff, spawn ready/handshake and its containment
    # kill, health probe and the wedged-probe kill,
    # shutdown drain, restart-entry sweep), but a respawn
    # that spawns successfully and then fences a global
    # stop landing post-spawn (global_stale, and its stale
    # / post-install global twins in the same segment)
    # still blocks the one monitor thread in that fence's
    # kill wait -- the fixed 5s group sweep while the
    # fresh child's group is unkillable, plus the bounded
    # pump join behind it -- with no tick at all: the
    # owner tick _restart already built for its entry
    # sweep is never stood for its own post-spawn kills,
    # and a global stop has no other kill actor. An
    # orphan standing beside the crashed child that spawns
    # a setsid descendant during that kill wait and then
    # dies on its own is never captured while its ppid
    # chain exists: the survivor-blocked FAILED landing
    # behind the fence then prunes the dead orphan beside
    # the live descendant and status reads orphaned=[]
    # over it. Capture and reap must keep their cadences
    # through the post-spawn fence kills too, without
    # shortening them and without reaping the fresh child
    # itself (it stands as a survivor before its kill,
    # 135B).
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    trigger = tmp_path / "spawn-grandchild.txt"
    gpid_file = tmp_path / "grandchild-pid.txt"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"gpid_file = {str(gpid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.05)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    start_new_session=True)\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(1.0)\n")
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    active = [False]
    sup = SidecarSupervisor(
        config, global_estop_check=lambda: active[0])
    held: list[bool] = [True]
    kill_wait_started = threading.Event()
    fresh_pid: list[int] = []
    held_stdin: list = []
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        start_new_session=True)
    grandchild_pid: int | None = None
    try:
        assert sup.health()["status"] == "ok"
        first_pid = sup.pid
        assert first_pid is not None
        real_kill = sup._kill_child
        real_signal = sup._signal_process_group
        real_stand = sup._stand_containment_survivor

        def held_kill(child, wait_s=5.0):
            # The orphan survives its reap ticks while held
            # (unkillable/D-state stand-in); every other
            # kill is the real one.
            if held and child.proc is orphan:
                return False
            if fresh_pid and child.proc.pid == fresh_pid[0]:
                # The unkillable stand-in must not exit on
                # the kill's stdin close either: the fence
                # kill wait itself is the segment under
                # test, so it runs its full bound.
                held_stdin.append(child.proc.stdin)
                child.proc.stdin = None
            return real_kill(child, wait_s=wait_s)

        def held_signal(proc, sig):
            # The fresh respawn child's group survives its
            # global-stale fence kill while held, so the
            # kill wait runs its bound; every other signal
            # is the real one.
            if fresh_pid and proc.pid == fresh_pid[0]:
                kill_wait_started.set()
                return
            return real_signal(proc, sig)

        def stand_then_global_estop(child):
            real_stand(child)
            if child.proc.pid not in (first_pid, orphan.pid) \
                    and not fresh_pid:
                fresh_pid.append(child.proc.pid)
                # Global stop lands post-spawn, before the
                # install verdict: the fence kill below is
                # the segment under test.
                active[0] = True

        sup._kill_child = held_kill  # type: ignore[method-assign]
        sup._signal_process_group = held_signal  # type: ignore[method-assign]
        sup._stand_containment_survivor = (  # type: ignore[method-assign]
            stand_then_global_estop)
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token=""))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # Crash the serving child; the respawn succeeds and
        # the global stop fences it pre-install, so the
        # monitor sits in the fence kill wait with the
        # orphan standing beside the dead child.
        os.kill(first_pid, signal.SIGKILL)
        assert kill_wait_started.wait(timeout=10.0), (
            sup.status())
        assert orphan.poll() is None, sup.status()
        assert _pid_alive(fresh_pid[0]), sup.status()
        # The held orphan spawns a setsid descendant and
        # dies on its own inside the fence kill wait: only
        # a capture cadence running through the wait
        # records the descendant while the chain exists.
        trigger.write_text("go", encoding="utf-8")
        assert wait_until(
            lambda: gpid_file.exists()
            and orphan.poll() is not None,
            timeout_s=10.0), sup.status()
        grandchild_pid = int(
            gpid_file.read_text(encoding="utf-8"))
        assert _pid_alive(grandchild_pid), sup.status()
        held.clear()
        # The reap tick through the fence kill wait must
        # kill the captured descendant and only then prune
        # the orphan, still inside the same fence kill:
        # the fresh child untouched and still standing, no
        # FAILED landing yet.
        assert wait_until(
            lambda: not _pid_alive(grandchild_pid)
            and orphan.pid
            not in sup.status()["orphaned_pids"],
            timeout_s=3.0), sup.status()
        status = sup.status()
        assert status["state"] == "restarting", status
        assert fresh_pid[0] in status["orphaned_pids"], status
        assert _pid_alive(fresh_pid[0]), status
        # Release the held fence signal and the global stop
        # so the explicit stop can really kill every group.
        active[0] = False
        for name in ("_kill_child", "_signal_process_group",
                     "_stand_containment_survivor"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=15.0), sup.status()
    finally:
        held.clear()
        active[0] = False
        for name in ("_kill_child", "_signal_process_group",
                     "_stand_containment_survivor"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        if grandchild_pid is not None \
                and _pid_alive(grandchild_pid):
            import contextlib

            with contextlib.suppress(
                    ProcessLookupError, PermissionError):
                os.kill(grandchild_pid, signal.SIGKILL)
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_stop_pump_join_captures_and_reaps_orphan_descendant(
        tmp_path):
    # 148B: 141B/143B kept the orphan reap tick and the
    # descendant-capture cadence running through the stop's
    # kill/drain/monitor-join waits, but the stop's final
    # bounded pump join still waits with no tick at all.
    # A held orphan beside the serving child that spawns a
    # setsid descendant (inheriting its stdout pipe, so its
    # pump stays blocked) and then dies on its own inside
    # that join is never captured while its ppid chain
    # exists: the join times out over the blocked pump, the
    # cleanup reaper's group sweep cannot see the uncaptured
    # descendant, and it stands alive holding the pipe with
    # the supervisor never fully stopped. Capture and reap
    # must keep their cadences through the pump join too,
    # capturing before any reap kill/prune.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    trigger = tmp_path / "spawn-grandchild.txt"
    gpid_file = tmp_path / "grandchild-pid.txt"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"gpid_file = {str(gpid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.05)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    start_new_session=True)\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(0.6)\n")
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    held: list[bool] = [True]
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    grandchild_pid: int | None = None
    try:
        assert sup.health()["status"] == "ok"
        real_signal = sup._signal_process_group
        real_join = sup._join_pump_threads

        def held_signal(proc, sig):
            # The orphan's group survives every kill while
            # held (unkillable/D-state stand-in), so it is
            # still standing when the stop reaches its
            # final pump join.
            if held and proc.pid == orphan.pid:
                return
            return real_signal(proc, sig)

        def join_then_trigger(children, timeout_s=1.0,
                              tick=None):
            children = list(children)
            if held and any(
                    c is not None and c.proc is orphan
                    for c in children):
                # The stop's final pump join is the segment
                # under test: release the held signal and
                # let the orphan spawn its descendant and
                # die inside this join.
                held.clear()
                trigger.write_text("go", encoding="utf-8")
            return real_join(children, timeout_s=timeout_s,
                             tick=tick)

        sup._signal_process_group = held_signal  # type: ignore[method-assign]
        sup._join_pump_threads = join_then_trigger  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        sup.emergency_stop()
        # Either the reap tick through the pump join killed
        # the orphan before it spawned, or capture recorded
        # the descendant and the reap killed it: no live
        # descendant may stand over a never-clean stop.
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        if gpid_file.exists():
            grandchild_pid = int(
                gpid_file.read_text(encoding="utf-8"))
            assert not _pid_alive(grandchild_pid), sup.status()
    finally:
        held.clear()
        for name in ("_signal_process_group",
                     "_join_pump_threads"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        if gpid_file.exists():
            grandchild_pid = int(
                gpid_file.read_text(encoding="utf-8"))
        if grandchild_pid is not None \
                and _pid_alive(grandchild_pid):
            import contextlib

            with contextlib.suppress(
                    ProcessLookupError, PermissionError):
                os.kill(grandchild_pid, signal.SIGKILL)
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_reap_kill_waits_capture_orphan_descendant(tmp_path):
    # 149B: 137B-148B kept the orphan reap tick and the
    # descendant-capture cadence running through every wait
    # segment around the reap, but the reap's own kill waits
    # still suspend capture: _reap_orphans kills standing
    # survivors one by one (0.25s group sweep each while a
    # survivor is unkillable) on the one monitor thread, and
    # _kill_child only ticks when a caller stood a tick on
    # the thread-local -- the monitor-loop, backoff, estop
    # and probe reap faces stand none. A later orphan that
    # spawns a setsid descendant and dies during the earlier
    # survivors' kill waits is never captured while its ppid
    # chain exists: the reap reaches it dead with an empty
    # snapshot, prunes it beside the live descendant, and
    # status reports it gone while the descendant stands
    # outside supervision. Capture must keep its cadence
    # through the reap kill waits themselves.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    trigger = tmp_path / "spawn-grandchild.txt"
    gpid_file = tmp_path / "grandchild-pid.txt"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"gpid_file = {str(gpid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.05)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    stdin=subprocess.DEVNULL,\n"
        "    stdout=subprocess.DEVNULL,\n"
        "    stderr=subprocess.DEVNULL,\n"
        "    start_new_session=True)\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(0.6)\n")
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    held: list[bool] = [True]
    sup.start()
    held_orphans = [
        subprocess.Popen(
            [sys.executable, "-c",
             "import time; time.sleep(60)"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            start_new_session=True)
        for _ in range(4)]
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pumps = []
    for proc in (*held_orphans, orphan):
        pump = threading.Thread(
            target=lambda proc=proc: proc.stdout.read(),
            daemon=True)
        pump.start()
        pumps.append(pump)
    grandchild_pid: int | None = None
    try:
        assert sup.health()["status"] == "ok"
        real_signal = sup._signal_process_group
        held_pids = {proc.pid for proc in held_orphans}

        def held_signal(proc, sig):
            # The earlier survivors' groups survive every
            # kill while held (unkillable/D-state
            # stand-in), so each reap kill wait runs its
            # full bound; the first one releases the later
            # orphan to spawn its descendant and die inside
            # those waits.
            if held and proc.pid in held_pids:
                if not trigger.exists():
                    trigger.write_text(
                        "go", encoding="utf-8")
                return
            return real_signal(proc, sig)

        sup._signal_process_group = held_signal  # type: ignore[method-assign]
        with sup._lock:
            for proc, pump in zip(
                    held_orphans, pumps, strict=False):
                sup._survivors.append(_Child(
                    proc=proc, token="",
                    pump_threads=(pump,)))
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pumps[-1],)))
        assert wait_until(
            lambda: gpid_file.exists(), timeout_s=10.0), (
            sup.status())
        grandchild_pid = int(
            gpid_file.read_text(encoding="utf-8"))
        # Either capture through the reap kill waits
        # recorded the descendant (the reap then kills it
        # beside its dead parent), or it stands alive
        # outside supervision over a pruned orphan.
        assert wait_until(
            lambda: not _pid_alive(grandchild_pid),
            timeout_s=10.0), sup.status()
    finally:
        held.clear()
        if "_signal_process_group" in sup.__dict__:
            del sup.__dict__["_signal_process_group"]
        if gpid_file.exists():
            grandchild_pid = int(
                gpid_file.read_text(encoding="utf-8"))
        if grandchild_pid is not None \
                and _pid_alive(grandchild_pid):
            import contextlib

            with contextlib.suppress(
                    ProcessLookupError, PermissionError):
                os.kill(grandchild_pid, signal.SIGKILL)
        for proc in (*held_orphans, orphan):
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_manual_start_spawn_wait_captures_and_reaps_orphan_descendant(
        tmp_path):
    # 150B: 137B-149B kept the orphan reap tick and the
    # descendant-capture cadence running through every
    # monitor-side wait and the reap's own kill waits, but
    # the manual start face still waits tickless. A start
    # entered beside a standing orphan (a stale-respawn
    # survivor appended after a completed stop) fences the
    # old reaper by generation, then sits in the verify
    # wait and the spawn ready/handshake wait --
    # startup_timeout_s default 10s, configurable to
    # 3600s; the 139B spawn tick only runs when a monitor
    # respawn set the reap generation -- with nobody
    # capturing or reaping the orphan. An orphan spawning
    # a setsid descendant during the long spawn and then
    # dying was never captured while its ppid chain
    # existed, so the monitor installed behind the start
    # pruned the dead orphan beside the live descendant:
    # RUNNING with orphaned=[] over it. The start segment
    # must own the same capture/reap cadences until the
    # installed monitor takes over.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    trigger = tmp_path / "spawn-grandchild.txt"
    gpid_file = tmp_path / "grandchild-pid.txt"
    pid_file = tmp_path / "spawn-pid.txt"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"gpid_file = {str(gpid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.05)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    stdin=subprocess.DEVNULL,\n"
        "    stdout=subprocess.DEVNULL,\n"
        "    stderr=subprocess.DEVNULL,\n"
        "    start_new_session=True)\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(0.6)\n")
    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    entry = tmp_path / "slow-first-entry.mjs"
    entry.write_text(
        "import fs from 'node:fs';\n"
        f"const pidFile = {str(pid_file)!r};\n"
        "fs.writeFileSync(pidFile, String(process.pid));\n"
        "await new Promise((r) => setTimeout(r, 8000));\n"
        f"await import({real_entry.as_uri()!r});\n",
        encoding="utf-8")
    config = SidecarConfig(
        server_entry=entry, startup_timeout_s=15.0,
        shutdown_grace_s=0.5, request_timeout_s=5.0,
        max_restarts=5, restart_window_s=30.0,
        backoff_base_s=0.1, backoff_max_s=1.0,
        health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    grandchild_pid: int | None = None
    start_errors: list[BaseException] = []

    def run_start() -> None:
        try:
            sup.start()
        except BaseException as exc:  # noqa: BLE001
            start_errors.append(exc)

    start_thread = threading.Thread(target=run_start, daemon=True)
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        # The orphan survives the start segment's reap
        # ticks until its descendant exists
        # (unkillable/D-state stand-in); every other
        # signal is the real one. Without the tick the
        # orphan still spawns and dies on the trigger
        # below, uncaptured.
        if proc.pid == orphan.pid and not gpid_file.exists():
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]
    try:
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
        start_thread.start()
        # The manual spawn is in its slow ready wait; only
        # then release the orphan to spawn its descendant
        # and die inside that wait.
        assert wait_until(
            lambda: pid_file.exists()
            and sup.status()["state"] == "starting",
            timeout_s=10.0), sup.status()
        trigger.write_text("go", encoding="utf-8")
        assert wait_until(
            lambda: gpid_file.exists(), timeout_s=10.0), (
            sup.status())
        grandchild_pid = int(
            gpid_file.read_text(encoding="utf-8"))
        # Capture through the start wait records the
        # descendant while the orphan chain exists and the
        # reap tick kills it beside its dead parent, well
        # before the slow spawn installs.
        assert wait_until(
            lambda: not _pid_alive(grandchild_pid),
            timeout_s=4.0), sup.status()
        assert sup.status()["state"] == "starting", (
            sup.status())
        start_thread.join(timeout=20.0)
        assert not start_thread.is_alive(), sup.status()
        assert not start_errors, start_errors
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        assert sup.status()["orphaned_pids"] == []
    finally:
        if "_signal_process_group" in sup.__dict__:
            del sup.__dict__["_signal_process_group"]
        if gpid_file.exists():
            grandchild_pid = int(
                gpid_file.read_text(encoding="utf-8"))
        if grandchild_pid is not None \
                and _pid_alive(grandchild_pid):
            import contextlib

            with contextlib.suppress(
                    ProcessLookupError, PermissionError):
                os.kill(grandchild_pid, signal.SIGKILL)
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_manual_start_starting_notify_block_captures_and_reaps_orphan(
        tmp_path):
    # 151B: 150B stood a cooperative owner tick through
    # the manual start waits, and 127B-131B stood an
    # independent owner before every monitor-side state
    # notify whose observer (user code) can block -- but
    # the manual start's own STARTING notify still runs
    # on the one owner thread with only the cooperative
    # tick stood: while the observer blocks, the tick
    # never executes, the generation bump already fenced
    # the old reaper, and a standing orphan spawning a
    # setsid descendant and then dying inside the block
    # was never captured while its ppid chain existed.
    # The installed monitor then pruned the dead orphan
    # beside the live descendant: RUNNING with
    # orphaned=[] over it. Capture/reap ownership must
    # stand independently through the STARTING notify,
    # as through every other blocking notify.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    trigger = tmp_path / "spawn-grandchild.txt"
    gpid_file = tmp_path / "grandchild-pid.txt"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"gpid_file = {str(gpid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.05)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    stdin=subprocess.DEVNULL,\n"
        "    stdout=subprocess.DEVNULL,\n"
        "    stderr=subprocess.DEVNULL,\n"
        "    start_new_session=True)\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(0.6)\n")
    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    notify_entered = threading.Event()
    notify_release = threading.Event()

    def blocking_observer(state) -> None:
        if state is SupervisorState.STARTING:
            notify_entered.set()
            notify_release.wait(timeout=30.0)

    sup = SidecarSupervisor(
        config, on_state_change=blocking_observer)
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    grandchild_pid: int | None = None
    start_errors: list[BaseException] = []

    def run_start() -> None:
        try:
            sup.start()
        except BaseException as exc:  # noqa: BLE001
            start_errors.append(exc)

    start_thread = threading.Thread(target=run_start, daemon=True)
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        # The orphan survives reap ticks until its
        # descendant exists (unkillable/D-state
        # stand-in); every other signal is the real one.
        if proc.pid == orphan.pid and not gpid_file.exists():
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]
    try:
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
        start_thread.start()
        assert notify_entered.wait(timeout=10.0), sup.status()
        # The observer now blocks the owner thread inside
        # the STARTING notify; only then release the
        # orphan to spawn its descendant and die there.
        trigger.write_text("go", encoding="utf-8")
        assert wait_until(
            lambda: gpid_file.exists(), timeout_s=10.0), (
            sup.status())
        grandchild_pid = int(
            gpid_file.read_text(encoding="utf-8"))
        # Independent capture/reap ownership through the
        # blocked notify records the descendant while the
        # orphan chain exists and kills it beside its
        # dead parent, before the observer ever returns.
        assert wait_until(
            lambda: not _pid_alive(grandchild_pid),
            timeout_s=4.0), sup.status()
        assert not notify_release.is_set()
        assert sup.status()["state"] == "starting", (
            sup.status())
        notify_release.set()
        start_thread.join(timeout=20.0)
        assert not start_thread.is_alive(), sup.status()
        assert not start_errors, start_errors
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        assert sup.status()["orphaned_pids"] == []
    finally:
        notify_release.set()
        if "_signal_process_group" in sup.__dict__:
            del sup.__dict__["_signal_process_group"]
        if gpid_file.exists():
            grandchild_pid = int(
                gpid_file.read_text(encoding="utf-8"))
        if grandchild_pid is not None \
                and _pid_alive(grandchild_pid):
            import contextlib

            with contextlib.suppress(
                    ProcessLookupError, PermissionError):
                os.kill(grandchild_pid, signal.SIGKILL)
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_manual_start_install_fence_stopped_notify_block_reaps_orphan(
        tmp_path):
    # 152B: 151B stood an independent owner tick through
    # the manual start's STARTING notify and 150B a
    # cooperative tick through its waits, but the install
    # fence's STOPPED notify (latched / plain-stop twins)
    # still runs on the one owner thread with only the
    # cooperative tick stood -- and that face never checks
    # for a standing survivor before landing STOPPED over
    # it. While the observer blocks, the tick never
    # executes, and a standing orphan spawning a setsid
    # descendant and then dying inside the block was never
    # captured while its ppid chain existed: the start
    # then raised over a landed STOPPED beside the live
    # descendant, orphaned=[] and is_fully_stopped clean.
    # Capture/reap ownership must stand independently
    # through this notify too, as through STARTING.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    trigger = tmp_path / "spawn-grandchild.txt"
    gpid_file = tmp_path / "grandchild-pid.txt"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"gpid_file = {str(gpid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.05)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    stdin=subprocess.DEVNULL,\n"
        "    stdout=subprocess.DEVNULL,\n"
        "    stderr=subprocess.DEVNULL,\n"
        "    start_new_session=True)\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(0.6)\n")
    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    notify_entered = threading.Event()
    notify_release = threading.Event()

    def blocking_observer(state) -> None:
        if state is SupervisorState.STOPPED:
            notify_entered.set()
            notify_release.wait(timeout=30.0)

    sup = SidecarSupervisor(
        config, on_state_change=blocking_observer)
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    grandchild_pid: int | None = None
    start_errors: list[BaseException] = []

    def run_start() -> None:
        try:
            sup.start()
        except BaseException as exc:  # noqa: BLE001
            start_errors.append(exc)

    start_thread = threading.Thread(target=run_start, daemon=True)
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        # The orphan survives reap ticks until its
        # descendant exists (unkillable/D-state
        # stand-in); every other signal is the real one.
        if proc.pid == orphan.pid and not gpid_file.exists():
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]
    real_spawn = sup._spawn_and_handshake

    latched: list[bool] = []

    def latch_after_spawn():
        # The latch lands after the spawn segments' estop
        # polls, so the install fence -- not the mid-spawn
        # abort -- is the landing under test. One-shot:
        # the recovery restart below spawns clean.
        child = real_spawn()
        if not latched:
            latched.append(True)
            sup._latch_emergency_stop()
        return child

    sup._spawn_and_handshake = latch_after_spawn  # type: ignore[method-assign]
    try:
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
        start_thread.start()
        assert notify_entered.wait(timeout=15.0), sup.status()
        assert sup.status()["state"] == "stopped", sup.status()
        # The observer now blocks the owner thread inside
        # the install fence's STOPPED notify; only then
        # release the orphan to spawn its descendant and
        # die there.
        trigger.write_text("go", encoding="utf-8")
        assert wait_until(
            lambda: gpid_file.exists(), timeout_s=10.0), (
            sup.status())
        grandchild_pid = int(
            gpid_file.read_text(encoding="utf-8"))
        # Independent capture/reap ownership through the
        # blocked notify records the descendant while the
        # orphan chain exists and kills it beside its
        # dead parent, before the observer ever returns.
        assert wait_until(
            lambda: not _pid_alive(grandchild_pid),
            timeout_s=4.0), sup.status()
        assert not notify_release.is_set()
        notify_release.set()
        start_thread.join(timeout=20.0)
        assert not start_thread.is_alive(), sup.status()
        assert len(start_errors) == 1, start_errors
        assert isinstance(start_errors[0], SidecarError)
        assert sup.status()["state"] == "stopped", sup.status()
        assert sup.status()["orphaned_pids"] == []
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        # Manual recovery over the landed truth.
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        notify_release.set()
        for attr in ("_signal_process_group",
                     "_spawn_and_handshake"):
            if attr in sup.__dict__:
                del sup.__dict__[attr]
        if gpid_file.exists():
            grandchild_pid = int(
                gpid_file.read_text(encoding="utf-8"))
        if grandchild_pid is not None \
                and _pid_alive(grandchild_pid):
            import contextlib

            with contextlib.suppress(
                    ProcessLookupError, PermissionError):
                os.kill(grandchild_pid, signal.SIGKILL)
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_manual_start_install_fence_stopped_standing_orphan_gets_cleanup_reaper():
    # 153B: 152B stood an independent owner tick through
    # the install fence's STOPPED notify, but that face
    # never checks for a standing survivor before landing
    # STOPPED over it, and the tick leaves with the start
    # segment: a held (unkillable) orphan standing through
    # the fence was left with no reaper once the start
    # raised -- every other STOPPED/FAILED survivor
    # landing hands it to the cleanup reaper (127B) -- so
    # it stayed alive and unsupervised after becoming
    # killable, is_fully_stopped never clean, until a
    # manual restart happened to retry the kill. The
    # fence landing must hand a standing survivor to the
    # cleanup reaper (reap-only under the STOPPED truth,
    # never a respawn) before the start segment ends.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    held: list[bool] = [True]
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        # The orphan survives every reap tick until the
        # test releases it (unkillable/D-state stand-in);
        # every other signal is the real one.
        if held and proc.pid == orphan.pid:
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]
    real_spawn = sup._spawn_and_handshake
    latched: list[bool] = []

    def latch_after_spawn():
        # The latch lands after the spawn segments' estop
        # polls, so the install fence -- not the mid-spawn
        # abort -- is the landing under test. One-shot:
        # the recovery restart below spawns clean.
        child = real_spawn()
        if not latched:
            latched.append(True)
            sup._latch_emergency_stop()
        return child

    sup._spawn_and_handshake = latch_after_spawn  # type: ignore[method-assign]
    try:
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
        with pytest.raises(SidecarError):
            sup.start()
        # Landed STOPPED over the still-standing orphan,
        # honestly reported beside it.
        assert sup.status()["state"] == "stopped", sup.status()
        assert sup.status()["orphaned_pids"] == [orphan.pid], (
            sup.status())
        assert orphan.poll() is None
        # The orphan becomes killable after the start
        # segment ended: the cleanup reaper the fence
        # landing stood owns the reap without any manual
        # restart, and the STOPPED truth never respawns.
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None,
            timeout_s=10.0), sup.status()
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "stopped", sup.status()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        # Manual recovery over the landed truth.
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        held.clear()
        for attr in ("_signal_process_group",
                     "_spawn_and_handshake"):
            if attr in sup.__dict__:
                del sup.__dict__[attr]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_stop_monitor_join_timeout_failed_standing_orphan_gets_cleanup_reaper():
    # 154B: 153B stood a cleanup reaper for the install
    # fence's STOPPED standing orphan and 127B stands the
    # reaper before the notify on every FAILED survivor
    # landing, but the stop's monitor-join-timeout FAILED
    # landing only landed FAILED, notified and returned:
    # a cleanup start there necessarily stands down while
    # the fenced monitor still lives (blocked in observer
    # user code past the join bound), and when that
    # monitor later exits through the generation fence
    # nobody hands the standing survivor/orphan to a
    # reaper -- it stayed alive and unsupervised after
    # becoming killable, is_fully_stopped never clean,
    # until a manual restart happened to retry the kill.
    # The join-timeout landing must stand the handoff
    # before its notifies: once the fenced monitor exits,
    # a cleanup reaper owns the survivor under the FAILED
    # truth (never a respawn).
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    held: list[bool] = [True]
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        # The orphan survives every reap tick until the
        # test releases it (unkillable/D-state stand-in);
        # every other signal is the real one.
        if held and proc.pid == orphan.pid:
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]
    real_shutdown = sup._shutdown_child

    def held_shutdown(child):
        # The held orphan's drain verdict is the survivor
        # truth under test, not its 2s+5s signal sweeps.
        if child.proc.pid == orphan.pid:
            return False
        return real_shutdown(child)

    sup._shutdown_child = held_shutdown  # type: ignore[method-assign]
    monitor_release = threading.Event()
    blocked_monitor = threading.Thread(
        target=lambda: monitor_release.wait(timeout=60.0),
        name="dual-engine-sidecar-monitor", daemon=True)
    try:
        sup.start()
        assert sup.health()["status"] == "ok"
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
            # The monitor blocked past the stop's join
            # bound (observer user code stand-in); the
            # real monitor exits through the stop's
            # generation fence on its own.
            blocked_monitor.start()
            sup._monitor = blocked_monitor
        # Shrink the join bound to its floor for the stop
        # under test (startup + probe + grace + 7s).
        sup._config = SidecarConfig(
            startup_timeout_s=0.01, shutdown_grace_s=0.01,
            request_timeout_s=5.0, max_restarts=5,
            restart_window_s=30.0, backoff_base_s=0.1,
            backoff_max_s=1.0, health_probe_interval_s=0.5,
            health_probe_timeout_s=0.01)
        sup.stop()
        # Landed honest FAILED over the still-standing
        # orphan beside the blocked fenced monitor.
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["orphaned_pids"] == [orphan.pid], (
            sup.status())
        assert orphan.poll() is None
        assert blocked_monitor.is_alive()
        # The fenced monitor exits and the orphan becomes
        # killable: the handoff the join-timeout landing
        # stood owns the reap without any manual restart,
        # and the stop intent never respawns.
        monitor_release.set()
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None,
            timeout_s=10.0), sup.status()
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "stopped", sup.status()
        # Manual recovery over the landed truth.
        sup._config = config
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        monitor_release.set()
        held.clear()
        for attr in ("_signal_process_group",
                     "_shutdown_child"):
            if attr in sup.__dict__:
                del sup.__dict__[attr]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup._config = config
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_failed_cleanup_landing_blocked_monitor_standing_orphan_gets_handoff_reaper():
    # 155B: 154B stood an aux handoff on the stop
    # monitor-join-timeout FAILED landing, but the shared
    # FAILED landing (_land_failed_with_cleanup: manual
    # start spawn failure, interrupted stop, install
    # fence survivor) and the install fence's STOPPED
    # finally only try the cleanup reaper once: while a
    # fenced monitor still lives (blocked in observer /
    # probe user code) that start necessarily stands
    # down, and when the monitor later exits through the
    # generation fence nobody hands the standing
    # survivor/orphan to a reaper -- it stayed alive and
    # unsupervised after becoming killable,
    # is_fully_stopped never clean, until a manual
    # restart happened to retry the kill. The landing
    # must stand the handoff before its notify: once the
    # fenced monitor exits, a cleanup reaper owns the
    # survivor under the landed truth (never a respawn).
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    held: list[bool] = [True]
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        # The orphan survives every reap tick until the
        # test releases it (unkillable/D-state stand-in);
        # every other signal is the real one.
        if held and proc.pid == orphan.pid:
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]

    def failing_spawn():
        raise SidecarError(
            ErrorCode.SIDECAR_STARTUP_FAILED,
            "sidecar startup failed: injected spawn failure")

    sup._spawn_and_handshake = failing_spawn  # type: ignore[method-assign]
    monitor_release = threading.Event()
    blocked_monitor = threading.Thread(
        target=lambda: monitor_release.wait(timeout=60.0),
        name="dual-engine-sidecar-monitor", daemon=True)
    try:
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
            # The fenced monitor blocked past the landing
            # (observer user code stand-in); it exits on
            # release with no handoff of its own.
            blocked_monitor.start()
            sup._monitor = blocked_monitor
        with pytest.raises(SidecarError):
            sup.start()
        # Landed honest FAILED over the still-standing
        # orphan beside the blocked fenced monitor.
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["orphaned_pids"] == [orphan.pid], (
            sup.status())
        assert orphan.poll() is None
        assert blocked_monitor.is_alive()
        # The fenced monitor exits and the orphan becomes
        # killable: the handoff the FAILED landing stood
        # owns the reap without any manual restart, the
        # preserved FAILED truth never respawns, and the
        # supervisor reads fully stopped once it is gone.
        monitor_release.set()
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None,
            timeout_s=10.0), sup.status()
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        # Manual recovery over the landed truth.
        if "_spawn_and_handshake" in sup.__dict__:
            del sup.__dict__["_spawn_and_handshake"]
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        monitor_release.set()
        held.clear()
        for attr in ("_signal_process_group",
                     "_spawn_and_handshake"):
            if attr in sup.__dict__:
                del sup.__dict__[attr]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_cleanup_handoff_join_ticks_capture_and_reap_standing_orphan(
        tmp_path):
    # 156B: 154B/155B stood an aux handoff on the FAILED /
    # STOPPED landings whose cleanup reaper cannot stand
    # while a fenced monitor still lives, but both handoff
    # auxes wait in a bare monitor.join() with no tick:
    # while that monitor blocks in observer user code
    # (unbounded), the standing orphan has no capture or
    # reap owner at all -- it stays alive after becoming
    # killable although status promises
    # survivor_auto_recovery, and a setsid descendant it
    # spawns and then dies beside in that window is never
    # captured while its ppid chain exists, so the cleanup
    # reaper stood behind the join sweeps blind to it.
    # The handoff join must tick capture + reap (the
    # cleanup reaper's own semantics, never a respawn)
    # until the fenced monitor exits.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    trigger = tmp_path / "spawn-grandchild"
    pid_file = tmp_path / "grandchild-pid"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"pid_file = {str(pid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.02)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    start_new_session=True)\n"
        "with open(pid_file, 'w') as handle:\n"
        "    handle.write(str(grandchild.pid))\n"
        "time.sleep(60)\n")
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    held: list[bool] = [True]
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        # The orphan survives every reap tick until the
        # test releases it (unkillable/D-state stand-in);
        # every other signal is the real one.
        if held and proc.pid == orphan.pid:
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]

    def failing_spawn():
        raise SidecarError(
            ErrorCode.SIDECAR_STARTUP_FAILED,
            "sidecar startup failed: injected spawn failure")

    sup._spawn_and_handshake = failing_spawn  # type: ignore[method-assign]
    monitor_release = threading.Event()
    blocked_monitor = threading.Thread(
        target=lambda: monitor_release.wait(timeout=60.0),
        name="dual-engine-sidecar-monitor", daemon=True)
    grandchild_pid: list[int] = []

    def grandchild_alive() -> bool:
        if not grandchild_pid:
            return False
        try:
            with open(
                    f"/proc/{grandchild_pid[0]}/stat",
                    encoding="utf-8") as handle:
                state = handle.read().rsplit(") ", 1)[-1][0]
        except OSError:
            return False
        return state not in ("Z", "X", "x")

    try:
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
            blocked_monitor.start()
            sup._monitor = blocked_monitor
        with pytest.raises(SidecarError):
            sup.start()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["orphaned_pids"] == [orphan.pid], (
            sup.status())
        assert blocked_monitor.is_alive()
        # The orphan spawns a setsid descendant inside the
        # handoff join, then becomes killable while the
        # fenced monitor is still blocked: the handoff
        # tick must capture the descendant while the ppid
        # chain exists and reap both without waiting for
        # the monitor to exit or a manual restart.
        trigger.touch()
        assert wait_until(
            pid_file.exists, timeout_s=10.0), sup.status()
        grandchild_pid.append(
            int(pid_file.read_text(encoding="utf-8")))
        assert grandchild_alive()
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None,
            timeout_s=10.0), sup.status()
        assert blocked_monitor.is_alive()
        assert wait_until(
            lambda: not grandchild_alive(),
            timeout_s=10.0), sup.status()
        # The fenced monitor exits: the original handoff
        # stands the cleanup reaper, the preserved FAILED
        # truth never respawns, and the supervisor reads
        # fully stopped once the reaper lands it.
        monitor_release.set()
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        if "_spawn_and_handshake" in sup.__dict__:
            del sup.__dict__["_spawn_and_handshake"]
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        monitor_release.set()
        held.clear()
        for attr in ("_signal_process_group",
                     "_spawn_and_handshake"):
            if attr in sup.__dict__:
                del sup.__dict__[attr]
        if grandchild_alive():
            os.kill(grandchild_pid[0], signal.SIGKILL)
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


@pytest.mark.skipif(os.name != "posix",
                    reason="descendant capture is POSIX")
def test_descendant_capture_stop_join_ticks_owner_capture(
        tmp_path, monkeypatch):
    # 157B: every wait segment around the reap ticks the
    # standing owner (137B-156B), but stopping a descendant
    # capture still waits in a bare thread.join(timeout=2):
    # the capture loop blocked in its /proc scan holds that
    # join while the one owner thread -- manual start
    # (verify/spawn finally), monitor respawn (spawn
    # finally), plain stop (shutdown finally) -- sits
    # tickless, so a standing orphan spawning a setsid
    # descendant and dying inside the join was never
    # captured while its ppid chain existed and the
    # landing behind the join pruned it beside the live
    # descendant (orphaned=[] over it). The stop join must
    # slice and tick the standing owner, exactly as the
    # pump join does (148B).
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    trigger = tmp_path / "spawn-grandchild"
    pid_file = tmp_path / "grandchild-pid"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"pid_file = {str(pid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.02)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    start_new_session=True)\n"
        "with open(pid_file, 'w') as handle:\n"
        "    handle.write(str(grandchild.pid))\n"
        "time.sleep(1.0)\n")
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    dummy = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    held: list[bool] = [True]
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        if held and proc.pid == orphan.pid:
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]
    scan_entered = threading.Event()
    real_capture = SidecarSupervisor.__dict__[
        "_capture_descendants"].__func__

    def blocking_capture(cls, proc):
        if proc.pid == dummy.pid:
            scan_entered.set()
            time.sleep(3.0)
            return
        return real_capture(cls, proc)

    monkeypatch.setattr(
        SidecarSupervisor, "_capture_descendants",
        classmethod(blocking_capture))
    grandchild_pid: list[int] = []

    def grandchild_alive() -> bool:
        if not grandchild_pid:
            return False
        try:
            with open(
                    f"/proc/{grandchild_pid[0]}/stat",
                    encoding="utf-8") as handle:
                state = handle.read().rsplit(") ", 1)[-1][0]
        except OSError:
            return False
        return state not in ("Z", "X", "x")

    capture = None
    try:
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
            generation = sup._generation
        capture = sup._start_descendant_capture(dummy)
        assert capture is not None
        assert scan_entered.wait(timeout=5.0)
        trigger.write_text("go", encoding="utf-8")
        with sup._manual_start_owner_tick(generation):
            sup._stop_descendant_capture(capture)
        capture = None
        assert wait_until(pid_file.exists, timeout_s=5.0)
        grandchild_pid.append(
            int(pid_file.read_text(encoding="utf-8")))
        assert wait_until(
            lambda: orphan.poll() is not None, timeout_s=5.0)
        # The descendant spawned and its parent died inside
        # the capture-stop join: only a ticking join could
        # have captured it while the ppid chain existed, so
        # the reap behind the join must reach it now.
        held.clear()
        sup._reap_orphans(generation)
        assert wait_until(
            lambda: not grandchild_alive(), timeout_s=5.0), (
            "setsid descendant spawned inside the capture-stop "
            "join was never captured")
    finally:
        held.clear()
        if capture is not None:
            sup._stop_descendant_capture(capture)
        if grandchild_alive():
            os.kill(grandchild_pid[0], signal.SIGKILL)
        for proc in (orphan, dummy):
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


@pytest.mark.skipif(os.name != "posix",
                    reason="descendant capture is POSIX")
def test_cleanup_handoff_aux_survives_transient_tick_failure(
        tmp_path, monkeypatch):
    # 158B: 154B-157B stood aux ownership threads (cleanup
    # handoff, manual-start notify owner, descendant-capture
    # loop), but none has the monitor's death landing
    # (117B): a transient Exception in the handoff join
    # tick -- a capture scan failure -- killed the aux
    # silently, so when the fenced monitor later exited
    # nobody stood the cleanup reaper and the standing
    # orphan stayed alive and unsupervised after becoming
    # killable, is_fully_stopped never clean, until a
    # manual restart happened to retry the kill. The aux
    # tick must guard Exception, log and keep owning the
    # join (generation / landed-state fences unchanged).
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    trigger = tmp_path / "spawn-grandchild"
    pid_file = tmp_path / "grandchild-pid"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"pid_file = {str(pid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.02)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    start_new_session=True)\n"
        "with open(pid_file, 'w') as handle:\n"
        "    handle.write(str(grandchild.pid))\n"
        "time.sleep(60)\n")
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    held: list[bool] = [True]
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        if held and proc.pid == orphan.pid:
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]

    def failing_spawn():
        raise SidecarError(
            ErrorCode.SIDECAR_STARTUP_FAILED,
            "sidecar startup failed: injected spawn failure")

    sup._spawn_and_handshake = failing_spawn  # type: ignore[method-assign]
    # Transient capture failure on the handoff aux thread
    # only: its first tick scans raise, then the real scan
    # resumes. Every other thread captures for real.
    real_capture = SidecarSupervisor.__dict__[
        "_capture_descendants"].__func__
    capture_failures = [5]

    def flaky_capture(cls, proc):
        if (threading.current_thread().name
                == "dual-engine-sidecar-cleanup-handoff"
                and capture_failures[0] > 0):
            capture_failures[0] -= 1
            raise RuntimeError("injected transient scan failure")
        return real_capture(cls, proc)

    monkeypatch.setattr(
        SidecarSupervisor, "_capture_descendants",
        classmethod(flaky_capture))
    monitor_release = threading.Event()
    blocked_monitor = threading.Thread(
        target=lambda: monitor_release.wait(timeout=60.0),
        name="dual-engine-sidecar-monitor", daemon=True)
    grandchild_pid: list[int] = []

    def grandchild_alive() -> bool:
        if not grandchild_pid:
            return False
        try:
            with open(
                    f"/proc/{grandchild_pid[0]}/stat",
                    encoding="utf-8") as handle:
                state = handle.read().rsplit(") ", 1)[-1][0]
        except OSError:
            return False
        return state not in ("Z", "X", "x")

    try:
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
            blocked_monitor.start()
            sup._monitor = blocked_monitor
        with pytest.raises(SidecarError):
            sup.start()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["orphaned_pids"] == [orphan.pid], (
            sup.status())
        assert blocked_monitor.is_alive()
        # The handoff aux survived its transient tick
        # failures: it captures the descendant spawned
        # inside the join and reaps both once killable,
        # while the fenced monitor is still blocked.
        trigger.touch()
        assert wait_until(
            pid_file.exists, timeout_s=10.0), sup.status()
        grandchild_pid.append(
            int(pid_file.read_text(encoding="utf-8")))
        assert grandchild_alive()
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None,
            timeout_s=10.0), (
            "handoff aux died on its transient tick "
            f"failure; orphan never reaped: {sup.status()}")
        assert blocked_monitor.is_alive()
        assert wait_until(
            lambda: not grandchild_alive(),
            timeout_s=10.0), sup.status()
        monitor_release.set()
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        monkeypatch.undo()
        if "_spawn_and_handshake" in sup.__dict__:
            del sup.__dict__["_spawn_and_handshake"]
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        monitor_release.set()
        held.clear()
        monkeypatch.undo()
        for attr in ("_signal_process_group",
                     "_spawn_and_handshake"):
            if attr in sup.__dict__:
                del sup.__dict__[attr]
        if grandchild_alive():
            os.kill(grandchild_pid[0], signal.SIGKILL)
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_spawn_pump_survives_transient_diagnostic_failure(
        tmp_path, monkeypatch):
    # 159B: 158B guarded the tick/scan segments of the
    # handoff, notify-owner and descendant-capture aux
    # threads, but the spawn stdout/stderr pumps -- aux
    # threads whose blocked state is the 95B/98B pipe-holder
    # survivor truth -- still died silently on a transient
    # Exception in _record_diagnostic. A spawn that failed
    # after its uncaptured setsid grandchild inherited the
    # pipes was then contained kill-clean (empty group,
    # empty snapshot, pump already dead), the dead child was
    # retained nowhere, no cleanup reaper stood, and manual
    # restart spawned RUNNING beside the live pipe-holding
    # orphan (orphaned=[], needs_manual_restart=False).
    # A diagnostic failure must not kill the pump: log it,
    # keep draining, and let the blocked pump keep the
    # survivor truth standing until pipe EOF.
    import json as _json
    import threading

    from src.dual_engine.protocol import SidecarError as _SE

    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import {spawn} from "node:child_process";\n'
        'import * as fs from "node:fs";\n'
        'const flag = new URL("./failed-once", import.meta.url);\n'
        'if (!fs.existsSync(flag)) {\n'
        # Post-setsid sync (verify faces twin): the
        # grandchild writes gc.ready only once running
        # detached, and the parent waits for it before
        # exiting, so containment killpg cannot land while
        # the grandchild is still in the spawn group and
        # legitimately kill it into a clean verdict.
        '  const ready = new URL("./gc.ready", import.meta.url);\n'
        '  const gc = spawn(process.execPath,'
        ' ["-e", "require(\'fs\').writeFileSync(process.argv[1],\'1\');'
        'setTimeout(()=>{},60000)", ready.pathname],'
        ' {stdio: ["ignore", "inherit", "ignore"],'
        ' detached: true});\n'
        '  gc.unref();\n'
        '  fs.writeFileSync(new URL("./gc.pid", import.meta.url),'
        ' String(gc.pid));\n'
        '  while (!fs.existsSync(ready)) {'
        ' Atomics.wait(new Int32Array(new SharedArrayBuffer(4)),'
        ' 0, 0, 10); }\n'
        '  fs.writeFileSync(flag, "1");\n'
        '  console.log("diagnostic one");\n'
        '  console.log("diagnostic two");\n'
        '  console.log("diagnostic three");\n'
        '  process.exit(1);\n'
        '}\n'
        f'await import({_json.dumps(real_entry.as_uri())});\n',
        encoding="utf-8")
    sup = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=10.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        backoff_base_s=0.1, backoff_max_s=1.0,
        health_probe_interval_s=60.0, health_probe_timeout_s=2.0))
    # Capture-miss model (95B/98B): the grandchild is in no
    # snapshot; its inherited pipe write ends are the only
    # trace.
    monkeypatch.setattr(
        SidecarSupervisor, "_capture_descendants",
        classmethod(lambda cls, proc: None))
    # Transient diagnostic failure on the stdout pump only:
    # its first record attempts raise, then the real record
    # resumes. Every other thread records for real.
    real_record = SidecarSupervisor._record_diagnostic
    record_failures = [3]

    def flaky_record(self, child, line):
        if (threading.current_thread().name
                == "dual-engine-sidecar-stdout"
                and record_failures[0] > 0):
            record_failures[0] -= 1
            raise RuntimeError(
                "injected transient diagnostic failure")
        return real_record(self, child, line)

    monkeypatch.setattr(
        SidecarSupervisor, "_record_diagnostic", flaky_record)
    gc_pid = None
    try:
        with pytest.raises(_SE):
            sup.start()
        gc_pid = int((entry_dir / "gc.pid").read_text(
            encoding="utf-8"))
        assert _pid_alive(gc_pid), "model broken: grandchild died"
        status = sup.status()
        assert status["state"] == "failed", status
        assert status["pid"] is None, status
        assert not sup.is_fully_stopped(), (
            "stdout pump died on its transient diagnostic "
            f"failure; pipe holder invisible: {status}")
        # Manual restart must not spawn beside the orphan.
        with pytest.raises(_SE):
            sup.restart()
        assert sup.pid is None, (
            "manual restart spawned beside a pipe-holding "
            f"orphan: {sup.status()}")
        assert _pid_alive(gc_pid)
        # Once the pipe holder dies the pumps EOF and manual
        # recovery works for real.
        os.kill(gc_pid, signal.SIGKILL)
        assert wait_until(
            lambda: not _pid_alive(gc_pid), timeout_s=5.0)
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
    finally:
        if gc_pid is not None and _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=5.0)


@pytest.mark.skipif(os.name != "posix",
                    reason="descendant capture is POSIX")
def test_monitor_owner_tick_survives_transient_capture_reap_failure(
        monkeypatch):
    # 160B: 158B guarded the aux handoff/notify/capture
    # threads and 159B the spawn pumps, but the monitor's
    # own owner tick -- _capture_supervised_trees plus
    # _reap_orphans, shared by every wait segment
    # (137B-157B) -- still propagated a transient
    # Exception into whichever owner ran it. On the
    # monitor loop that killed supervision over a healthy
    # RUNNING child (FAILED/manual-restart, crash
    # recovery gone) for a scan failure the next tick
    # would have healed; in a wait segment it aborted
    # the segment (spawn/backoff/probe/stop) the same
    # way. The tick must guard per candidate/survivor,
    # log and retry on its cadence, exactly as the aux
    # ticks do; fences and cadences unchanged.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5,
        health_probe_timeout_s=2.0,
        health_probe_max_failures=10)
    sup = SidecarSupervisor(config)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    first_pid = sup.pid
    real_capture = SidecarSupervisor.__dict__[
        "_capture_descendants"].__func__
    capture_failures = [5]

    def flaky_capture(cls, proc):
        if (threading.current_thread().name
                == "dual-engine-sidecar-monitor"
                and capture_failures[0] > 0):
            capture_failures[0] -= 1
            raise RuntimeError(
                "injected transient scan failure")
        return real_capture(cls, proc)

    monkeypatch.setattr(
        SidecarSupervisor, "_capture_descendants",
        classmethod(flaky_capture))
    real_kill = sup._kill_child
    kill_failures = [3]

    def flaky_kill(child, wait_s=5.0):
        if child.proc is orphan and kill_failures[0] > 0:
            kill_failures[0] -= 1
            raise RuntimeError(
                "injected transient reap failure")
        return real_kill(child, wait_s=wait_s)

    sup._kill_child = flaky_kill  # type: ignore[method-assign]
    try:
        assert sup.health()["status"] == "ok"
        assert first_pid is not None
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token=""))
        # Both transient failure budgets burn down on the
        # monitor's own ticks, then the orphan is reaped
        # beside the undisturbed serving child.
        assert wait_until(
            lambda: capture_failures[0] == 0
            and kill_failures[0] == 0
            and orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=15.0), (
            "monitor owner tick died on a transient "
            f"capture/reap failure: {sup.status()}")
        status = sup.status()
        assert status["state"] == "running", status
        assert sup.pid == first_pid, status
        assert status["needs_manual_restart"] is False, status
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        monkeypatch.undo()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


@pytest.mark.skipif(os.name != "posix",
                    reason="descendant capture is POSIX")
def test_verdict_and_signal_survive_transient_capture_failure(
        tmp_path, monkeypatch):
    # 161B: 158B-160B guarded the aux ticks, spawn pumps
    # and the monitor owner tick against a transient
    # descendant-capture scan failure, but the scan's
    # direct verdict/signal faces stayed unguarded.
    # _process_group_alive refreshes the tree before any
    # clean verdict on a dead root (85B/88B): a transient
    # failure there raised out of status() /
    # is_fully_stopped() / the reap prune / the monitor's
    # FAILED and cleanup branches instead of reading
    # fail-closed alive, killing the monitor or crashing
    # the health surface over a standing orphan. And
    # _signal_process_group captured before signalling:
    # the same failure meant the kill signal was never
    # sent at all, so a stop/kill over a live orphan
    # raised with the orphan untouched. The verdict must
    # fail closed (alive, never clean over an unscanned
    # tree) and the signal must still go to the group
    # and the already-captured snapshot; the next
    # cadence scan heals the capture.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    sup = SidecarSupervisor(SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, health_probe_interval_s=0.5))
    pid_file = tmp_path / "grandchild-pid"
    root_script = (
        "import os, subprocess, sys, time\n"
        f"pid_file = {str(pid_file)!r}\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    start_new_session=True)\n"
        "with open(pid_file, 'w') as handle:\n"
        "    handle.write(str(grandchild.pid))\n"
        "time.sleep(60)\n")
    root = subprocess.Popen(
        [sys.executable, "-c", root_script],
        start_new_session=True)
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    grandchild_pid = None
    failing: set[int] = set()
    real_capture = SidecarSupervisor.__dict__[
        "_capture_descendants"].__func__

    def flaky_capture(cls, proc):
        if proc.pid in failing:
            raise RuntimeError(
                "injected transient scan failure")
        return real_capture(cls, proc)

    try:
        assert wait_until(pid_file.exists, timeout_s=10.0)
        grandchild_pid = int(
            pid_file.read_text(encoding="utf-8"))
        # Capture the setsid grandchild while the ppid
        # chain exists, then the root dies: the snapshot
        # is the only trace of the standing orphan.
        SidecarSupervisor._capture_descendants(root)
        assert SidecarSupervisor._descendant_snapshot(root)
        root.kill()
        root.wait(timeout=5)
        assert _pid_alive(grandchild_pid)
        with sup._lock:
            sup._survivors.append(_Child(proc=root, token=""))
        monkeypatch.setattr(
            SidecarSupervisor, "_capture_descendants",
            classmethod(flaky_capture))
        failing.add(root.pid)
        # Verdict face: status / is_fully_stopped read
        # fail-closed over the unscanned tree, never
        # raise and never report clean.
        status = sup.status()
        assert status["orphaned_pids"] == [root.pid], status
        assert not sup.is_fully_stopped(), status
        # Signal face: the kill still lands on a live
        # orphan whose capture scan is failing.
        failing.add(orphan.pid)
        assert sup._kill_child(
            _Child(proc=orphan, token=""), wait_s=5.0), (
            "kill signal never sent over a transient "
            "capture failure")
        assert orphan.poll() is not None
        # Capture heals: once the grandchild dies the
        # verdict reads clean again for real.
        failing.clear()
        os.kill(grandchild_pid, signal.SIGKILL)
        assert wait_until(
            lambda: not _pid_alive(grandchild_pid),
            timeout_s=5.0)
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [],
            timeout_s=5.0), sup.status()
        assert sup.is_fully_stopped(), sup.status()
    finally:
        failing.clear()
        monkeypatch.undo()
        if grandchild_pid is not None and _pid_alive(
                grandchild_pid):
            os.kill(grandchild_pid, signal.SIGKILL)
        for proc in (root, orphan):
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


@pytest.mark.skipif(os.name != "posix",
                    reason="setsid descendants are POSIX")
def test_pipe_reader_aux_survives_transient_read_failure(
        tmp_path, monkeypatch):
    # 162B: 158B-161B guarded the aux ticks, the spawn
    # pumps' diagnostic segment, the monitor owner tick
    # and the capture verdict/signal faces, but the pipe
    # readers' own read segment stayed unguarded: a
    # transient OSError from readline/read1 killed the
    # spawn stdout pump and the node-verify reader
    # silently. Their blocked state is the 95B/98B/99B
    # pipe-holder survivor truth, so a spawn/verify that
    # failed after an uncaptured setsid grandchild
    # inherited the pipe was then contained kill-clean
    # (empty group, empty snapshot, reader already
    # dead), retained nowhere with no cleanup reaper,
    # and manual restart spawned RUNNING beside the
    # live pipe-holding orphan (orphaned=[],
    # is_fully_stopped clean). A read failure must not
    # kill the reader: log it, retry the read on a
    # bounded cadence, and let the blocked reader keep
    # the survivor truth standing until pipe EOF.
    import json as _json
    monkeypatch.setattr(
        SidecarSupervisor, "_capture_descendants",
        classmethod(lambda cls, proc: None))

    # Face 1: node-verify reader (99B model).
    node = shutil.which("node")
    assert node is not None
    verify_dir = tmp_path / "verify"
    verify_dir.mkdir()
    gc_pid_file = verify_dir / "gc.pid"
    flag = verify_dir / "failed-once"
    fake = verify_dir / "fakenode"
    fake.write_text(
        "#!/bin/sh\n"
        'if [ "$1" = "--version" ]; then\n'
        f"  if [ ! -f {flag} ]; then\n"
        # gc.pid is written by the grandchild only after
        # setsid, and the fake waits for it before exiting:
        # without this sync the containment killpg could
        # land while the grandchild was still in the verify
        # group (setsid not yet executed), legitimately
        # killing it -- reader EOF, verify passing, and
        # start() spawning beside nobody (CI DID NOT RAISE
        # on the verify pipe-holder faces). The wait is on
        # the post-setsid readiness file, not a fixed sleep.
        f"    setsid sh -c 'echo $$ > {gc_pid_file}; "
        "exec sleep 60' >&1 &\n"
        f"    while [ ! -s {gc_pid_file} ]; do "
        "sleep 0.01; done\n"
        f"    touch {flag}\n"
        "  fi\n"
        "  echo v24.24.0\n"
        "  exit 0\n"
        "fi\n"
        f'exec {node} "$@"\n',
        encoding="utf-8")
    fake.chmod(0o755)
    # Transient read failure on the verify reader only:
    # swap in a stdout proxy whose first read1 calls
    # raise, then delegate to the real pipe.
    real_verify = SidecarSupervisor._verify_node_captured
    read1_failures = [3]

    def flaky_verify(self, proc, executable, source,
                     verify_timeout):
        real_stdout = proc.stdout

        class FlakyStdout:
            def read1(self, size=-1):
                if read1_failures[0] > 0:
                    read1_failures[0] -= 1
                    raise OSError(
                        "injected transient read failure")
                return real_stdout.read1(size)

        proc.stdout = FlakyStdout()
        try:
            return real_verify(
                self, proc, executable, source,
                verify_timeout)
        finally:
            proc.stdout = real_stdout

    monkeypatch.setattr(
        SidecarSupervisor, "_verify_node_captured",
        flaky_verify)
    sup = SidecarSupervisor(SidecarConfig(
        node_executable=str(fake), startup_timeout_s=10.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        health_probe_interval_s=0.2,
        health_probe_timeout_s=2.0))
    gc_pid = None
    try:
        with pytest.raises(SidecarError):
            sup.start()
        gc_pid = int(gc_pid_file.read_text(encoding="utf-8"))
        assert _pid_alive(gc_pid), "model broken: grandchild died"
        status = sup.status()
        assert status["state"] == "failed", status
        assert status["pid"] is None, status
        assert not sup.is_fully_stopped(), (
            "verify reader died on its transient read "
            f"failure; pipe holder invisible: {status}")
        with pytest.raises(SidecarError):
            sup.restart()
        assert sup.pid is None, (
            "manual restart spawned beside a verify "
            f"pipe-holding orphan: {sup.status()}")
        os.kill(gc_pid, signal.SIGKILL)
        assert wait_until(
            lambda: not _pid_alive(gc_pid), timeout_s=5.0)
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
    finally:
        if gc_pid is not None and _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=5.0)

    # Face 2: spawn stdout pump (159B model).
    real_entry = (Path(__file__).resolve().parents[1]
                  / "sidecar" / "src" / "server.ts")
    entry_dir = tmp_path / "src"
    entry_dir.mkdir()
    entry = entry_dir / "server.ts"
    entry.write_text(
        'import {spawn} from "node:child_process";\n'
        'import * as fs from "node:fs";\n'
        'const flag = new URL("./failed-once", import.meta.url);\n'
        'if (!fs.existsSync(flag)) {\n'
        # Post-setsid sync (verify faces twin): the
        # grandchild writes gc.ready only once running
        # detached, and the parent waits for it before
        # exiting, so containment killpg cannot land while
        # the grandchild is still in the spawn group and
        # legitimately kill it into a clean verdict.
        '  const ready = new URL("./gc.ready", import.meta.url);\n'
        '  const gc = spawn(process.execPath,'
        ' ["-e", "require(\'fs\').writeFileSync(process.argv[1],\'1\');'
        'setTimeout(()=>{},60000)", ready.pathname],'
        ' {stdio: ["ignore", "inherit", "ignore"],'
        ' detached: true});\n'
        '  gc.unref();\n'
        '  fs.writeFileSync(new URL("./gc.pid", import.meta.url),'
        ' String(gc.pid));\n'
        '  while (!fs.existsSync(ready)) {'
        ' Atomics.wait(new Int32Array(new SharedArrayBuffer(4)),'
        ' 0, 0, 10); }\n'
        '  fs.writeFileSync(flag, "1");\n'
        '  console.log("diagnostic one");\n'
        '  process.exit(1);\n'
        '}\n'
        f'await import({_json.dumps(real_entry.as_uri())});\n',
        encoding="utf-8")
    real_pump = SidecarSupervisor._pump_stdout
    readline_failures = [3]

    def flaky_pump(self, child, ready_queue):
        real_stdout = child.proc.stdout

        class FlakyStdout:
            def readline(self, size=-1):
                if readline_failures[0] > 0:
                    readline_failures[0] -= 1
                    raise OSError(
                        "injected transient read failure")
                return real_stdout.readline(size)

        child.proc.stdout = FlakyStdout()
        try:
            return real_pump(self, child, ready_queue)
        finally:
            child.proc.stdout = real_stdout

    monkeypatch.setattr(
        SidecarSupervisor, "_pump_stdout", flaky_pump)
    sup2 = SidecarSupervisor(SidecarConfig(
        server_entry=entry, startup_timeout_s=10.0,
        shutdown_grace_s=2.0, request_timeout_s=5.0,
        backoff_base_s=0.1, backoff_max_s=1.0,
        health_probe_interval_s=60.0,
        health_probe_timeout_s=2.0))
    gc_pid2 = None
    try:
        with pytest.raises(SidecarError):
            sup2.start()
        gc_pid2 = int((entry_dir / "gc.pid").read_text(
            encoding="utf-8"))
        assert _pid_alive(gc_pid2), "model broken: grandchild died"
        status = sup2.status()
        assert status["state"] == "failed", status
        assert status["pid"] is None, status
        assert not sup2.is_fully_stopped(), (
            "stdout pump died on its transient read "
            f"failure; pipe holder invisible: {status}")
        with pytest.raises(SidecarError):
            sup2.restart()
        assert sup2.pid is None, (
            "manual restart spawned beside a pipe-holding "
            f"orphan: {sup2.status()}")
        os.kill(gc_pid2, signal.SIGKILL)
        assert wait_until(
            lambda: not _pid_alive(gc_pid2), timeout_s=5.0)
        assert sup2.restart()["status"] == "ok"
        assert sup2.health()["status"] == "ok"
        sup2.stop()
        assert wait_until(sup2.is_fully_stopped, timeout_s=5.0)
    finally:
        if gc_pid2 is not None and _pid_alive(gc_pid2):
            os.kill(gc_pid2, signal.SIGKILL)
        sup2.stop()
        wait_until(sup2.is_fully_stopped, timeout_s=5.0)


@pytest.mark.skipif(os.name != "posix",
                    reason="descendant capture is POSIX")
def test_cleanup_handoff_aux_retries_transient_stand_failure(
        monkeypatch):
    # 163B: 158B guarded the cleanup-handoff aux threads'
    # join tick, but the segment after the join -- standing
    # the cleanup reaper / landing the terminal truth --
    # still ran exactly once. A transient failure there
    # (the cleanup-monitor start raising, suppressed inside
    # the stand, or the survivor verdict raising out of it)
    # killed / retired the aux with the standing orphan
    # handed to nobody: the fenced monitor had already
    # exited, no cleanup reaper ever stood, and the orphan
    # stayed alive and unsupervised after becoming
    # killable until a manual restart happened to retry
    # the kill. The aux must retry the stand on a bounded
    # cadence until it settles (reaper stood, terminal
    # truth landed, or the generation / landed-state
    # fence moved to a later lifecycle action).
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    held: list[bool] = [True]
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        if held and proc.pid == orphan.pid:
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]

    def failing_spawn():
        raise SidecarError(
            ErrorCode.SIDECAR_STARTUP_FAILED,
            "sidecar startup failed: injected spawn failure")

    sup._spawn_and_handshake = failing_spawn  # type: ignore[method-assign]
    # Transient cleanup-monitor start failure on the
    # handoff aux thread only: its first post-join stand
    # attempts raise, then the real start resumes. Every
    # other thread starts for real.
    real_start_cleanup = (
        SidecarSupervisor._maybe_start_cleanup_monitor)
    stand_failures = [3]

    def flaky_start_cleanup(self, generation, *,
                            preserve_failed):
        if (threading.current_thread().name
                == "dual-engine-sidecar-cleanup-handoff"
                and stand_failures[0] > 0):
            stand_failures[0] -= 1
            raise RuntimeError(
                "injected transient cleanup start failure")
        return real_start_cleanup(
            self, generation,
            preserve_failed=preserve_failed)

    monkeypatch.setattr(
        SidecarSupervisor, "_maybe_start_cleanup_monitor",
        flaky_start_cleanup)
    monitor_release = threading.Event()
    blocked_monitor = threading.Thread(
        target=lambda: monitor_release.wait(timeout=60.0),
        name="dual-engine-sidecar-monitor", daemon=True)
    try:
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
            blocked_monitor.start()
            sup._monitor = blocked_monitor
        with pytest.raises(SidecarError):
            sup.start()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["orphaned_pids"] == [orphan.pid], (
            sup.status())
        assert blocked_monitor.is_alive()
        # The fenced monitor exits; the handoff aux reaches
        # its post-join stand and burns the transient
        # failures there. The orphan is still held
        # unkillable, so only a cleanup reaper stood by a
        # retried stand can own it once it becomes killable.
        monitor_release.set()
        assert wait_until(
            lambda: stand_failures[0] < 3,
            timeout_s=10.0), sup.status()
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None,
            timeout_s=10.0), (
            "handoff aux retired on its transient stand "
            f"failure; orphan never reaped: {sup.status()}")
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        monkeypatch.undo()
        if "_spawn_and_handshake" in sup.__dict__:
            del sup.__dict__["_spawn_and_handshake"]
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        monitor_release.set()
        held.clear()
        monkeypatch.undo()
        for attr in ("_signal_process_group",
                     "_spawn_and_handshake"):
            if attr in sup.__dict__:
                del sup.__dict__[attr]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


@pytest.mark.skipif(os.name != "posix",
                    reason="descendant capture is POSIX")
def test_sync_cleanup_stand_hands_off_after_transient_failure(
        monkeypatch):
    # 164B: 163B made the cleanup-handoff aux retry its
    # post-join stand, but the synchronous landing face --
    # no fenced monitor alive, so _stand_cleanup_reaper_
    # or_handoff stands the reaper itself -- still ran the
    # stand exactly once and ignored its False. A transient
    # cleanup-monitor start failure there (suppressed
    # inside the stand) retired the landing over a standing
    # orphan handed to nobody: no monitor, no aux, no
    # cleanup reaper ever stood, and the orphan stayed
    # alive and unsupervised after becoming killable until
    # a manual restart happened to retry the kill. The
    # unsettled synchronous stand must hand off to the
    # same resilient aux retry the handoff faces use.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    held: list[bool] = [True]
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        if held and proc.pid == orphan.pid:
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]

    def failing_spawn():
        raise SidecarError(
            ErrorCode.SIDECAR_STARTUP_FAILED,
            "sidecar startup failed: injected spawn failure")

    sup._spawn_and_handshake = failing_spawn  # type: ignore[method-assign]
    # Transient cleanup-monitor start failure: the first
    # four stand attempts raise -- more than the two the
    # synchronous landing makes on its own -- then the
    # real start resumes.
    real_start_cleanup = (
        SidecarSupervisor._maybe_start_cleanup_monitor)
    stand_failures = [4]

    def flaky_start_cleanup(self, generation, *,
                            preserve_failed):
        if stand_failures[0] > 0:
            stand_failures[0] -= 1
            raise RuntimeError(
                "injected transient cleanup start failure")
        return real_start_cleanup(
            self, generation,
            preserve_failed=preserve_failed)

    monkeypatch.setattr(
        SidecarSupervisor, "_maybe_start_cleanup_monitor",
        flaky_start_cleanup)
    try:
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
        with pytest.raises(SidecarError):
            sup.start()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["orphaned_pids"] == [orphan.pid], (
            sup.status())
        # The synchronous stand burned its attempts on the
        # transient failure; only a handed-off resilient
        # retry can still stand the cleanup reaper. The
        # orphan is held unkillable until the failures are
        # exhausted, so the reaper -- not this test -- is
        # what owns it once it becomes killable.
        assert wait_until(
            lambda: stand_failures[0] == 0,
            timeout_s=10.0), sup.status()
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None,
            timeout_s=10.0), (
            "synchronous stand retired on its transient "
            f"failure; orphan never reaped: {sup.status()}")
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        monkeypatch.undo()
        if "_spawn_and_handshake" in sup.__dict__:
            del sup.__dict__["_spawn_and_handshake"]
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        held.clear()
        monkeypatch.undo()
        for attr in ("_signal_process_group",
                     "_spawn_and_handshake"):
            if attr in sup.__dict__:
                del sup.__dict__[attr]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_monitor_death_orphan_stand_retries_transient_failure(
        monkeypatch):
    # 165B: 163B/164B made the cleanup handoff aux and the
    # synchronous landing retry a transient reaper-stand
    # failure, but the monitor-death landing (120B/122B)
    # still stood its reaper exactly once under suppress:
    # a transient orphan-reaper start failure there retired
    # the dying monitor over a standing orphan handed to
    # nobody -- no monitor, no aux, no reaper ever stood,
    # and the orphan stayed alive and unsupervised beside
    # the serving child after becoming killable until a
    # manual restart killed both. The death landing must
    # hand the orphan to the same resilient retry.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    class _MonitorKill(BaseException):
        pass

    armed: list[bool] = []
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    try:
        assert sup.health()["status"] == "ok"
        real_kill = sup._kill_child
        held: list[bool] = [True]

        def held_kill(child, wait_s=5.0):
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(_Child(proc=orphan, token=""))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # Transient orphan-reaper start failure: the first
        # four stand attempts raise -- more than the one the
        # death landing makes on its own -- then the real
        # start resumes.
        real_start_orphan = (
            SidecarSupervisor._maybe_start_orphan_reaper)
        stand_failures = [4]

        def flaky_start_orphan(self, generation):
            if stand_failures[0] > 0:
                stand_failures[0] -= 1
                raise RuntimeError(
                    "injected transient orphan start failure")
            return real_start_orphan(self, generation)

        monkeypatch.setattr(
            SidecarSupervisor, "_maybe_start_orphan_reaper",
            flaky_start_orphan)
        # Kill the monitor on its probe tick (122B face).
        real_probe = sup._probe_health

        def killing_probe(child, generation):
            if armed:
                armed.clear()
                raise _MonitorKill()
            return real_probe(child, generation)

        sup._probe_health = killing_probe  # type: ignore[method-assign]
        armed.append(True)
        assert wait_until(
            lambda: sup.status()["state"] == "failed"
            and sup.status()["needs_manual_restart"] is True,
            timeout_s=10.0), sup.status()
        serving_pid = sup.pid
        assert serving_pid is not None, sup.status()
        assert orphan.poll() is None, sup.status()
        # Only a resilient retry can still stand the orphan
        # reaper; the orphan stays held until the transient
        # failures are exhausted, so the reaper -- not this
        # test -- owns it once it becomes killable.
        assert wait_until(
            lambda: stand_failures[0] == 0,
            timeout_s=10.0), (
            "monitor-death stand retired on its transient "
            f"failure; nobody retried: {sup.status()}")
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=15.0), (
            "orphan never reaped after transient stand "
            f"failure: {sup.status()}")
        assert sup.pid == serving_pid, sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["needs_manual_restart"] is True
        monkeypatch.undo()
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        armed.clear()
        held.clear()
        monkeypatch.undo()
        for attr in ("_kill_child", "_probe_health"):
            if attr in sup.__dict__:
                del sup.__dict__[attr]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_monitor_death_cleanup_stand_retries_transient_failure(
        monkeypatch):
    # 165B cleanup twin: the monitor-death landing over a
    # standing kill survivor (120B) stood the cleanup
    # reaper exactly once under suppress, so a transient
    # cleanup-monitor start failure there left the fresh
    # child alive and unsupervised in FAILED/manual-restart
    # indefinitely -- the 163B/164B resilient stand never
    # ran on this face. Route it through the same
    # stand-or-handoff the synchronous landing uses.
    from src.dual_engine.client import SidecarClient

    class _MonitorKill(BaseException):
        pass

    armed: list[bool] = []
    real_handshake = SidecarClient.handshake

    def killing_handshake(self, **kwargs):
        if armed:
            armed.clear()
            raise _MonitorKill()
        return real_handshake(self, **kwargs)

    sup = SidecarSupervisor(FAST)
    sup.start()
    try:
        old_pid = sup.pid
        assert sup.health()["status"] == "ok"
        monkeypatch.setattr(
            SidecarClient, "handshake", killing_handshake)

        def unkillable_once(child, wait_s=5.0):
            del sup.__dict__["_kill_child"]
            return False

        sup._kill_child = unkillable_once  # type: ignore[method-assign]
        # Transient cleanup-monitor start failure: the first
        # four stand attempts raise -- more than the death
        # landing plus the synchronous stand make on their
        # own -- then the real start resumes.
        real_start_cleanup = (
            SidecarSupervisor._maybe_start_cleanup_monitor)
        stand_failures = [4]

        def flaky_start_cleanup(self, generation, *,
                                preserve_failed):
            if stand_failures[0] > 0:
                stand_failures[0] -= 1
                raise RuntimeError(
                    "injected transient cleanup start failure")
            return real_start_cleanup(
                self, generation,
                preserve_failed=preserve_failed)

        monkeypatch.setattr(
            SidecarSupervisor, "_maybe_start_cleanup_monitor",
            flaky_start_cleanup)
        armed.append(True)
        sup.kill_child_for_test()
        assert wait_until(
            lambda: sup.status()["state"] == "failed"
            and sup.status()["needs_manual_restart"] is True,
            timeout_s=10.0), sup.status()
        assert wait_until(
            lambda: stand_failures[0] == 0,
            timeout_s=10.0), (
            "monitor-death cleanup stand retired on its "
            f"transient failure; nobody retried: "
            f"{sup.status()}")
        # The survivor is reaped automatically and the
        # FAILED truth stands over no live process.
        assert wait_until(
            lambda: sup.pid is None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        assert sup.pid != old_pid
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["needs_manual_restart"] is True
        assert wait_until(
            sup.is_fully_stopped, timeout_s=5.0), sup.status()
        monkeypatch.undo()
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=5.0), sup.status()
    finally:
        armed.clear()
        monkeypatch.undo()
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        sup.stop()


def test_cleanup_handoff_aux_start_retries_transient_failure(
        monkeypatch):
    # 166B: 163B-165B made every handoff aux retry its
    # reaper stand, but starting that aux still ran exactly
    # once under suppress: a transient thread-start failure
    # (can't start new thread under load) retired the
    # landing over a standing orphan handed to nobody -- no
    # monitor, no aux, no reaper ever stood, and the orphan
    # stayed alive and unsupervised after becoming killable
    # until a manual restart happened to retry the kill.
    # The landing must retry the handoff aux start itself
    # on a bounded cadence while the survivor still stands
    # under its fence.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    held: list[bool] = [True]
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        if held and proc.pid == orphan.pid:
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]

    def failing_spawn():
        raise SidecarError(
            ErrorCode.SIDECAR_STARTUP_FAILED,
            "sidecar startup failed: injected spawn failure")

    sup._spawn_and_handshake = failing_spawn  # type: ignore[method-assign]
    # Transient handoff-aux start failure: the first four
    # starts of the cleanup handoff aux raise, then the
    # real start resumes. Every other aux starts for real.
    real_start_aux = SidecarSupervisor._start_aux_thread
    aux_failures = [4]

    def flaky_start_aux(self, name, target):
        if (name == "dual-engine-sidecar-cleanup-handoff"
                and aux_failures[0] > 0):
            aux_failures[0] -= 1
            raise RuntimeError(
                "injected transient aux start failure")
        return real_start_aux(self, name, target)

    monkeypatch.setattr(
        SidecarSupervisor, "_start_aux_thread",
        flaky_start_aux)
    monitor_release = threading.Event()
    blocked_monitor = threading.Thread(
        target=lambda: monitor_release.wait(timeout=60.0),
        name="dual-engine-sidecar-monitor", daemon=True)
    try:
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
            blocked_monitor.start()
            sup._monitor = blocked_monitor
        with pytest.raises(SidecarError):
            sup.start()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["orphaned_pids"] == [orphan.pid], (
            sup.status())
        assert blocked_monitor.is_alive()
        # Only a retried aux start can still hand the orphan
        # to a reaper once the fenced monitor exits; the
        # orphan stays held until the transient failures
        # are exhausted, so the reaper -- not this test --
        # owns it once it becomes killable.
        assert wait_until(
            lambda: aux_failures[0] == 0,
            timeout_s=10.0), (
            "cleanup handoff aux start retired on its "
            f"transient failure; nobody retried: "
            f"{sup.status()}")
        monitor_release.set()
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None,
            timeout_s=10.0), (
            "orphan never reaped after transient aux start "
            f"failure: {sup.status()}")
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        monkeypatch.undo()
        if "_spawn_and_handshake" in sup.__dict__:
            del sup.__dict__["_spawn_and_handshake"]
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        monitor_release.set()
        held.clear()
        monkeypatch.undo()
        for attr in ("_signal_process_group",
                     "_spawn_and_handshake"):
            if attr in sup.__dict__:
                del sup.__dict__[attr]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_orphan_handoff_aux_start_retries_transient_failure(
        monkeypatch):
    # 166B orphan twin: 165B stood the orphan handoff aux
    # to retry a transient reaper stand, but that aux's own
    # start still ran exactly once under suppress, so a
    # transient thread-start failure there retired the
    # dying monitor over a standing orphan beside the
    # serving child handed to nobody -- survivor_auto_
    # recovery False, and the only recovery (manual
    # restart) killed the healthy serving child with it.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    class _MonitorKill(BaseException):
        pass

    armed: list[bool] = []
    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    try:
        assert sup.health()["status"] == "ok"
        real_kill = sup._kill_child
        held: list[bool] = [True]

        def held_kill(child, wait_s=5.0):
            if held and child.proc is orphan:
                return False
            return real_kill(child, wait_s=wait_s)

        sup._kill_child = held_kill  # type: ignore[method-assign]
        with sup._lock:
            sup._survivors.append(_Child(proc=orphan, token=""))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # One transient orphan-reaper stand failure forces
        # the death landing onto its handoff aux; the aux
        # start then fails transiently four times.
        real_start_orphan = (
            SidecarSupervisor._maybe_start_orphan_reaper)
        stand_failures = [1]

        def flaky_start_orphan(self, generation):
            if stand_failures[0] > 0:
                stand_failures[0] -= 1
                raise RuntimeError(
                    "injected transient orphan start failure")
            return real_start_orphan(self, generation)

        monkeypatch.setattr(
            SidecarSupervisor, "_maybe_start_orphan_reaper",
            flaky_start_orphan)
        real_start_aux = SidecarSupervisor._start_aux_thread
        aux_failures = [4]

        def flaky_start_aux(self, name, target):
            if (name == "dual-engine-sidecar-orphan-handoff"
                    and aux_failures[0] > 0):
                aux_failures[0] -= 1
                raise RuntimeError(
                    "injected transient aux start failure")
            return real_start_aux(self, name, target)

        monkeypatch.setattr(
            SidecarSupervisor, "_start_aux_thread",
            flaky_start_aux)
        real_probe = sup._probe_health

        def killing_probe(child, generation):
            if armed:
                armed.clear()
                raise _MonitorKill()
            return real_probe(child, generation)

        sup._probe_health = killing_probe  # type: ignore[method-assign]
        armed.append(True)
        assert wait_until(
            lambda: sup.status()["state"] == "failed"
            and sup.status()["needs_manual_restart"] is True,
            timeout_s=10.0), sup.status()
        serving_pid = sup.pid
        assert serving_pid is not None, sup.status()
        assert orphan.poll() is None, sup.status()
        assert wait_until(
            lambda: aux_failures[0] == 0,
            timeout_s=10.0), (
            "orphan handoff aux start retired on its "
            f"transient failure; nobody retried: "
            f"{sup.status()}")
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=15.0), (
            "orphan never reaped after transient aux start "
            f"failure: {sup.status()}")
        assert sup.pid == serving_pid, sup.status()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["needs_manual_restart"] is True
        monkeypatch.undo()
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        armed.clear()
        held.clear()
        monkeypatch.undo()
        for attr in ("_kill_child", "_probe_health"):
            if attr in sup.__dict__:
                del sup.__dict__[attr]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_stop_handoff_aux_start_retries_transient_failure(
        monkeypatch):
    # 166B stop twin: the stop monitor-join-timeout FAILED
    # landing (154B) stood its cleanup handoff aux exactly
    # once under suppress, so a transient thread-start
    # failure there left the standing orphan with no
    # handoff when the fenced monitor later exited -- it
    # stayed alive and unsupervised after becoming
    # killable, is_fully_stopped never clean, until a
    # manual restart happened to retry the kill.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    held: list[bool] = [True]
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        if held and proc.pid == orphan.pid:
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]
    real_shutdown = sup._shutdown_child

    def held_shutdown(child):
        if child.proc.pid == orphan.pid:
            return False
        return real_shutdown(child)

    sup._shutdown_child = held_shutdown  # type: ignore[method-assign]
    real_start_aux = SidecarSupervisor._start_aux_thread
    aux_failures = [4]

    def flaky_start_aux(self, name, target):
        if (name
                == "dual-engine-sidecar-stop-monitor-handoff"
                and aux_failures[0] > 0):
            aux_failures[0] -= 1
            raise RuntimeError(
                "injected transient aux start failure")
        return real_start_aux(self, name, target)

    monkeypatch.setattr(
        SidecarSupervisor, "_start_aux_thread",
        flaky_start_aux)
    monitor_release = threading.Event()
    blocked_monitor = threading.Thread(
        target=lambda: monitor_release.wait(timeout=60.0),
        name="dual-engine-sidecar-monitor", daemon=True)
    try:
        sup.start()
        assert sup.health()["status"] == "ok"
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
            blocked_monitor.start()
            sup._monitor = blocked_monitor
        sup._config = SidecarConfig(
            startup_timeout_s=0.01, shutdown_grace_s=0.01,
            request_timeout_s=5.0, max_restarts=5,
            restart_window_s=30.0, backoff_base_s=0.1,
            backoff_max_s=1.0, health_probe_interval_s=0.5,
            health_probe_timeout_s=0.01)
        sup.stop()
        assert sup.status()["state"] == "failed", sup.status()
        assert sup.status()["orphaned_pids"] == [orphan.pid], (
            sup.status())
        assert orphan.poll() is None
        assert blocked_monitor.is_alive()
        assert wait_until(
            lambda: aux_failures[0] == 0,
            timeout_s=10.0), (
            "stop handoff aux start retired on its "
            f"transient failure; nobody retried: "
            f"{sup.status()}")
        monitor_release.set()
        held.clear()
        assert wait_until(
            lambda: orphan.poll() is not None,
            timeout_s=10.0), (
            "orphan never reaped after transient aux start "
            f"failure: {sup.status()}")
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [],
            timeout_s=10.0), sup.status()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
        assert sup.status()["state"] == "stopped", sup.status()
        monkeypatch.undo()
        sup._config = config
        assert sup.restart()["status"] == "ok"
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        monitor_release.set()
        held.clear()
        monkeypatch.undo()
        for attr in ("_signal_process_group",
                     "_shutdown_child"):
            if attr in sup.__dict__:
                del sup.__dict__[attr]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup._config = config
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


@pytest.mark.skipif(os.name != "posix", reason="SIGINT queue probe is POSIX")
def test_deferred_queued_kill_aux_start_retries_transient_failure(
        monkeypatch):
    # 167B: 166B made the three survivor-handoff aux starts
    # retry transient thread-start failures, but the deferred
    # queued-kill owner (103B/111B) still started exactly once
    # under a BaseException swallow: a transient can't-start-
    # new-thread failure at that moment retired the transfer
    # with the stop intent / emergency latch standing and
    # nobody owning the kill -- the child stood RUNNING
    # (emergency: RUNNING under the latch) indefinitely after
    # the lifecycle holder released, desktop actions
    # outliving the emergency stop. The deferred start must
    # retry on the same bounded cadence; the deferred body
    # fences (67B/68B) still decide stand-down, and the
    # original interruption still re-raises.
    import threading

    real_start_aux = SidecarSupervisor._start_aux_thread

    def run_mode(mode: str) -> None:
        sup = SidecarSupervisor(SidecarConfig(
            startup_timeout_s=30.0, shutdown_grace_s=2.0,
            request_timeout_s=5.0, backoff_base_s=0.1,
            backoff_max_s=1.0, health_probe_interval_s=0.2,
            health_probe_timeout_s=2.0))
        sup.start()
        old_pid = sup.pid
        assert old_pid is not None
        deferred_name = (
            "dual-engine-sidecar-deferred-stop"
            if mode == "stop" else
            "dual-engine-sidecar-deferred-emergency-stop")
        aux_failures = [4]

        def flaky_start_aux(self, name, target):
            if name == deferred_name and aux_failures[0] > 0:
                aux_failures[0] -= 1
                raise RuntimeError(
                    "injected transient aux start failure")
            return real_start_aux(self, name, target)

        monkeypatch.setattr(
            SidecarSupervisor, "_start_aux_thread",
            flaky_start_aux)
        held = threading.Event()
        release = threading.Event()

        def hold() -> None:
            sup._lifecycle_lock.acquire()
            held.set()
            release.wait(timeout=15.0)
            sup._lifecycle_lock.release()

        holder = threading.Thread(target=hold, daemon=True)
        holder.start()
        assert held.wait(timeout=5.0)
        timer = threading.Timer(
            0.5, lambda: os.kill(os.getpid(), signal.SIGINT))
        try:
            timer.start()
            action = (
                sup.stop if mode == "stop"
                else sup.emergency_stop)
            with pytest.raises(KeyboardInterrupt):
                action()
            timer.cancel()
            if mode == "emergency":
                assert sup.emergency_stopped is True
            assert _pid_alive(old_pid), "model broken: child died"
            # Only a retried deferred start can still own the
            # queued kill; the transient failures must all be
            # consumed by retries, not retired after the first.
            assert aux_failures[0] == 0, (
                "deferred queued-kill aux start retired on its "
                f"transient failure; nobody retried: "
                f"{mode} {sup.status()}")
            release.set()
            holder.join(timeout=5.0)
            assert not holder.is_alive()
            assert wait_until(
                lambda: not _pid_alive(old_pid)
                and sup.state is SupervisorState.STOPPED,
                timeout_s=10.0), (mode, sup.status())
            status = sup.status()
            assert status["pid"] is None, (mode, status)
            assert status["needs_manual_restart"] is True, (
                mode, status)
            assert status["emergency_stopped"] is (
                mode == "emergency"), (mode, status)
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0), (
                mode, sup.status())
            monkeypatch.undo()
            assert sup.restart()["status"] == "ok"
            assert sup.health()["status"] == "ok"
            assert sup.pid not in (None, old_pid), sup.status()
            assert sup.emergency_stopped is False
            sup.stop()
            assert wait_until(sup.is_fully_stopped, timeout_s=5.0)
        finally:
            timer.cancel()
            release.set()
            holder.join(timeout=5.0)
            monkeypatch.undo()
            if _pid_alive(old_pid):
                os.kill(old_pid, signal.SIGKILL)
            sup.stop()

    for mode in ("stop", "emergency"):
        run_mode(mode)


def test_manual_start_notify_owner_aux_start_retries_transient_failure(
        tmp_path, monkeypatch):
    # 168B: 166B/167B made the survivor-handoff and deferred
    # queued-kill aux starts retry transient thread-start
    # failures, but the manual-start notify owner (151B/152B)
    # still started exactly once and degraded to a tickless
    # notify on failure: a can't-start-new-thread failure at
    # that moment left the blocking observer notify with no
    # independent capture/reap owner, so a standing orphan
    # spawning a setsid descendant and dying inside the block
    # was never captured while its ppid chain existed and the
    # installed monitor pruned it beside the live descendant
    # (RUNNING, orphaned=[]). The owner start must retry on
    # the same bounded cadence, ticking cooperatively between
    # attempts; a start that never heals keeps the pre-151B
    # tickless notify, never a refused start.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    real_start_aux = SidecarSupervisor._start_aux_thread
    aux_failures = [4]

    def flaky_start_aux(self, name, target):
        if name == (
                "dual-engine-sidecar-manual-start-notify-owner"
        ) and aux_failures[0] > 0:
            aux_failures[0] -= 1
            raise RuntimeError(
                "injected transient aux start failure")
        return real_start_aux(self, name, target)

    monkeypatch.setattr(
        SidecarSupervisor, "_start_aux_thread", flaky_start_aux)
    trigger = tmp_path / "spawn-grandchild.txt"
    gpid_file = tmp_path / "grandchild-pid.txt"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"gpid_file = {str(gpid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.05)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    stdin=subprocess.DEVNULL,\n"
        "    stdout=subprocess.DEVNULL,\n"
        "    stderr=subprocess.DEVNULL,\n"
        "    start_new_session=True)\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(0.6)\n")
    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    notify_entered = threading.Event()
    notify_release = threading.Event()

    def blocking_observer(state) -> None:
        if state is SupervisorState.STARTING:
            notify_entered.set()
            notify_release.wait(timeout=30.0)

    sup = SidecarSupervisor(
        config, on_state_change=blocking_observer)
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    grandchild_pid: int | None = None
    start_errors: list[BaseException] = []

    def run_start() -> None:
        try:
            sup.start()
        except BaseException as exc:  # noqa: BLE001
            start_errors.append(exc)

    start_thread = threading.Thread(target=run_start, daemon=True)
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        if proc.pid == orphan.pid and not gpid_file.exists():
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]
    try:
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
        start_thread.start()
        assert notify_entered.wait(timeout=15.0), sup.status()
        assert aux_failures[0] == 0, (
            "notify-owner aux start retired on its transient "
            f"failure; notify ran tickless: {sup.status()}")
        trigger.write_text("go", encoding="utf-8")
        assert wait_until(
            lambda: gpid_file.exists(), timeout_s=10.0), (
            sup.status())
        grandchild_pid = int(
            gpid_file.read_text(encoding="utf-8"))
        assert wait_until(
            lambda: not _pid_alive(grandchild_pid),
            timeout_s=4.0), sup.status()
        assert not notify_release.is_set()
        notify_release.set()
        start_thread.join(timeout=20.0)
        assert not start_thread.is_alive(), sup.status()
        assert not start_errors, start_errors
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        assert sup.status()["orphaned_pids"] == []
    finally:
        notify_release.set()
        monkeypatch.undo()
        if "_signal_process_group" in sup.__dict__:
            del sup.__dict__["_signal_process_group"]
        if gpid_file.exists():
            grandchild_pid = int(
                gpid_file.read_text(encoding="utf-8"))
        if grandchild_pid is not None \
                and _pid_alive(grandchild_pid):
            import contextlib

            with contextlib.suppress(
                    ProcessLookupError, PermissionError):
                os.kill(grandchild_pid, signal.SIGKILL)
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_shutdown_capture_aux_start_retries_transient_failure(
        tmp_path, monkeypatch):
    # 168B shutdown twin: the until-stopped descendant
    # capture (82B) still started exactly once in
    # _shutdown_child and degraded to the entry capture on
    # failure, so a transient thread-start failure at drain
    # entry left the whole grace captureless: a setsid
    # descendant spawned during the drain and left behind
    # when the child exited was never recorded while its
    # ppid chain existed, the group sweep could not see it,
    # and shutdown reported clean over the live orphan. The
    # capture start must retry on the bounded cadence,
    # capturing cooperatively between attempts; a start
    # that never heals keeps the entry-capture degradation,
    # never a leaked child.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    real_start_aux = SidecarSupervisor._start_aux_thread
    aux_failures = [4]

    def flaky_start_aux(self, name, target):
        if name == "dual-engine-descendant-capture" \
                and aux_failures[0] > 0:
            aux_failures[0] -= 1
            raise RuntimeError(
                "injected transient aux start failure")
        return real_start_aux(self, name, target)

    monkeypatch.setattr(
        SidecarSupervisor, "_start_aux_thread", flaky_start_aux)
    pid_file = tmp_path / "gc.pid"
    script = (
        "import subprocess, sys, time\n"
        "time.sleep(0.6)\n"
        "gc = subprocess.Popen(\n"
        "    [sys.executable, '-c', 'import time; time.sleep(60)'],\n"
        "    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,\n"
        "    stderr=subprocess.DEVNULL, start_new_session=True)\n"
        f"open({str(pid_file)!r}, 'w').write(str(gc.pid))\n"
        "time.sleep(1.2)\n"
    )
    proc = subprocess.Popen(
        [sys.executable, "-c", script],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, start_new_session=True)
    sup = SidecarSupervisor(SidecarConfig(
        shutdown_grace_s=5.0, health_probe_interval_s=30.0))
    gc_pid = None
    try:
        assert sup._shutdown_child(
            _Child(proc=proc, token="x" * 64)) is True
        assert proc.poll() is not None
        assert aux_failures[0] == 0, (
            "shutdown capture aux start retired on its "
            "transient failure; drain ran captureless")
        gc_pid = int(pid_file.read_text(encoding="utf-8"))
        assert wait_until(
            lambda: not _pid_alive(gc_pid), timeout_s=5.0), (
            "shutdown reported clean over a setsid grandchild "
            "spawned during the drain grace")
    finally:
        monkeypatch.undo()
        if gc_pid is None and pid_file.exists():
            gc_pid = int(pid_file.read_text(encoding="utf-8"))
        if gc_pid is not None and _pid_alive(gc_pid):
            os.kill(gc_pid, signal.SIGKILL)
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=5)



@pytest.mark.skipif(os.name != "posix", reason="setsid descendants are POSIX")
def test_successor_monitor_start_retries_transient_failure(
        tmp_path, monkeypatch):
    # 169B: 163B-168B made every handoff / deferred /
    # degraded aux start retry transient thread-start
    # failures, but the successor monitor (129B FAILED /
    # 130B RESTARTING / 131B RUNNING notify handoff) still
    # started exactly once: a can't-start-new-thread
    # failure at that moment restored the predecessor's
    # ownership and the predecessor then entered the
    # blocking observer notify anyway, so the standing
    # orphan had no reap/capture owner for the whole
    # block -- a setsid descendant spawned and orphaned
    # inside it was never captured while its ppid chain
    # existed. The successor start must retry on the same
    # bounded cadence, capturing between attempts; a
    # start that never heals restores the predecessor's
    # ownership exactly as before.
    import subprocess
    import sys
    import threading

    from src.dual_engine.supervisor import _Child

    real_thread_start = threading.Thread.start
    start_failures = [4]

    def flaky_thread_start(self):
        if self.name == "dual-engine-sidecar-monitor" \
                and start_failures[0] > 0:
            start_failures[0] -= 1
            raise RuntimeError(
                "injected transient successor start failure")
        return real_thread_start(self)

    monkeypatch.setattr(
        threading.Thread, "start", flaky_thread_start)
    trigger = tmp_path / "spawn-grandchild.txt"
    gpid_file = tmp_path / "grandchild-pid.txt"
    orphan_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger)!r}\n"
        f"gpid_file = {str(gpid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.05)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    stdin=subprocess.DEVNULL,\n"
        "    stdout=subprocess.DEVNULL,\n"
        "    stderr=subprocess.DEVNULL,\n"
        "    start_new_session=True)\n"
        "with open(gpid_file, 'w') as fh:\n"
        "    fh.write(str(grandchild.pid))\n"
        "time.sleep(0.6)\n")
    config = SidecarConfig(
        startup_timeout_s=15.0, shutdown_grace_s=0.5,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    notify_entered = threading.Event()
    notify_release = threading.Event()

    def blocking_observer(state) -> None:
        if state is SupervisorState.FAILED:
            notify_entered.set()
            notify_release.wait(timeout=30.0)

    sup = SidecarSupervisor(
        config, on_state_change=blocking_observer)
    orphan = subprocess.Popen(
        [sys.executable, "-c", orphan_script],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        start_new_session=True)
    pump = threading.Thread(
        target=lambda: orphan.stdout.read(), daemon=True)
    pump.start()
    grandchild_pid: int | None = None
    land_errors: list[BaseException] = []

    def run_land() -> None:
        try:
            with sup._lock:
                sup._monitor = threading.current_thread()
                generation = sup._generation
            sup._land_failed_monitor_owned(generation)
        except BaseException as exc:  # noqa: BLE001
            land_errors.append(exc)

    land_thread = threading.Thread(target=run_land, daemon=True)
    real_signal = sup._signal_process_group

    def held_signal(proc, sig):
        if proc.pid == orphan.pid and not gpid_file.exists():
            return
        return real_signal(proc, sig)

    sup._signal_process_group = held_signal  # type: ignore[method-assign]
    try:
        with sup._lock:
            sup._survivors.append(_Child(
                proc=orphan, token="",
                pump_threads=(pump,)))
        land_thread.start()
        assert notify_entered.wait(timeout=15.0), sup.status()
        assert start_failures[0] == 0, (
            "successor monitor start retired on its "
            "transient failure; predecessor entered the "
            f"blocking notify ownerless: {sup.status()}")
        trigger.write_text("go", encoding="utf-8")
        assert wait_until(
            lambda: gpid_file.exists(), timeout_s=10.0), (
            sup.status())
        grandchild_pid = int(
            gpid_file.read_text(encoding="utf-8"))
        assert wait_until(
            lambda: not _pid_alive(grandchild_pid),
            timeout_s=6.0), sup.status()
        assert wait_until(
            lambda: orphan.poll() is not None, timeout_s=6.0), (
            sup.status())
        assert not notify_release.is_set()
        notify_release.set()
        land_thread.join(timeout=20.0)
        assert not land_thread.is_alive(), sup.status()
        assert not land_errors, land_errors
        assert sup.state is SupervisorState.FAILED
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [],
            timeout_s=6.0), sup.status()
    finally:
        notify_release.set()
        monkeypatch.undo()
        if "_signal_process_group" in sup.__dict__:
            del sup.__dict__["_signal_process_group"]
        if gpid_file.exists():
            grandchild_pid = int(
                gpid_file.read_text(encoding="utf-8"))
        if grandchild_pid is not None \
                and _pid_alive(grandchild_pid):
            import contextlib

            with contextlib.suppress(
                    ProcessLookupError, PermissionError):
                os.kill(grandchild_pid, signal.SIGKILL)
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_install_monitor_start_retries_transient_failure(monkeypatch):
    # 170B: 166B-169B made every handoff / deferred /
    # degraded / successor-monitor start retry transient
    # thread-start failures, but the primary monitor stood
    # at install still started exactly once: a
    # can't-start-new-thread failure at that moment --
    # under the same load a wedged stop / dying monitor
    # creates -- killed the healthy just-spawned child and
    # landed FAILED for manual restart, although the
    # failure heals on the next cadence tick exactly as
    # the successor face's does. The install monitor start
    # must retry on the same bounded cadence, ticking the
    # manual-start owner between attempts so a standing
    # orphan keeps its capture/reap owner through the
    # window; a start that never heals keeps the existing
    # kill + honest FAILED landing.
    import threading

    real_thread_start = threading.Thread.start
    start_failures = [3]

    def flaky_thread_start(self):
        if self.name == "dual-engine-sidecar-monitor" \
                and start_failures[0] > 0:
            start_failures[0] -= 1
            raise RuntimeError(
                "injected transient install monitor "
                "start failure")
        return real_thread_start(self)

    monkeypatch.setattr(
        threading.Thread, "start", flaky_thread_start)
    sup = SidecarSupervisor(FAST)
    try:
        sup.start()
        assert start_failures[0] == 0, (
            "install monitor start retired on its "
            f"transient failure: {sup.status()}")
        assert sup.state is SupervisorState.RUNNING
        assert sup.pid is not None
        assert _pid_alive(sup.pid)
        assert sup.health()["status"] == "ok"
        assert sup.status()["needs_manual_restart"] is False
    finally:
        monkeypatch.undo()
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


@pytest.mark.skipif(os.name != "posix", reason="descendant capture is POSIX")
def test_spawn_verify_capture_start_retries_transient_failure(monkeypatch):
    # 171B: 168B made the shutdown until-stopped descendant
    # capture start retry transient thread-start failures,
    # but the spawn and node-verify descendant captures
    # still started exactly once: a can't-start-new-thread
    # failure at either moment entered containment and
    # killed the healthy spawn / verify process, and the
    # capture loop never stood, so a setsid descendant
    # spawned while its ppid chain existed was recorded by
    # nobody -- the group sweep cannot see it and it lived
    # on beside the clean-reported containment. Both
    # capture starts must retry on the bounded cadence,
    # capturing cooperatively between attempts; a start
    # that never heals keeps the existing containment.
    real_start_aux = SidecarSupervisor._start_aux_thread
    # Mode A fails the first capture starts (node verify);
    # mode B lets verify's capture stand and fails the
    # next ones (the spawn itself).
    for allow_first in (0, 1):
        capture_starts = [0]
        failures = [3]

        def flaky_start_aux(
                self, name, target,
                _starts=capture_starts, _failures=failures,
                _allow_first=allow_first):
            if name == "dual-engine-descendant-capture":
                _starts[0] += 1
                if _starts[0] > _allow_first \
                        and _failures[0] > 0:
                    _failures[0] -= 1
                    raise RuntimeError(
                        "injected transient capture "
                        "start failure")
            return real_start_aux(self, name, target)

        monkeypatch.setattr(
            SidecarSupervisor, "_start_aux_thread",
            flaky_start_aux)
        sup = SidecarSupervisor(FAST)
        try:
            sup.start()
            assert failures[0] == 0, (
                "spawn/verify capture start retired on "
                f"its transient failure: {sup.status()}")
            assert sup.state is SupervisorState.RUNNING
            assert sup.pid is not None
            assert _pid_alive(sup.pid)
            assert sup.health()["status"] == "ok"
            assert sup.status()[
                "needs_manual_restart"] is False
        finally:
            monkeypatch.undo()
            sup.stop()
            wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_spawn_verify_aux_start_retries_transient_failure(monkeypatch):
    # 172B: 171B made the spawn/verify descendant capture
    # starts retry transient thread-start failures, but the
    # bounded-wait aux threads beside them still started
    # exactly once: the node-verify version reader, the
    # spawn stdout/stderr pumps (the pipe-holder survivor
    # truth, 95B/99B) and the spawn handshake thread. A
    # can't-start-new-thread failure at any of those
    # moments entered containment and killed the healthy
    # verify / spawn process although the capture loop
    # already stood and the failure heals on the next
    # cadence tick. Every contained aux start must retry
    # on the bounded cadence, ticking its owner between
    # attempts; a start that never heals keeps the
    # existing containment, and a start that raised after
    # the thread truly stood must not stand a second pump
    # beside it.
    real_start_aux = SidecarSupervisor._start_aux_thread
    for aux_name in (
            "dual-engine-node-verify",
            "dual-engine-sidecar-stdout",
            "dual-engine-sidecar-stderr",
            "dual-engine-spawn-handshake"):
        failures = [3]

        def flaky_start_aux(
                self, name, target,
                _failures=failures, _aux_name=aux_name):
            if name == _aux_name and _failures[0] > 0:
                _failures[0] -= 1
                raise RuntimeError(
                    "injected transient aux start failure")
            return real_start_aux(self, name, target)

        monkeypatch.setattr(
            SidecarSupervisor, "_start_aux_thread",
            flaky_start_aux)
        sup = SidecarSupervisor(FAST)
        try:
            sup.start()
            assert failures[0] == 0, (
                f"{aux_name} start retired on its "
                f"transient failure: {sup.status()}")
            assert sup.state is SupervisorState.RUNNING
            assert sup.pid is not None
            assert _pid_alive(sup.pid)
            assert sup.health()["status"] == "ok"
            assert sup.status()[
                "needs_manual_restart"] is False
        finally:
            monkeypatch.undo()
            sup.stop()
            wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_bounded_wait_thread_start_retries_transient_failure(
        monkeypatch):
    # 173B: 172B made the spawn/verify contained aux starts
    # retry transient thread-start failures, but the
    # bounded-wait threads themselves still started exactly
    # once: _run_bounded (health / handshake / shutdown RPC
    # / watchdog health probe) and _call_client_bounded
    # (decision calls). A can't-start-new-thread failure at
    # any of those moments was never a verdict on the
    # child, yet the shutdown drain suppresses SidecarError
    # only, so the bare RuntimeError aborted the drain
    # before stdin close / group sweep and leaked the
    # child in STOPPING; the watchdog probe counted it as
    # a wedged-child health failure toward killing a
    # healthy child; and health / handshake / decision
    # callers got an untyped RuntimeError instead of the
    # healed result. Every bounded-wait start must retry
    # on the bounded cadence inside the caller's own
    # deadline (never extending it), ticking the owner
    # between attempts; a start that never heals, one that
    # raised after truly starting, and a BaseException
    # keep the existing handling.
    import dataclasses
    import threading

    real_thread_start = threading.Thread.start
    probe_config = dataclasses.replace(
        FAST, health_probe_interval_s=0.2,
        health_probe_max_failures=1)
    for thread_name, config in (
            ("dual-engine-health", FAST),
            ("dual-engine-handshake", FAST),
            ("dual-engine-call", FAST),
            ("dual-engine-health probe", probe_config),
            ("dual-engine-shutdown", FAST)):
        failures = [3]

        def flaky_thread_start(
                self, _failures=failures,
                _name=thread_name):
            if self.name == _name and _failures[0] > 0:
                _failures[0] -= 1
                raise RuntimeError(
                    "injected transient bounded-wait "
                    "start failure")
            return real_thread_start(self)

        monkeypatch.setattr(
            threading.Thread, "start", flaky_thread_start)
        sup = SidecarSupervisor(config)
        try:
            sup.start()
            pid = sup.pid
            assert pid is not None
            assert _pid_alive(pid)
            if thread_name == "dual-engine-health":
                assert sup.health()["status"] == "ok"
            elif thread_name == "dual-engine-handshake":
                assert sup.handshake()
            elif thread_name == "dual-engine-call":
                assert sup.call(
                    "health", {})["status"] == "ok"
            elif thread_name == "dual-engine-health probe":
                assert wait_until(
                    lambda _f=failures: _f[0] == 0,
                    timeout_s=6.0), sup.status()
                # Give a wrongly-counted failure its kill /
                # respawn window, then prove the same
                # healthy child still serves.
                time.sleep(1.0)
                assert sup.pid == pid, sup.status()
                assert sup.health()["status"] == "ok"
            else:
                sup.stop()
                assert wait_until(
                    sup.is_fully_stopped, timeout_s=10.0), \
                    sup.status()
                assert not _pid_alive(pid)
            assert failures[0] == 0, (
                f"{thread_name} start retired on its "
                f"transient failure: {sup.status()}")
            if thread_name != "dual-engine-shutdown":
                assert sup.state is SupervisorState.RUNNING
                assert sup.pid == pid
                assert sup.status()[
                    "needs_manual_restart"] is False
        finally:
            monkeypatch.undo()
            sup.stop()
            wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_stop_reap_tick_survives_transient_kill_failure():
    # 174B: 160B guarded the monitor owner tick and
    # _reap_orphans per survivor, but the stop's reap tick
    # is a hand-rolled twin of that loop with no guard: a
    # transient kill / verdict failure inside it (the tick
    # rides the drain, monitor-join and pump-join waits)
    # propagated raw out of stop(), aborting the stop
    # mid-drain into the interrupted-stop FAILED landing
    # although the next tick / the direct survivor sweep
    # behind it would have healed it -- and restart()'s
    # stop-first aborted the same way. The tick must guard
    # per candidate, log and retry on its cadence exactly
    # as _reap_orphans does; fences and cadences unchanged.
    import dataclasses
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    config = dataclasses.replace(
        FAST, shutdown_grace_s=0.5,
        health_probe_interval_s=0.2,
        health_probe_timeout_s=2.0,
        health_probe_max_failures=10)
    sup = SidecarSupervisor(config)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    real_kill = sup._kill_child
    armed = [False]
    kill_failures = [3]

    def flaky_kill(child, wait_s=5.0):
        if (armed[0] and child.proc is orphan
                and wait_s == 0.25
                and kill_failures[0] > 0):
            kill_failures[0] -= 1
            raise RuntimeError(
                "injected transient stop reap failure")
        return real_kill(child, wait_s=wait_s)

    sup._kill_child = flaky_kill  # type: ignore[method-assign]
    try:
        assert sup.health()["status"] == "ok"
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token=""))
        armed[0] = True
        # The stop must ride over the tick's transient
        # failures and still land its clean truth: serving
        # child drained, orphan swept, STOPPED.
        sup.stop()
        assert kill_failures[0] < 3, (
            "stop reap tick never attempted the orphan: "
            f"{sup.status()}")
        assert orphan.poll() is not None, sup.status()
        assert sup.state is SupervisorState.STOPPED, \
            sup.status()
        assert sup.status()["orphaned_pids"] == []
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), sup.status()
    finally:
        armed[0] = False
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_reap_prune_verdict_survives_transient_failure():
    # 175B: 160B guarded _reap_orphans / _reap_blocked_survivor
    # per-survivor kill, and 174B guarded the stop tick's prune,
    # but the reap helpers' own prune verdicts stayed bare: a
    # transient _survivor_alive failure in the prune list-comp
    # propagated out of the monitor loop's reap tick and killed
    # the monitor over a healthy RUNNING child (FAILED /
    # manual-restart, crash recovery gone), and out of every
    # wait segment ticking _reap_orphans. Doubt must read
    # standing (164B/174B terms): keep the survivor, log, and
    # let the next cadence re-measure it; _survivors_all_dead
    # likewise reads not-all-dead on a verdict failure, never
    # clean over an unmeasured survivor.
    import dataclasses
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    config = dataclasses.replace(
        FAST, shutdown_grace_s=0.5,
        health_probe_interval_s=0.2,
        health_probe_timeout_s=2.0,
        health_probe_max_failures=10)
    sup = SidecarSupervisor(config)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    orphan2 = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    real_alive = sup._survivor_alive
    armed = [False]
    verdict_failures = [3]
    targets = [orphan]

    def flaky_alive(child):
        if (armed[0] and child is not None
                and child.proc in targets
                and verdict_failures[0] > 0):
            verdict_failures[0] -= 1
            raise RuntimeError(
                "injected transient prune verdict failure")
        return real_alive(child)

    sup._survivor_alive = flaky_alive  # type: ignore[method-assign]
    try:
        assert sup.health()["status"] == "ok"
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan, token=""))
        armed[0] = True
        # The monitor reap tick kills the orphan, then its
        # prune verdict fails transiently: the monitor must
        # ride over it, keep the survivor while in doubt,
        # and prune it once the verdict heals -- RUNNING
        # throughout, never a monitor-death FAILED landing.
        assert wait_until(
            lambda: verdict_failures[0] == 0
            and not sup._survivors,
            timeout_s=15.0), sup.status()
        assert orphan.poll() is not None, sup.status()
        assert sup.state is SupervisorState.RUNNING, \
            sup.status()
        assert sup.health()["status"] == "ok"
        assert sup.status()["orphaned_pids"] == []
        # Blocked-reap twin: same prune, direct face.
        targets[0] = orphan2
        verdict_failures[0] = 1
        with sup._lock:
            sup._survivors.append(
                _Child(proc=orphan2, token=""))
        assert sup._reap_blocked_survivor(None) is True
        assert verdict_failures[0] == 0
        assert orphan2.poll() is not None, sup.status()
        assert wait_until(
            lambda: not sup._survivors,
            timeout_s=15.0), sup.status()
        assert sup.state is SupervisorState.RUNNING, \
            sup.status()
    finally:
        armed[0] = False
        if "_survivor_alive" in sup.__dict__:
            del sup.__dict__["_survivor_alive"]
        for proc in (orphan, orphan2):
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        sup.stop()
        wait_until(sup.is_fully_stopped, timeout_s=10.0)


def test_failed_orphan_gate_verdict_survives_transient_failure():
    # 176B: 175B guarded the reap helpers' prune verdicts,
    # but the monitor loop's own survivor verdicts stayed
    # bare: the orphan-only FAILED gate (121B), the cleanup
    # STOPPED exit/prune (153B), and _failed_orphan_standing
    # all read _survivor_alive unguarded. A transient verdict
    # failure at the FAILED gate killed the monitor, and the
    # death landing's own bare verdict then propagated out
    # of the handler, so no cleanup/orphan reaper ever stood
    # and the orphan beside the FAILED truth was dropped
    # unsupervised. Doubt must read standing (164B/175B
    # terms): keep reaping under the FAILED truth and let
    # the next cadence re-measure; never return, never die.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=0,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    real_kill = sup._kill_child
    real_alive = sup._survivor_alive
    held = [True]
    armed = [False]
    verdict_failures = [0]

    def held_kill(child, wait_s=5.0):
        if held[0] and child.proc is orphan:
            return False
        return real_kill(child, wait_s=wait_s)

    def flaky_alive(child):
        if (armed[0] and child is not None
                and child.proc is orphan):
            verdict_failures[0] += 1
            raise RuntimeError(
                "injected transient gate verdict failure")
        return real_alive(child)

    sup._kill_child = held_kill  # type: ignore[method-assign]
    sup._survivor_alive = flaky_alive  # type: ignore[method-assign]
    try:
        assert sup.health()["status"] == "ok"
        with sup._lock:
            sup._survivors.append(_Child(proc=orphan, token="x"))
            generation = sup._generation
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # Crash the serving child: zero budget lands FAILED
        # beside the held orphan (121B orphan-only reap).
        sup.kill_child_for_test()
        assert wait_until(
            lambda: sup.state is SupervisorState.FAILED
            and sup.status()["needs_manual_restart"] is True,
            timeout_s=10.0), sup.status()
        assert orphan.poll() is None, sup.status()
        # Direct face: the standing verdict itself rides
        # over a transient failure and reads standing.
        armed[0] = True
        assert sup._failed_orphan_standing(generation) is True
        assert verdict_failures[0] >= 1
        # The monitor gate verdict now fails on every read:
        # the monitor must stay alive reaping under the
        # FAILED truth, not die and drop the orphan.
        assert wait_until(
            lambda: verdict_failures[0] >= 5,
            timeout_s=10.0), verdict_failures
        time.sleep(0.5)
        assert sup.state is SupervisorState.FAILED
        assert orphan.poll() is None
        # Verdict heals and the orphan becomes killable: the
        # same monitor reaps it, FAILED truth unchanged.
        armed[0] = False
        held[0] = False
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=15.0), sup.status()
        assert sup.state is SupervisorState.FAILED, sup.status()
        assert sup.status()["needs_manual_restart"] is True
        assert sup.pid is None, sup.status()
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=10.0), (
            sup.status())
    finally:
        armed[0] = False
        held[0] = False
        if "_kill_child" in sup.__dict__:
            del sup.__dict__["_kill_child"]
        if "_survivor_alive" in sup.__dict__:
            del sup.__dict__["_survivor_alive"]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_start_abort_landing_verdict_survives_transient_failure():
    # 177B: 176B unified the monitor loop's survivor
    # verdicts under _survivor_standing, but the manual
    # start landing faces stayed bare: the estop-abort and
    # plain-stop-abort branches and the interrupted-install
    # landing all read _survivor_alive unguarded. A
    # transient verdict failure there propagated out of
    # start() in place of the true abort, no FAILED/STOPPED
    # truth landed, and the kill survivor was handed to no
    # cleanup reaper. Doubt must read standing (164B/175B/
    # 176B terms): retain the survivor, land FAILED with
    # the cleanup reaper owning it, re-raise the abort.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child, _SpawnAbortedByStop

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=0,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    real_kill = sup._kill_child
    real_alive = sup._survivor_alive
    real_spawn = sup._spawn_and_handshake
    held = [True]
    armed = [True]
    verdict_failures = [0]

    def held_kill(child, wait_s=5.0):
        if held[0] and child.proc is orphan:
            return False
        return real_kill(child, wait_s=wait_s)

    def flaky_alive(child):
        if (armed[0] and child is not None
                and child.proc is orphan):
            verdict_failures[0] += 1
            raise RuntimeError(
                "injected transient landing verdict failure")
        return real_alive(child)

    def aborted_spawn():
        # The spawn containment registered its kill
        # survivor, then the plain stop aborted the spawn.
        survivor = _Child(proc=orphan, token="<redacted>")
        with sup._lock:
            sup._spawning_child = survivor
            sup._survivors.append(survivor)
        raise _SpawnAbortedByStop(
            ErrorCode.SIDECAR_UNAVAILABLE,
            "sidecar_stopped: stop requested during "
            "startup; manual restart required",
            retryable=True)

    sup._kill_child = held_kill  # type: ignore[method-assign]
    sup._survivor_alive = flaky_alive  # type: ignore[method-assign]
    sup._spawn_and_handshake = aborted_spawn  # type: ignore[method-assign]
    try:
        # The true abort surfaces, not the verdict error,
        # and FAILED lands over the retained survivor.
        with pytest.raises(SidecarError, match="sidecar_stopped"):
            sup.start()
        assert verdict_failures[0] >= 1
        assert sup.state is SupervisorState.FAILED
        assert orphan.poll() is None
        # Verdict heals and the orphan becomes killable:
        # the cleanup owner reaps it and, preserve_failed
        # being False on the stop-abort face, lands STOPPED.
        armed[0] = False
        held[0] = False
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.state is SupervisorState.STOPPED,
            timeout_s=15.0), sup.state
        assert sup.status()["orphaned_pids"] == []
        # Manual restart recovers a healthy child.
        sup._spawn_and_handshake = real_spawn  # type: ignore[method-assign]
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=10.0), (
            sup.status())
    finally:
        armed[0] = False
        held[0] = False
        for name in ("_kill_child", "_survivor_alive",
                     "_spawn_and_handshake"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_stop_landing_verdict_survives_transient_failure():
    # 178B: 176B unified the monitor loop's survivor
    # verdicts and 177B the manual start landing faces
    # under _survivor_standing, but the manual stop faces
    # stayed bare: the live-candidate gate, the retained
    # survivor check, the survivor selection/prune, the
    # monitor-handoff still-owed read and the interrupted-
    # stop terminal check all read _survivor_alive
    # unguarded. A transient verdict failure at the gate
    # propagated raw out of stop() (the terminal check
    # re-raised it), no STOPPING/FAILED truth landed, and
    # the serving child kept running beside the standing
    # stop intent. Doubt must read standing (164B/175B/
    # 176B terms): proceed with the kill sweep, retain the
    # survivor, land FAILED with the cleanup reaper
    # owning it until the verdict heals.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=0,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    real_kill = sup._kill_child
    real_shutdown = sup._shutdown_child
    real_alive = sup._survivor_alive
    held = [True]
    armed = [False]
    verdict_failures = [0]

    def held_kill(child, wait_s=5.0):
        if held[0] and child.proc is orphan:
            return False
        return real_kill(child, wait_s=wait_s)

    def held_shutdown(child):
        if held[0] and child.proc is orphan:
            return False
        return real_shutdown(child)

    def flaky_alive(child):
        if (armed[0] and child is not None
                and child.proc is orphan):
            verdict_failures[0] += 1
            raise RuntimeError(
                "injected transient stop verdict failure")
        return real_alive(child)

    sup._kill_child = held_kill  # type: ignore[method-assign]
    sup._shutdown_child = held_shutdown  # type: ignore[method-assign]
    sup._survivor_alive = flaky_alive  # type: ignore[method-assign]
    try:
        assert sup.health()["status"] == "ok"
        with sup._lock:
            sup._survivors.append(_Child(proc=orphan, token="orphan"))
        # The stop verdict now fails on every orphan read:
        # stop() must still sweep the serving child, retain
        # the survivor and land FAILED, not raise raw.
        armed[0] = True
        sup.stop()
        assert verdict_failures[0] >= 1
        assert sup.state is SupervisorState.FAILED, sup.status()
        assert orphan.poll() is None
        # The retained survivor is the reported child.
        assert sup.pid == orphan.pid, sup.status()
        # Verdict heals and the orphan becomes killable:
        # the cleanup owner reaps it and lands STOPPED
        # (the stop was not preserving a FAILED truth).
        armed[0] = False
        held[0] = False
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.state is SupervisorState.STOPPED,
            timeout_s=15.0), sup.status()
        assert sup.status()["orphaned_pids"] == []
        # Manual restart recovers a healthy child.
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=10.0), (
            sup.status())
    finally:
        armed[0] = False
        held[0] = False
        for name in ("_kill_child", "_shutdown_child",
                     "_survivor_alive"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_monitor_death_landing_verdict_survives_transient_failure():
    # 179B: 176B unified the monitor loop's survivor
    # verdicts, 177B the manual start landings and 178B
    # the manual stop landings under _survivor_standing,
    # but the monitor death landing itself stayed bare:
    # its reaper_needed / orphan_reaper_needed reads call
    # _survivor_alive unguarded inside the except handler.
    # A transient verdict failure there propagated out of
    # the handler, so no FAILED truth landed and no
    # cleanup/orphan reaper ever stood -- the monitor died
    # with the state still RUNNING beside the live orphan
    # nobody owned. Doubt must read standing (164B/175B/
    # 176B terms): land FAILED, hand the orphan to its
    # reaper/handoff, and let the retry re-measure once
    # the verdict heals.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    class _MonitorKill(BaseException):
        pass

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    real_kill = sup._kill_child
    real_alive = sup._survivor_alive
    real_probe = sup._probe_health
    held = [True]
    armed = [False]
    probe_kill = [False]
    verdict_failures = [0]

    def held_kill(child, wait_s=5.0):
        if held[0] and child.proc is orphan:
            return False
        return real_kill(child, wait_s=wait_s)

    def flaky_alive(child):
        if (armed[0] and child is not None
                and child.proc is orphan):
            verdict_failures[0] += 1
            raise RuntimeError(
                "injected transient death-landing verdict "
                "failure")
        return real_alive(child)

    def killing_probe(child, generation):
        if probe_kill[0]:
            probe_kill[0] = False
            raise _MonitorKill()
        return real_probe(child, generation)

    sup._kill_child = held_kill  # type: ignore[method-assign]
    sup._survivor_alive = flaky_alive  # type: ignore[method-assign]
    sup._probe_health = killing_probe  # type: ignore[method-assign]
    try:
        assert sup.health()["status"] == "ok"
        serving_pid = sup.pid
        assert serving_pid is not None
        with sup._lock:
            sup._survivors.append(_Child(proc=orphan, token="<redacted>"))
        assert wait_until(
            lambda: sup.status()["orphaned_pids"] == [orphan.pid]
            and sup.status()["survivor_auto_recovery"] is True,
            timeout_s=10.0), sup.status()
        # The death-landing verdict now fails on every
        # orphan read and the monitor dies on its probe
        # tick: FAILED must still land over the retained
        # orphan, not RUNNING over a dead monitor. (No
        # status() while armed: its orphaned_pids read is
        # a separate surface.)
        armed[0] = True
        probe_kill[0] = True
        assert wait_until(
            lambda: sup.state is SupervisorState.FAILED,
            timeout_s=10.0), sup.state
        assert verdict_failures[0] >= 1
        assert orphan.poll() is None
        assert sup.pid == serving_pid
        # Verdict heals and the orphan becomes killable:
        # the handed-off orphan reaper reaps it under the
        # FAILED truth without touching the serving child.
        armed[0] = False
        held[0] = False
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=15.0), sup.status()
        assert sup.pid == serving_pid, sup.status()
        assert sup.state is SupervisorState.FAILED, sup.status()
        assert sup.status()["needs_manual_restart"] is True
        # Manual restart recovers a healthy child.
        assert sup.restart()["status"] == "ok"
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=10.0), (
            sup.status())
    finally:
        armed[0] = False
        held[0] = False
        probe_kill[0] = False
        for name in ("_kill_child", "_survivor_alive",
                     "_probe_health"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_containment_stand_verdict_survives_transient_failure():
    # 180B: 176B unified the monitor loop's survivor
    # verdicts, 177B/178B the manual start/stop landings
    # and 179B the monitor death landing under
    # _survivor_standing, but the containment registration
    # itself stayed bare: _stand_containment_survivor
    # reads _survivor_alive unguarded before the kill
    # (108B stand-before-kill, 135B restart install
    # segment, verify containment). A transient verdict
    # failure there raised before registration and before
    # the kill, so the live containment target stood in
    # no registry -- FAILED beside a live unsupervised
    # orphan (orphaned=[]) no reaper could ever own.
    # Doubt must read standing (164B/175B/176B terms):
    # register the target, run the containment kill, and
    # let the reap cadence re-measure once it heals.
    import subprocess
    import sys

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    real_kill = sup._kill_child
    real_alive = sup._survivor_alive
    held = [True]
    armed = [True]
    verdict_failures = [0]

    def held_kill(child, wait_s=5.0):
        if held[0] and child.proc is orphan:
            return False
        return real_kill(child, wait_s=wait_s)

    def flaky_alive(child):
        if (armed[0] and child is not None
                and child.proc is orphan):
            verdict_failures[0] += 1
            raise RuntimeError(
                "injected transient containment-stand "
                "verdict failure")
        return real_alive(child)

    sup._kill_child = held_kill  # type: ignore[method-assign]
    sup._survivor_alive = flaky_alive  # type: ignore[method-assign]
    try:
        assert sup.health()["status"] == "ok"
        serving_pid = sup.pid
        assert serving_pid is not None
        # Containment of the held orphan while its stand
        # verdict fails on every read: registration must
        # still land (doubt stands), the kill must still
        # run (held: survivor stands), and containment
        # honestly reports not-contained instead of
        # raising over an unregistered live orphan.
        contained = sup._contain_verify_proc(orphan)
        assert contained is False
        assert verdict_failures[0] >= 1
        assert orphan.poll() is None
        assert sup.pid == serving_pid
        # Verdict heals and the orphan becomes killable:
        # the monitor's reap cadence owns the registered
        # survivor beside the untouched serving child.
        armed[0] = False
        held[0] = False
        assert wait_until(
            lambda: sup.status()["orphaned_pids"]
            == [orphan.pid],
            timeout_s=10.0), sup.status()
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=15.0), sup.status()
        assert sup.pid == serving_pid, sup.status()
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=10.0), (
            sup.status())
    finally:
        armed[0] = False
        held[0] = False
        for name in ("_kill_child", "_survivor_alive"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_promotion_verdict_survives_transient_failure():
    # 181B: 180B guarded the containment stand verdict,
    # but the promotion verdict behind it stayed bare on
    # both faces that install a containment survivor as
    # the reported child -- verify containment
    # (_contain_verify_proc) and the spawn-failure
    # landing (_spawn_and_handshake except segment) both
    # read _survivor_alive(self._child) unguarded to
    # decide whether promoting over the reported child
    # is safe (108B/83B). A transient verdict failure
    # there raised out of the containment instead of
    # returning its honest not-contained truth (verify:
    # the caller's SidecarError never landed; spawn:
    # the original spawn error was masked), even though
    # the survivor already stood registered. Doubt must
    # read standing (176B terms): never promote over a
    # reported child that may still live, keep the
    # containment survivor tracked beside it, and let
    # the reap cadence re-measure once the verdict
    # heals.
    import subprocess
    import sys

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    real_kill = sup._kill_child
    real_alive = sup._survivor_alive
    held = [True]
    armed = [True]
    verdict_failures = [0]

    def held_kill(child, wait_s=5.0):
        if held[0] and child.proc is orphan:
            return False
        return real_kill(child, wait_s=wait_s)

    def flaky_alive(child):
        if (armed[0] and child is not None
                and child.proc is not orphan
                and child.proc.pid == sup.pid):
            verdict_failures[0] += 1
            raise RuntimeError(
                "injected transient promotion "
                "verdict failure")
        return real_alive(child)

    sup._kill_child = held_kill  # type: ignore[method-assign]
    sup._survivor_alive = flaky_alive  # type: ignore[method-assign]
    try:
        assert sup.health()["status"] == "ok"
        serving_pid = sup.pid
        assert serving_pid is not None
        # Containment of the held orphan while the
        # promotion verdict on the serving child fails
        # on every read: containment must honestly
        # report not-contained instead of raising, the
        # serving child must not be promoted over, and
        # the orphan must stand tracked beside it.
        contained = sup._contain_verify_proc(orphan)
        assert contained is False
        assert verdict_failures[0] >= 1
        assert orphan.poll() is None
        assert sup.pid == serving_pid
        assert sup.status()["orphaned_pids"] == [orphan.pid]
        # Verdict heals and the orphan becomes killable:
        # the monitor's reap cadence owns the tracked
        # survivor beside the untouched serving child.
        armed[0] = False
        held[0] = False
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=15.0), sup.status()
        assert sup.pid == serving_pid, sup.status()
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=10.0), (
            sup.status())
    finally:
        armed[0] = False
        held[0] = False
        for name in ("_kill_child", "_survivor_alive"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


def test_status_orphan_verdict_survives_transient_failure():
    # 182B: 176B-181B converged the monitor, landing,
    # containment and promotion verdicts onto
    # _survivor_standing (doubt reads standing), but
    # status() -- the single snapshot ready /
    # system-health / frontend read -- still read
    # _survivor_alive bare to build orphaned_pids. A
    # transient verdict failure there raised out of
    # status() instead of reporting the orphan beside
    # the serving child, so every health surface
    # crashed over exactly the standing orphan it
    # exists to surface (161B named status() raising
    # on a verdict failure as the defect, fixed then
    # only at the scan level). Doubt must read
    # standing here too: the unmeasured survivor
    # stays in orphaned_pids, survivor_auto_recovery
    # / needs_manual_restart keep deriving from it,
    # and the reap cadence re-measures once the
    # verdict heals.
    import subprocess
    import sys

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    sup.start()
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    real_kill = sup._kill_child
    real_alive = sup._survivor_alive
    held = [True]
    armed = [False]
    verdict_failures = [0]

    def held_kill(child, wait_s=5.0):
        if held[0] and child.proc is orphan:
            return False
        return real_kill(child, wait_s=wait_s)

    def flaky_alive(child):
        if (armed[0] and child is not None
                and child.proc is orphan):
            verdict_failures[0] += 1
            raise RuntimeError(
                "injected transient status "
                "verdict failure")
        return real_alive(child)

    sup._kill_child = held_kill  # type: ignore[method-assign]
    sup._survivor_alive = flaky_alive  # type: ignore[method-assign]
    try:
        assert sup.health()["status"] == "ok"
        serving_pid = sup.pid
        assert serving_pid is not None
        # Register the held orphan beside the serving
        # child while the verdict still reads true.
        contained = sup._contain_verify_proc(orphan)
        assert contained is False
        assert orphan.poll() is None
        assert sup.status()["orphaned_pids"] == [orphan.pid]
        # The orphan verdict now fails on every read:
        # status() must report the unmeasured survivor
        # standing instead of raising, with the
        # auto-recovery truth derived from it intact.
        armed[0] = True
        failures_before = verdict_failures[0]
        snapshot = sup.status()
        assert verdict_failures[0] > failures_before
        assert snapshot["state"] == "running", snapshot
        assert snapshot["pid"] == serving_pid, snapshot
        assert snapshot["orphaned_pids"] == [orphan.pid], (
            snapshot)
        assert snapshot["survivor_auto_recovery"] is True, (
            snapshot)
        assert snapshot["needs_manual_restart"] is False, (
            snapshot)
        assert sup.health()["status"] == "ok"
        assert sup.pid == serving_pid
        # Verdict heals and the orphan becomes killable:
        # the monitor's reap cadence owns the tracked
        # survivor beside the untouched serving child.
        armed[0] = False
        held[0] = False
        assert wait_until(
            lambda: orphan.poll() is not None
            and sup.status()["orphaned_pids"] == [],
            timeout_s=15.0), sup.status()
        assert sup.pid == serving_pid, sup.status()
        assert sup.state is SupervisorState.RUNNING
        assert sup.health()["status"] == "ok"
        sup.stop()
        assert wait_until(sup.is_fully_stopped, timeout_s=10.0), (
            sup.status())
    finally:
        armed[0] = False
        held[0] = False
        for name in ("_kill_child", "_survivor_alive"):
            if name in sup.__dict__:
                del sup.__dict__[name]
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup.stop()


@pytest.mark.skipif(os.name != "posix",
                    reason="descendant capture is POSIX")
def test_capture_loop_exit_verdict_survives_transient_failure(
        tmp_path, monkeypatch):
    # 183B: 158B guarded the descendant-capture loop's
    # scan, but its exit verdict stayed bare -- once the
    # root died, a transient _process_group_alive failure
    # killed the until-stopped loop silently (no monitor
    # death landing, 117B), so a setsid descendant the
    # captured grandchild spawned after the root's death
    # was never captured while its ppid chain existed and
    # the sweep reported clean beside it. Doubt must read
    # standing here too (164B/176B terms): keep capturing
    # and re-measure on the next cadence; the 119B
    # lost-handle exit still lands once the verdict heals
    # and the group / captured tree are all dead.
    import subprocess
    import sys
    import threading

    config = SidecarConfig(
        startup_timeout_s=10.0, shutdown_grace_s=3.0,
        request_timeout_s=5.0, max_restarts=5,
        restart_window_s=30.0, backoff_base_s=0.1,
        backoff_max_s=1.0, health_probe_interval_s=0.5)
    sup = SidecarSupervisor(config)
    trigger1 = tmp_path / "spawn-child"
    trigger2 = tmp_path / "spawn-grandchild"
    child_pid_file = tmp_path / "child-pid"
    grandchild_pid_file = tmp_path / "grandchild-pid"
    child_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger2)!r}\n"
        f"pid_file = {str(grandchild_pid_file)!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.02)\n"
        "grandchild = subprocess.Popen(\n"
        "    [sys.executable, '-c',\n"
        "     'import time; time.sleep(60)'],\n"
        "    start_new_session=True)\n"
        "with open(pid_file, 'w') as handle:\n"
        "    handle.write(str(grandchild.pid))\n"
        "time.sleep(60)\n")
    root_script = (
        "import os, subprocess, sys, time\n"
        f"trigger = {str(trigger1)!r}\n"
        f"pid_file = {str(child_pid_file)!r}\n"
        f"child_script = {child_script!r}\n"
        "while not os.path.exists(trigger):\n"
        "    time.sleep(0.02)\n"
        "child = subprocess.Popen(\n"
        "    [sys.executable, '-c', child_script],\n"
        "    start_new_session=True)\n"
        "with open(pid_file, 'w') as handle:\n"
        "    handle.write(str(child.pid))\n"
        "time.sleep(60)\n")
    root = subprocess.Popen(
        [sys.executable, "-c", root_script],
        start_new_session=True)
    real_group_alive = SidecarSupervisor.__dict__[
        "_process_group_alive"].__func__
    armed = [False]
    verdict_failures = [0]

    def flaky_group_alive(cls, proc):
        if (armed[0] and proc is root
                and threading.current_thread().name
                == "dual-engine-descendant-capture"):
            verdict_failures[0] += 1
            raise RuntimeError(
                "injected transient capture exit "
                "verdict failure")
        return real_group_alive(cls, proc)

    monkeypatch.setattr(
        SidecarSupervisor, "_process_group_alive",
        classmethod(flaky_group_alive))
    capture = None
    child_pid: list[int] = []
    grandchild_pid: list[int] = []

    def snapshot_pids() -> set[int]:
        return {
            pid for pid, _start
            in sup._descendant_snapshot(root)}

    def pid_alive(pid: int) -> bool:
        try:
            with open(
                    f"/proc/{pid}/stat",
                    encoding="utf-8") as handle:
                state = handle.read().rsplit(") ", 1)[-1][0]
        except OSError:
            return False
        return state not in ("Z", "X", "x")

    try:
        capture = sup._start_descendant_capture(
            root, until_stopped=True)
        assert capture is not None
        _stop_event, capture_thread = capture
        trigger1.touch()
        assert wait_until(
            child_pid_file.exists, timeout_s=10.0)
        child_pid.append(
            int(child_pid_file.read_text(encoding="utf-8")))
        assert wait_until(
            lambda: child_pid[0] in snapshot_pids(),
            timeout_s=10.0), snapshot_pids()
        # Root dies; the exit verdict now fails on every
        # read. The loop must keep owning capture instead
        # of dying silently over the standing child.
        armed[0] = True
        os.kill(root.pid, signal.SIGKILL)
        root.wait(timeout=5)
        assert wait_until(
            lambda: verdict_failures[0] > 0, timeout_s=10.0)
        assert capture_thread.is_alive(), (
            "capture loop died on its transient exit "
            "verdict failure")
        # The captured child spawns its own setsid
        # descendant inside the failure window: only a
        # living capture loop records it.
        trigger2.touch()
        assert wait_until(
            grandchild_pid_file.exists, timeout_s=10.0)
        grandchild_pid.append(int(
            grandchild_pid_file.read_text(encoding="utf-8")))
        assert pid_alive(grandchild_pid[0])
        assert wait_until(
            lambda: grandchild_pid[0] in snapshot_pids(),
            timeout_s=10.0), (
            "setsid descendant spawned inside the verdict "
            f"failure window was never captured: "
            f"{snapshot_pids()}")
        assert capture_thread.is_alive()
        # Verdict heals and the whole tree dies: the 119B
        # lost-handle exit still lands on its own.
        armed[0] = False
        for pid in (grandchild_pid[0], child_pid[0]):
            os.kill(pid, signal.SIGKILL)
        assert wait_until(
            lambda: not capture_thread.is_alive(),
            timeout_s=10.0), (
            "capture loop never exited after the tree "
            "died and the verdict healed")
    finally:
        armed[0] = False
        monkeypatch.undo()
        if capture is not None:
            sup._stop_descendant_capture(capture)
        for pid in (*grandchild_pid, *child_pid):
            if pid_alive(pid):
                os.kill(pid, signal.SIGKILL)
        if root.poll() is None:
            root.kill()
            root.wait(timeout=5)
        sup.stop()


def test_fully_stopped_verdict_survives_transient_failure(
        monkeypatch):
    # 184B: 182B guarded status()'s orphan verdict, but
    # is_fully_stopped() -- the reset/forget gate and the
    # emergency-stop latch gate for a never-started /
    # failed-first-start supervisor -- still read
    # _process_group_alive bare over its candidates. A
    # transient verdict failure there raised out of
    # reset_default_client() after its stop, and worse,
    # out of emergency_stop_default_sidecar() before the
    # latch: a failed first start whose child survived
    # the kill stayed unlatched under the global
    # emergency stop exactly because the verdict that
    # proves it lives failed. Doubt must read not fully
    # stopped here too (164B/176B terms): the supervisor
    # stays the default truth / the latch lands, and
    # the next read re-measures once the verdict heals.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    sup = default_supervisor()
    assert not sup.ever_started
    assert sup.state is SupervisorState.STOPPED
    orphan = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(60)"],
        start_new_session=True)
    sup._survivors.append(
        _Child(proc=orphan, token="t" * 32))
    real_group_alive = SidecarSupervisor.__dict__[
        "_process_group_alive"].__func__
    failures_left = [0]
    verdict_failures = [0]

    def flaky_group_alive(cls, proc):
        if proc is orphan and failures_left[0] > 0:
            failures_left[0] -= 1
            verdict_failures[0] += 1
            raise RuntimeError(
                "injected transient fully-stopped "
                "verdict failure")
        return real_group_alive(cls, proc)

    monkeypatch.setattr(
        SidecarSupervisor, "_process_group_alive",
        classmethod(flaky_group_alive))
    try:
        assert sup.is_fully_stopped() is False
        # Two transient failures: the direct read and
        # the emergency gate's own read. Neither may
        # raise, and the gate must still latch over
        # the standing survivor once the verdict heals
        # for the kill itself.
        failures_left[0] = 2
        assert sup.is_fully_stopped() is False
        report = emergency_stop_default_sidecar()
        assert verdict_failures[0] == 2
        assert report["latched"] is True, report
        assert sup.emergency_stopped is True
        assert wait_until(
            lambda: orphan.poll() is not None,
            timeout_s=10.0), sup.status()
        assert wait_until(
            sup.is_fully_stopped, timeout_s=10.0), (
            sup.status())
    finally:
        failures_left[0] = 0
        monkeypatch.undo()
        if orphan.poll() is None:
            orphan.kill()
            orphan.wait(timeout=5)
        sup._survivors.clear()
        sup.stop()


def test_kill_shutdown_verdicts_survive_transient_failure(
        monkeypatch):
    # 185B: 182B-184B guarded the status / capture-exit /
    # fully-stopped verdicts, but the kill itself still
    # read _process_group_alive bare: _kill_child's first
    # read raising meant the SIGKILL was never sent and
    # the failure propagated through spawn/verify
    # containment (masking the original error / never
    # returning its honest not-contained False), the
    # install fences, the monitor-start failure landing
    # and the wedged-child kill; _wait_process_group_dead
    # and the shutdown drain's clean / sweep / terminal
    # reads were bare twins. Doubt must read standing
    # here too (176B terms): the signal still goes out,
    # the wait re-measures to its deadline instead of
    # raising or reading clean, and a terminal doubt
    # reports not-killed, never a false clean.
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    sup = SidecarSupervisor(
        SidecarConfig(shutdown_grace_s=0.2))
    real_group_alive = SidecarSupervisor.__dict__[
        "_process_group_alive"].__func__
    failures_left = [0]
    verdict_failures = [0]
    watched = [None]

    def flaky_group_alive(cls, proc):
        if proc is watched[0] and failures_left[0] > 0:
            failures_left[0] -= 1
            verdict_failures[0] += 1
            raise RuntimeError(
                "injected transient kill verdict failure")
        return real_group_alive(cls, proc)

    monkeypatch.setattr(
        SidecarSupervisor, "_process_group_alive",
        classmethod(flaky_group_alive))
    procs = []
    try:
        # Kill face: the verdict fails through the first
        # read and into the wait, then heals; the signal
        # must still land and the kill report truthfully.
        victim = subprocess.Popen(
            [sys.executable, "-c",
             "import time; time.sleep(60)"],
            start_new_session=True)
        procs.append(victim)
        watched[0] = victim
        failures_left[0] = 3
        assert sup._kill_child(
            _Child(proc=victim, token="x" * 32),
            wait_s=5.0) is True
        assert verdict_failures[0] == 3
        assert victim.poll() is not None
        # Shutdown face: a live child with no client and
        # no stdin pipe drains its grace, then the sweep
        # verdicts fail transiently before healing; the
        # SIGTERM sweep must still land, not raise out
        # of the drain mid-stop.
        drained = subprocess.Popen(
            [sys.executable, "-c",
             "import time; time.sleep(60)"],
            stdin=subprocess.DEVNULL,
            start_new_session=True)
        procs.append(drained)
        watched[0] = drained
        failures_left[0] = 3
        assert sup._shutdown_child(
            _Child(proc=drained, token="x" * 32)) is True
        assert verdict_failures[0] == 6
        assert drained.poll() is not None
    finally:
        failures_left[0] = 0
        monkeypatch.undo()
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        sup.stop()


def test_restart_verdicts_survive_transient_failure(
        monkeypatch):
    # 186B: 182B-185B guarded the status / capture-exit /
    # fully-stopped / kill-shutdown verdicts, but _restart
    # still read _process_group_alive bare twice. The entry
    # sweep gate raising meant the SIGKILL to the crashed
    # child's grandchildren was never sent and the failure
    # killed the monitor into FAILED/manual with no reaper
    # over the orphan (the RUNNING exclusion); the spawn-
    # failure survivor verdict sits inside the attempt
    # except handler, so raising there likewise killed the
    # monitor instead of landing the survivor-blocked
    # FAILED the reap resumes from. Doubt must read
    # standing here too (185B terms): the sweep signal
    # still goes out, and an unmeasured failed respawn
    # blocks recovery, never respawns beside it.
    import contextlib
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    real_group_alive = SidecarSupervisor.__dict__[
        "_process_group_alive"].__func__
    failures_left = [0]
    verdict_failures = [0]
    watched = [None]

    def flaky_group_alive(cls, proc):
        if proc is watched[0] and failures_left[0] > 0:
            failures_left[0] -= 1
            verdict_failures[0] += 1
            raise RuntimeError(
                "injected transient restart verdict failure")
        return real_group_alive(cls, proc)

    monkeypatch.setattr(
        SidecarSupervisor, "_process_group_alive",
        classmethod(flaky_group_alive))
    procs = []
    grandchild_pid = [None]
    sups = []
    try:
        # Entry sweep face: a crashed child whose same-group
        # grandchild still lives; the verdict fails through
        # the gate and into the group wait, then heals. The
        # sweep must still land and kill the grandchild;
        # max_restarts=0 then lands the honest budget
        # FAILED without a respawn.
        sup = SidecarSupervisor(SidecarConfig(
            shutdown_grace_s=0.2, max_restarts=0))
        sups.append(sup)
        dead = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys;"
             "p = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)']);"
             "print(p.pid, flush=True)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        procs.append(dead)
        grandchild_pid[0] = int(dead.stdout.readline())
        assert dead.wait(timeout=5) == 0
        dead_child = _Child(proc=dead, token="t" * 32)
        sup._child = dead_child
        sup._state = SupervisorState.RUNNING
        watched[0] = dead
        failures_left[0] = 3
        assert sup._restart(
            dead_child, sup._generation) is False
        assert verdict_failures[0] == 3
        assert sup._state is SupervisorState.FAILED

        def grandchild_dead():
            try:
                os.kill(grandchild_pid[0], 0)
            except ProcessLookupError:
                return True
            return False

        assert wait_until(grandchild_dead, timeout_s=5.0)
        # Spawn-failure face: the respawn dies in spawn
        # while its candidate still stands; the survivor
        # verdict fails transiently. Doubt reads standing:
        # survivor-blocked FAILED, no respawn beside it,
        # candidate left for the reap (not killed here).
        sup2 = SidecarSupervisor(SidecarConfig(
            shutdown_grace_s=0.2, max_restarts=5,
            backoff_base_s=0.01, backoff_max_s=0.01))
        sups.append(sup2)
        dead2 = subprocess.Popen(
            [sys.executable, "-c", "pass"],
            start_new_session=True)
        procs.append(dead2)
        assert dead2.wait(timeout=5) == 0
        candidate = subprocess.Popen(
            [sys.executable, "-c",
             "import time; time.sleep(60)"],
            start_new_session=True)
        procs.append(candidate)
        candidate_child = _Child(
            proc=candidate, token="t" * 32)
        dead2_child = _Child(proc=dead2, token="t" * 32)
        sup2._child = dead2_child
        sup2._state = SupervisorState.RUNNING

        def failing_spawn():
            sup2._child = candidate_child
            raise RuntimeError("injected spawn failure")

        monkeypatch.setattr(
            sup2, "_spawn_and_handshake", failing_spawn)
        watched[0] = candidate
        failures_left[0] = 3
        assert sup2._restart(
            dead2_child, sup2._generation) is False
        assert verdict_failures[0] == 4
        assert sup2._recovery_blocked_by_survivor is True
        assert sup2._state is SupervisorState.FAILED
        assert candidate.poll() is None
    finally:
        failures_left[0] = 0
        monkeypatch.undo()
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        if grandchild_pid[0] is not None:
            with contextlib.suppress(ProcessLookupError):
                os.kill(grandchild_pid[0], signal.SIGKILL)
        for sup in sups:
            sup._child = None
            sup._survivors.clear()
            sup.stop()



def test_signal_verdicts_survive_transient_failure(
        monkeypatch):
    # 187B: 161B guarded the pre-signal capture and
    # 185B/186B guarded the verdicts around the signal,
    # but _signal_process_group's own identity and
    # snapshot reads stayed bare. A transient
    # _root_pid_reused failure raised before any signal
    # was sent -- out of _kill_child, the shutdown sweep
    # and the restart sweep alike -- and a transient
    # _descendant_snapshot failure left every captured
    # setsid descendant unsignalled. Doubt must never
    # signal an unverified group (it may be an innocent
    # pid-reuse leader), but the identity-verified
    # captured descendants still get their signal, the
    # group signal still goes out when only the snapshot
    # read fails, and the wait verdicts report
    # not-killed until a healed retry finishes the sweep
    # -- never a false clean, never a raised kill.
    import contextlib
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    real_reused = SidecarSupervisor.__dict__[
        "_root_pid_reused"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    reused_failures = [0]
    snapshot_failures = [0]
    watched = [None]

    def flaky_reused(cls, proc):
        if proc is watched[0] and reused_failures[0] > 0:
            reused_failures[0] -= 1
            raise RuntimeError(
                "injected transient root-identity failure")
        return real_reused(cls, proc)

    def flaky_snapshot(cls, proc):
        if proc is watched[0] and snapshot_failures[0] > 0:
            snapshot_failures[0] -= 1
            raise RuntimeError(
                "injected transient snapshot failure")
        return real_snapshot(cls, proc)

    monkeypatch.setattr(
        SidecarSupervisor, "_root_pid_reused",
        classmethod(flaky_reused))
    monkeypatch.setattr(
        SidecarSupervisor, "_descendant_snapshot",
        classmethod(flaky_snapshot))
    procs = []
    stray_pids = []
    sups = []

    def spawn_tree():
        # Root with a same-group grandchild and a
        # setsid-escaped grandchild, captured while the
        # root lives, then the root alone is killed.
        root = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "g = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)']);"
             "s = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)'],"
             " start_new_session=True);"
             "print(g.pid, s.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        procs.append(root)
        group_pid, setsid_pid = (
            int(part) for part in root.stdout.readline().split())
        stray_pids.extend((group_pid, setsid_pid))
        SidecarSupervisor._pin_root_identity(root)
        SidecarSupervisor._capture_descendants(root)
        captured = {
            pid for pid, _start
            in SidecarSupervisor._descendant_snapshot(root)}
        assert {group_pid, setsid_pid} <= captured
        os.kill(root.pid, signal.SIGKILL)
        assert root.wait(timeout=5) == -signal.SIGKILL
        return root, group_pid, setsid_pid

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        return False

    try:
        # Identity face: the verdict fails through the
        # kill gate and the signal's reuse read, then
        # heals. The group signal is withheld under
        # doubt, but every identity-verified captured
        # descendant -- same-group and setsid alike --
        # is still signalled individually and dies, and
        # the kill reports the true clean instead of
        # raising before any signal was sent.
        sup = SidecarSupervisor(SidecarConfig(
            shutdown_grace_s=0.2))
        sups.append(sup)
        root, group_pid, setsid_pid = spawn_tree()
        child = _Child(proc=root, token="x" * 64)
        watched[0] = root
        reused_failures[0] = 2
        assert sup._kill_child(child, wait_s=5.0) is True
        assert reused_failures[0] == 0
        assert wait_until(lambda: pid_dead(setsid_pid),
                          timeout_s=5.0)
        assert wait_until(lambda: pid_dead(group_pid),
                          timeout_s=5.0)
        # Snapshot face: the snapshot read fails through
        # the whole first kill. The group signal still
        # goes out (same-group grandchild dies), the
        # captured setsid descendant is unsignalled this
        # attempt and the kill honestly reports
        # not-killed; a healed retry signals it.
        sup2 = SidecarSupervisor(SidecarConfig(
            shutdown_grace_s=0.2))
        sups.append(sup2)
        root2, group2_pid, setsid2_pid = spawn_tree()
        child2 = _Child(proc=root2, token="x" * 64)
        watched[0] = root2
        snapshot_failures[0] = 1000
        assert sup2._kill_child(child2, wait_s=0.3) is False
        snapshot_failures[0] = 0
        assert wait_until(lambda: pid_dead(group2_pid),
                          timeout_s=5.0)
        assert not pid_dead(setsid2_pid)
        assert sup2._kill_child(child2, wait_s=5.0) is True
        assert wait_until(lambda: pid_dead(setsid2_pid),
                          timeout_s=5.0)
    finally:
        reused_failures[0] = 0
        snapshot_failures[0] = 0
        monkeypatch.undo()
        for pid in stray_pids:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        for sup in sups:
            sup._child = None
            sup._survivors.clear()
            sup.stop()


def test_root_identity_pin_survives_transient_failure(
        monkeypatch):
    # 188B: 187B guarded the signal's identity reads, but
    # the root-identity pin itself stayed bare on both
    # post-Popen faces. A transient _proc_stat failure
    # inside the pin contained and raised raw out of the
    # node verify, and containment-killed the healthy
    # just-spawned child on the spawn face -- a false
    # kill for a read the capture scan redoes on its
    # cadence while the root polls alive (87B), with
    # _root_pid_reused already fail-closed while the pin
    # is missing. Doubt leaves the root unpinned for the
    # next capture scan; a BaseException interruption
    # still propagates into 107B containment untouched.
    real_pin = SidecarSupervisor.__dict__[
        "_pin_root_identity"].__func__
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__

    def run_mode(fail_on: int) -> None:
        sup = SidecarSupervisor(SidecarConfig(
            startup_timeout_s=10.0, shutdown_grace_s=2.0,
            request_timeout_s=5.0, backoff_base_s=0.1,
            backoff_max_s=1.0, health_probe_interval_s=0.2,
            health_probe_timeout_s=2.0))
        pins = [0]

        def flaky_pin(cls, proc):
            pins[0] += 1
            if pins[0] != fail_on:
                return real_pin(cls, proc)

            def failing_stat(pid):
                if pid == proc.pid:
                    raise RuntimeError(
                        "injected transient pin identity "
                        "failure")
                return real_stat(pid)

            monkeypatch.setattr(
                SidecarSupervisor, "_proc_stat",
                staticmethod(failing_stat))
            try:
                return real_pin(cls, proc)
            finally:
                monkeypatch.setattr(
                    SidecarSupervisor, "_proc_stat",
                    staticmethod(real_stat))

        monkeypatch.setattr(
            SidecarSupervisor, "_pin_root_identity",
            classmethod(flaky_pin))
        try:
            sup.start()
            assert pins[0] >= 2, pins
            status = sup.status()
            assert status["state"] == "running", status
            assert status["pid"] is not None, status
            # The capture cadence re-pins the serving root
            # while it polls alive, healing the doubt.
            assert wait_until(
                lambda: getattr(
                    sup._child.proc, "_root_starttime",
                    None) is not None,
                timeout_s=5.0), sup.status()
            sup.stop()
            assert sup.is_fully_stopped(), sup.status()
        finally:
            monkeypatch.undo()
            sup._child = None
            sup._survivors.clear()
            sup.stop()

    # Verify face: the first pin is the verify runtime's.
    run_mode(1)
    # Spawn face: the second pin is the serving child's.
    run_mode(2)


def test_capture_scan_survives_transient_entry_failure(
        monkeypatch):
    # 189B: 161B guarded the capture scan's faces and
    # 187B guarded the signal's per-descendant reads,
    # but the scan's own per-entry _proc_stat stayed
    # bare: one transient read failure on any /proc
    # entry -- an unrelated process nobody supervises
    # -- raised the whole scan, so no descendant was
    # captured that pass. On the pre-signal face that
    # is fatal to the sweep: the group signal still
    # goes out (161B best-effort), the root dies, the
    # ppid chain breaks, and a setsid descendant the
    # scan would have recorded lives on beside the
    # clean-reported kill. A failed entry is doubt for
    # that entry only (the unparsable-entry terms the
    # scan already keeps: prune never drops it, the
    # root pin waits for the next scan, a captured
    # root is not walked this pass); every other entry
    # still scans and the tree is captured.
    import contextlib
    import subprocess
    import sys

    from src.dual_engine.supervisor import _Child

    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    failing_pids = [set()]

    def flaky_stat(pid):
        if pid in failing_pids[0]:
            raise RuntimeError(
                "injected transient /proc entry failure")
        return real_stat(pid)

    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    procs = []
    stray_pids = []
    sups = []

    def spawn_tree():
        root = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "s = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)'],"
             " start_new_session=True);"
             "print(s.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        procs.append(root)
        setsid_pid = int(root.stdout.readline().split()[0])
        stray_pids.append(setsid_pid)
        return root, setsid_pid

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        return False

    try:
        # Scan face: an unrelated entry (this test
        # process) fails through the whole scan; the
        # setsid grandchild is still captured, and a
        # second scan whose grandchild entry itself
        # fails keeps it captured (doubt never prunes).
        root, setsid_pid = spawn_tree()
        SidecarSupervisor._pin_root_identity(root)
        failing_pids[0] = {os.getpid()}
        SidecarSupervisor._capture_descendants(root)
        captured = {
            pid for pid, _start
            in SidecarSupervisor._descendant_snapshot(root)}
        assert setsid_pid in captured, captured
        failing_pids[0] = {setsid_pid}
        SidecarSupervisor._capture_descendants(root)
        captured = {
            pid for pid, _start
            in SidecarSupervisor._descendant_snapshot(root)}
        assert setsid_pid in captured, captured
        failing_pids[0] = set()
        os.kill(root.pid, signal.SIGKILL)
        assert root.wait(timeout=5) == -signal.SIGKILL
        with contextlib.suppress(ProcessLookupError):
            os.kill(setsid_pid, signal.SIGKILL)
        # Signal face: nothing captured yet, the
        # unrelated entry fails through the kill's
        # pre-signal capture; the scan still records
        # the setsid grandchild while the ppid chain
        # exists, the sweep signals it individually,
        # and the kill reports the true clean instead
        # of leaving it beside a clean verdict.
        sup = SidecarSupervisor(SidecarConfig(
            shutdown_grace_s=0.2))
        sups.append(sup)
        root2, setsid2_pid = spawn_tree()
        SidecarSupervisor._pin_root_identity(root2)
        child = _Child(proc=root2, token="x" * 64)
        failing_pids[0] = {os.getpid()}
        assert sup._kill_child(child, wait_s=5.0) is True
        failing_pids[0] = set()
        assert wait_until(lambda: pid_dead(setsid2_pid),
                          timeout_s=5.0)
    finally:
        failing_pids[0] = set()
        monkeypatch.undo()
        for pid in stray_pids:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        for sup in sups:
            sup._child = None
            sup._survivors.clear()
            sup.stop()


def test_group_verdict_survives_transient_entry_failure(
        monkeypatch, tmp_path):
    # 190B: 189B guarded the capture scan's per-entry
    # reads and 187B the signal's, but the verdict core
    # behind _process_group_alive stayed bare:
    # _group_alive's root-reuse read and zombie scan,
    # and _descendants_alive per descendant. One
    # transient failure on an unrelated /proc entry
    # raised the whole verdict -- and with an empty
    # snapshot the refresh gate reads _group_alive
    # first, so the raise also kept the 85B/88B
    # capture refresh from ever running: an in-group
    # grandchild could spawn a setsid descendant and
    # exit inside the failure window, after which the
    # healed verdict read clean beside the orphan.
    # Per-entry guards, doubt reads alive (never a
    # false clean), every other entry still scans,
    # and the refresh still runs.
    import contextlib
    import subprocess
    import sys

    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    failing_pids = [set()]

    def flaky_stat(pid):
        if pid in failing_pids[0]:
            raise RuntimeError(
                "injected transient /proc entry failure")
        return real_stat(pid)

    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    root = subprocess.Popen(
        [sys.executable, "-c",
         "import subprocess, sys, time;"
         "s = subprocess.Popen([sys.executable, '-c',"
         " 'import time; time.sleep(60)']);"
         "print(s.pid, flush=True);"
         "time.sleep(60)"],
        stdout=subprocess.PIPE, text=True,
        start_new_session=True)
    grandchild_pid = int(root.stdout.readline().split()[0])

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids():
        return {
            pid for pid, _start
            in SidecarSupervisor._descendant_snapshot(root)}

    try:
        SidecarSupervisor._pin_root_identity(root)
        os.kill(root.pid, signal.SIGKILL)
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert not pid_dead(grandchild_pid)
        # Root-reuse face: the dead root's own entry
        # fails; doubt reads alive and, on the
        # 196B/201B terms, adoption is withheld while
        # root ownership is unproven -- the healed
        # refresh then captures the in-group
        # grandchild once the root is proven gone.
        failing_pids[0] = {root.pid}
        assert SidecarSupervisor._process_group_alive(
            root) is True
        assert grandchild_pid not in captured_pids()
        failing_pids[0] = set()
        assert SidecarSupervisor._process_group_alive(
            root) is True
        assert grandchild_pid in captured_pids()
        # Refresh-gate face: snapshot emptied, an
        # unrelated entry (this test process) fails
        # through the zombie scan; the verdict still
        # reads alive and the refresh re-captures the
        # grandchild instead of raising before it.
        root._descendants = set()
        failing_pids[0] = {os.getpid()}
        assert SidecarSupervisor._process_group_alive(
            root) is True
        assert grandchild_pid in captured_pids()
        # Descendant face: the captured grandchild's
        # own entry fails; doubt reads alive, never
        # clean, and it stays captured (189B prune).
        failing_pids[0] = {grandchild_pid}
        assert SidecarSupervisor._descendants_alive(
            root) is True
        assert SidecarSupervisor._process_group_alive(
            root) is True
        assert grandchild_pid in captured_pids()
        # Clean face: grandchild dead and the group
        # empty, the healed verdict reads the true
        # clean.
        os.kill(grandchild_pid, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(grandchild_pid), timeout_s=5.0)
        failing_pids[0] = set()
        assert SidecarSupervisor._process_group_alive(
            root) is False
        # Zombie-only face: killpg still succeeds over
        # an unreaped zombie member, so zombie-only
        # must be proven by the scan; with an unrelated
        # entry failing, that proof carries doubt and
        # reads alive rather than a false clean, and
        # the healed scan proves the true clean.
        import ctypes

        libc = ctypes.CDLL("libc.so.6", use_errno=True)
        previous = ctypes.c_int(0)
        if libc.prctl(37, ctypes.byref(previous), 0, 0, 0) != 0 \
                or libc.prctl(36, 1, 0, 0, 0) != 0:
            pytest.skip("prctl subreaper unavailable")
        pid_file = tmp_path / "gc.pid"
        leader = subprocess.Popen(
            [sys.executable, "-c",
             "import os, time\n"
             "gc = os.fork()\n"
             "if gc == 0:\n"
             "    os._exit(0)\n"
             f"open({str(pid_file)!r}, 'w').write(str(gc))\n"
             "time.sleep(0.6)\n"],
            stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True)
        zombie_pid = None
        try:
            assert wait_until(
                lambda: pid_file.exists(), timeout_s=5.0)
            zombie_pid = int(
                pid_file.read_text(encoding="utf-8"))
            leader.wait(timeout=5)
            assert wait_until(
                lambda: (real_stat(zombie_pid) or ("",))[0]
                == "Z", timeout_s=5.0)
            failing_pids[0] = {os.getpid()}
            assert SidecarSupervisor._process_group_alive(
                leader) is True
            failing_pids[0] = set()
            assert SidecarSupervisor._process_group_alive(
                leader) is False
        finally:
            failing_pids[0] = set()
            if zombie_pid is not None:
                with contextlib.suppress(
                        ChildProcessError, OSError):
                    os.waitpid(zombie_pid, os.WNOHANG)
            if leader.poll() is None:
                leader.kill()
                leader.wait(timeout=5)
            libc.prctl(36, previous.value, 0, 0, 0)
    finally:
        failing_pids[0] = set()
        monkeypatch.undo()
        with contextlib.suppress(ProcessLookupError):
            os.kill(grandchild_pid, signal.SIGKILL)
        if root.poll() is None:
            root.kill()
            root.wait(timeout=5)


def test_group_verdict_survives_transient_snapshot_failure(
        monkeypatch):
    # 191B: 187B guarded the signal's descendant
    # snapshot and 190B the verdict scans' per-entry
    # reads, but the verdict core's own snapshot reads
    # stayed bare: _process_group_alive's refresh gate
    # and _descendants_alive's entry. A transient
    # snapshot failure at the gate raised the whole
    # verdict and kept the 85B/88B capture refresh
    # from running at all -- an in-group grandchild
    # could spawn a setsid descendant and exit inside
    # the failure window, after which the healed
    # verdict read clean beside the orphan (the 190B
    # root-reuse gate's twin). Doubt reads alive, the
    # refresh still runs, and a healed verdict still
    # reads the true clean. BaseException propagates.
    import contextlib
    import subprocess
    import sys

    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    watched = [None]
    snapshot_failures = [0]
    snapshot_interrupt = [False]

    def flaky_snapshot(cls, proc):
        if proc is watched[0] and snapshot_interrupt[0]:
            snapshot_interrupt[0] = False
            raise KeyboardInterrupt(
                "injected snapshot interruption")
        if proc is watched[0] and snapshot_failures[0] > 0:
            snapshot_failures[0] -= 1
            raise RuntimeError(
                "injected transient snapshot failure")
        return real_snapshot(cls, proc)

    monkeypatch.setattr(
        SidecarSupervisor, "_descendant_snapshot",
        classmethod(flaky_snapshot))
    root = subprocess.Popen(
        [sys.executable, "-c",
         "import subprocess, sys, time;"
         "s = subprocess.Popen([sys.executable, '-c',"
         " 'import time; time.sleep(60)']);"
         "print(s.pid, flush=True);"
         "time.sleep(60)"],
        stdout=subprocess.PIPE, text=True,
        start_new_session=True)
    grandchild_pid = int(root.stdout.readline().split()[0])
    watched[0] = root

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids():
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, root)}

    try:
        SidecarSupervisor._pin_root_identity(root)
        os.kill(root.pid, signal.SIGKILL)
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert not pid_dead(grandchild_pid)
        # Refresh-gate face: the gate's snapshot read
        # fails once over an empty snapshot; doubt
        # still runs the capture refresh, which
        # records the in-group grandchild, and the
        # verdict reads alive instead of raising
        # before the refresh.
        root._descendants = set()
        snapshot_failures[0] = 1
        assert SidecarSupervisor._process_group_alive(
            root) is True
        assert grandchild_pid in captured_pids()
        # Descendant face: the snapshot read fails
        # persistently; the descendant verdict reads
        # doubt as alive, never clean, and the group
        # verdict stands the same way.
        snapshot_failures[0] = 1000
        assert SidecarSupervisor._descendants_alive(
            root) is True
        assert SidecarSupervisor._process_group_alive(
            root) is True
        snapshot_failures[0] = 0
        assert grandchild_pid in captured_pids()
        # Interruption face: a BaseException snapshot
        # failure is not doubt to swallow.
        snapshot_interrupt[0] = True
        with pytest.raises(KeyboardInterrupt):
            SidecarSupervisor._descendants_alive(root)
        # Clean face: grandchild dead and the group
        # empty, one last transient gate failure still
        # refreshes and the healed verdict reads the
        # true clean instead of wedging on doubt.
        os.kill(grandchild_pid, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(grandchild_pid), timeout_s=5.0)
        snapshot_failures[0] = 1
        assert SidecarSupervisor._process_group_alive(
            root) is False
        assert grandchild_pid not in captured_pids()
    finally:
        snapshot_failures[0] = 0
        snapshot_interrupt[0] = False
        monkeypatch.undo()
        with contextlib.suppress(ProcessLookupError):
            os.kill(grandchild_pid, signal.SIGKILL)
        if root.poll() is None:
            root.kill()
            root.wait(timeout=5)


def test_capture_survives_transient_snapshot_failure(
        monkeypatch):
    # 192B: 187B guarded the signal's descendant
    # snapshot and 191B the verdict core's two, but
    # the capture scan's own snapshot read stayed
    # bare. A transient failure there aborted the
    # whole scan before anything it had already
    # measured was recorded: on the pre-signal face
    # the best-effort wrapper swallowed it, the
    # group signal still went out, the root died,
    # the ppid chain broke, and a setsid descendant
    # the scan would have recorded from the live
    # root lived on beside the clean kill, owned by
    # nobody. Snapshot doubt skips only this pass's
    # captured-root walk; the root/group scan still
    # records, the held captured set is not wiped,
    # and a healed scan walks the captured roots
    # again. BaseException propagates.
    import contextlib
    import subprocess
    import sys

    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    watched = [None]
    snapshot_failures = [0]
    snapshot_interrupt = [False]

    def flaky_snapshot(cls, proc):
        if proc is watched[0] and snapshot_interrupt[0]:
            snapshot_interrupt[0] = False
            raise KeyboardInterrupt(
                "injected snapshot interruption")
        if proc is watched[0] and snapshot_failures[0] > 0:
            snapshot_failures[0] -= 1
            raise RuntimeError(
                "injected transient snapshot failure")
        return real_snapshot(cls, proc)

    monkeypatch.setattr(
        SidecarSupervisor, "_descendant_snapshot",
        classmethod(flaky_snapshot))
    root = subprocess.Popen(
        [sys.executable, "-c",
         "import subprocess, sys, time;"
         "s = subprocess.Popen([sys.executable, '-c',"
         " 'import time; time.sleep(60)'],"
         " start_new_session=True);"
         "print(s.pid, flush=True);"
         "time.sleep(60)"],
        stdout=subprocess.PIPE, text=True,
        start_new_session=True)
    grandchild_pid = int(root.stdout.readline().split()[0])
    watched[0] = root

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids():
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, root)}

    try:
        SidecarSupervisor._pin_root_identity(root)
        assert not pid_dead(grandchild_pid)
        # Capture face: the scan's snapshot read fails
        # once over an empty held set; the scan still
        # records the setsid grandchild from the live
        # root instead of raising and recording
        # nothing.
        root._descendants = set()
        snapshot_failures[0] = 1
        SidecarSupervisor._capture_descendants(root)
        assert grandchild_pid in captured_pids()
        # Held-set face: a failing snapshot read does
        # not wipe the captured set it could not
        # enumerate; the live grandchild stays
        # captured for the sweep.
        snapshot_failures[0] = 1
        SidecarSupervisor._capture_descendants(root)
        assert grandchild_pid in captured_pids()
        # Interruption face: a BaseException snapshot
        # failure is not doubt to swallow.
        snapshot_interrupt[0] = True
        with pytest.raises(KeyboardInterrupt):
            SidecarSupervisor._capture_descendants(root)
        # Pre-signal face: reset the held set, fail
        # the pre-signal capture's snapshot read once,
        # and signal the group. The capture still
        # records the setsid grandchild, so the
        # signal's own snapshot read reaches it
        # individually; without the guard the capture
        # aborted, the group signal killed only the
        # root, and the grandchild survived the kill
        # as an unowned orphan.
        root._descendants = set()
        snapshot_failures[0] = 1
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(grandchild_pid), timeout_s=5.0)
    finally:
        snapshot_failures[0] = 0
        snapshot_interrupt[0] = False
        monkeypatch.undo()
        with contextlib.suppress(ProcessLookupError):
            os.kill(grandchild_pid, signal.SIGKILL)
        if root.poll() is None:
            root.kill()
            root.wait(timeout=5)


def test_capture_scan_enumeration_failure_not_success(
        monkeypatch):
    # 193B: 189B-192B guarded the capture scan's entry,
    # snapshot and verdict reads, but its /proc
    # enumeration still swallowed every OSError as a
    # silent success. A transient enumeration failure
    # (fd exhaustion and kin) scanned nothing, yet
    # _capture_descendants_best_effort reported True,
    # so the verdict refresh gate in
    # _process_group_alive proceeded to a clean final
    # verdict over a tree nobody had measured -- a
    # setsid descendant spawned in the window lived
    # on beside the clean verdict, owned by nobody.
    # Enumeration doubt is a scan failure: best-effort
    # reports False, the verdict fails closed, the
    # held captured set is not wiped, and the
    # pre-signal face still sends its signal on the
    # held snapshot (161B terms). A missing /proc is
    # the no-/proc platform face (group sweep is the
    # whole sweep) and stays a silent success.
    # BaseException propagates.
    import contextlib
    import errno
    import subprocess
    import sys

    real_listdir = os.listdir
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    enumeration_mode = [None]

    def flaky_listdir(path="."):
        if path == "/proc" and enumeration_mode[0]:
            if enumeration_mode[0] == "interrupt":
                raise KeyboardInterrupt(
                    "injected enumeration interruption")
            if enumeration_mode[0] == "missing":
                raise FileNotFoundError(
                    errno.ENOENT, "injected missing /proc")
            raise OSError(
                errno.EMFILE,
                "injected transient enumeration failure")
        return real_listdir(path)

    monkeypatch.setattr(os, "listdir", flaky_listdir)
    root = subprocess.Popen(
        [sys.executable, "-c",
         "import subprocess, sys, time;"
         "s = subprocess.Popen([sys.executable, '-c',"
         " 'import time; time.sleep(60)'],"
         " start_new_session=True);"
         "print(s.pid, flush=True);"
         "time.sleep(60)"],
        stdout=subprocess.PIPE, text=True,
        start_new_session=True)
    grandchild_pid = int(root.stdout.readline().split()[0])
    root2 = None
    grandchild2_pid = None

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in SidecarSupervisor._descendant_snapshot(proc)}

    try:
        SidecarSupervisor._pin_root_identity(root)
        SidecarSupervisor._capture_descendants(root)
        assert grandchild_pid in captured_pids(root)
        # Kill both without another capture: the held
        # snapshot still stands over the dead tree, so
        # the verdict gate refreshes before any clean.
        os.kill(grandchild_pid, signal.SIGKILL)
        root.kill()
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(grandchild_pid), timeout_s=5.0)
        assert grandchild_pid in captured_pids(root)
        # Enumeration face: a transient failure is a
        # scan failure, not a success, and the held
        # captured set survives it unwiped.
        enumeration_mode[0] = "emfile"
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert grandchild_pid in captured_pids(root)
        # Verdict face: the refresh gate fails closed
        # instead of reading clean over the unscanned
        # tree.
        assert SidecarSupervisor._process_group_alive(root)
        # No-/proc face: a missing /proc keeps the
        # silent-success platform terms.
        enumeration_mode[0] = "missing"
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert grandchild_pid in captured_pids(root)
        # Interruption face: a BaseException
        # enumeration failure is not doubt to swallow.
        enumeration_mode[0] = "interrupt"
        with pytest.raises(KeyboardInterrupt):
            SidecarSupervisor \
                ._capture_descendants_best_effort(root)
        # Healed face: enumeration back, the refresh
        # prunes the dead captured entry and the true
        # clean verdict lands -- doubt never wedges.
        enumeration_mode[0] = None
        assert not SidecarSupervisor._process_group_alive(root)
        # Pre-signal face: enumeration failing through
        # the signal still sends it on the held
        # snapshot; the in-group grandchild dies with
        # the group instead of the kill raising.
        root2 = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "s = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)']);"
             "print(s.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        grandchild2_pid = int(
            root2.stdout.readline().split()[0])
        SidecarSupervisor._pin_root_identity(root2)
        enumeration_mode[0] = "emfile"
        SidecarSupervisor._signal_process_group(
            root2, signal.SIGKILL)
        assert root2.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(grandchild2_pid), timeout_s=5.0)
    finally:
        enumeration_mode[0] = None
        monkeypatch.undo()
        for pid in (grandchild_pid, grandchild2_pid):
            if pid is not None:
                with contextlib.suppress(ProcessLookupError):
                    os.kill(pid, signal.SIGKILL)
        for proc in (root, root2):
            if proc is not None and proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_proc_stat_transient_failure_is_doubt_not_gone(
        monkeypatch):
    # 194B: 187B-193B guarded every identity read
    # against a transient failure raising into the
    # verdict / signal / capture faces, but the read
    # itself, _proc_stat, swallowed every OSError as
    # None -- the same answer as a process that is
    # gone. A real transient failure (fd exhaustion
    # and kin, the 193B enumeration terms) therefore
    # never reached those guards: a captured
    # descendant whose stat read failed read as dead
    # and the descendant verdict reported a false
    # clean, and a dead root whose stat read failed
    # read as not-reused, so the signal face killpg'd
    # a group that may belong to an innocent pid-reuse
    # leader instead of withholding on doubt (187B).
    # Only a missing entry is gone; every other read
    # failure, and a present-but-unparsable entry, is
    # doubt and raises into the guarded faces.
    # BaseException propagates.
    import builtins
    import contextlib
    import errno
    import io
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc identity reads only")
    real_open = builtins.open
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_killpg = os.killpg
    fail_pids: set[int] = set()
    garbage_pids: set[int] = set()
    interrupt = [False]
    killpg_calls: list[int] = []

    def flaky_open(file, *args, **kwargs):
        if isinstance(file, str) \
                and file.startswith("/proc/") \
                and file.endswith("/stat"):
            pid = int(file.split("/")[2])
            if pid in garbage_pids:
                return io.StringIO("garbage")
            if pid in fail_pids:
                if interrupt[0]:
                    raise KeyboardInterrupt(
                        "injected stat interruption")
                raise OSError(
                    errno.EMFILE,
                    "injected transient stat failure")
        return real_open(file, *args, **kwargs)

    def recording_killpg(pid, sig):
        killpg_calls.append(pid)
        return real_killpg(pid, sig)

    monkeypatch.setattr(builtins, "open", flaky_open)
    monkeypatch.setattr(os, "killpg", recording_killpg)
    root = subprocess.Popen(
        [sys.executable, "-c",
         "import subprocess, sys, time;"
         "s = subprocess.Popen([sys.executable, '-c',"
         " 'import time; time.sleep(60)'],"
         " start_new_session=True);"
         "print(s.pid, flush=True);"
         "time.sleep(60)"],
        stdout=subprocess.PIPE, text=True,
        start_new_session=True)
    grandchild_pid = int(root.stdout.readline().split()[0])
    root2 = None

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in SidecarSupervisor._descendant_snapshot(proc)}

    try:
        SidecarSupervisor._pin_root_identity(root)
        SidecarSupervisor._capture_descendants(root)
        assert grandchild_pid in captured_pids(root)
        root.kill()
        assert root.wait(timeout=5) == -signal.SIGKILL
        # Live descendant, healed read: alive.
        assert SidecarSupervisor._descendants_alive(root)
        # Capture face: the failed entry is doubt for
        # that entry only (189B) and the held captured
        # set is not wiped; since the entry is a
        # captured descendant the scan reports its
        # relevant doubt instead of success (195B).
        fail_pids.add(grandchild_pid)
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert grandchild_pid in captured_pids(root)
        fail_pids.discard(grandchild_pid)
        os.kill(grandchild_pid, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(grandchild_pid), timeout_s=5.0)
        # Held snapshot still names the dead descendant;
        # no capture has pruned it.
        assert grandchild_pid in captured_pids(root)
        # Descendant verdict face: a transient stat
        # failure is doubt and reads alive, never the
        # false clean a gone process earns.
        fail_pids.add(grandchild_pid)
        assert SidecarSupervisor._descendants_alive(root)
        # Present-but-unparsable is doubt on the same
        # terms, not gone.
        fail_pids.discard(grandchild_pid)
        garbage_pids.add(grandchild_pid)
        assert SidecarSupervisor._descendants_alive(root)
        garbage_pids.discard(grandchild_pid)
        # Healed face: the true clean verdict lands --
        # doubt never wedges.
        assert not SidecarSupervisor._descendants_alive(root)
        # Root identity face: a transient stat failure
        # on the dead root is doubt, not proof the pid
        # is unreused.
        fail_pids.add(root.pid)
        with pytest.raises(
                OSError, match="injected transient stat"):
            SidecarSupervisor._root_pid_reused(root)
        # The group verdict reads the doubt alive
        # (190B) instead of adopting the group.
        assert SidecarSupervisor._group_alive(root)
        # The signal face withholds the group signal
        # on doubt (187B) instead of killpg'ing a
        # possibly innocent reused group.
        killpg_calls.clear()
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert root.pid not in killpg_calls
        fail_pids.discard(root.pid)
        # Gone face: a missing entry is still gone --
        # not reused, group clean, signal attempted.
        assert not SidecarSupervisor._root_pid_reused(root)
        assert not SidecarSupervisor._group_alive(root)
        killpg_calls.clear()
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert root.pid in killpg_calls
        # Pin face: a transient stat failure leaves a
        # just-spawned root unpinned (188B), never
        # raises into the spawn; the healed pin lands.
        root2 = subprocess.Popen(
            [sys.executable, "-c",
             "import time; time.sleep(60)"],
            start_new_session=True)
        fail_pids.add(root2.pid)
        SidecarSupervisor._pin_root_identity(root2)
        assert getattr(root2, "_root_starttime", None) is None
        fail_pids.discard(root2.pid)
        SidecarSupervisor._pin_root_identity(root2)
        assert getattr(root2, "_root_starttime", None) \
            is not None
        # Interruption face: a BaseException stat
        # failure is not doubt to swallow. The healed
        # signal face above pruned the held snapshot,
        # so re-stand the entry it must read.
        root._descendants = {(grandchild_pid, 1)}
        fail_pids.add(grandchild_pid)
        interrupt[0] = True
        with pytest.raises(KeyboardInterrupt):
            SidecarSupervisor._descendants_alive(root)
    finally:
        fail_pids.clear()
        garbage_pids.clear()
        interrupt[0] = False
        monkeypatch.undo()
        with contextlib.suppress(ProcessLookupError):
            os.kill(grandchild_pid, signal.SIGKILL)
        for proc in (root, root2):
            if proc is not None and proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_proc_stat_esrch_on_read_is_gone_not_doubt(
        monkeypatch):
    # Gone has two spellings: a process reaped between
    # the open and the read of /proc/<pid>/stat fails
    # the read ESRCH (ProcessLookupError) instead of
    # the open ENOENT. _proc_stat treated only ENOENT
    # as gone, so that ESRCH leaked raw into readers
    # (CI shard6: pid_dead over a just-killed captured
    # grandchild) and read a provably dead descendant
    # as doubt on the guarded faces. ESRCH at either
    # syscall is absence and returns None; every other
    # read failure stays 194B doubt and raises.
    import builtins
    import errno
    import io

    if os.name != "posix":
        pytest.skip("POSIX /proc identity reads only")
    real_open = builtins.open
    mode = ["esrch-read"]

    class _FailingRead(io.StringIO):
        def read(self, *args, **kwargs):
            if mode[0] == "emfile-read":
                raise OSError(
                    errno.EMFILE,
                    "injected transient stat failure")
            raise ProcessLookupError(
                errno.ESRCH, "No such process")

    def flaky_open(file, *args, **kwargs):
        if isinstance(file, str) \
                and file.startswith("/proc/") \
                and file.endswith("/stat"):
            if mode[0] == "esrch-open":
                raise ProcessLookupError(
                    errno.ESRCH, "No such process")
            return _FailingRead()
        return real_open(file, *args, **kwargs)

    monkeypatch.setattr(builtins, "open", flaky_open)
    # Died between open and read: gone, not doubt.
    assert SidecarSupervisor._proc_stat(424242) is None
    # ESRCH at the open itself: gone on the same terms.
    mode[0] = "esrch-open"
    assert SidecarSupervisor._proc_stat(424242) is None
    # Any other read failure is still doubt (194B):
    # it raises into the guarded faces, never None.
    mode[0] = "emfile-read"
    with pytest.raises(
            OSError, match="injected transient stat"):
        SidecarSupervisor._proc_stat(424242)


def test_capture_scan_relevant_doubt_not_success(
        monkeypatch, tmp_path):
    # 195B: 189B/192B guarded the capture scan's
    # per-entry and snapshot reads so one transient
    # failure no longer aborted the scan, and 193B
    # made its enumeration failure a scan failure --
    # but the scan's internal relevant doubt still
    # reported success. When the failed entry is the
    # root or a captured descendant, that root is not
    # walked this pass, and when the snapshot read
    # fails no captured root is walked at all, so a
    # setsid descendant spawned under a captured
    # grandchild after the last capture stays
    # undiscovered; if the failure then heals before
    # the verdict's own reads and the grandchild is
    # gone, _process_group_alive proceeded from the
    # "successful" refresh to a false clean beside
    # the live great-grandchild, owned by nobody.
    # Relevant doubt is a scan failure on the 193B
    # terms: best-effort reports False, the verdict
    # refresh gate fails closed, what the scan did
    # measure is still recorded, the held set is not
    # wiped, and the pre-signal face still signals.
    # An unrelated entry's failure stays 189B doubt
    # for that entry only and never wedges the kill
    # verdict. BaseException propagates.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    fail_counts: dict[int, int] = {}
    interrupt_pids: set[int] = set()
    snapshot_failures = [0]
    watched = [None]

    def flaky_stat(pid):
        if pid in interrupt_pids:
            raise KeyboardInterrupt(
                "injected capture entry interruption")
        if fail_counts.get(pid, 0) > 0:
            fail_counts[pid] -= 1
            raise RuntimeError(
                "injected transient capture entry failure")
        return real_stat(pid)

    def flaky_snapshot(cls, proc):
        if proc is watched[0] \
                and snapshot_failures[0] > 0:
            snapshot_failures[0] -= 1
            raise RuntimeError(
                "injected transient snapshot failure")
        return real_snapshot(cls, proc)

    real_listdir = os.listdir

    def flaky_listdir(path="."):
        entries = real_listdir(path)
        if path == "/proc":
            # 198B: the dead grandchild's zombie entry
            # is reaped by init within a fraction of a
            # second, so under load it vanished before
            # the verdict scan enumerated and the
            # injected entry failure never reached the
            # scan (baseline red the same way). Keep a
            # pending-failure pid enumerated so the
            # failure lands in the scan it models.
            for pid, count in fail_counts.items():
                if count > 0 and str(pid) not in entries:
                    entries.append(str(pid))
        return entries

    monkeypatch.setattr(os, "listdir", flaky_listdir)
    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    monkeypatch.setattr(
        SidecarSupervisor, "_descendant_snapshot",
        classmethod(flaky_snapshot))
    grandchild_code = (
        "import os, subprocess, sys, time;"
        "h = subprocess.Popen([sys.executable, '-c',"
        " 'import time; time.sleep(60)'],"
        " start_new_session=True);"
        "open(os.path.join(sys.argv[1], 'h.pid'), 'w')"
        ".write(str(h.pid));"
        "time.sleep(60)")
    root = subprocess.Popen(
        [sys.executable, "-c",
         "import os, subprocess, sys, time;"
         "g = subprocess.Popen([sys.executable, '-c',"
         " sys.argv[2], sys.argv[1]],"
         " start_new_session=True);"
         "open(os.path.join(sys.argv[1], 'g.pid'), 'w')"
         ".write(str(g.pid));"
         "time.sleep(60)",
         str(tmp_path), grandchild_code],
        start_new_session=True)
    root2 = None
    root3 = None
    root4 = None
    grandchild2_pid = None
    grandchild4_pid = None
    grandchild_pid = None
    great_pid = None

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    try:
        assert wait_until(
            lambda: (tmp_path / "g.pid").exists()
            and (tmp_path / "h.pid").exists(),
            timeout_s=5.0)
        grandchild_pid = int(
            (tmp_path / "g.pid").read_text(
                encoding="utf-8"))
        great_pid = int(
            (tmp_path / "h.pid").read_text(
                encoding="utf-8"))
        watched[0] = root
        SidecarSupervisor._pin_root_identity(root)
        SidecarSupervisor._capture_descendants(root)
        assert grandchild_pid in captured_pids(root)
        assert great_pid in captured_pids(root)
        # Model the great-grandchild spawned after the
        # last capture: only the grandchild stands in
        # the held set, so only walking it (or failing
        # closed on doubt) keeps the verdict honest.
        root._descendants = {
            entry for entry
            in real_snapshot(SidecarSupervisor, root)
            if entry[0] == grandchild_pid}
        os.kill(grandchild_pid, signal.SIGKILL)
        root.kill()
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(grandchild_pid),
            timeout_s=5.0)
        assert not pid_dead(great_pid)
        assert grandchild_pid in captured_pids(root)
        # Verdict face: the captured grandchild's entry
        # fails once inside the refresh scan and heals
        # before the verdict's own reads; the gate
        # must fail closed instead of reading clean
        # beside the live great-grandchild.
        fail_counts[grandchild_pid] = 1
        assert SidecarSupervisor._process_group_alive(
            root) is True
        assert not pid_dead(great_pid)
        assert grandchild_pid in captured_pids(root)
        # Entry / snapshot / unrelated faces run on a
        # second live tree, whose captured grandchild
        # entry is present for every scan.
        root4 = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "s = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)'],"
             " start_new_session=True);"
             "print(s.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        grandchild4_pid = int(
            root4.stdout.readline().split()[0])
        watched[0] = root4
        SidecarSupervisor._pin_root_identity(root4)
        SidecarSupervisor._capture_descendants(root4)
        assert grandchild4_pid in captured_pids(root4)
        # Best-effort entry face: relevant doubt is a
        # scan failure, and the held set survives it.
        fail_counts[grandchild4_pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root4)
        assert grandchild4_pid in captured_pids(root4)
        # Snapshot face: a failed snapshot read walks
        # no captured root, so it is relevant doubt on
        # the same terms, held set unwiped.
        snapshot_failures[0] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root4)
        assert grandchild4_pid in captured_pids(root4)
        # Unrelated face: an entry nobody supervises
        # failing stays 189B doubt for that entry only;
        # the scan still succeeds.
        fail_counts[os.getpid()] = 1
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root4)
        # Healed face: great-grandchild dead, the true
        # clean verdict lands -- doubt never wedges.
        os.kill(great_pid, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(great_pid), timeout_s=5.0)
        assert not SidecarSupervisor._process_group_alive(
            root)
        # Pre-signal face: the root's own entry fails
        # once inside the pre-signal capture; the
        # group signal still goes out and the in-group
        # grandchild dies with it.
        root2 = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "s = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)']);"
             "print(s.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        grandchild2_pid = int(
            root2.stdout.readline().split()[0])
        SidecarSupervisor._pin_root_identity(root2)
        fail_counts[root2.pid] = 1
        SidecarSupervisor._signal_process_group(
            root2, signal.SIGKILL)
        assert root2.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(grandchild2_pid),
            timeout_s=5.0)
        # Interruption face: a BaseException entry
        # failure is not doubt to swallow.
        root3 = subprocess.Popen(
            [sys.executable, "-c",
             "import time; time.sleep(60)"],
            start_new_session=True)
        interrupt_pids.add(root3.pid)
        with pytest.raises(KeyboardInterrupt):
            SidecarSupervisor \
                ._capture_descendants_best_effort(root3)
    finally:
        fail_counts.clear()
        interrupt_pids.clear()
        snapshot_failures[0] = 0
        monkeypatch.undo()
        for pid in (grandchild_pid, great_pid,
                    grandchild2_pid, grandchild4_pid):
            if pid is not None:
                with contextlib.suppress(
                        ProcessLookupError):
                    os.kill(pid, signal.SIGKILL)
        for proc in (root, root2, root3, root4):
            if proc is not None and proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_capture_root_doubt_never_adopts_reused_group(
        monkeypatch, tmp_path):
    # 196B: 87B guarded group-member capture roots
    # (88B) with the pinned root identity, 194B made a
    # transient root stat failure doubt instead of
    # gone, and 195B made that doubt a scan failure --
    # but the scan still recorded what it measured,
    # and its reused-root check read the failed root
    # entry (parsed None, the same value as gone) as
    # not reused. A dead root whose pid an innocent
    # session leader had reused therefore adopted the
    # innocent leader's in-group child into the
    # captured set on the doubt pass; when the read
    # healed before the signal face, 187B withheld
    # the group signal yet the adopted innocent child
    # was signalled individually as a captured
    # descendant. Root identity doubt on a dead root
    # withholds group adoption exactly as proven
    # reuse does; the verdict already fails closed on
    # the 195B doubt and a healed cadence scan adopts
    # the group only once it is proven ours. A live
    # root holds its pid, so its group is ours by
    # construction and still captures on the doubt
    # pass. BaseException propagates.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    fail_pids: set[int] = set()
    interrupt_pids: set[int] = set()

    def flaky_stat(pid):
        if pid in interrupt_pids:
            raise KeyboardInterrupt(
                "injected capture root interruption")
        if pid in fail_pids:
            raise RuntimeError(
                "injected transient capture root failure")
        return real_stat(pid)

    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    root = subprocess.Popen(
        [sys.executable, "-c",
         "import os, subprocess, sys, time;"
         "g = subprocess.Popen([sys.executable, '-c',"
         " 'import time; time.sleep(60)'],"
         " start_new_session=True);"
         "open(os.path.join(sys.argv[1], 'g.pid'), 'w')"
         ".write(str(g.pid));"
         "time.sleep(60)", str(tmp_path)],
        start_new_session=True)
    innocent = None
    root2 = None
    grandchild_pid = None
    innocent_child_pid = None
    grandchild2_pid = None

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in SidecarSupervisor._descendant_snapshot(proc)}

    try:
        assert wait_until(
            lambda: (tmp_path / "g.pid").exists()
            and (tmp_path / "g.pid").stat().st_size > 0,
            timeout_s=5.0)
        grandchild_pid = int(
            (tmp_path / "g.pid").read_text(encoding="utf-8"))
        SidecarSupervisor._pin_root_identity(root)
        SidecarSupervisor._capture_descendants(root)
        assert grandchild_pid in captured_pids(root)
        root.kill()
        assert root.wait(timeout=5) == -signal.SIGKILL
        # Model the dead root pid reused by an innocent
        # session leader (87B terms), its in-group child
        # standing in the group the scan would adopt.
        time.sleep(0.1)
        innocent = subprocess.Popen(
            [sys.executable, "-c",
             "import os, subprocess, sys, time;"
             "k = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)']);"
             "open(os.path.join(sys.argv[1], 'k.pid'), 'w')"
             ".write(str(k.pid));"
             "time.sleep(60)", str(tmp_path)],
            start_new_session=True)
        assert wait_until(
            lambda: (tmp_path / "k.pid").exists()
            and (tmp_path / "k.pid").stat().st_size > 0,
            timeout_s=5.0)
        innocent_child_pid = int(
            (tmp_path / "k.pid").read_text(encoding="utf-8"))
        root.pid = innocent.pid
        # Doubt pass: the dead root entry fails, so the
        # scan reports relevant doubt (195B) and must
        # not adopt the possibly innocent group, while
        # our held grandchild stays captured.
        fail_pids.add(root.pid)
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert innocent_child_pid not in captured_pids(root), (
            "capture adopted a possibly innocent reused "
            f"group on root doubt: {captured_pids(root)}")
        assert grandchild_pid in captured_pids(root)
        fail_pids.discard(root.pid)
        # Interruption face: a BaseException root entry
        # failure is not doubt to swallow, and adopts
        # nothing on its way out.
        interrupt_pids.add(root.pid)
        with pytest.raises(KeyboardInterrupt):
            SidecarSupervisor \
                ._capture_descendants_best_effort(root)
        assert innocent_child_pid not in captured_pids(root)
        interrupt_pids.discard(root.pid)
        # Healed signal face: our grandchild is swept,
        # the innocent leader and child stay alive --
        # no adopted entry is signalled individually.
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(grandchild_pid), timeout_s=5.0)
        assert not pid_dead(innocent.pid)
        assert not pid_dead(innocent_child_pid), (
            "signal killed the innocent reused-group child")
        # Live-root face: the root holds its pid, so
        # its group is ours and the in-group grandchild
        # still captures on the root-doubt pass; the
        # pre-signal face then sweeps both.
        root2 = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "g = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)']);"
             "print(g.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        grandchild2_pid = int(
            root2.stdout.readline().split()[0])
        SidecarSupervisor._pin_root_identity(root2)
        fail_pids.add(root2.pid)
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        assert grandchild2_pid in captured_pids(root2)
        fail_pids.discard(root2.pid)
        SidecarSupervisor._signal_process_group(
            root2, signal.SIGKILL)
        assert root2.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(grandchild2_pid), timeout_s=5.0)
    finally:
        fail_pids.clear()
        interrupt_pids.clear()
        monkeypatch.undo()
        for pid in (grandchild_pid, innocent_child_pid,
                    grandchild2_pid):
            if pid is not None:
                with contextlib.suppress(ProcessLookupError):
                    os.kill(pid, signal.SIGKILL)
        for proc in (root2, innocent):
            if proc is not None and proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        if root.poll() is None:
            root.kill()
            root.wait(timeout=5)


def test_capture_prune_never_drops_concurrently_captured(
        monkeypatch, tmp_path):
    # 197B: 192B/195B guarded the capture scan's
    # snapshot read and made its relevant doubt a
    # scan failure, and 196B withheld group adoption
    # on root doubt -- but the scan still read its
    # snapshot after enumerating /proc and pruned
    # the held set against that enumeration. Capture
    # runs concurrently (cadence loop, verdict
    # refresh, pre-signal face), so a setsid
    # descendant spawned after this scan enumerated
    # and captured by a concurrent scan was absent
    # from this scan's entries and pruned as proven
    # dead; the verdict then read clean beside the
    # live descendant, owned by nobody. Absence (or
    # an identity mismatch read before the spawn)
    # proves death only for entries held before the
    # enumeration: one snapshot, read first, is the
    # single authority for the captured-root walk,
    # the relevant-doubt judgement and prune
    # eligibility, entries captured after it are
    # never pruned by this pass, and a failed
    # snapshot read prunes nothing and reports the
    # 195B doubt. Entries held before the scan that
    # it proves dead still prune. BaseException
    # propagates.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_listdir = os.listdir
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    armed = [False]
    watched = [None]
    snapshot_failures = [0]
    snapshot_interrupt = [False]
    root = subprocess.Popen(
        [sys.executable, "-c",
         "import os, subprocess, sys, time;"
         "g = subprocess.Popen([sys.executable, '-c',"
         " 'import time; time.sleep(60)'],"
         " start_new_session=True);"
         "open(os.path.join(sys.argv[1], 'g.pid'), 'w')"
         ".write(str(g.pid));"
         "exec(\"while not os.path.exists(os.path.join("
         "sys.argv[1], 'spawn')):\\n time.sleep(0.01)\");"
         "h = subprocess.Popen([sys.executable, '-c',"
         " 'import time; time.sleep(60)'],"
         " start_new_session=True);"
         "open(os.path.join(sys.argv[1], 'h.pid'), 'w')"
         ".write(str(h.pid));"
         "time.sleep(60)", str(tmp_path)],
        start_new_session=True)
    root2 = None
    root3 = None
    innocent = None
    grandchild_pid = None
    late_pid = None
    grandchild2_pid = None
    grandchild3_pid = None

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    def flaky_listdir(path="."):
        if path == "/proc" and armed[0]:
            armed[0] = False
            entries = real_listdir(path)
            # This scan has enumerated; only now does
            # the root spawn its second setsid
            # descendant, and a concurrent capture
            # scan records it while this scan still
            # holds its stale enumeration.
            (tmp_path / "spawn").touch()
            assert wait_until(
                lambda: (tmp_path / "h.pid").exists()
                and (tmp_path / "h.pid").stat().st_size > 0,
                timeout_s=5.0)
            SidecarSupervisor._capture_descendants(root)
            assert int((tmp_path / "h.pid").read_text(
                encoding="utf-8")) in captured_pids(root)
            return entries
        return real_listdir(path)

    def flaky_snapshot(cls, proc):
        if proc is watched[0] and snapshot_interrupt[0]:
            snapshot_interrupt[0] = False
            raise KeyboardInterrupt(
                "injected snapshot interruption")
        if proc is watched[0] \
                and snapshot_failures[0] > 0:
            snapshot_failures[0] -= 1
            raise RuntimeError(
                "injected transient snapshot failure")
        return real_snapshot(cls, proc)

    monkeypatch.setattr(os, "listdir", flaky_listdir)
    monkeypatch.setattr(
        SidecarSupervisor, "_descendant_snapshot",
        classmethod(flaky_snapshot))
    try:
        assert wait_until(
            lambda: (tmp_path / "g.pid").exists()
            and (tmp_path / "g.pid").stat().st_size > 0,
            timeout_s=5.0)
        grandchild_pid = int(
            (tmp_path / "g.pid").read_text(
                encoding="utf-8"))
        SidecarSupervisor._pin_root_identity(root)
        SidecarSupervisor._capture_descendants(root)
        assert grandchild_pid in captured_pids(root)
        # Concurrent-capture face: the late descendant
        # is captured after this scan enumerated, so
        # this scan's stale entries prove nothing
        # about it and must not prune it.
        armed[0] = True
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        late_pid = int(
            (tmp_path / "h.pid").read_text(
                encoding="utf-8"))
        assert late_pid in captured_pids(root), (
            "capture pruned a concurrently captured "
            f"descendant: {captured_pids(root)}")
        assert grandchild_pid in captured_pids(root)
        # Verdict / signal face: root and first
        # grandchild die, the late descendant keeps
        # the verdict standing and the signal sweep
        # reaches it individually; an innocent
        # bystander is never touched.
        innocent = subprocess.Popen(
            [sys.executable, "-c",
             "import time; time.sleep(60)"],
            start_new_session=True)
        os.kill(grandchild_pid, signal.SIGKILL)
        root.kill()
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(grandchild_pid),
            timeout_s=5.0)
        assert SidecarSupervisor._process_group_alive(
            root) is True
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(late_pid), timeout_s=5.0)
        assert not pid_dead(innocent.pid)
        # Prune face: an entry held before the scan
        # that the scan proves dead still prunes, and
        # the true clean verdict lands.
        root2 = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "s = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)'],"
             " start_new_session=True);"
             "print(s.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        grandchild2_pid = int(
            root2.stdout.readline().split()[0])
        SidecarSupervisor._pin_root_identity(root2)
        SidecarSupervisor._capture_descendants(root2)
        assert grandchild2_pid in captured_pids(root2)
        os.kill(grandchild2_pid, signal.SIGKILL)
        root2.kill()
        assert root2.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(grandchild2_pid),
            timeout_s=5.0)
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        assert grandchild2_pid not in captured_pids(root2)
        assert not SidecarSupervisor._process_group_alive(
            root2)
        # Snapshot-doubt face: a failed snapshot read
        # prunes nothing -- the dead held entry stays
        # until a healed scan proves it -- and the
        # scan reports the doubt instead of success.
        root3 = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "s = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)'],"
             " start_new_session=True);"
             "print(s.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        grandchild3_pid = int(
            root3.stdout.readline().split()[0])
        watched[0] = root3
        SidecarSupervisor._pin_root_identity(root3)
        SidecarSupervisor._capture_descendants(root3)
        assert grandchild3_pid in captured_pids(root3)
        os.kill(grandchild3_pid, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(grandchild3_pid),
            timeout_s=5.0)
        snapshot_failures[0] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert grandchild3_pid in captured_pids(root3), (
            "snapshot doubt pruned the held set it "
            "could not enumerate")
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert grandchild3_pid not in captured_pids(root3)
        # Interruption face: a BaseException snapshot
        # failure is not doubt to swallow.
        snapshot_interrupt[0] = True
        with pytest.raises(KeyboardInterrupt):
            SidecarSupervisor \
                ._capture_descendants_best_effort(root3)
    finally:
        armed[0] = False
        snapshot_failures[0] = 0
        snapshot_interrupt[0] = False
        monkeypatch.undo()
        for pid in (grandchild_pid, late_pid,
                    grandchild2_pid, grandchild3_pid):
            if pid is not None:
                with contextlib.suppress(
                        ProcessLookupError):
                    os.kill(pid, signal.SIGKILL)
        for proc in (root, root2, root3, innocent):
            if proc is not None and proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)



def test_capture_uncaptured_entry_doubt_not_success(
        monkeypatch, tmp_path):
    # 198B: 195B made the capture scan's relevant
    # doubt a scan failure, but only for the root, a
    # captured entry, or the snapshot read. An
    # uncaptured intermediate descendant whose entry
    # transiently failed was neither walked nor
    # recorded -- its setsid child, scanned with a
    # ppid pointing at the failed entry, was never
    # reached -- yet the scan reported success, so
    # the verdict refresh gate proceeded and the
    # pre-signal sweep signalled past the subtree;
    # once the intermediate died and the child
    # reparented, no scan could find it and the
    # verdict read clean beside the live descendant,
    # owned by nobody. A failed entry is relevant
    # doubt unless the scan proves it outside the
    # tree: this process itself and the ancestors of
    # the root / captured entries cannot be our
    # descendants, and their failure stays 189B
    # doubt for that entry only. Everything else
    # fails closed on the 195B terms -- best-effort
    # reports False, what was measured is recorded,
    # the held set is not wiped, a healed cadence
    # scan captures the subtree, and the pre-signal
    # face still signals. BaseException propagates.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    fail_counts: dict[int, int] = {}
    interrupt_pids: set[int] = set()

    def flaky_stat(pid):
        if pid in interrupt_pids:
            raise KeyboardInterrupt(
                "injected capture entry interruption")
        if fail_counts.get(pid, 0) > 0:
            fail_counts[pid] -= 1
            raise RuntimeError(
                "injected transient capture entry failure")
        return real_stat(pid)

    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    leaf_code = "import time; time.sleep(60)"
    a_code = (
        "import os, subprocess, sys, time;"
        "b = subprocess.Popen([sys.executable, '-c',"
        " 'import time; time.sleep(60)'],"
        " start_new_session=True);"
        "open(os.path.join(sys.argv[1], 'b.pid'), 'w')"
        ".write(str(b.pid));"
        "time.sleep(60)")
    g_code = (
        "import os, subprocess, sys, time;"
        "a = subprocess.Popen([sys.executable, '-c',"
        " sys.argv[2], sys.argv[1]],"
        " start_new_session=True);"
        "open(os.path.join(sys.argv[1], 'a.pid'), 'w')"
        ".write(str(a.pid));"
        "time.sleep(60)")
    root = subprocess.Popen(
        [sys.executable, "-c",
         "import os, subprocess, sys, time;"
         "g = subprocess.Popen([sys.executable, '-c',"
         " sys.argv[2], sys.argv[1], sys.argv[3]],"
         " start_new_session=True);"
         "open(os.path.join(sys.argv[1], 'g.pid'), 'w')"
         ".write(str(g.pid));"
         "time.sleep(60)",
         str(tmp_path), g_code, a_code],
        start_new_session=True)
    root2 = None
    root3 = None
    root4 = None
    g_pid = a_pid = b_pid = None
    leaf_pid = member_pid = None

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    def spawn_leaf_root():
        proc = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "s = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)'],"
             " start_new_session=True);"
             "print(s.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        return proc, int(proc.stdout.readline().split()[0])

    try:
        assert wait_until(
            lambda: all(
                (tmp_path / name).exists()
                and (tmp_path / name).stat().st_size > 0
                for name in ("g.pid", "a.pid", "b.pid")),
            timeout_s=5.0)
        g_pid = int((tmp_path / "g.pid").read_text(
            encoding="utf-8"))
        a_pid = int((tmp_path / "a.pid").read_text(
            encoding="utf-8"))
        b_pid = int((tmp_path / "b.pid").read_text(
            encoding="utf-8"))
        SidecarSupervisor._pin_root_identity(root)
        SidecarSupervisor._capture_descendants(root)
        assert {g_pid, a_pid, b_pid} <= captured_pids(root)
        # Model the intermediate and its child spawned
        # after the last capture: only the grandchild
        # stands in the held set.
        root._descendants = {
            entry
            for entry in real_snapshot(
                SidecarSupervisor, root)
            if entry[0] == g_pid}
        root.kill()
        assert root.wait(timeout=5) == -signal.SIGKILL
        # Intermediate face: the uncaptured
        # intermediate's entry fails once; its subtree
        # is unmeasured, so the scan must report
        # relevant doubt instead of success, keep the
        # held grandchild, and capture nothing of the
        # subtree it could not walk.
        fail_counts[a_pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root), (
                "capture reported success over an "
                "unmeasured uncaptured subtree")
        assert g_pid in captured_pids(root)
        assert b_pid not in captured_pids(root)
        # Healed face: the cadence rescan captures the
        # whole subtree, the verdict stands, and the
        # signal sweep reaches every descendant.
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert {g_pid, a_pid, b_pid} <= captured_pids(root)
        assert SidecarSupervisor._process_group_alive(
            root) is True
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert wait_until(
            lambda: all(
                pid_dead(pid)
                for pid in (g_pid, a_pid, b_pid)),
            timeout_s=5.0)
        assert not SidecarSupervisor._process_group_alive(
            root)
        # Leaf face: an uncaptured setsid leaf whose
        # entry fails is the same doubt -- it is not
        # recorded and the group sweep cannot see it.
        root2, leaf_pid = spawn_leaf_root()
        SidecarSupervisor._pin_root_identity(root2)
        fail_counts[leaf_pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root2), (
                "capture reported success over an "
                "unrecorded setsid leaf")
        assert leaf_pid not in captured_pids(root2)
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        assert leaf_pid in captured_pids(root2)
        SidecarSupervisor._signal_process_group(
            root2, signal.SIGKILL)
        assert root2.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(leaf_pid), timeout_s=5.0)
        # Proven-outside face: this process and its
        # parent are ancestors of the root, never our
        # descendants; their entry failure stays 189B
        # doubt for that entry only and the scan still
        # succeeds with the tree captured.
        root3, member_pid = spawn_leaf_root()
        SidecarSupervisor._pin_root_identity(root3)
        fail_counts[os.getpid()] = 1
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert member_pid in captured_pids(root3)
        parent_pid = real_stat(os.getpid())[1]
        if parent_pid > 0:
            fail_counts[parent_pid] = 1
            assert SidecarSupervisor \
                ._capture_descendants_best_effort(root3)
            assert member_pid in captured_pids(root3)
        SidecarSupervisor._signal_process_group(
            root3, signal.SIGKILL)
        assert root3.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(member_pid), timeout_s=5.0)
        # Interruption face: a BaseException entry
        # failure is not doubt to swallow.
        root4 = subprocess.Popen(
            [sys.executable, "-c", leaf_code],
            start_new_session=True)
        interrupt_pids.add(root4.pid)
        with pytest.raises(KeyboardInterrupt):
            SidecarSupervisor \
                ._capture_descendants_best_effort(root4)
    finally:
        fail_counts.clear()
        interrupt_pids.clear()
        monkeypatch.undo()
        for pid in (g_pid, a_pid, b_pid,
                    leaf_pid, member_pid):
            if pid is not None:
                with contextlib.suppress(
                        ProcessLookupError):
                    os.kill(pid, signal.SIGKILL)
        for proc in (root, root2, root3, root4):
            if proc is not None and proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_capture_enumeration_absence_not_prune_proof(
        monkeypatch, tmp_path):
    # 199B: 193B made a failed /proc enumeration a
    # scan failure and 197B/198B guarded prune
    # eligibility and entry doubt, but a held captured
    # entry merely absent from one enumeration was
    # still pruned as proven dead and the scan
    # reported success. Absence from a transiently
    # partial enumeration is not death: the captured
    # setsid grandchild was dropped from the held
    # set, its subtree went unmeasured that pass, and
    # once the rest of the tree died the verdict read
    # clean beside the live grandchild, owned by
    # nobody. A direct identity read is the death
    # proof: gone, zombie or starttime mismatch
    # still prunes, a live same-identity entry is
    # retained and the pass reports relevant doubt
    # (195B terms), and a failed direct read retains
    # on the same doubt. An unrelated entry's absence
    # stays no doubt at all. BaseException propagates.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    real_listdir = os.listdir
    omit_counts: dict[int, int] = {}
    interrupt_omit: set[int] = set()

    def flaky_listdir(path="."):
        entries = real_listdir(path)
        if path != "/proc":
            return entries
        kept = []
        for entry in entries:
            if entry.isdigit():
                pid = int(entry)
                if pid in interrupt_omit:
                    raise KeyboardInterrupt(
                        "injected enumeration interruption")
                if omit_counts.get(pid, 0) > 0:
                    omit_counts[pid] -= 1
                    continue
            kept.append(entry)
        return kept

    monkeypatch.setattr(os, "listdir", flaky_listdir)
    root = subprocess.Popen(
        [sys.executable, "-c",
         "import os, subprocess, sys, time;"
         "g = subprocess.Popen([sys.executable, '-c',"
         " sys.argv[2], sys.argv[1]],"
         " start_new_session=True);"
         "open(os.path.join(sys.argv[1], 'g.pid'), 'w')"
         ".write(str(g.pid));"
         "time.sleep(60)",
         str(tmp_path),
         "import os, subprocess, sys, time;"
         "a = subprocess.Popen([sys.executable, '-c',"
         " 'import time; time.sleep(60)'],"
         " start_new_session=True);"
         "open(os.path.join(sys.argv[1], 'a.pid'), 'w')"
         ".write(str(a.pid));"
         "time.sleep(60)"],
        start_new_session=True)
    root2 = None
    g_pid = a_pid = member_pid = None

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    try:
        assert wait_until(
            lambda: all(
                (tmp_path / name).exists()
                and (tmp_path / name).stat().st_size > 0
                for name in ("g.pid", "a.pid")),
            timeout_s=15.0)
        g_pid = int((tmp_path / "g.pid").read_text(
            encoding="utf-8"))
        a_pid = int((tmp_path / "a.pid").read_text(
            encoding="utf-8"))
        SidecarSupervisor._pin_root_identity(root)
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert {g_pid, a_pid} <= captured_pids(root)
        root.kill()
        assert root.wait(timeout=5) == -signal.SIGKILL
        # Absence face: one enumeration omits the live
        # captured grandchild; it must be retained on
        # direct identity proof and the pass must
        # report doubt, never prune-and-succeed.
        omit_counts[g_pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root), (
                "capture pruned a live captured "
                "descendant on enumeration absence "
                "and reported success")
        assert {g_pid, a_pid} <= captured_pids(root)
        # Healed face: the cadence rescan measures the
        # whole tree, the verdict stands, and the
        # signal sweep reaches every descendant.
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert {g_pid, a_pid} <= captured_pids(root)
        assert SidecarSupervisor._process_group_alive(
            root) is True
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert wait_until(
            lambda: all(
                pid_dead(pid) for pid in (g_pid, a_pid)),
            timeout_s=15.0)
        # Proven-dead face: once both are dead, a scan
        # still prunes them and the verdict reads the
        # true clean -- retention is doubt-only, never
        # a wedge.
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert not ({g_pid, a_pid} & captured_pids(root))
        assert not SidecarSupervisor._process_group_alive(
            root)
        # Unrelated-absence face: omitting this process
        # itself from one enumeration is no doubt; the
        # tree still captures and the scan succeeds.
        root2 = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "s = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)'],"
             " start_new_session=True);"
             "print(s.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        member_pid = int(
            root2.stdout.readline().split()[0])
        SidecarSupervisor._pin_root_identity(root2)
        omit_counts[os.getpid()] = 1
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        assert member_pid in captured_pids(root2)
        SidecarSupervisor._signal_process_group(
            root2, signal.SIGKILL)
        assert root2.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(member_pid), timeout_s=15.0)
        # Interruption face: a BaseException during
        # enumeration is not doubt to swallow.
        interrupt_omit.add(os.getpid())
        with pytest.raises(KeyboardInterrupt):
            SidecarSupervisor \
                ._capture_descendants_best_effort(root2)
    finally:
        omit_counts.clear()
        interrupt_omit.clear()
        monkeypatch.undo()
        for pid in (g_pid, a_pid, member_pid):
            if pid is not None:
                with contextlib.suppress(
                        ProcessLookupError):
                    os.kill(pid, signal.SIGKILL)
        for proc in (root, root2):
            if proc is not None and proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_capture_captured_ancestor_doubt_not_success(
        monkeypatch, tmp_path):
    # 200B: 198B exempted every ancestor of a
    # captured entry as proven outside the tree, but
    # an ancestor can be an uncaptured intermediate
    # descendant below the root. When the
    # intermediate's entry transiently failed, group
    # adoption (88B) still captured its in-group
    # child while its setsid child's subtree went
    # unmeasured; the first scan correctly reported
    # doubt, but on the next scan the still-failing
    # intermediate was exempt as the captured child's
    # ancestor and the scan reported success, so the
    # verdict refresh gate proceeded and the
    # pre-signal sweep signalled past the setsid
    # subtree; once the intermediate died and the
    # setsid child reparented, no scan could find it
    # and the verdict read clean beside the live
    # descendant, owned by nobody. Only this process,
    # pid 1 and the root's strict ancestors (including
    # ancestors above the root reached through a
    # captured chain) are proven outside; an ancestor
    # at or below the root is relevant doubt on the
    # 195B/198B terms -- best-effort reports False,
    # what was measured is recorded, the held set is
    # not wiped, a healed cadence scan captures the
    # whole subtree, and the pre-signal face still
    # signals. BaseException propagates.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    fail_counts: dict[int, int] = {}
    interrupt_pids: set[int] = set()

    def flaky_stat(pid):
        if pid in interrupt_pids:
            raise KeyboardInterrupt(
                "injected capture entry interruption")
        if fail_counts.get(pid, 0) > 0:
            fail_counts[pid] -= 1
            raise RuntimeError(
                "injected transient capture entry failure")
        return real_stat(pid)

    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    a_code = (
        "import os, subprocess, sys, time;"
        "b = subprocess.Popen([sys.executable, '-c',"
        " 'import time; time.sleep(60)']);"
        "c = subprocess.Popen([sys.executable, '-c',"
        " 'import time; time.sleep(60)'],"
        " start_new_session=True);"
        "open(os.path.join(sys.argv[1], 'b.pid'), 'w')"
        ".write(str(b.pid));"
        "open(os.path.join(sys.argv[1], 'c.pid'), 'w')"
        ".write(str(c.pid));"
        "time.sleep(60)")
    root = subprocess.Popen(
        [sys.executable, "-c",
         "import os, subprocess, sys, time;"
         "a = subprocess.Popen([sys.executable, '-c',"
         " sys.argv[2], sys.argv[1]]);"
         "open(os.path.join(sys.argv[1], 'a.pid'), 'w')"
         ".write(str(a.pid));"
         "time.sleep(60)",
         str(tmp_path), a_code],
        start_new_session=True)
    root2 = None
    root3 = None
    a_pid = b_pid = c_pid = member_pid = None

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    try:
        assert wait_until(
            lambda: all(
                (tmp_path / name).exists()
                and (tmp_path / name).stat().st_size > 0
                for name in ("a.pid", "b.pid", "c.pid")),
            timeout_s=15.0)
        a_pid = int((tmp_path / "a.pid").read_text(
            encoding="utf-8"))
        b_pid = int((tmp_path / "b.pid").read_text(
            encoding="utf-8"))
        c_pid = int((tmp_path / "c.pid").read_text(
            encoding="utf-8"))
        SidecarSupervisor._pin_root_identity(root)
        # First failing scan: the intermediate is
        # relevant doubt (198B), group adoption still
        # captures its in-group child, and the setsid
        # child stays unmeasured.
        fail_counts[a_pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert b_pid in captured_pids(root)
        assert a_pid not in captured_pids(root)
        assert c_pid not in captured_pids(root)
        # Second failing scan: the intermediate is now
        # an ancestor of a captured entry, but it sits
        # below the root and its setsid subtree is
        # still unmeasured, so the scan must keep
        # reporting doubt instead of healing into
        # success on the exemption.
        fail_counts[a_pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root), (
                "capture reported success over an "
                "unmeasured subtree below a captured "
                "entry's uncaptured ancestor")
        assert b_pid in captured_pids(root)
        assert c_pid not in captured_pids(root)
        # Healed face: the cadence rescan captures the
        # whole subtree, the verdict stands, and the
        # signal sweep reaches every descendant.
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert {a_pid, b_pid, c_pid} <= captured_pids(root)
        assert SidecarSupervisor._process_group_alive(
            root) is True
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: all(
                pid_dead(pid)
                for pid in (a_pid, b_pid, c_pid)),
            timeout_s=15.0)
        assert not SidecarSupervisor._process_group_alive(
            root)
        # Proven-outside face: this process and its
        # parent are strict ancestors of the root (and
        # ancestors above the root of the captured
        # leaf), never our descendants; their entry
        # failure stays 189B doubt for that entry only
        # and the scan still succeeds.
        root2 = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "s = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)'],"
             " start_new_session=True);"
             "print(s.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        member_pid = int(
            root2.stdout.readline().split()[0])
        SidecarSupervisor._pin_root_identity(root2)
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        assert member_pid in captured_pids(root2)
        fail_counts[os.getpid()] = 1
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        assert member_pid in captured_pids(root2)
        parent_pid = real_stat(os.getpid())[1]
        if parent_pid > 0:
            fail_counts[parent_pid] = 1
            assert SidecarSupervisor \
                ._capture_descendants_best_effort(root2)
            assert member_pid in captured_pids(root2)
        SidecarSupervisor._signal_process_group(
            root2, signal.SIGKILL)
        assert root2.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(member_pid), timeout_s=15.0)
        # Interruption face: a BaseException entry
        # failure is not doubt to swallow.
        root3 = subprocess.Popen(
            [sys.executable, "-c",
             "import time; time.sleep(60)"],
            start_new_session=True)
        interrupt_pids.add(root3.pid)
        with pytest.raises(KeyboardInterrupt):
            SidecarSupervisor \
                ._capture_descendants_best_effort(root3)
    finally:
        fail_counts.clear()
        interrupt_pids.clear()
        monkeypatch.undo()
        for pid in (a_pid, b_pid, c_pid, member_pid):
            if pid is not None:
                with contextlib.suppress(
                        ProcessLookupError):
                    os.kill(pid, signal.SIGKILL)
        for proc in (root, root2, root3):
            if proc is not None and proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_capture_root_enumeration_absence_not_adoption_proof(
        monkeypatch, tmp_path):
    # 201B: 196B withheld group adoption on a failed
    # dead-root entry and 199B made a captured entry's
    # enumeration absence direct-read proof, but the
    # root's own enumeration absence still read as
    # gone: root_parsed None is the same value as an
    # unclaimed number, so a transiently partial
    # enumeration that omitted an innocent leader who
    # had reused the dead root's pid adopted the
    # leader's in-group child and reported success --
    # the 196B mis-kill through absence instead of
    # entry failure, since the healed signal face
    # withholds the group signal yet signals the
    # adopted child individually. Root absence is
    # direct-read proof on the 199B terms: a present
    # entry proves the enumeration partial (relevant
    # doubt, 195B terms) and judges reuse by the
    # pinned identity, a failed direct read withholds
    # adoption on the 196B terms, and only a proven
    # gone root keeps the 87B/88B orphan-group
    # adoption with no doubt. A live root omitted by
    # the partial enumeration still captures its
    # measured tree on the doubt pass. BaseException
    # propagates.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_listdir = os.listdir
    omit_counts: dict[int, int] = {}
    fail_pids: set[int] = set()
    interrupt_pids: set[int] = set()

    def flaky_listdir(path="."):
        entries = real_listdir(path)
        if path != "/proc":
            return entries
        kept = []
        for entry in entries:
            if entry.isdigit() \
                    and omit_counts.get(int(entry), 0) > 0:
                omit_counts[int(entry)] -= 1
                continue
            kept.append(entry)
        return kept

    def flaky_stat(pid):
        if pid in interrupt_pids:
            raise KeyboardInterrupt(
                "injected capture root absence interruption")
        if pid in fail_pids:
            raise RuntimeError(
                "injected transient capture root absence "
                "failure")
        return real_stat(pid)

    monkeypatch.setattr(os, "listdir", flaky_listdir)
    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    root = subprocess.Popen(
        [sys.executable, "-c",
         "import os, subprocess, sys, time;"
         "g = subprocess.Popen([sys.executable, '-c',"
         " 'import time; time.sleep(60)'],"
         " start_new_session=True);"
         "open(os.path.join(sys.argv[1], 'g.pid'), 'w')"
         ".write(str(g.pid));"
         "time.sleep(60)", str(tmp_path)],
        start_new_session=True)
    innocent = None
    root2 = None
    root3 = None
    grandchild_pid = None
    innocent_child_pid = None
    grandchild2_pid = None
    grandchild3_pid = None

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in SidecarSupervisor._descendant_snapshot(proc)}

    try:
        assert wait_until(
            lambda: (tmp_path / "g.pid").exists()
            and (tmp_path / "g.pid").stat().st_size > 0,
            timeout_s=15.0)
        grandchild_pid = int(
            (tmp_path / "g.pid").read_text(encoding="utf-8"))
        SidecarSupervisor._pin_root_identity(root)
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert grandchild_pid in captured_pids(root)
        root.kill()
        assert root.wait(timeout=5) == -signal.SIGKILL
        # Model the dead root pid reused by an innocent
        # session leader (87B terms), its in-group child
        # standing in the group the scan would adopt.
        innocent = subprocess.Popen(
            [sys.executable, "-c",
             "import os, subprocess, sys, time;"
             "k = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)']);"
             "open(os.path.join(sys.argv[1], 'k.pid'), 'w')"
             ".write(str(k.pid));"
             "time.sleep(60)", str(tmp_path)],
            start_new_session=True)
        assert wait_until(
            lambda: (tmp_path / "k.pid").exists()
            and (tmp_path / "k.pid").stat().st_size > 0,
            timeout_s=15.0)
        innocent_child_pid = int(
            (tmp_path / "k.pid").read_text(encoding="utf-8"))
        root.pid = innocent.pid
        # Absence face: one enumeration omits the reused
        # root entry; the direct read proves the leader
        # present and reused, so the pass reports doubt
        # and adopts nothing of the innocent group,
        # while our held grandchild stays captured.
        omit_counts[root.pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root), (
                "capture reported success over a partial "
                "enumeration omitting the reused root")
        assert innocent_child_pid not in captured_pids(root), (
            "capture adopted the innocent reused group on "
            f"root enumeration absence: {captured_pids(root)}")
        assert grandchild_pid in captured_pids(root)
        # Failed-direct-read face: the root is omitted
        # and its direct identity read fails, so
        # adoption stays withheld on the 196B terms.
        omit_counts[root.pid] = 1
        fail_pids.add(root.pid)
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert innocent_child_pid not in captured_pids(root)
        assert grandchild_pid in captured_pids(root)
        fail_pids.discard(root.pid)
        # Interruption face: a BaseException direct read
        # is not doubt to swallow, and adopts nothing.
        omit_counts[root.pid] = 1
        interrupt_pids.add(root.pid)
        with pytest.raises(KeyboardInterrupt):
            SidecarSupervisor \
                ._capture_descendants_best_effort(root)
        assert innocent_child_pid not in captured_pids(root)
        interrupt_pids.discard(root.pid)
        # Healed face: the reused root is measured, the
        # scan succeeds without adopting the innocent
        # group, and the signal sweep reaches only our
        # grandchild.
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert innocent_child_pid not in captured_pids(root)
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(grandchild_pid), timeout_s=15.0)
        assert not pid_dead(innocent.pid)
        assert not pid_dead(innocent_child_pid), (
            "signal killed the innocent reused-group child")
        # Live-root face: the root holds its pid, so an
        # enumeration omitting it is partial-enumeration
        # doubt, but its measured in-group grandchild
        # still captures on the doubt pass and the
        # healed scan succeeds.
        root2 = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "g = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)']);"
             "print(g.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        grandchild2_pid = int(
            root2.stdout.readline().split()[0])
        SidecarSupervisor._pin_root_identity(root2)
        omit_counts[root2.pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root2), (
                "capture reported success over a partial "
                "enumeration omitting the live root")
        assert grandchild2_pid in captured_pids(root2)
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        SidecarSupervisor._signal_process_group(
            root2, signal.SIGKILL)
        assert root2.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(grandchild2_pid), timeout_s=15.0)
        # Proven-gone face: a dead root whose number is
        # unclaimed keeps the 88B orphan-group adoption
        # with no doubt -- absence explained by death
        # never wedges the verdict.
        root3 = subprocess.Popen(
            [sys.executable, "-c",
             "import os, subprocess, sys, time;"
             "g = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)']);"
             "open(os.path.join(sys.argv[1], 'g3.pid'), 'w')"
             ".write(str(g.pid))", str(tmp_path)],
            start_new_session=True)
        assert root3.wait(timeout=15) == 0
        grandchild3_pid = int(
            (tmp_path / "g3.pid").read_text(encoding="utf-8"))
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert grandchild3_pid in captured_pids(root3)
        SidecarSupervisor._signal_process_group(
            root3, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(grandchild3_pid), timeout_s=15.0)
    finally:
        omit_counts.clear()
        fail_pids.clear()
        interrupt_pids.clear()
        monkeypatch.undo()
        for pid in (grandchild_pid, innocent_child_pid,
                    grandchild2_pid, grandchild3_pid):
            if pid is not None:
                with contextlib.suppress(ProcessLookupError):
                    os.kill(pid, signal.SIGKILL)
        for proc in (root2, root3, innocent):
            if proc is not None and proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        if root.poll() is None:
            root.kill()
            root.wait(timeout=5)


def test_capture_absent_intermediate_parent_doubt_not_success(
        monkeypatch, tmp_path):
    # 202B: 200B made a failed uncaptured intermediate
    # relevant doubt and 199B/201B made a captured
    # entry's and the root's enumeration absence
    # direct-read proof, but an uncaptured intermediate
    # merely absent from one enumeration left no failed
    # entry at all: group adoption (88B) still captured
    # its in-group child while its setsid child scanned
    # with a ppid pointing at the absent intermediate,
    # was never reached, and the scan reported success,
    # so the verdict refresh gate proceeded and once
    # the intermediate died and the setsid child
    # reparented no scan could find it beside the false
    # clean. A live scanned entry whose ppid is absent
    # from the enumeration is partial-enumeration
    # evidence judged by direct reads up the ppid
    # chain: reaching the root, an identity-matched
    # captured entry or a proven-ours group member is
    # relevant doubt on the 195B terms, a failed or
    # gone ancestor read is unproven and fails closed
    # on the 198B broken-chain terms, and a chain
    # proven outside (this process, pid 1, the root's
    # strict ancestors, a proven-reused root) stays no
    # doubt at all. What was measured is still
    # recorded, nothing is adopted on the doubt pass,
    # and a healed cadence scan captures the whole
    # subtree. BaseException propagates.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    real_listdir = os.listdir
    omit_counts: dict[int, int] = {}
    fail_counts: dict[int, int] = {}
    interrupt_pids: set[int] = set()

    def flaky_listdir(path="."):
        entries = real_listdir(path)
        if path != "/proc":
            return entries
        kept = []
        for entry in entries:
            if entry.isdigit() \
                    and omit_counts.get(int(entry), 0) > 0:
                omit_counts[int(entry)] -= 1
                continue
            kept.append(entry)
        return kept

    def flaky_stat(pid):
        if pid in interrupt_pids:
            raise KeyboardInterrupt(
                "injected absent-parent interruption")
        if fail_counts.get(pid, 0) > 0:
            fail_counts[pid] -= 1
            raise RuntimeError(
                "injected transient absent-parent failure")
        return real_stat(pid)

    monkeypatch.setattr(os, "listdir", flaky_listdir)
    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    a_code = (
        "import os, subprocess, sys, time;"
        "b = subprocess.Popen([sys.executable, '-c',"
        " 'import time; time.sleep(60)']);"
        "c = subprocess.Popen([sys.executable, '-c',"
        " 'import time; time.sleep(60)'],"
        " start_new_session=True);"
        "open(os.path.join(sys.argv[1], 'b.pid'), 'w')"
        ".write(str(b.pid));"
        "open(os.path.join(sys.argv[1], 'c.pid'), 'w')"
        ".write(str(c.pid));"
        "time.sleep(60)")
    root = subprocess.Popen(
        [sys.executable, "-c",
         "import os, subprocess, sys, time;"
         "a = subprocess.Popen([sys.executable, '-c',"
         " sys.argv[2], sys.argv[1]]);"
         "open(os.path.join(sys.argv[1], 'a.pid'), 'w')"
         ".write(str(a.pid));"
         "time.sleep(60)",
         str(tmp_path), a_code],
        start_new_session=True)
    root2 = None
    unrelated = None
    a_pid = b_pid = c_pid = member_pid = None
    unrelated_child_pid = None

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    try:
        assert wait_until(
            lambda: all(
                (tmp_path / name).exists()
                and (tmp_path / name).stat().st_size > 0
                for name in ("a.pid", "b.pid", "c.pid")),
            timeout_s=15.0)
        a_pid = int((tmp_path / "a.pid").read_text(
            encoding="utf-8"))
        b_pid = int((tmp_path / "b.pid").read_text(
            encoding="utf-8"))
        c_pid = int((tmp_path / "c.pid").read_text(
            encoding="utf-8"))
        SidecarSupervisor._pin_root_identity(root)
        # Absence face: one enumeration omits the live
        # uncaptured intermediate; group adoption still
        # captures its in-group child, its setsid child
        # is reached by nobody, and the pass must report
        # doubt instead of success.
        omit_counts[a_pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root), (
                "capture reported success over a partial "
                "enumeration omitting an uncaptured "
                "intermediate whose setsid child went "
                "unmeasured")
        assert b_pid in captured_pids(root)
        assert a_pid not in captured_pids(root)
        assert c_pid not in captured_pids(root)
        # Failed-direct-read face: the intermediate is
        # omitted and its direct identity read fails, so
        # the absent-parent chain is unproven and the
        # pass still reports doubt, adopting nothing.
        omit_counts[a_pid] = 1
        fail_counts[a_pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert c_pid not in captured_pids(root)
        fail_counts.clear()
        # Interruption face: a BaseException direct read
        # is not doubt to swallow, and adopts nothing.
        omit_counts[a_pid] = 1
        interrupt_pids.add(a_pid)
        with pytest.raises(KeyboardInterrupt):
            SidecarSupervisor \
                ._capture_descendants_best_effort(root)
        assert c_pid not in captured_pids(root)
        interrupt_pids.clear()
        # Healed face: the cadence rescan captures the
        # whole subtree, the verdict stands, and the
        # signal sweep reaches every descendant.
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert {a_pid, b_pid, c_pid} <= captured_pids(root)
        assert SidecarSupervisor._process_group_alive(
            root) is True
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: all(
                pid_dead(pid)
                for pid in (a_pid, b_pid, c_pid)),
            timeout_s=15.0)
        assert not SidecarSupervisor._process_group_alive(
            root)
        # Unrelated absent-parent face: omitting an
        # unrelated parent whose child points at it is
        # proven outside by the chain to this process,
        # so the tree still captures and the scan
        # succeeds without adopting the unrelated child.
        root2 = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "s = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)'],"
             " start_new_session=True);"
             "print(s.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        member_pid = int(
            root2.stdout.readline().split()[0])
        unrelated = subprocess.Popen(
            [sys.executable, "-c",
             "import subprocess, sys, time;"
             "k = subprocess.Popen([sys.executable, '-c',"
             " 'import time; time.sleep(60)']);"
             "print(k.pid, flush=True);"
             "time.sleep(60)"],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        unrelated_child_pid = int(
            unrelated.stdout.readline().split()[0])
        SidecarSupervisor._pin_root_identity(root2)
        omit_counts[unrelated.pid] = 1
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        assert member_pid in captured_pids(root2)
        assert unrelated_child_pid not in captured_pids(root2)
        SidecarSupervisor._signal_process_group(
            root2, signal.SIGKILL)
        assert root2.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(member_pid), timeout_s=15.0)
    finally:
        omit_counts.clear()
        fail_counts.clear()
        interrupt_pids.clear()
        monkeypatch.undo()
        for pid in (a_pid, b_pid, c_pid, member_pid,
                    unrelated_child_pid):
            if pid is not None:
                with contextlib.suppress(
                        ProcessLookupError):
                    os.kill(pid, signal.SIGKILL)
        for proc in (root, root2, unrelated):
            if proc is not None and proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_capture_zombie_ancestor_still_roots_walk(
        monkeypatch, tmp_path):
    # 203B: 202B judged a live entry whose ppid was
    # absent from the enumeration, but a live setsid
    # descendant whose ppid pointed at a zombie
    # ancestor in the same scan was reached by nobody
    # and left no doubt at all: the pinned root read
    # zombie (it died during the scan, its setsid
    # child read before reparenting), a captured
    # grandchild read zombie, and an in-group member
    # read zombie were all excluded from rooting the
    # walk -- although the walk itself already walks
    # through zombie children -- so the scan reported
    # success, the verdict refresh gate proceeded,
    # and once the child reparented no scan could
    # find it beside the false clean. A zombie
    # ancestor proven ours (pinned root identity,
    # identity-matched captured entry, in-group
    # member under a root not proven reused) still
    # roots the walk without being recorded itself:
    # its scanned ppid children are ours by the same
    # chain the walk already trusts, and in a
    # consistent scan a zombie has no ppid children,
    # so nothing extra is adopted. An unrelated
    # zombie parent roots nothing and wedges nothing.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    real_listdir = os.listdir
    overrides: dict[int, object] = {}
    extra_pids: set[int] = set()

    def flaky_listdir(path="."):
        entries = real_listdir(path)
        if path != "/proc":
            return entries
        return entries + [
            str(pid) for pid in extra_pids
            if str(pid) not in entries]

    def flaky_stat(pid):
        parsed = real_stat(pid)
        override = overrides.get(pid)
        if override is None:
            return parsed
        if callable(override):
            return override(parsed)
        return override

    monkeypatch.setattr(os, "listdir", flaky_listdir)
    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    procs: list = []
    pids: list[int] = []

    def spawn(code, *args):
        proc = subprocess.Popen(
            [sys.executable, "-c", code, *args],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        procs.append(proc)
        return proc

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    try:
        # Zombie-root face: the root dies during the
        # scan and reads zombie with its pinned
        # identity, its setsid child still pointing at
        # it; the child must be captured, not left
        # beside a successful scan.
        root = spawn(
            "import subprocess, sys, time;"
            "g = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(g.pid, flush=True); time.sleep(60)")
        g_pid = int(root.stdout.readline().split()[0])
        pids.append(g_pid)
        SidecarSupervisor._pin_root_identity(root)
        pin = root._root_starttime
        assert pin is not None
        root.kill()
        root.wait(timeout=5)
        overrides[root.pid] = ("Z", os.getpid(), root.pid, pin)
        overrides[g_pid] = lambda parsed: (
            parsed[0], root.pid, parsed[2], parsed[3])
        extra_pids.add(root.pid)
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root), (
                "capture reported doubt over a zombie "
                "root whose setsid child it could walk")
        assert g_pid in captured_pids(root), (
            "capture reported success beside a live "
            "setsid child of a zombie root, captured "
            "by nobody")
        overrides.clear()
        extra_pids.clear()
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(g_pid), timeout_s=15.0)
        assert not SidecarSupervisor._process_group_alive(root)

        # Zombie captured-root face: a captured setsid
        # grandchild spawns its own setsid child after
        # the root dies, then reads zombie in the scan
        # that should discover the child through it.
        m_code = (
            "import os, subprocess, sys, time\n"
            "while not os.path.exists(sys.argv[1]):\n"
            "    time.sleep(0.02)\n"
            "s = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True)\n"
            "open(sys.argv[2], 'w').write(str(s.pid))\n"
            "time.sleep(60)")
        root2 = spawn(
            "import subprocess, sys, time;"
            "m = subprocess.Popen([sys.executable, '-c',"
            " sys.argv[3], sys.argv[1], sys.argv[2]],"
            " start_new_session=True);"
            "print(m.pid, flush=True); time.sleep(60)",
            str(tmp_path / "go"), str(tmp_path / "s.pid"),
            m_code)
        m_pid = int(root2.stdout.readline().split()[0])
        pids.append(m_pid)
        SidecarSupervisor._pin_root_identity(root2)
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        assert m_pid in captured_pids(root2)
        root2.kill()
        root2.wait(timeout=5)
        (tmp_path / "go").write_text("go", encoding="utf-8")
        assert wait_until(
            lambda: (tmp_path / "s.pid").exists()
            and (tmp_path / "s.pid").stat().st_size > 0,
            timeout_s=15.0)
        s_pid = int((tmp_path / "s.pid").read_text(
            encoding="utf-8"))
        pids.append(s_pid)
        overrides[m_pid] = lambda parsed: (
            "Z", parsed[1], parsed[2], parsed[3])
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        assert s_pid in captured_pids(root2), (
            "capture reported success beside a live "
            "setsid child of a zombie captured root, "
            "captured by nobody")
        assert m_pid not in captured_pids(root2)
        overrides.clear()
        assert SidecarSupervisor._process_group_alive(root2)
        SidecarSupervisor._signal_process_group(
            root2, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(s_pid), timeout_s=15.0)

        # Zombie group-member face: the dead root's
        # in-group grandchild reads zombie while its
        # setsid child still points at it; group
        # adoption must root the walk through it
        # without recording the zombie itself.
        root3 = spawn(
            "import subprocess, sys, time;"
            "g = subprocess.Popen([sys.executable, '-c',"
            " sys.argv[1]]);"
            "print(g.pid, flush=True); time.sleep(60)",
            "import subprocess, sys, time;"
            "s = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(s.pid, flush=True); time.sleep(60)")
        g3_pid = int(root3.stdout.readline().split()[0])
        s3_pid = int(root3.stdout.readline().split()[0])
        pids.extend([g3_pid, s3_pid])
        SidecarSupervisor._pin_root_identity(root3)
        root3.kill()
        root3.wait(timeout=5)
        overrides[g3_pid] = lambda parsed: (
            "Z", parsed[1], parsed[2], parsed[3])
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert s3_pid in captured_pids(root3), (
            "capture reported success beside a live "
            "setsid child of a zombie group member, "
            "captured by nobody")
        assert g3_pid not in captured_pids(root3)
        overrides.clear()
        SidecarSupervisor._signal_process_group(
            root3, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(g3_pid) and pid_dead(s3_pid),
            timeout_s=15.0)
        assert not SidecarSupervisor._process_group_alive(root3)

        # Unrelated zombie-parent face: a zombie parent
        # outside the tree roots nothing, adopts
        # nothing and wedges no verdict.
        root4 = spawn(
            "import subprocess, sys, time;"
            "s = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(s.pid, flush=True); time.sleep(60)")
        member_pid = int(root4.stdout.readline().split()[0])
        pids.append(member_pid)
        unrelated = spawn(
            "import subprocess, sys, time;"
            "k = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(k.pid, flush=True); time.sleep(60)")
        k_pid = int(unrelated.stdout.readline().split()[0])
        pids.append(k_pid)
        SidecarSupervisor._pin_root_identity(root4)
        overrides[unrelated.pid] = lambda parsed: (
            "Z", parsed[1], parsed[2], parsed[3])
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root4)
        assert member_pid in captured_pids(root4)
        assert k_pid not in captured_pids(root4)
        assert unrelated.pid not in captured_pids(root4)
        overrides.clear()
        SidecarSupervisor._signal_process_group(
            root4, signal.SIGKILL)
        assert root4.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(member_pid), timeout_s=15.0)
    finally:
        overrides.clear()
        extra_pids.clear()
        monkeypatch.undo()
        for pid in pids:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_capture_gone_or_zombie_intermediate_parent_doubt(
        monkeypatch, tmp_path):
    # 204B: 202B judged a live entry whose ppid was
    # absent from the enumeration and 203B rooted the
    # walk at a zombie ancestor proven ours, but a
    # live setsid descendant whose ppid pointed at an
    # intermediate parent enumerated in the same scan
    # yet gone at its stat read (scanned None, no
    # failed entry) or zombie without being the root,
    # a captured entry or a group member was reached
    # by nobody and left no doubt at all: the
    # absent-parent judgement skipped every ppid
    # merely present in the scanned map, so the scan
    # reported success, the verdict refresh gate
    # proceeded, and once the descendant reparented
    # no scan could find it beside the false clean.
    # A scanned parent proves the walk reached the
    # child only while it is live; a gone or zombie
    # parent is judged up the ppid chain on the 202B
    # terms -- reaching the root or an unproven
    # ancestor is relevant doubt, a chain proven
    # outside stays no doubt -- and nothing is
    # adopted on the doubt pass, so an unrelated
    # parent dying mid-scan doubts one pass without
    # being signalled and the healed cadence scan
    # measures the tree again.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    overrides: dict[int, object] = {}

    def flaky_stat(pid):
        parsed = real_stat(pid)
        override = overrides.get(pid)
        if override is None:
            return parsed
        if callable(override):
            return override(parsed)
        return override

    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    procs: list = []
    pids: list[int] = []

    def spawn(code, *args):
        proc = subprocess.Popen(
            [sys.executable, "-c", code, *args],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        procs.append(proc)
        return proc

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    try:
        # Gone-intermediate face: the uncaptured
        # in-group intermediate is enumerated but gone
        # at its stat read; group adoption still
        # captures its in-group child, its setsid
        # child is reached by nobody, and the pass
        # must report doubt instead of success.
        a_code = (
            "import subprocess, sys, time;"
            "b = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "c = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)']);"
            "print(b.pid, c.pid, flush=True);"
            "time.sleep(60)")
        root = spawn(
            "import subprocess, sys, time;"
            "a = subprocess.Popen([sys.executable, '-c',"
            " sys.argv[1]], stdout=subprocess.PIPE,"
            " text=True);"
            "print(a.pid, flush=True);"
            "print(a.stdout.readline(), flush=True);"
            "time.sleep(60)", a_code)
        a_pid = int(root.stdout.readline().split()[0])
        b_pid, c_pid = (
            int(word)
            for word in root.stdout.readline().split())
        pids.extend([a_pid, b_pid, c_pid])
        SidecarSupervisor._pin_root_identity(root)
        overrides[a_pid] = lambda parsed: None
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root), (
                "capture reported success over an "
                "enumerated-but-gone intermediate whose "
                "setsid child went unmeasured")
        assert c_pid in captured_pids(root)
        assert a_pid not in captured_pids(root)
        assert b_pid not in captured_pids(root)
        # Healed face: the cadence rescan captures the
        # whole subtree and the signal sweep reaches
        # every descendant.
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert {a_pid, b_pid, c_pid} <= captured_pids(root)
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: all(
                pid_dead(pid)
                for pid in (a_pid, b_pid, c_pid)),
            timeout_s=15.0)
        assert not SidecarSupervisor._process_group_alive(root)

        # Zombie-intermediate face: an uncaptured
        # setsid intermediate reads zombie under the
        # dead root while its setsid child still
        # points at it; it roots no walk (not root,
        # captured or group member), so the pass must
        # report doubt and adopt nothing.
        m_code = (
            "import subprocess, sys, time;"
            "s = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(s.pid, flush=True); time.sleep(60)")
        root2 = spawn(
            "import subprocess, sys, time;"
            "m = subprocess.Popen([sys.executable, '-c',"
            " sys.argv[1]], stdout=subprocess.PIPE,"
            " text=True, start_new_session=True);"
            "print(m.pid, flush=True);"
            "print(m.stdout.readline(), flush=True);"
            "time.sleep(60)", m_code)
        m_pid = int(root2.stdout.readline().split()[0])
        s_pid = int(root2.stdout.readline().split()[0])
        pids.extend([m_pid, s_pid])
        SidecarSupervisor._pin_root_identity(root2)
        root2.kill()
        root2.wait(timeout=5)
        overrides[m_pid] = lambda parsed: (
            "Z", root2.pid, parsed[2], parsed[3])
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root2), (
                "capture reported success beside a live "
                "setsid child of an uncaptured zombie "
                "intermediate, captured by nobody")
        assert m_pid not in captured_pids(root2)
        assert s_pid not in captured_pids(root2)
        overrides.clear()

        # Unrelated gone-parent face: an unrelated
        # parent gone at its stat read leaves its
        # child's chain unproven, so one pass doubts
        # without adopting or signalling it, and the
        # healed scan succeeds over the measured tree.
        root3 = spawn(
            "import subprocess, sys, time;"
            "s = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(s.pid, flush=True); time.sleep(60)")
        member_pid = int(root3.stdout.readline().split()[0])
        unrelated = spawn(
            "import subprocess, sys, time;"
            "k = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)']);"
            "print(k.pid, flush=True); time.sleep(60)")
        k_pid = int(unrelated.stdout.readline().split()[0])
        pids.extend([member_pid, k_pid])
        SidecarSupervisor._pin_root_identity(root3)
        overrides[unrelated.pid] = lambda parsed: None
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert member_pid in captured_pids(root3)
        assert k_pid not in captured_pids(root3)
        assert unrelated.pid not in captured_pids(root3)
        assert not pid_dead(k_pid)
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert member_pid in captured_pids(root3)
        assert k_pid not in captured_pids(root3)
        SidecarSupervisor._signal_process_group(
            root3, signal.SIGKILL)
        assert root3.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(member_pid), timeout_s=15.0)
        assert not pid_dead(k_pid)
    finally:
        overrides.clear()
        monkeypatch.undo()
        for pid in pids:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_capture_reused_parent_starttime_is_doubt(
        monkeypatch, tmp_path):
    # 205B: 204B judged a gone or zombie intermediate
    # parent, but a live setsid descendant whose ppid
    # pointed at an intermediate that died mid-scan
    # and whose pid was already reused by a live
    # unrelated process was reached by nobody and left
    # no doubt at all -- the absent-parent judgement
    # skipped every live scanned parent, and a chain
    # direct-read through the reused number exited
    # outside, so the scan reported success and once
    # the descendant reparented no scan could find it
    # beside the false clean. A birth parent starts no
    # later than its child, so a parent (or chain
    # ancestor) whose starttime is after the child's
    # is a reused number, not the parent the ppid
    # named: relevant doubt on the 195B terms, nothing
    # adopted or signalled on the doubt pass, and the
    # healed cadence scan measures the tree again, so
    # an unrelated reused-looking parent doubts one
    # pass without being adopted or signalled.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    real_listdir = os.listdir
    overrides: dict[int, object] = {}
    omit_counts: dict[int, int] = {}

    def flaky_listdir(path="."):
        entries = real_listdir(path)
        if path != "/proc":
            return entries
        kept = []
        for entry in entries:
            if entry.isdigit() \
                    and omit_counts.get(int(entry), 0) > 0:
                omit_counts[int(entry)] -= 1
                continue
            kept.append(entry)
        return kept

    def flaky_stat(pid):
        parsed = real_stat(pid)
        override = overrides.get(pid)
        if override is None:
            return parsed
        if callable(override):
            return override(parsed)
        return override

    monkeypatch.setattr(os, "listdir", flaky_listdir)
    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    procs: list = []
    pids: list[int] = []

    def spawn(code, *args):
        proc = subprocess.Popen(
            [sys.executable, "-c", code, *args],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        procs.append(proc)
        return proc

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    def reused_after(child_pid):
        return real_stat(child_pid)[3] + 100000

    tree_code = (
        "import subprocess, sys, time;"
        "a = subprocess.Popen([sys.executable, '-c',"
        " sys.argv[1]], stdout=subprocess.PIPE,"
        " text=True);"
        "print(a.pid, flush=True);"
        "print(a.stdout.readline(), flush=True);"
        "time.sleep(60)")
    a_code = (
        "import subprocess, sys, time;"
        "b = subprocess.Popen([sys.executable, '-c',"
        " 'import time; time.sleep(60)'],"
        " start_new_session=True);"
        "c = subprocess.Popen([sys.executable, '-c',"
        " 'import time; time.sleep(60)']);"
        "print(b.pid, c.pid, flush=True);"
        "time.sleep(60)")
    try:
        # Reused-intermediate face: the uncaptured
        # in-group intermediate reads as a live
        # unrelated process started after its setsid
        # child (its pid reused mid-scan); group
        # adoption still captures its in-group child,
        # its setsid child is reached by nobody, and
        # the pass must report doubt, not success.
        root = spawn(tree_code, a_code)
        a_pid = int(root.stdout.readline().split()[0])
        b_pid, c_pid = (
            int(word)
            for word in root.stdout.readline().split())
        pids.extend([a_pid, b_pid, c_pid])
        SidecarSupervisor._pin_root_identity(root)
        overrides[a_pid] = lambda parsed: (
            "S", os.getpid(), os.getpid(),
            reused_after(b_pid))
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root), (
                "capture reported success over a reused "
                "intermediate parent whose setsid child "
                "went unmeasured")
        assert c_pid in captured_pids(root)
        assert a_pid not in captured_pids(root)
        assert b_pid not in captured_pids(root)
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert {a_pid, b_pid, c_pid} <= captured_pids(root)
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: all(
                pid_dead(pid)
                for pid in (a_pid, b_pid, c_pid)),
            timeout_s=15.0)
        assert not SidecarSupervisor._process_group_alive(root)

        # Absent-intermediate face: the intermediate is
        # omitted from the enumeration and its direct
        # chain read finds the reused number started
        # after the setsid child; exiting outside
        # through that number is not outside proof.
        root4 = spawn(tree_code, a_code)
        a4_pid = int(root4.stdout.readline().split()[0])
        b4_pid, c4_pid = (
            int(word)
            for word in root4.stdout.readline().split())
        pids.extend([a4_pid, b4_pid, c4_pid])
        SidecarSupervisor._pin_root_identity(root4)
        overrides[a4_pid] = lambda parsed: (
            "S", os.getpid(), os.getpid(),
            reused_after(b4_pid))
        omit_counts[a4_pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root4), (
                "capture reported success through a "
                "reused absent intermediate parent")
        assert c4_pid in captured_pids(root4)
        assert b4_pid not in captured_pids(root4)
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root4)
        assert {a4_pid, b4_pid, c4_pid} \
            <= captured_pids(root4)
        SidecarSupervisor._signal_process_group(
            root4, signal.SIGKILL)
        assert root4.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: all(
                pid_dead(pid)
                for pid in (a4_pid, b4_pid, c4_pid)),
            timeout_s=15.0)

        # Reused-root face: the dead root's pid reads
        # as a live leader started after our setsid
        # child whose stale ppid still names the root;
        # proven reuse of the number does not prove
        # the child outside, so the pass doubts and
        # adopts nothing.
        root2 = spawn(
            "import subprocess, sys, time;"
            "s = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(s.pid, flush=True); time.sleep(60)")
        s_pid = int(root2.stdout.readline().split()[0])
        pids.append(s_pid)
        SidecarSupervisor._pin_root_identity(root2)
        root2.kill()
        root2.wait(timeout=5)
        overrides[s_pid] = lambda parsed: (
            parsed[0], root2.pid, parsed[2], parsed[3])
        overrides[root2.pid] = lambda parsed: (
            "S", os.getpid(), root2.pid,
            reused_after(s_pid))
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root2), (
                "capture reported success beside a live "
                "setsid child of the reused root number, "
                "captured by nobody")
        assert s_pid not in captured_pids(root2)
        assert not pid_dead(s_pid)
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        assert s_pid not in captured_pids(root2)
        assert not pid_dead(s_pid)

        # Unrelated face: an unrelated parent reading
        # as started after its child doubts one pass
        # without either being adopted or signalled,
        # and the healed scan succeeds over the
        # measured tree.
        root3 = spawn(
            "import subprocess, sys, time;"
            "s = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(s.pid, flush=True); time.sleep(60)")
        member_pid = int(root3.stdout.readline().split()[0])
        unrelated = spawn(
            "import subprocess, sys, time;"
            "k = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)']);"
            "print(k.pid, flush=True); time.sleep(60)")
        k_pid = int(unrelated.stdout.readline().split()[0])
        pids.extend([member_pid, k_pid])
        SidecarSupervisor._pin_root_identity(root3)
        overrides[unrelated.pid] = lambda parsed: (
            parsed[0], parsed[1], parsed[2],
            reused_after(k_pid))
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert member_pid in captured_pids(root3)
        assert k_pid not in captured_pids(root3)
        assert unrelated.pid not in captured_pids(root3)
        assert not pid_dead(k_pid)
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert member_pid in captured_pids(root3)
        assert k_pid not in captured_pids(root3)
        # Outside-exemption face: a ppid naming this
        # process is proven outside only while that
        # entry can be the birth parent; reading as
        # started after the child, it is a reused
        # number and the exemption does not cover it.
        overrides[k_pid] = lambda parsed: (
            parsed[0], os.getpid(), parsed[2], parsed[3])
        overrides[os.getpid()] = lambda parsed: (
            parsed[0], parsed[1], parsed[2],
            reused_after(k_pid))
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert k_pid not in captured_pids(root3)
        assert not pid_dead(k_pid)
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert k_pid not in captured_pids(root3)
        SidecarSupervisor._signal_process_group(
            root3, signal.SIGKILL)
        assert root3.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(member_pid), timeout_s=15.0)
        assert not pid_dead(k_pid)
        assert not pid_dead(unrelated.pid)
    finally:
        overrides.clear()
        omit_counts.clear()
        monkeypatch.undo()
        for pid in pids:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_capture_outside_number_gone_parent_is_doubt(
        monkeypatch, tmp_path):
    # 206B: 204B judged a gone or zombie intermediate
    # parent and 205B a reused one, but the
    # absent-parent judgement still skipped every
    # child whose ppid named a proven-outside number
    # (the root's strict ancestors) before judging
    # that parent at all, and the chain walk exited
    # outside at such a number without reading it.
    # The outside set holds pid numbers, not
    # identities: a root ancestor read early in the
    # scan can die, its number be reused by our
    # uncaptured intermediate, and that intermediate
    # die again before its own entry is read, so a
    # live setsid descendant whose ppid names the
    # number was reached by nobody, the outside
    # exemption read the gone or zombie parent as
    # proven outside, and the scan reported success
    # beside the false clean once the descendant
    # reparented. Outside proof needs a live entry
    # at the number: a gone, zombie or failed
    # outside parent is judged up the ppid chain on
    # the 202B/204B terms, a live outside parent
    # still exits with no doubt, and nothing is
    # adopted or signalled on the doubt pass, so an
    # unrelated outside parent dying mid-scan doubts
    # one pass and the healed cadence scan measures
    # the tree again.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    real_listdir = os.listdir
    overrides: dict[int, object] = {}
    omit_counts: dict[int, int] = {}

    def flaky_listdir(path="."):
        entries = real_listdir(path)
        if path != "/proc":
            return entries
        kept = []
        for entry in entries:
            if entry.isdigit() \
                    and omit_counts.get(int(entry), 0) > 0:
                omit_counts[int(entry)] -= 1
                continue
            kept.append(entry)
        return kept

    def flaky_stat(pid):
        parsed = real_stat(pid)
        override = overrides.get(pid)
        if override is None:
            return parsed
        if callable(override):
            return override(parsed)
        return override

    monkeypatch.setattr(os, "listdir", flaky_listdir)
    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    procs: list = []
    pids: list[int] = []

    def spawn(code, *args):
        proc = subprocess.Popen(
            [sys.executable, "-c", code, *args],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        procs.append(proc)
        return proc

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    tree_code = (
        "import subprocess, sys, time;"
        "a = subprocess.Popen([sys.executable, '-c',"
        " sys.argv[1]], stdout=subprocess.PIPE,"
        " text=True);"
        "print(a.pid, flush=True);"
        "print(a.stdout.readline(), flush=True);"
        "time.sleep(60)")
    a_code = (
        "import subprocess, sys, time;"
        "b = subprocess.Popen([sys.executable, '-c',"
        " 'import time; time.sleep(60)'],"
        " start_new_session=True);"
        "c = subprocess.Popen([sys.executable, '-c',"
        " 'import time; time.sleep(60)']);"
        "print(b.pid, c.pid, flush=True);"
        "time.sleep(60)")
    try:
        # Gone-outside-number face: the uncaptured
        # in-group intermediate is gone at its stat
        # read and its number also stands in the
        # outside set (the root's ancestor number,
        # reused by the intermediate mid-scan); group
        # adoption still captures its in-group child,
        # its setsid child is reached by nobody, and
        # the pass must report doubt, not success.
        root = spawn(tree_code, a_code)
        a_pid = int(root.stdout.readline().split()[0])
        b_pid, c_pid = (
            int(word)
            for word in root.stdout.readline().split())
        pids.extend([a_pid, b_pid, c_pid])
        SidecarSupervisor._pin_root_identity(root)
        overrides[a_pid] = lambda parsed: None
        overrides[root.pid] = lambda parsed: (
            parsed[0], a_pid, parsed[2], parsed[3])
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root), (
                "capture reported success over a gone "
                "intermediate whose number stood in "
                "the outside set, its setsid child "
                "unmeasured")
        assert c_pid in captured_pids(root)
        assert a_pid not in captured_pids(root)
        assert b_pid not in captured_pids(root)
        # Healed face: the cadence rescan captures
        # the whole subtree and the sweep reaches
        # every descendant.
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert {a_pid, b_pid, c_pid} <= captured_pids(root)
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: all(
                pid_dead(pid)
                for pid in (a_pid, b_pid, c_pid)),
            timeout_s=15.0)
        assert wait_until(
            lambda: not SidecarSupervisor
            ._process_group_alive(root), timeout_s=15.0)

        # Zombie-outside-number face: an uncaptured
        # setsid intermediate reads zombie under the
        # dead root, whose number reads reused and
        # whose ancestor link puts the intermediate
        # number in the outside set; it roots no
        # walk (not root, captured or group member),
        # ascending its ppid reaches the reused
        # root number started after the child, so
        # the pass doubts and adopts nothing.
        root2 = spawn(
            "import subprocess, sys, time;"
            "m = subprocess.Popen([sys.executable, '-c',"
            " sys.argv[1]], stdout=subprocess.PIPE,"
            " text=True, start_new_session=True);"
            "print(m.pid, flush=True);"
            "print(m.stdout.readline(), flush=True);"
            "time.sleep(60)",
            "import subprocess, sys, time;"
            "s = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(s.pid, flush=True); time.sleep(60)")
        m_pid = int(root2.stdout.readline().split()[0])
        s_pid = int(root2.stdout.readline().split()[0])
        pids.extend([m_pid, s_pid])
        SidecarSupervisor._pin_root_identity(root2)
        root2.kill()
        root2.wait(timeout=5)
        overrides[m_pid] = lambda parsed: (
            "Z", root2.pid, parsed[2], parsed[3])
        overrides[root2.pid] = lambda parsed: (
            "S", m_pid, root2.pid,
            real_stat(s_pid)[3] + 100000)
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root2), (
                "capture reported success beside a "
                "live setsid child of a zombie "
                "intermediate whose number stood in "
                "the outside set")
        assert m_pid not in captured_pids(root2)
        assert s_pid not in captured_pids(root2)
        assert not pid_dead(s_pid)
        overrides.clear()

        # Chain-exit face: the setsid intermediate is
        # omitted from the enumeration and its direct
        # chain read ascends to an outside number
        # gone at its stat read; exiting outside at
        # that number without reading it is not
        # outside proof.
        root4 = spawn(
            "import subprocess, sys, time;"
            "a = subprocess.Popen([sys.executable, '-c',"
            " sys.argv[1]], stdout=subprocess.PIPE,"
            " text=True, start_new_session=True);"
            "print(a.pid, flush=True);"
            "print(a.stdout.readline(), flush=True);"
            "time.sleep(60)",
            "import subprocess, sys, time;"
            "b = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(b.pid, flush=True); time.sleep(60)")
        a4_pid = int(root4.stdout.readline().split()[0])
        b4_pid = int(root4.stdout.readline().split()[0])
        unrelated = spawn(
            "import time; time.sleep(60)")
        pids.extend([a4_pid, b4_pid])
        SidecarSupervisor._pin_root_identity(root4)
        overrides[a4_pid] = lambda parsed: (
            parsed[0], unrelated.pid, a4_pid, parsed[3])
        overrides[unrelated.pid] = lambda parsed: None
        overrides[root4.pid] = lambda parsed: (
            parsed[0], unrelated.pid, parsed[2],
            parsed[3])
        omit_counts[a4_pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root4), (
                "capture reported success exiting "
                "outside at a gone outside number "
                "above an absent intermediate")
        assert b4_pid not in captured_pids(root4)
        assert not pid_dead(b4_pid)
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root4)
        assert {a4_pid, b4_pid} <= captured_pids(root4)
        SidecarSupervisor._signal_process_group(
            root4, signal.SIGKILL)
        assert root4.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: all(
                pid_dead(pid) for pid in (a4_pid, b4_pid)),
            timeout_s=15.0)

        # Unrelated faces: a live outside parent
        # still proves its child outside with no
        # doubt and no adoption; the same parent gone
        # at its stat read doubts one pass without
        # either being adopted or signalled, and the
        # healed scan succeeds over the measured tree.
        root3 = spawn(
            "import subprocess, sys, time;"
            "s = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(s.pid, flush=True); time.sleep(60)")
        member_pid = int(root3.stdout.readline().split()[0])
        unrelated3 = spawn(
            "import subprocess, sys, time;"
            "k = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)']);"
            "print(k.pid, flush=True); time.sleep(60)")
        k_pid = int(unrelated3.stdout.readline().split()[0])
        pids.extend([member_pid, k_pid])
        SidecarSupervisor._pin_root_identity(root3)
        overrides[root3.pid] = lambda parsed: (
            parsed[0], unrelated3.pid, parsed[2],
            parsed[3])
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert member_pid in captured_pids(root3)
        assert k_pid not in captured_pids(root3)
        assert unrelated3.pid not in captured_pids(root3)
        overrides[unrelated3.pid] = lambda parsed: None
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root3), (
                "capture reported success beside a "
                "live child of a gone outside parent")
        assert k_pid not in captured_pids(root3)
        assert unrelated3.pid not in captured_pids(root3)
        assert not pid_dead(k_pid)
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert member_pid in captured_pids(root3)
        assert k_pid not in captured_pids(root3)
        SidecarSupervisor._signal_process_group(
            root3, signal.SIGKILL)
        assert root3.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(member_pid), timeout_s=15.0)
        assert not pid_dead(k_pid)
        assert not pid_dead(unrelated3.pid)
    finally:
        overrides.clear()
        omit_counts.clear()
        monkeypatch.undo()
        for pid in pids:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_capture_outside_number_failed_or_reused_entry_is_doubt(
        monkeypatch, tmp_path):
    # 207B: 206B required a live entry before an
    # outside number could prove a parent outside,
    # but two faces still trusted the number alone.
    # A failed entry at a root-ancestor number was
    # exempt from relevant doubt with no identity
    # read at all, so an uncaptured in-group
    # descendant reusing the ancestor number whose
    # entry transiently failed was never recorded
    # and the scan reported success; and a live
    # entry at an outside number exited the chain
    # (or skipped the child) without checking that
    # it started no later than the pinned root, so
    # a live reused intermediate standing at the
    # ancestor number proved its setsid child
    # outside. Outside proof is identity proof: a
    # failed outside entry is judged by a direct
    # re-read (live and started no later than the
    # root is the ancestor; gone, zombie, failed
    # again or started after the root is doubt),
    # and a live outside parent or chain ancestor
    # started after the root is a reused number
    # judged up its ppid chain. Nothing is adopted
    # or signalled on the doubt pass, so an
    # unrelated ancestor failure doubts one pass
    # and the healed cadence scan measures again.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    real_listdir = os.listdir
    overrides: dict[int, object] = {}
    omit_counts: dict[int, int] = {}

    def flaky_listdir(path="."):
        entries = real_listdir(path)
        if path != "/proc":
            return entries
        kept = []
        for entry in entries:
            if entry.isdigit() \
                    and omit_counts.get(int(entry), 0) > 0:
                omit_counts[int(entry)] -= 1
                continue
            kept.append(entry)
        return kept

    def flaky_stat(pid):
        parsed = real_stat(pid)
        override = overrides.get(pid)
        if override is None:
            return parsed
        if callable(override):
            return override(parsed)
        return override

    monkeypatch.setattr(os, "listdir", flaky_listdir)
    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    procs: list = []
    pids: list[int] = []

    def spawn(code, *args):
        proc = subprocess.Popen(
            [sys.executable, "-c", code, *args],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        procs.append(proc)
        return proc

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    def fail_once_then(value):
        state = {"calls": 0}

        def override(parsed):
            state["calls"] += 1
            if state["calls"] == 1:
                raise OSError("transient entry failure")
            if value == "parsed":
                return parsed
            return value

        return override

    try:
        # Failed-outside-number face: the uncaptured
        # in-group descendant is the failed entry and
        # its number stands in the outside set (the
        # root ancestor number, reused mid-scan); no
        # scanned child points at it, so only the
        # failed-entry exemption could read the pass
        # clean, and the direct re-read proves the
        # entry started after the root.
        root = spawn(
            "import subprocess, sys, time;"
            "time.sleep(0.05);"
            "a = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)']);"
            "print(a.pid, flush=True); time.sleep(60)")
        a_pid = int(root.stdout.readline().split()[0])
        pids.append(a_pid)
        SidecarSupervisor._pin_root_identity(root)
        overrides[a_pid] = fail_once_then("parsed")
        overrides[root.pid] = lambda parsed: (
            parsed[0], a_pid, parsed[2], parsed[3])
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root), (
                "capture reported success over a failed "
                "in-group descendant whose number stood "
                "in the outside set")
        assert a_pid not in captured_pids(root)
        assert not pid_dead(a_pid)
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert a_pid in captured_pids(root)
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(a_pid), timeout_s=15.0)

        # Live-reused-outside-number chain face: the
        # setsid intermediate is omitted from the
        # enumeration and its direct chain read finds
        # a live entry at the outside number started
        # after the root; exiting outside there is
        # not outside proof, and ascending its ppid
        # reaches the root.
        root2 = spawn(
            "import subprocess, sys, time;"
            "time.sleep(0.05);"
            "a = subprocess.Popen([sys.executable, '-c',"
            " sys.argv[1]], stdout=subprocess.PIPE,"
            " text=True, start_new_session=True);"
            "print(a.pid, flush=True);"
            "print(a.stdout.readline(), flush=True);"
            "time.sleep(60)",
            "import subprocess, sys, time;"
            "b = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(b.pid, flush=True); time.sleep(60)")
        a2_pid = int(root2.stdout.readline().split()[0])
        b2_pid = int(root2.stdout.readline().split()[0])
        pids.extend([a2_pid, b2_pid])
        SidecarSupervisor._pin_root_identity(root2)
        overrides[root2.pid] = lambda parsed: (
            parsed[0], a2_pid, parsed[2], parsed[3])
        omit_counts[a2_pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root2), (
                "capture reported success exiting "
                "outside at a live reused outside "
                "number above an absent intermediate")
        assert b2_pid not in captured_pids(root2)
        assert not pid_dead(b2_pid)
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        assert {a2_pid, b2_pid} <= captured_pids(root2)
        SidecarSupervisor._signal_process_group(
            root2, signal.SIGKILL)
        assert root2.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: all(
                pid_dead(pid) for pid in (a2_pid, b2_pid)),
            timeout_s=15.0)

        # Proven-ancestor faces: an ancestor started
        # before the root whose entry fails once is
        # proven by the direct re-read and stays no
        # doubt with no adoption; the same entry
        # gone at the re-read is unproven and doubts
        # one pass without either process being
        # adopted or signalled.
        ancestor = spawn("import time; time.sleep(60)")
        root3 = spawn(
            "import subprocess, sys, time;"
            "s = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(s.pid, flush=True); time.sleep(60)")
        member_pid = int(root3.stdout.readline().split()[0])
        pids.append(member_pid)
        SidecarSupervisor._pin_root_identity(root3)
        overrides[root3.pid] = lambda parsed: (
            parsed[0], ancestor.pid, parsed[2],
            parsed[3])
        overrides[ancestor.pid] = fail_once_then("parsed")
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert member_pid in captured_pids(root3)
        assert ancestor.pid not in captured_pids(root3)
        overrides[ancestor.pid] = fail_once_then(None)
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root3), (
                "capture reported success over a failed "
                "outside entry gone at its direct "
                "re-read")
        assert ancestor.pid not in captured_pids(root3)
        assert not pid_dead(ancestor.pid)
        assert not pid_dead(member_pid)
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert member_pid in captured_pids(root3)
        SidecarSupervisor._signal_process_group(
            root3, signal.SIGKILL)
        assert root3.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(member_pid), timeout_s=15.0)
        assert not pid_dead(ancestor.pid)
    finally:
        overrides.clear()
        omit_counts.clear()
        monkeypatch.undo()
        for pid in pids:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_capture_outside_number_same_tick_entry_is_doubt(
        monkeypatch, tmp_path):
    # 208B: 207B judged an outside number by identity,
    # but only a starttime after the pinned root was
    # doubt. Starttime is clock-tick granular: a root
    # ancestor starts strictly before the root, while
    # a descendant may start in the same tick as the
    # root, so a live or failed entry at an outside
    # number started exactly at the pin may be a
    # same-tick uncaptured descendant reusing the
    # ancestor number -- yet the child skip, the
    # chain outside exit and the failed-entry direct
    # re-read all read equality as ancestor proof and
    # the scan reported success beside the false
    # clean. Equality is not outside proof: a live
    # same-tick outside parent or chain ancestor is
    # judged up its ppid chain (a true ancestor's
    # chain exits above it, a reused descendant's
    # reaches the root), and a failed same-tick
    # outside entry is judged by its direct entry
    # and ppid chain on the same terms. Nothing is
    # adopted
    # or signalled on the doubt pass.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    real_listdir = os.listdir
    overrides: dict[int, object] = {}
    omit_counts: dict[int, int] = {}

    def flaky_listdir(path="."):
        entries = real_listdir(path)
        if path != "/proc":
            return entries
        kept = []
        for entry in entries:
            if entry.isdigit() \
                    and omit_counts.get(int(entry), 0) > 0:
                omit_counts[int(entry)] -= 1
                continue
            kept.append(entry)
        return kept

    def flaky_stat(pid):
        parsed = real_stat(pid)
        override = overrides.get(pid)
        if override is None:
            return parsed
        if callable(override):
            return override(parsed)
        return override

    monkeypatch.setattr(os, "listdir", flaky_listdir)
    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    procs: list = []
    pids: list[int] = []

    def spawn(code, *args):
        proc = subprocess.Popen(
            [sys.executable, "-c", code, *args],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        procs.append(proc)
        return proc

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    def fail_once_then(value):
        state = {"calls": 0}

        def override(parsed):
            state["calls"] += 1
            if state["calls"] == 1:
                raise OSError("transient entry failure")
            return value

        return override

    try:
        # Failed same-tick outside face: the uncaptured
        # in-group descendant is the failed entry, its
        # number stands in the outside set, and the
        # direct re-read starts exactly at the pin.
        root = spawn(
            "import subprocess, sys, time;"
            "time.sleep(0.05);"
            "a = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)']);"
            "print(a.pid, flush=True); time.sleep(60)")
        a_pid = int(root.stdout.readline().split()[0])
        pids.append(a_pid)
        SidecarSupervisor._pin_root_identity(root)
        pin = root._root_starttime
        a_parsed = real_stat(a_pid)
        overrides[a_pid] = fail_once_then(
            (a_parsed[0], a_parsed[1], a_parsed[2], pin))
        overrides[root.pid] = lambda parsed: (
            parsed[0], a_pid, parsed[2], parsed[3])
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root), (
                "capture reported success over a failed "
                "same-tick in-group descendant whose "
                "number stood in the outside set")
        assert a_pid not in captured_pids(root)
        assert not pid_dead(a_pid)
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert a_pid in captured_pids(root)
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(a_pid), timeout_s=15.0)

        # Live same-tick outside chain face: the setsid
        # intermediate is omitted from the enumeration
        # and its direct chain read finds a live entry
        # at the outside number started exactly at the
        # pin; exiting outside there is not proof, and
        # ascending its ppid reaches the root.
        root2 = spawn(
            "import subprocess, sys, time;"
            "time.sleep(0.05);"
            "a = subprocess.Popen([sys.executable, '-c',"
            " sys.argv[1]], stdout=subprocess.PIPE,"
            " text=True, start_new_session=True);"
            "print(a.pid, flush=True);"
            "print(a.stdout.readline(), flush=True);"
            "time.sleep(60)",
            "import subprocess, sys, time;"
            "b = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(b.pid, flush=True); time.sleep(60)")
        a2_pid = int(root2.stdout.readline().split()[0])
        b2_pid = int(root2.stdout.readline().split()[0])
        pids.extend([a2_pid, b2_pid])
        SidecarSupervisor._pin_root_identity(root2)
        pin2 = root2._root_starttime
        assert pin2 is not None
        overrides[root2.pid] = lambda parsed: (
            parsed[0], a2_pid, parsed[2], parsed[3])
        overrides[a2_pid] = lambda parsed: (
            parsed[0], parsed[1], parsed[2], pin2)
        omit_counts[a2_pid] = 1
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root2), (
                "capture reported success exiting "
                "outside at a live same-tick outside "
                "number above an absent intermediate")
        assert b2_pid not in captured_pids(root2)
        assert not pid_dead(b2_pid)
        overrides.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        assert {a2_pid, b2_pid} <= captured_pids(root2)
        SidecarSupervisor._signal_process_group(
            root2, signal.SIGKILL)
        assert root2.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: all(
                pid_dead(pid) for pid in (a2_pid, b2_pid)),
            timeout_s=15.0)

        # True-ancestor same-tick face: a live outside
        # parent started exactly at the pin whose ppid
        # chain exits above it (init) is chain-judged
        # to no doubt, with no adoption or signal, so
        # equality alone never wedges the verdict.
        ancestor = spawn(
            "import subprocess, sys, time;"
            "time.sleep(0.3);"
            "c = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(c.pid, flush=True); time.sleep(60)")
        root3 = spawn(
            "import subprocess, sys, time;"
            "s = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(s.pid, flush=True); time.sleep(60)")
        member_pid = int(root3.stdout.readline().split()[0])
        pids.append(member_pid)
        SidecarSupervisor._pin_root_identity(root3)
        pin3 = root3._root_starttime
        c_pid = int(ancestor.stdout.readline().split()[0])
        pids.append(c_pid)
        overrides[root3.pid] = lambda parsed: (
            parsed[0], ancestor.pid, parsed[2],
            parsed[3])
        overrides[ancestor.pid] = lambda parsed: (
            parsed[0], 1, parsed[2], pin3)
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3), (
                "capture doubted a true same-tick "
                "ancestor whose chain exits above it")
        assert member_pid in captured_pids(root3)
        assert ancestor.pid not in captured_pids(root3)
        assert c_pid not in captured_pids(root3)
        assert not pid_dead(ancestor.pid)
        assert not pid_dead(c_pid)
        # The same true ancestor with a failed entry
        # and no scanned child pointing at it is
        # judged by its direct ppid chain, not
        # doubted for same-tick equality alone.
        os.kill(c_pid, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(c_pid), timeout_s=15.0)
        ancestor_parsed = real_stat(ancestor.pid)
        overrides[ancestor.pid] = fail_once_then(
            (ancestor_parsed[0], 1, ancestor_parsed[2],
             pin3))
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3), (
                "capture doubted a failed true "
                "same-tick ancestor whose direct chain "
                "exits above it")
        assert ancestor.pid not in captured_pids(root3)
        assert c_pid not in captured_pids(root3)
        overrides.clear()
        SidecarSupervisor._signal_process_group(
            root3, signal.SIGKILL)
        assert root3.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(member_pid), timeout_s=15.0)
        assert not pid_dead(ancestor.pid)
    finally:
        overrides.clear()
        omit_counts.clear()
        monkeypatch.undo()
        for pid in pids:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_capture_unpinned_dead_root_is_doubt(monkeypatch, tmp_path):
    # 209B: 188B left a root whose identity pin failed
    # unpinned and the signal face fail-closed, but a
    # root that died before any capture re-pinned it
    # stays unpinned forever -- the pin is the identity
    # baseline the 206B-208B outside/starttime
    # judgements compare against, the walk root is
    # gone, and group adoption is withheld while an
    # entry stands at the number -- yet the scan still
    # reported success over a live uncaptured setsid
    # descendant nobody reached, and the verdict
    # refresh gate proceeded to a false clean. A dead
    # root whose pin failed is relevant doubt on the 195B
    # terms: what the scan measured is still recorded
    # and signalled on the held snapshot, a live root
    # still re-pins and scans clean, and the verdict
    # gate only refreshes while a snapshot or the
    # group stands, so once the tree is truly dead
    # the clean verdict lands without the scan and
    # the lost pin never wedges recovery.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    procs: list = []
    pids: list[int] = []

    def spawn(code, *args):
        proc = subprocess.Popen(
            [sys.executable, "-c", code, *args],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        procs.append(proc)
        return proc

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    def fail_pin(proc):
        def raising_stat(pid):
            if pid == proc.pid:
                raise OSError("transient pin failure")
            return real_stat(pid)

        monkeypatch.setattr(
            SidecarSupervisor, "_proc_stat",
            staticmethod(raising_stat))
        try:
            SidecarSupervisor._pin_root_identity(proc)
        finally:
            monkeypatch.undo()
        assert getattr(proc, "_root_starttime", None) is None
        assert proc._root_pin_failed

    tree_code = (
        "import subprocess, sys, time;"
        "a = subprocess.Popen([sys.executable, '-c',"
        " sys.argv[1]], stdout=subprocess.PIPE,"
        " text=True, start_new_session=True);"
        "print(a.pid, flush=True);"
        "print(a.stdout.readline(), flush=True);"
        "time.sleep(60)")
    leaf_code = (
        "import subprocess, sys, time;"
        "b = subprocess.Popen([sys.executable, '-c',"
        " 'import time; time.sleep(60)'],"
        " start_new_session=True);"
        "print(b.pid, flush=True); time.sleep(60)")
    try:
        # Dead unpinned face: the root spawns a setsid
        # intermediate with a setsid leaf, its pin
        # fails, then it dies before any re-pin; no
        # walk root, no group member
        # and no snapshot reaches the leaf, so success
        # would be a false clean.
        root = spawn(tree_code, leaf_code)
        a_pid = int(root.stdout.readline().split()[0])
        b_pid = int(root.stdout.readline().split()[0])
        pids.extend([a_pid, b_pid])
        fail_pin(root)
        root.kill()
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root), (
                "capture reported success over a live "
                "setsid descendant of a dead unpinned "
                "root nobody reached")
        assert b_pid not in captured_pids(root)
        assert not pid_dead(a_pid)
        assert not pid_dead(b_pid)
        # The doubt pass adopts and signals nothing
        # unverified: the pre-signal face still runs
        # and the leaf is untouched.
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert not pid_dead(b_pid)
        # Once the tree is truly dead the verdict is
        # clean without the scan: the lost pin doubts
        # the scan, it never wedges recovery.
        os.kill(a_pid, signal.SIGKILL)
        os.kill(b_pid, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(a_pid) and pid_dead(b_pid),
            timeout_s=15.0)
        assert not SidecarSupervisor \
            ._process_group_alive(root)

        # Standing snapshot face: a captured
        # intermediate of a dead unpinned root still
        # roots the walk and its leaf is recorded on
        # the doubt pass, the verdict stands, and the
        # signal sweep still cleans the measured tree.
        root2 = spawn(tree_code, leaf_code)
        a2_pid = int(root2.stdout.readline().split()[0])
        b2_pid = int(root2.stdout.readline().split()[0])
        pids.extend([a2_pid, b2_pid])
        a2_parsed = real_stat(a2_pid)
        root2._descendants = {(a2_pid, a2_parsed[3])}
        fail_pin(root2)
        root2.kill()
        assert root2.wait(timeout=5) == -signal.SIGKILL
        assert not SidecarSupervisor \
            ._capture_descendants_best_effort(root2), (
                "capture reported success for a dead "
                "unpinned root with a standing snapshot")
        assert {a2_pid, b2_pid} <= captured_pids(root2)
        assert SidecarSupervisor._process_group_alive(root2)
        SidecarSupervisor._signal_process_group(
            root2, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(a2_pid) and pid_dead(b2_pid),
            timeout_s=15.0)
        assert wait_until(
            lambda: not SidecarSupervisor
            ._process_group_alive(root2), timeout_s=15.0)

        # Live unpinned face: a live root re-pins on
        # the scan (188B) and measures clean, so the
        # doubt is the dead root's lost baseline, not
        # the missing pin alone.
        root3 = spawn(
            "import subprocess, sys, time;"
            "c = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)']);"
            "print(c.pid, flush=True); time.sleep(60)")
        c_pid = int(root3.stdout.readline().split()[0])
        pids.append(c_pid)
        assert getattr(root3, "_root_starttime", None) is None
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3), (
                "capture doubted a live unpinned root "
                "it could re-pin")
        assert root3._root_starttime is not None
        assert c_pid in captured_pids(root3)
        SidecarSupervisor._signal_process_group(
            root3, signal.SIGKILL)
        assert root3.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(c_pid), timeout_s=15.0)
    finally:
        for pid in pids:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_capture_pre_pin_entry_is_not_descendant_proof(
        monkeypatch, tmp_path):
    # 210B: 206B exempted a child started before the
    # pinned root from the absent-parent judgement
    # because it cannot be the root's descendant, but
    # group adoption and the walk still adopted such
    # an entry unconditionally -- a leftover orphan
    # group member from before the root's pid number
    # was reused (pgid naming the root, starttime
    # before the pin) was recorded as a captured
    # descendant, rooted the walk into its subtree,
    # and was signalled individually beside the
    # standing verdict; and the chain judgement read
    # a pre-pin group ancestor as ours, doubting an
    # unrelated broken chain every pass. A pre-pin
    # entry is not descendant proof: it is neither
    # adopted nor walked nor a doubt link, while a
    # same-tick entry still is adopted on the 208B
    # terms. Nothing unrelated is signalled.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    real_listdir = os.listdir
    overrides: dict[int, object] = {}
    omit_counts: dict[int, int] = {}

    def flaky_listdir(path="."):
        entries = real_listdir(path)
        if path != "/proc":
            return entries
        kept = []
        for entry in entries:
            if entry.isdigit() \
                    and omit_counts.get(int(entry), 0) > 0:
                omit_counts[int(entry)] -= 1
                continue
            kept.append(entry)
        return kept

    def flaky_stat(pid):
        parsed = real_stat(pid)
        override = overrides.get(pid)
        if override is None:
            return parsed
        if callable(override):
            return override(parsed)
        return override

    monkeypatch.setattr(os, "listdir", flaky_listdir)
    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    procs: list = []
    pids: list[int] = []

    def spawn(code, *args):
        proc = subprocess.Popen(
            [sys.executable, "-c", code, *args],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        procs.append(proc)
        return proc

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    def captured_pids(proc):
        return {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, proc)}

    sleeper = "import time; time.sleep(60)"
    try:
        # Pre-pin group face: an unrelated tree stands
        # at the root's group number from before the
        # pin; neither it nor its setsid child is
        # adopted, the root's own in-group child still
        # is, and the signal sweep leaves it alive.
        root = spawn(
            "import subprocess, sys, time;"
            "a = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)']);"
            "print(a.pid, flush=True); time.sleep(60)")
        a_pid = int(root.stdout.readline().split()[0])
        pids.append(a_pid)
        SidecarSupervisor._pin_root_identity(root)
        pin = root._root_starttime
        unrelated = spawn(
            "import subprocess, sys, time;"
            "v = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(v.pid, flush=True); time.sleep(60)")
        v_pid = int(unrelated.stdout.readline().split()[0])
        pids.append(v_pid)
        overrides[unrelated.pid] = lambda parsed: (
            parsed[0], 1, root.pid, pin - 1)
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root), (
                "capture doubted a tree beside a "
                "pre-pin group member")
        assert a_pid in captured_pids(root)
        assert unrelated.pid not in captured_pids(root), (
            "capture adopted a pre-pin group member "
            "as a descendant")
        assert v_pid not in captured_pids(root), (
            "capture walked a pre-pin group member "
            "into its subtree")
        overrides.clear()
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(a_pid), timeout_s=15.0)
        assert not pid_dead(unrelated.pid)
        assert not pid_dead(v_pid)

        # Pre-pin walk face and same-tick group face:
        # a stale entry naming the root as parent from
        # before the pin is not adopted through the
        # walk, while a same-tick in-group entry is
        # still adopted on the 208B terms.
        root2 = spawn(
            "import subprocess, sys, time;"
            "a = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)']);"
            "print(a.pid, flush=True); time.sleep(60)")
        a2_pid = int(root2.stdout.readline().split()[0])
        pids.append(a2_pid)
        SidecarSupervisor._pin_root_identity(root2)
        pin2 = root2._root_starttime
        stale = spawn(sleeper)
        overrides[stale.pid] = lambda parsed: (
            parsed[0], root2.pid, stale.pid, pin2 - 1)
        overrides[a2_pid] = lambda parsed: (
            parsed[0], 1, root2.pid, pin2)
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        assert stale.pid not in captured_pids(root2), (
            "capture adopted a pre-pin entry through "
            "the ppid walk")
        assert a2_pid in captured_pids(root2), (
            "capture refused a same-tick in-group "
            "descendant")
        assert not pid_dead(stale.pid)
        overrides.clear()
        SidecarSupervisor._signal_process_group(
            root2, signal.SIGKILL)
        assert root2.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(a2_pid), timeout_s=15.0)
        assert not pid_dead(stale.pid)

        # Pre-pin chain face: a broken ppid chain
        # ascending to a pre-pin group member exits
        # outside with no doubt instead of wedging
        # every pass, and the healed scan still
        # measures the root's own tree.
        root3 = spawn(
            "import subprocess, sys, time;"
            "m = subprocess.Popen([sys.executable, '-c',"
            " sys.argv[1]], stdout=subprocess.PIPE,"
            " text=True, start_new_session=True);"
            "print(m.pid, flush=True);"
            "print(m.stdout.readline(), flush=True);"
            "time.sleep(60)",
            "import subprocess, sys, time;"
            "l = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)'],"
            " start_new_session=True);"
            "print(l.pid, flush=True); time.sleep(60)")
        m_pid = int(root3.stdout.readline().split()[0])
        l_pid = int(root3.stdout.readline().split()[0])
        pids.extend([m_pid, l_pid])
        SidecarSupervisor._pin_root_identity(root3)
        pin3 = root3._root_starttime
        group_ancestor = spawn(sleeper)
        overrides[group_ancestor.pid] = lambda parsed: (
            parsed[0], 1, root3.pid, pin3 - 1)
        overrides[m_pid] = lambda parsed: (
            parsed[0], group_ancestor.pid, m_pid,
            parsed[3])
        omit_counts[m_pid] = 1
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3), (
                "capture doubted a broken chain "
                "ascending to a pre-pin group member")
        assert group_ancestor.pid \
            not in captured_pids(root3)
        assert not pid_dead(l_pid)
        overrides.clear()
        omit_counts.clear()
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        assert {m_pid, l_pid} <= captured_pids(root3)
        SidecarSupervisor._signal_process_group(
            root3, signal.SIGKILL)
        assert root3.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(m_pid) and pid_dead(l_pid),
            timeout_s=15.0)
        assert not pid_dead(group_ancestor.pid)
    finally:
        overrides.clear()
        omit_counts.clear()
        monkeypatch.undo()
        for pid in pids:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)


def test_capture_pre_pin_group_member_not_signalled_or_standing(
        monkeypatch, tmp_path):
    # 211B: 210B closed the capture adoption/judgement
    # faces for a pre-pin entry, but the group faces
    # stayed unconditional -- _signal_process_group
    # killpg'd the whole group, so a leftover orphan
    # member from before the root pid number was
    # reused (pgid naming the root, starttime before
    # the pin) was signalled with our tree, and
    # _group_alive read any live member at the root's
    # group number as our survivor, so the verdict
    # stood forever after our tree died. A proven
    # live pre-pin member withholds the killpg and
    # signals the root and captured descendants
    # individually; the group verdict does not count
    # a pre-pin member, while a same-tick member
    # still counts (208B), a failed entry still
    # reads doubt-alive (190B), and no pin keeps the
    # 88B terms.
    import contextlib
    import subprocess
    import sys

    if os.name != "posix":
        pytest.skip("POSIX /proc capture only")
    real_stat = SidecarSupervisor.__dict__[
        "_proc_stat"].__func__
    real_snapshot = SidecarSupervisor.__dict__[
        "_descendant_snapshot"].__func__
    real_killpg = os.killpg
    real_listdir = os.listdir
    overrides: dict[int, object] = {}
    killpg_calls: list[int] = []
    fake_alive_groups: set[int] = set()
    proc_allowlist: set[int] | None = None

    def flaky_listdir(path="."):
        entries = real_listdir(path)
        if path != "/proc" or proc_allowlist is None:
            return entries
        return [
            entry for entry in entries
            if entry.isdigit()
            and int(entry) in proc_allowlist]

    def flaky_stat(pid):
        parsed = real_stat(pid)
        override = overrides.get(pid)
        if override is None:
            return parsed
        if callable(override):
            return override(parsed)
        return override

    def recording_killpg(pid, sig):
        killpg_calls.append(pid)
        if sig == 0 and pid in fake_alive_groups:
            # The override member stands at this group
            # number, so the existence probe succeeds
            # and the member scan is what decides.
            return None
        return real_killpg(pid, sig)

    monkeypatch.setattr(
        SidecarSupervisor, "_proc_stat",
        staticmethod(flaky_stat))
    monkeypatch.setattr(os, "killpg", recording_killpg)
    monkeypatch.setattr(os, "listdir", flaky_listdir)
    procs: list = []
    pids: list[int] = []

    def spawn(code, *args):
        proc = subprocess.Popen(
            [sys.executable, "-c", code, *args],
            stdout=subprocess.PIPE, text=True,
            start_new_session=True)
        procs.append(proc)
        return proc

    def spawn_tree():
        root = spawn(
            "import subprocess, sys, time;"
            "a = subprocess.Popen([sys.executable, '-c',"
            " 'import time; time.sleep(60)']);"
            "print(a.pid, flush=True); time.sleep(60)")
        a_pid = int(root.stdout.readline().split()[0])
        pids.append(a_pid)
        return root, a_pid

    def pid_dead(pid):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        parsed = real_stat(pid)
        return parsed is None or parsed[0] in ("Z", "X", "x")

    sleeper = "import time; time.sleep(60)"
    try:
        # Signal face: a proven live pre-pin group
        # member withholds the killpg; the root and
        # its captured in-group child still die by
        # individual signal, the member is untouched.
        root, a_pid = spawn_tree()
        SidecarSupervisor._pin_root_identity(root)
        pin = root._root_starttime
        unrelated = spawn(sleeper)
        overrides[unrelated.pid] = lambda parsed: (
            parsed[0], 1, root.pid, pin - 1)
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root)
        assert a_pid in {
            pid for pid, _start
            in real_snapshot(SidecarSupervisor, root)}
        killpg_calls.clear()
        SidecarSupervisor._signal_process_group(
            root, signal.SIGKILL)
        assert root.pid not in killpg_calls, (
            "signal killpg'd a group holding a proven "
            "pre-pin member")
        assert root.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(a_pid), timeout_s=15.0)
        assert not pid_dead(unrelated.pid)
        overrides.clear()

        # Verdict face: our tree dead, only the
        # pre-pin member stands at the group number;
        # the group verdict reads clean instead of
        # wedging, a same-tick member still stands,
        # and a failed entry still reads doubt.
        root2, a2_pid = spawn_tree()
        SidecarSupervisor._pin_root_identity(root2)
        pin2 = root2._root_starttime
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root2)
        root2.kill()
        assert root2.wait(timeout=5) == -signal.SIGKILL
        os.kill(a2_pid, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(a2_pid), timeout_s=15.0)
        unrelated2 = spawn(sleeper)
        fake_alive_groups.add(root2.pid)
        # Restrict the scan to the known entries:
        # unrelated host churn reads doubt-alive for
        # a pass (190B) and would mask the verdict.
        proc_allowlist = {
            root2.pid, a2_pid, unrelated2.pid}
        overrides[unrelated2.pid] = lambda parsed: (
            parsed[0], 1, root2.pid, pin2 - 1)
        # A transient unrelated entry failure reads
        # doubt-alive for that pass (190B) and heals;
        # the pre-pin member alone never stands it.
        assert wait_until(
            lambda: not SidecarSupervisor
            ._group_alive(root2), timeout_s=15.0), (
            "group verdict stood over a pre-pin "
            "leftover member alone")
        assert wait_until(
            lambda: not SidecarSupervisor
            ._process_group_alive(root2), timeout_s=15.0)
        overrides[unrelated2.pid] = lambda parsed: (
            parsed[0], 1, root2.pid, pin2)
        assert SidecarSupervisor._group_alive(root2), (
            "group verdict refused a same-tick member")
        overrides[unrelated2.pid] = lambda parsed: (
            parsed[0], 1, root2.pid, pin2 - 1)

        def failing_entry(parsed):
            raise OSError("injected group scan failure")

        overrides[unrelated2.pid] = failing_entry
        assert SidecarSupervisor._group_alive(root2), (
            "group verdict read a failed entry clean")
        overrides.clear()
        fake_alive_groups.discard(root2.pid)
        proc_allowlist = None
        assert not SidecarSupervisor._group_alive(root2)

        # Scan-doubt signal face: the root identity
        # is proven ours, so an unreadable unrelated
        # entry keeps the 161B terms -- the group
        # signal still goes out and the tree dies.
        root3, a3_pid = spawn_tree()
        SidecarSupervisor._pin_root_identity(root3)
        assert SidecarSupervisor \
            ._capture_descendants_best_effort(root3)
        unrelated3 = spawn(sleeper)
        overrides[unrelated3.pid] = failing_entry
        killpg_calls.clear()
        SidecarSupervisor._signal_process_group(
            root3, signal.SIGKILL)
        assert root3.pid in killpg_calls, (
            "signal withheld the group on scan doubt")
        assert root3.wait(timeout=5) == -signal.SIGKILL
        assert wait_until(
            lambda: pid_dead(a3_pid), timeout_s=15.0)
        assert not pid_dead(unrelated3.pid)
        overrides.clear()

        # No-pin face: without a pin the 88B terms
        # stand -- a live member at the group number
        # is ours to judge, never silently dropped.
        root4, a4_pid = spawn_tree()
        assert getattr(root4, "_root_starttime", None) \
            is None
        root4.kill()
        assert root4.wait(timeout=5) == -signal.SIGKILL
        os.kill(a4_pid, signal.SIGKILL)
        assert wait_until(
            lambda: pid_dead(a4_pid), timeout_s=15.0)
        unrelated4 = spawn(sleeper)
        fake_alive_groups.add(root4.pid)
        overrides[unrelated4.pid] = lambda parsed: (
            parsed[0], 1, root4.pid, 1)
        assert SidecarSupervisor._group_alive(root4), (
            "unpinned group verdict dropped a live "
            "member")
        overrides.clear()
        fake_alive_groups.discard(root4.pid)
        assert not SidecarSupervisor._group_alive(root4)
    finally:
        overrides.clear()
        monkeypatch.undo()
        for pid in pids:
            with contextlib.suppress(ProcessLookupError):
                os.kill(pid, signal.SIGKILL)
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
