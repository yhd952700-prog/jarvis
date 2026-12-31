"""worker-check-b guards: residual worker shapes fail-closed."""
import asyncio
import math

import pytest

from src.workers import _support, runner, scheduler


def test_audit_details_values_sanitized_bounded(monkeypatch):
    calls = []
    monkeypatch.setattr(_support, "log_event",
                        lambda *a, **k: calls.append((a, k)))
    _support.audit("a", "success", {
        "secret": {"token": "s3cr3t"}, "api_key": "s3cr3t",
        "big": "x" * 100000, "n": math.nan, "inf": math.inf,
        "items": list(range(10000)), "nested": {"password": "s3cr3t", "ok": 1},
        "obj": object(), "count": 3, "name": "ok"})
    details = calls[-1][1]["details"]
    assert "s3cr3t" not in repr(details)
    assert len(repr(details)) < 10000
    assert details["count"] == 3 and details["name"] == "ok"
    assert details["nested"]["ok"] == 1


def test_startup_scan_checkpoint_sanitized(monkeypatch):
    class CP:
        def to_dict(self):
            return {"token": "s3cr3t", "blob": "y" * 100000, "seq": 7}

    class Item:
        execution_id = "e1"

    class Journal:
        def incomplete_executions(self):
            return [Item()]

        def latest_checkpoint(self, i):
            return CP()

        def verify_checkpoint(self, i, cp):
            pass

    monkeypatch.setattr(runner, "get_execution_journal", lambda: Journal())
    calls = []
    monkeypatch.setattr(runner, "audit", lambda a, o, d: calls.append(d))
    assert runner._startup_execution_scan() == 1
    assert "s3cr3t" not in repr(calls)
    assert len(repr(calls)) < 10000
    assert calls[-1]["checkpoints"][0]["checkpoint"]["seq"] == 7


def test_require_audit_env_control_rejected(monkeypatch):
    for bad in ("/tmp/a.db\nSECRET", "/tmp/a\t.db", "x" * 5000):
        monkeypatch.setenv("AUDIT_DB_PATH", bad)
        with pytest.raises(RuntimeError):
            _support.require_audit_env()


def test_run_rc_garbage_reads_failure(monkeypatch):
    async def fake_host(*, enabled, poll_interval=1.0):
        return {"token": "s3cr3t"}

    for mod, coro in ((runner, lambda: runner._run(with_local_scheduler=False)),
                      (scheduler, lambda: scheduler._run(0.5, with_local_scheduler=False))):
        monkeypatch.setattr(mod, "run_local_scheduler_host", fake_host)
        monkeypatch.setattr(mod, "require_audit_env", lambda: None)
        calls = []
        monkeypatch.setattr(mod, "audit", lambda a, o, d: calls.append((o, d)))
        if mod is runner:
            monkeypatch.setattr(runner, "_startup_execution_scan", lambda: 0)
        assert asyncio.run(coro()) == 1
        assert "s3cr3t" not in repr(calls)
        assert calls[-1][0] == "failure" and calls[-1][1]["rc"] == 1


def test_runner_found_garbage_not_riding(monkeypatch):
    async def fake_host(*, enabled, poll_interval=1.0):
        return 0

    monkeypatch.setattr(runner, "run_local_scheduler_host", fake_host)
    monkeypatch.setattr(runner, "require_audit_env", lambda: None)
    monkeypatch.setattr(runner, "_startup_execution_scan",
                        lambda: {"token": "s3cr3t"})
    calls = []
    monkeypatch.setattr(runner, "audit", lambda a, o, d: calls.append(d))
    assert asyncio.run(runner._run(with_local_scheduler=False)) == 0
    assert "s3cr3t" not in repr(calls)
