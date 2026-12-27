import asyncio

import pytest


def test_restart_guard_inputs_judged(monkeypatch):
    from src.ai import bot_patrol as bp
    seen = {}
    def fake_core(name, payload, space_id=None, client=None):
        seen.update(payload)
        return {"action": "restart", "recent_restarts": "abc"}
    monkeypatch.setattr(bp, "_core_call", fake_core)
    state = {"restarts": "12345", "escalated_window": {"secret": "x"}}
    bp._restart_guard(probation={"x": 1}, bot_state=state, now=1000.0,
                      window_seconds=float("inf"), max_restarts="3",
                      probation_max_restarts=True, base_backoff_seconds=-5)
    assert seen["restarts"] == [] and seen["escalated_window"] is None
    assert seen["probation"] == "probation"  # garbage -> strictest
    assert seen["window_seconds"] == bp.WINDOW_SECONDS
    assert seen["max_restarts"] == bp.MAX_RESTARTS
    assert seen["probation_max_restarts"] == bp.PROBATION_MAX_RESTARTS
    assert seen["base_backoff_seconds"] == 0.0
    assert state["restarts"] == []  # bare-string reply not split into chars
    state2 = {"restarts": [900.0, {"s": 1}, "x", None, float("nan"), True, -1]}
    bp._restart_guard(probation="promoted", bot_state=state2, now=1000.0,
                      window_seconds=3600, max_restarts=3,
                      probation_max_restarts=1, base_backoff_seconds=60)
    assert seen["restarts"] == [900.0] and seen["probation"] == "promoted"


def test_default_restarter_tampered_pump():
    from src.ai.bot_patrol import _default_restarter
    calls = []
    class Pump:
        _task = "alive"
        state = "stopped"
        stop_reason = "x"
        async def stop(self): calls.append("stop")
        async def start(self): calls.append(("start", self.state, self.stop_reason))
    asyncio.run(_default_restarter(Pump()))
    assert calls == [("start", "idle", None)]  # garbage task not alive, no crash
    class Pump2:
        _task = None
        state = {"secret": 1}
        async def start(self): calls.append("start2")
    asyncio.run(_default_restarter(Pump2()))
    assert "start2" in calls
    class Pump3:
        pass
    with pytest.raises((TypeError, AttributeError)):
        asyncio.run(_default_restarter(Pump3()))


def test_switch_port_garbage_no_fake_restart(monkeypatch, tmp_path):
    from src.desktop import repair
    monkeypatch.setattr(repair, "port_is_free", lambda p: True)
    monkeypatch.setattr(repair, "http_json", lambda *a, **k: {"status": "ok"})
    calls = []
    class Svc:
        port = 19052
        base_url = "http://x"
        last_error = {"secret": "tok"}
        def is_running(self): return "false"
        def stop(self): calls.append("stop"); return {"stopped": True}
        def start(self, timeout=None, allow_port_fallback=None):
            calls.append(("start", timeout)); return "false"
    out = repair.switch_port(Svc(), requested=True, timeout=float("nan"),
                             log_dir=tmp_path)
    assert out["ok"] is False  # start returning "false" is not success
    assert "stop" not in calls  # is_running "false" does not stop anything
    assert calls and calls[0][1] == repair.START_TIMEOUT
    assert "tok" not in str(out)
    out2 = repair.switch_port(Svc(), requested={"x": 1}, log_dir=tmp_path)
    assert out2["ok"] is False  # garbage requested, no crash, no port 1


def test_change_data_dir_restart_flag_judged(monkeypatch, tmp_path):
    from src.desktop import repair
    calls = []
    class Svc:
        base_url = "http://x"
        last_error = {"secret": "tok"}
        def is_running(self): return True
        def stop(self): calls.append("stop"); return {"stopped": True}
        def start(self, timeout=None, allow_port_fallback=None):
            calls.append("start"); return "false"
    monkeypatch.setattr(repair, "http_json", lambda *a, **k: {"status": "ok"})
    monkeypatch.setattr(repair, "desktop_config_path",
                        lambda: tmp_path / "desktop.json")
    monkeypatch.delenv(repair.DATA_DIR_ENV, raising=False)
    monkeypatch.delenv(repair.LOG_DIR_ENV, raising=False)
    target = tmp_path / "data"
    out = repair.change_data_dir(target, service=Svc(), restart="false",
                                 timeout="x", log_dir=tmp_path)
    assert calls == []  # restart="false" never stops/starts the gateway
    assert out["ok"] is True
    out2 = repair.change_data_dir(tmp_path / "data2", service=Svc(),
                                  restart=True, timeout=float("inf"),
                                  log_dir=tmp_path)
    assert out2["ok"] is False and "tok" not in str(out2)


def test_desktop_app_restart_flags_judged():
    from src.desktop.app import DesktopApp
    app = DesktopApp.__new__(DesktopApp)
    app._closing = "false"; app._boot_pending = False; app._stopping = False
    app._restart_after_stop = False
    calls = []
    class Svc:
        def is_running(self): return True
    app.service = Svc()
    app._stop_service = lambda source=None: calls.append(("stop", source))
    app._begin_boot = lambda note=None: calls.append(("boot", note))
    app._restart_service()
    assert calls == [("stop", "restart")] and app._restart_after_stop is True
    # garbage restart-after-stop must not boot after a plain stop
    app2 = DesktopApp.__new__(DesktopApp)
    app2._closing = False; app2._boot_pending = False; app2._stopping = False
    app2._restart_after_stop = "false"; app2._labels = {}
    class Svc2:
        def is_running(self): return False
    app2.service = Svc2()
    app2._refresh_status_text = lambda running=None: None
    boots = []
    app2._begin_boot = lambda note=None: boots.append(note)
    DesktopApp._stop_service(app2)
    assert boots == [] and app2._restart_after_stop is False


def test_sidecar_restart_clean_fence_garbage():
    from src.dual_engine import computer as dc
    class Sup:
        def __init__(self, status): self._s = status
        def status(self): return self._s
    good = {"state": "running", "pid": 123, "emergency_stopped": False,
            "orphaned_pids": [], "health_probe_failures": 0}
    assert dc._raise_if_restart_not_clean(Sup(good))["pid"] == 123
    for bad in ({**good, "pid": "123"}, {**good, "pid": True},
                {**good, "emergency_stopped": "false"},
                {**good, "orphaned_pids": "x"},
                {**good, "health_probe_failures": "0"},
                {"state": "running"}, "running", None):
        with pytest.raises(dc.SidecarUnavailableError) as ei:
            dc._raise_if_restart_not_clean(Sup(bad))
        assert "secret" not in str(ei.value)
    with pytest.raises(dc.SidecarUnavailableError) as ei:
        dc._raise_if_restart_not_clean(
            Sup({**good, "orphaned_pids": [{"secret": "tok"}]}))
    assert "tok" not in str(ei.value)


def test_restart_cancel_event_garbage_fail_closed():
    from src.common.restart_value import judged_cancelled
    assert judged_cancelled(None) is False
    class Ev:
        def __init__(self, v): self._v = v
        def is_set(self): return self._v
    assert judged_cancelled(Ev(True)) is True
    assert judged_cancelled(Ev(False)) is False
    assert judged_cancelled(Ev("false")) is True  # unknown shape: abandon
    assert judged_cancelled("event") is True
    class Boom:
        def is_set(self): raise RuntimeError("secret")
    assert judged_cancelled(Boom()) is True
