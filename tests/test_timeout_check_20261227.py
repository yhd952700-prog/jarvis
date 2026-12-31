import asyncio, subprocess, sys, time

GARBAGE = ["x", [], {}, None, True, float("nan"), float("inf"), -1, 0, 1e308, "5", "false"]

def test_timeout_value_judgement():
    from src.common.timeout_value import retry_allowed, timeout_seconds_or_default
    assert timeout_seconds_or_default(5, 10.0) == 5.0
    assert timeout_seconds_or_default(0.05, 10.0) == 0.05
    for v in GARBAGE:
        assert timeout_seconds_or_default(v, 10.0) == 10.0, v
    assert timeout_seconds_or_default(99999, 10.0, high=60.0) == 10.0
    assert retry_allowed(True) is True
    for v in [False, "false", "true", 1, None, []]:
        assert retry_allowed(v) is False, v

def test_resident_wait_stopped_garbage_no_crash():
    from src.ai.resident_pump import ResidentPump
    async def go(v):
        pump = ResidentPump.__new__(ResidentPump)
        pump._task = asyncio.create_task(asyncio.sleep(0.05))
        pump.state = "running"
        pump.status = lambda: {"state": "done"}
        return await pump.wait_stopped(timeout=v)
    for v in ["x", [], float("nan"), -1, True]:
        assert asyncio.run(go(v)) == {"state": "done"}

def test_desktop_stop_process_garbage_uses_default():
    from src.desktop.service import stop_process
    for v in ["x", [], float("nan"), True]:
        p = subprocess.Popen([sys.executable, "-c", "import time;time.sleep(0.05)"])
        r = stop_process(p, timeout=v)
        assert r["stopped"] is True and r["forced"] is False, (v, r)

def test_a2b_retry_false_string_never_retries():
    from src.gateway.a2b import run_reliable_operation
    calls = []
    def slow():
        calls.append(1); time.sleep(0.3); return 1
    r = run_reliable_operation("k", "l", slow, max_attempts=3,
        timeout_seconds=0.05, retry_on_timeout="false", sleep=lambda s: None)
    assert r["attempts"] == 1 and len(calls) == 1
    # garbage/huge timeout falls back, never overflow-masks the result
    r = run_reliable_operation("k", "l", lambda: 7, timeout_seconds=1e308)
    assert r["ok"] is True and r["result"] == 7
    r = run_reliable_operation("k", "l", lambda: 7, timeout_seconds=True)
    assert r["ok"] is True

def test_team_approve_meta_timeout_judged():
    import inspect
    from src.ai import team_service
    src = inspect.getsource(team_service)
    assert 'float(meta.get("timeout")' not in src
