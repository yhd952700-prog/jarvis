"""interval-check-b guards: residual interval/wait surfaces fail closed."""
import asyncio
import math
import os
import tempfile
import time

os.environ.setdefault(
    "AUDIT_DB_PATH",
    os.path.join(tempfile.mkdtemp(prefix="interval-b-"), "audit.db"))

import pytest


def test_desktop_wait_judged():
    from src.ai.desktop_control.controller import DesktopController

    c = DesktopController()
    for bad in ("x", "1", [], {}, True, -1, math.inf, math.nan, 10 ** 30):
        with pytest.raises(ValueError):
            c.wait(bad)
    assert c.wait(0).ok is True


def test_desktop_service_wait_not_bare_float():
    import inspect

    from src.ai.desktop_control import service

    src = inspect.getsource(service)
    assert 'float(p.get("seconds")' not in src


def test_chain_handler_interval_judged():
    from src.tasks.local_handlers import local_heartbeat

    class FakeScheduler:
        owner = "test"

    for bad in ([], {}, "x", True, math.inf, math.nan):
        with pytest.raises(ValueError):
            asyncio.run(local_heartbeat(FakeScheduler(), interval_seconds=bad))


def test_health_backup_interval_finite():
    from src.gateway.health import _audit_backup_view

    old = time.time() - 10_000_000
    for bad in (math.inf, math.nan):
        view = _audit_backup_view({
            "enabled": True, "ok": True, "last_backup_at": old,
            "last_backup_seq": 1, "generations": 1, "interval_sec": bad,
        })
        assert view["interval_sec"] is None
        assert view["state"] != "ok"


def test_boot_trace_interval_judged(monkeypatch):
    from src.desktop._runner import _boot_trace_interval

    for raw, expected in (("inf", 0.0), ("nan", 0.0), ("1e30", 3600.0),
                          ("-5", 0.0), ("x", 0.0), ("30", 30.0), ("", 0.0)):
        monkeypatch.setenv("JARVIS_BOOT_TRACEBACK_SEC", raw)
        assert _boot_trace_interval() == expected


def test_execution_checkpoint_interval_judged():
    from src.kernels.execution import ExecutionEngine

    assert ExecutionEngine(checkpoint_interval=5).checkpoint_interval == 5
    for bad in ("x", [], True, 0, -1, 1.5, math.nan):
        assert ExecutionEngine(
            checkpoint_interval=bad).checkpoint_interval == 100
