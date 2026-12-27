import os, subprocess, sys, tempfile

GARBAGE = ["x", [], {}, None, True, float("nan"), float("inf"), -1, 0, 1e308, "5", "false"]

def test_interval_value_judgement():
    from src.common.interval_value import interval_ms_or_default, interval_seconds_or_default
    assert interval_seconds_or_default(0.25, 2.0) == 0.25
    for v in GARBAGE:
        assert interval_seconds_or_default(v, 2.0) == 2.0, v
    assert interval_seconds_or_default(99999, 2.0, high=60.0) == 2.0
    # documented disable: finite <= 0 only when caller allows it
    assert interval_seconds_or_default(0, 0.04, allow_zero=True) == 0.0
    assert interval_seconds_or_default(-1, 0.04, allow_zero=True) == 0.0
    assert interval_seconds_or_default(float("nan"), 0.04, allow_zero=True) == 0.04
    # ms surface clamps valid numbers, garbage reads default
    assert interval_ms_or_default(50, 1000, low=200, high=10000) == 200
    assert interval_ms_or_default(99999, 1000, low=200, high=10000) == 10000
    for v in ["x", [], {}, None, True, float("nan"), float("inf"), -1, 0, "5"]:
        assert interval_ms_or_default(v, 1000, low=200, high=10000) == 1000, v
    assert interval_ms_or_default(5, 1000, low=200, high=10000) == 200

def test_coalesce_stream_garbage_interval_no_crash():
    from src.ai.providers import _coalesce_stream
    for v in ["x", [], True, float("nan"), float("inf"), "0.04"]:
        assert list(_coalesce_stream(["a", "b", "c"], interval=v)) == ["a", "bc"], v
    assert list(_coalesce_stream(["a", "b"], interval=0)) == ["a", "b"]

def test_parent_watch_garbage_interval_still_fires():
    from src.common.parent_watch import watch_parent
    for v in ["x", [], float("nan"), -1, True]:
        parent = subprocess.Popen([sys.executable, "-c", "pass"])
        fired = []
        thread = watch_parent(None, parent_pid=parent.pid, interval=v,
                              on_exit=lambda: fired.append(1))
        assert thread is not None
        thread.join(5)
        parent.wait()
        assert fired == [1], v

def test_upgrade_interval_garbage_no_crash():
    from src.upgrade.orchestrator import probe_gateway_health, wait_for_lock_release
    for v in ["x", [], float("nan"), -1, True, float("inf")]:
        r = wait_for_lock_release(tempfile.mkdtemp(), pid=os.getpid(),
                                  timeout=1, interval=v)
        assert r["released"] is False and r["pid_alive"] is True, (v, r)
    r = probe_gateway_health(port=9, timeout=1, interval="x")
    assert r["ok"] is False

def test_sse_and_startup_probe_delegate_interval():
    import inspect
    from src.gateway import desktop_control
    from src.upgrade import startup_probe
    assert "int(interval_ms)" not in inspect.getsource(desktop_control)
    assert "float(config.health_probe_interval_seconds)" not in inspect.getsource(startup_probe)
