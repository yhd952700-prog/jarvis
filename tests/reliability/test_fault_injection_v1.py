"""Route J first batch: controlled fault injection + light concurrency.

Loopback-only, ephemeral ports, tmp state only. No production, no large
load: 20 concurrent tool executions and 50 concurrent health probes.
Records recovery time / failure behaviour / p95 via printed JSON so a
run leaves numbers, not adjectives.
"""
from __future__ import annotations

import json
import os
import resource
import socket
import statistics
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx
import pytest

from src.ai.tool_registry import Tool, ToolRegistry, ToolRouter

ROOT = Path(__file__).resolve().parents[2]


def _get(url, timeout=2):
    # trust_env=False: ambient proxy vars must not hijack loopback probes.
    with httpx.Client(trust_env=False) as client:
        return client.get(url, timeout=timeout)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _start_server(port: int, tmp: Path) -> subprocess.Popen:
    env = dict(os.environ, AUDIT_DB_PATH=str(tmp / "audit.db"),
               PYTHONPATH=str(ROOT))
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.api.server:app",
         "--host", "127.0.0.1", "--port", str(port), "--log-level",
         "warning"],
        cwd=str(ROOT), env=env,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.time() + 30
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"server exited early rc={proc.returncode}")
        try:
            r = _get(f"http://127.0.0.1:{port}/health", timeout=1)
            if r.status_code == 200:
                return proc
        except httpx.HTTPError:
            time.sleep(0.2)
    proc.kill()
    raise RuntimeError("server did not become healthy in 30s")


def _stop(proc):
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=10)


@pytest.fixture
def server(tmp_path):
    port = _free_port()
    proc = _start_server(port, tmp_path)
    yield port, proc, tmp_path
    _stop(proc)


def test_service_kill_and_restart_recovers(server):
    port, proc, tmp = server
    assert _get(f"http://127.0.0.1:{port}/health",
                     timeout=2).status_code == 200
    killed_at = time.perf_counter()
    proc.kill()  # hard kill: crash simulation, not graceful stop
    proc.wait(timeout=10)
    with pytest.raises(httpx.HTTPError):
        _get(f"http://127.0.0.1:{port}/health", timeout=2)
    proc2 = _start_server(port, tmp)
    try:
        rto = time.perf_counter() - killed_at
        assert _get(f"http://127.0.0.1:{port}/health",
                         timeout=2).status_code == 200
        print("\n" + json.dumps({"fault": "service_kill_restart",
                                 "rto_s": round(rto, 2)}))
        assert rto < 30
    finally:
        _stop(proc2)


def test_network_disconnect_then_recover(server):
    port, proc, tmp = server
    dead = _free_port()  # nothing listening: disconnect simulation
    with pytest.raises(httpx.HTTPError):
        _get(f"http://127.0.0.1:{dead}/health", timeout=2)
    # Original service unaffected and still reachable after the fault.
    assert _get(f"http://127.0.0.1:{port}/health",
                     timeout=2).status_code == 200
    print("\n" + json.dumps({"fault": "network_disconnect",
                             "recovered": True}))


def test_task_timeout_bounded_and_registry_still_usable():
    reg = ToolRegistry(timeout_seconds=0.3)
    slow = Tool(tool_id="slow", name="slow", version="1",
                description="slow", capability="cap.slow",
                schema={"type": "object", "properties": {}},
                fn=lambda: time.sleep(3) or "late",
                permission="workspace.read")
    fast = Tool(tool_id="fast", name="fast", version="1",
                description="fast", capability="cap.fast",
                schema={"type": "object", "properties": {}},
                fn=lambda: "ok", permission="workspace.read")
    for tool in (slow, fast):
        reg.register(tool)
        assert reg.validate(tool.tool_id)
        assert reg.approve(tool.tool_id)
        assert reg.activate(tool.tool_id)
    router = ToolRouter(reg)
    started = time.perf_counter()
    assert not router.execute("cap.slow", {}).success
    elapsed = time.perf_counter() - started
    assert elapsed < 2.0
    # Task-level fault must not wedge the registry for the next task.
    res = router.execute("cap.fast", {})
    assert res.success
    assert res.output == "ok"
    print("\n" + json.dumps({"fault": "task_timeout",
                             "bounded_s": round(elapsed, 2),
                             "next_task_ok": True}))


