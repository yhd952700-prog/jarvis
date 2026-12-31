"""worker-check-c guards: residual worker shapes fail-closed."""
import asyncio

import pytest

from src.workers import _support, runner, scheduler


def _scan(monkeypatch, journal):
    monkeypatch.setattr(runner, "get_execution_journal", lambda: journal)
    calls = []
    monkeypatch.setattr(runner, "audit",
                        lambda a, o, d: calls.append((a, o, d)))
    return runner._startup_execution_scan(), calls


def test_verify_false_or_garbage_never_reads_verified(monkeypatch):
    class CP:
        def to_dict(self):
            return {"seq": 1}

    class Item:
        execution_id = "e1"

    for verdict in (False, None, "false", 0, {"ok": True}):
        class Journal:
            def incomplete_executions(self):
                return [Item()]

            def latest_checkpoint(self, i):
                return CP()

            def verify_checkpoint(self, i, cp):
                return verdict

        _, calls = _scan(monkeypatch, Journal())
        entry = calls[-1][2]["checkpoints"][0]
        assert entry["verified"] is False, verdict
    for verdict in (True, "cp"):
        class Journal:
            def incomplete_executions(self):
                return [Item()]

            def latest_checkpoint(self, i):
                return CP()

            def verify_checkpoint(self, i, cp):
                return cp if verdict == "cp" else True

        _, calls = _scan(monkeypatch, Journal())
        assert calls[-1][2]["checkpoints"][0]["verified"] is True


def test_scan_bad_row_generator_and_duplicates(monkeypatch):
    class Item:
        def __init__(self, i):
            self.execution_id = i

    class Bad:
        @property
        def execution_id(self):
            raise RuntimeError("boom token=s3cr3t")

    class Journal:
        def incomplete_executions(self):
            return (x for x in [Bad(), Item("e1"), Item("e1"), Item("e2")])

        def latest_checkpoint(self, i):
            return None

    found, calls = _scan(monkeypatch, Journal())
    assert found == 2
    assert calls[-1][2]["executions"] == ["e1", "e2"]
    assert "s3cr3t" not in repr(calls)

    class Garbage:
        def incomplete_executions(self):
            return "e1e2"

    found, calls = _scan(monkeypatch, Garbage())
    assert found == -1
    assert calls[-1][1] == "failure"


def test_sensitive_key_variants_and_detail_text_judged(monkeypatch):
    calls = []
    monkeypatch.setattr(_support, "log_event",
                        lambda *a, **k: calls.append((a, k)))
    _support.audit("a", "success", {
        "bearer": "s3cr3t", "cookie": "s3cr3t", "session_id": "s3cr3t",
        "auth": "s3cr3t", "x-api-key": "s3cr3t", "passwd2": "s3cr3t",
        "ctrl": "a\x00b\x1bc", "big_float": 1e308, "ok": "fine", "n": 1.5})
    details = calls[-1][1]["details"]
    assert "s3cr3t" not in repr(details)
    assert "\x00" not in repr(details) and "\x1b" not in repr(details)
    assert details["big_float"] is None
    assert details["ok"] == "fine" and details["n"] == 1.5


def test_main_argv_garbage_shapes_parser_error():
    for fn in (runner.main, scheduler.main):
        for bad in (42, [42], "--no-local-scheduler", b"--help", [None]):
            with pytest.raises(SystemExit) as exc:
                fn(bad)
            assert exc.value.code == 2


def _host(monkeypatch, local, *, busy=None, build_error=False):
    import src.tasks.local_handlers as lh
    import src.tasks.scheduler_host as sh

    released = []

    class Guard:
        def release(self):
            released.append("guard")

    monkeypatch.setattr(sh, "claim_local_scheduler_owner", lambda: Guard())
    monkeypatch.setattr(sh, "host_lease_busy_reason", lambda loc: busy)
    if build_error:
        def boom(audit_sink=None):
            raise RuntimeError("build boom token=s3cr3t")
        monkeypatch.setattr(lh, "build_local_scheduler", boom)
    else:
        monkeypatch.setattr(lh, "build_local_scheduler",
                            lambda audit_sink=None: local)
    monkeypatch.setattr(_support, "audit", lambda *a: None)
    stop = asyncio.Event()
    stop.set()
    monkeypatch.setattr(_support, "install_stop_handlers", lambda loop: stop)
    return released


class _Local:
    db_path = "/tmp/x.db"

    def __init__(self, released, *, fail=()):
        self.released = released
        self.fail = fail

    def run(self):
        async def _r():
            raise RuntimeError("run boom token=s3cr3t")
        return _r()

    def stop(self):
        if "stop" in self.fail:
            raise RuntimeError("stop boom token=s3cr3t")

    def stats(self):
        if "stats" in self.fail:
            raise RuntimeError("stats boom token=s3cr3t")
        return {}

    def dead_letter_count(self):
        if "dead" in self.fail:
            raise RuntimeError("dead boom token=s3cr3t")
        return {"token": "s3cr3t"}

    def close(self):
        self.released.append("closed")
        if "close" in self.fail:
            raise RuntimeError("close boom token=s3cr3t")


def test_host_cleanup_failures_never_leak_guard_or_mask(monkeypatch):
    released = []
    local = _Local(released, fail=("stop", "stats", "dead", "close"))
    host_released = _host(monkeypatch, local)
    monkeypatch.setattr(_support, "install_stop_handlers",
                        lambda loop: asyncio.Event())
    rc = asyncio.run(_support.run_local_scheduler_host(
        enabled=True, poll_interval=0.01))
    assert rc == 1
    assert "closed" in released and "guard" in host_released


def test_host_build_and_busy_close_failures_release_guard(monkeypatch):
    released = _host(monkeypatch, None, build_error=True)
    rc = asyncio.run(_support.run_local_scheduler_host(
        enabled=True, poll_interval=0.01))
    assert rc == 1
    assert released == ["guard"]

    released2 = []
    local = _Local(released2, fail=("close",))
    host_released2 = _host(monkeypatch, local, busy="busy")
    rc = asyncio.run(_support.run_local_scheduler_host(
        enabled=True, poll_interval=0.01))
    assert rc == 0
    assert "guard" in host_released2
