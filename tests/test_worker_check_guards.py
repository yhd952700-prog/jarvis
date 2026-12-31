"""worker-check guards: worker/scheduler entry shapes fail-closed."""
import asyncio
import math

import pytest

from src.workers import _support, runner, scheduler


def test_require_audit_env_whitespace_refused(monkeypatch):
    for bad in ("", "  ", "\t\n"):
        monkeypatch.setenv("AUDIT_DB_PATH", bad)
        with pytest.raises(RuntimeError):
            _support.require_audit_env()
    monkeypatch.setenv("AUDIT_DB_PATH", "/tmp/audit.db")
    _support.require_audit_env()


def test_audit_action_cannot_be_forged_and_shapes_judged(monkeypatch):
    calls = []
    monkeypatch.setattr(_support, "log_event",
                        lambda *a, **k: calls.append((a, k)))
    _support.audit("real.action", "success", {"action": "forged", "x": 1})
    assert calls[-1][1]["details"] == {"action": "real.action", "x": 1}
    for bad_details in ("str", [("a", 1)], None, 42, {1: "x"}):
        with pytest.raises(ValueError):
            _support.audit("a", "success", bad_details)
    for bad in ({"token": "x"}, ["a"], "", "  ", "a\nb", 42, None):
        with pytest.raises(ValueError):
            _support.audit(bad, "success", {})
        with pytest.raises(ValueError):
            _support.audit("a", bad, {})
    with pytest.raises(ValueError):
        _support.audit("a", "success", {}, correlation_id={"z": 1})
    _support.audit("a", "success", {}, correlation_id="corr-1")
    assert calls[-1][1]["correlation_id"] == "corr-1"


def test_poll_interval_nan_inf_rejected_everywhere():
    for bad in ("nan", "inf", "-inf", "1e400", "0", "-1"):
        with pytest.raises(SystemExit):
            scheduler.main(["--poll-interval", bad])
    for bad in (math.nan, math.inf, -1, 0, "1", {"x": 1}, True, None):
        with pytest.raises(ValueError):
            asyncio.run(_support.run_local_scheduler_host(
                enabled=False, poll_interval=bad))
        with pytest.raises(ValueError):
            asyncio.run(scheduler._run(bad, with_local_scheduler=False))


def test_enabled_only_true_starts_scheduler(monkeypatch):
    started = []

    async def fake_host(*, enabled, poll_interval=1.0):
        started.append(enabled)
        return 0

    monkeypatch.setattr(runner, "run_local_scheduler_host", fake_host)
    monkeypatch.setattr(runner, "require_audit_env", lambda: None)
    monkeypatch.setattr(runner, "_startup_execution_scan", lambda: 0)
    monkeypatch.setattr(runner, "audit", lambda *a: None)
    for bad in ("false", "true", 1, [True], None):
        assert asyncio.run(runner._run(with_local_scheduler=bad)) == 0
        assert started[-1] is False
    assert asyncio.run(runner._run(with_local_scheduler=True)) == 0
    assert started[-1] is True
    monkeypatch.setattr(scheduler, "run_local_scheduler_host", fake_host)
    monkeypatch.setattr(scheduler, "require_audit_env", lambda: None)
    monkeypatch.setattr(scheduler, "audit", lambda *a: None)
    assert asyncio.run(scheduler._run(0.5, with_local_scheduler="false")) == 0
    assert started[-1] is False


def test_startup_scan_garbage_never_crashes_or_rides(monkeypatch):
    class Item:
        def __init__(self, i):
            self.execution_id = i

    class Journal:
        def incomplete_executions(self):
            return ([Item({"token": "secret"}), Item("ok-1")]
                    + [Item(f"e{i}") for i in range(30)])

        def latest_checkpoint(self, i):
            raise RuntimeError("boom token=secret123")

    monkeypatch.setattr(runner, "get_execution_journal", lambda: Journal())
    calls = []
    monkeypatch.setattr(runner, "audit",
                        lambda a, o, d: calls.append((a, o, d)))
    assert runner._startup_execution_scan() == 31
    details = calls[-1][2]
    assert len(details["executions"]) <= 20
    assert len(details["checkpoints"]) <= 20
    assert all(isinstance(x, str) for x in details["executions"])
    assert "secret123" not in repr(details)
    assert "secret" not in repr(details["checkpoints"])


def test_install_stop_handlers_garbage_loop_rejected():
    for bad in (None, object(), {"x": 1}, "loop"):
        with pytest.raises(ValueError):
            _support.install_stop_handlers(bad)
