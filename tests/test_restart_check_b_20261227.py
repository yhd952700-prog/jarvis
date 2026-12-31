"""restart-check-b: self-heal outcome/probes + gateway restart faces."""
import asyncio

import pytest


def test_restart_garbage_outcome_not_fake_restarted():
    from src.reliability.self_heal import Component, SelfHealWatchdog
    for ret in ("false", {"ok": False}, None, {"state": "failed"},
                {"restarted": False}, 0):
        wd = SelfHealWatchdog(components=[Component(
            "x", "X", lambda: {"state": "down"},
            restart=lambda r=ret: r)])
        comp = wd.check_once()["components"][0]
        assert comp["action"] == "restart_failed", ret
        assert "restart_error" in comp
    # real dict outcome (pid/state running) still restarted
    for ret in ({"pid": 123}, {"state": "running"}, {"ok": True}):
        wd = SelfHealWatchdog(components=[Component(
            "x", "X", lambda: {"state": "down"},
            restart=lambda r=ret: r)])
        assert wd.check_once()["components"][0]["action"] == "restarted"


def test_restart_exception_error_presented_type_only():
    from src.reliability.self_heal import Component, SelfHealWatchdog

    def boom():
        raise RuntimeError("s3cr3t-token")
    wd = SelfHealWatchdog(components=[Component(
        "x", "X", lambda: {"state": "down"}, restart=boom)])
    comp = wd.check_once()["components"][0]
    assert comp["action"] == "restart_failed"
    assert comp["restart_error"] == "RuntimeError"
    assert "s3cr3t" not in str(comp)


def test_probe_sidecar_garbage_judged(monkeypatch):
    import src.dual_engine.computer as dc
    from src.reliability.self_heal import _probe_sidecar
    monkeypatch.setattr(dc, "default_sidecar_status", lambda: {
        "state": {"secret": "s3cr3t"}, "emergency_stopped": "false",
        "pid": {"x": 1}})
    out = _probe_sidecar()
    assert out["state"] == "unknown"
    assert "s3cr3t" not in out["detail"]
    monkeypatch.setattr(dc, "default_sidecar_status", lambda: {
        "state": "failed", "emergency_stopped": "false",
        "global_emergency_stop": "false"})
    out = _probe_sidecar()
    assert out["state"] == "down"  # "false" must not mask as estop
    for garbage in ("garbage", None, 42):
        monkeypatch.setattr(dc, "default_sidecar_status",
                            lambda g=garbage: g)
        assert _probe_sidecar()["state"] == "unknown"
    monkeypatch.setattr(dc, "default_sidecar_status", lambda: {
        "state": "failed", "emergency_stopped": True})
    assert _probe_sidecar()["state"] == "degraded"


def test_probe_supervised_garbage_judged(monkeypatch):
    import src.workers.process_supervisor as ps
    from src.reliability.self_heal import _probe_supervised
    monkeypatch.setattr(ps, "read_status", lambda d, n: {
        "state": {"secret": "s3cr3t"}, "restart_count": {"x": 1},
        "last_exit_reason": {"secret": "s3cr3t"}, "pid": "12"})
    out = _probe_supervised("w", "W")
    assert out["state"] == "unknown"
    assert "s3cr3t" not in out["detail"]
    monkeypatch.setattr(ps, "read_status", lambda d, n: {
        "state": "dead_letter", "restart_count": 3,
        "last_exit_reason": "boom"})
    out = _probe_supervised("w", "W")
    assert out["state"] == "down" and "3" in out["detail"]


def test_sidecar_restart_endpoint_garbage_not_ok(monkeypatch):
    import src.dual_engine.computer as dc
    from fastapi import HTTPException
    from src.gateway import system_health as sh
    from src.gateway.system_health import sidecar_restart

    async def direct(key, fn, timeout):
        return fn()
    monkeypatch.setattr(sh, "_run_control", direct)
    monkeypatch.setattr(dc, "default_restart_probe_timeout_s",
                        lambda: 5.0)
    for ret in ("garbage", None, {"state": "failed"}, {"ok": False}):
        monkeypatch.setattr(dc, "restart_default_sidecar",
                            lambda r=ret: r)
        with pytest.raises(HTTPException) as ei:
            asyncio.run(sidecar_restart(principal="root"))
        assert ei.value.status_code == 503
    monkeypatch.setattr(dc, "restart_default_sidecar",
                        lambda: {"state": "running", "pid": 7})
    out = asyncio.run(sidecar_restart(principal="root"))
    assert out["ok"] is True and out["sidecar"]["state"] == "running"


def test_sidecar_restart_endpoint_exc_no_secret_ride(monkeypatch):
    import src.dual_engine.computer as dc
    from fastapi import HTTPException
    from src.gateway import system_health as sh
    from src.gateway.system_health import sidecar_restart

    async def direct(key, fn, timeout):
        return fn()
    monkeypatch.setattr(sh, "_run_control", direct)
    monkeypatch.setattr(dc, "default_restart_probe_timeout_s",
                        lambda: 5.0)

    def boom():
        raise dc.SidecarUnavailableError("token s3cr3t leaked")
    monkeypatch.setattr(dc, "restart_default_sidecar", boom)
    with pytest.raises(HTTPException) as ei:
        asyncio.run(sidecar_restart(principal="root"))
    assert "s3cr3t" not in str(ei.value.detail)


def test_sidecar_health_check_garbage_judged(monkeypatch):
    import src.dual_engine.computer as dc
    monkeypatch.setattr(dc, "default_sidecar_status", lambda: {
        "state": {"secret": "s3cr3t"}, "emergency_stopped": "false",
        "global_emergency_stop": "false",
        "survivor_auto_recovery": "false",
        "health_probe_failures": {"x": 1},
        "orphaned_pids": "123", "needs_manual_restart": "false",
        "status": "healthy", "display_status": "fake",
        "user_message": "fake"})
    out = dc.sidecar_health_check()
    assert out["status"] == "degraded"
    assert out["display_status"] != "fake"
    assert "s3cr3t" not in str(out)
    assert out["needs_manual_restart"] is False
    monkeypatch.setattr(dc, "default_sidecar_status", lambda: "garbage")
    assert dc.sidecar_health_check()["status"] == "degraded"