def test_disk_full_write_fails_loudly_not_silently():
    if not Path("/dev/full").exists():
        pytest.skip("/dev/full unavailable on this platform")
    fd = os.open("/dev/full", os.O_WRONLY)
    try:
        with pytest.raises(OSError, match="No space"):
            os.write(fd, b"x" * 8192)
    finally:
        os.close(fd)
    print("\n" + json.dumps({"fault": "disk_full_dev_full",
                             "raised": "OSError"}))


def test_light_concurrent_tool_execution():
    reg = ToolRegistry(timeout_seconds=10)
    tool = Tool(tool_id="echo", name="echo", version="1",
                description="echo", capability="cap.echo",
                schema={"type": "object",
                        "properties": {"x": {"type": "integer"}},
                        "required": ["x"]},
                fn=lambda x: x * 2, permission="workspace.read")
    reg.register(tool)
    assert reg.validate("echo")
    assert reg.approve("echo")
    assert reg.activate("echo")
    router = ToolRouter(reg)
    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(
            lambda i: router.execute("cap.echo", {"x": i}), range(20)))
    elapsed = time.perf_counter() - started
    assert all(r.success and r.output == i * 2
               for i, r in enumerate(results))
    rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print("\n" + json.dumps({"load": "tool_concurrency", "n": 20,
                             "failures": 0,
                             "elapsed_s": round(elapsed, 2),
                             "rss_mb": round(rss_mb, 1)}))


def test_light_concurrent_health_probes(server):
    port, proc, tmp = server

    def probe(_):
        t0 = time.perf_counter()
        r = _get(f"http://127.0.0.1:{port}/health", timeout=5)
        return r.status_code, (time.perf_counter() - t0) * 1000

    with ThreadPoolExecutor(max_workers=10) as pool:
        outcomes = list(pool.map(probe, range(50)))
    codes = [c for c, _ in outcomes]
    lat = sorted(ms for _, ms in outcomes)
    p95 = lat[int(0.95 * len(lat)) - 1]
    assert codes.count(200) == 50
    print("\n" + json.dumps({"load": "health_concurrency", "n": 50,
                             "failures": 50 - codes.count(200),
                             "p50_ms": round(statistics.median(lat), 1),
                             "p95_ms": round(p95, 1)}))


def test_graceful_terminate_and_restart(server):
    port, proc, tmp = server
    proc.terminate()
    proc.wait(timeout=10)
    proc2 = _start_server(port, tmp)
    try:
        assert _get(f"http://127.0.0.1:{port}/health",
                    timeout=2).status_code == 200
        print("\n" + json.dumps({"fault": "graceful_terminate_restart",
                                 "recovered": True}))
    finally:
        _stop(proc2)


def test_ready_endpoint_answers(server):
    port, proc, tmp = server
    r = _get(f"http://127.0.0.1:{port}/ready", timeout=2)
    print("\n" + json.dumps({"probe": "ready", "status": r.status_code}))
    assert r.status_code in (200, 503)  # must answer, never hang


def test_concurrent_same_idempotency_key_single_execution(
        tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_IDEMPOTENCY_DB", str(tmp_path / "idem.db"))
    from src.gateway import idempotency as idem

    executions = {"n": 0}

    def create():
        executions["n"] += 1
        time.sleep(0.05)
        return {"id": executions["n"]}

    def attempt(_):
        try:
            idem.idempotent_response(
                "load-principal", "same-key", "POST", "/load",
                {"a": 1}, 200, create)
            return "ok"
        except Exception:
            return "conflict"  # 409 in-progress is acceptable

    with ThreadPoolExecutor(max_workers=10) as pool:
        outcomes = list(pool.map(attempt, range(10)))
    print("\n" + json.dumps({"load": "idempotent_concurrency", "n": 10,
                             "executions": executions["n"],
                             "ok": outcomes.count("ok"),
                             "conflict": outcomes.count("conflict")}))
    assert executions["n"] == 1
