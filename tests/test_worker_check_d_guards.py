"""worker-check-d guards: evil subclass/secret/unbounded residual shapes."""
import asyncio

import pytest

from src.common import worker_value as w
from src.workers import _support, runner, scheduler

SECRET = "sk-proj-" + "A" * 40


class EvilStr(str):
    def strip(self, *a):
        raise RuntimeError(SECRET)

    def __iter__(self):
        yield from SECRET


class EvilInt(int):
    def __le__(self, other):
        raise RuntimeError(SECRET)

    __ge__ = __le__


class EvilList(list):
    def __len__(self):
        return 1

    def __iter__(self):
        return iter([SECRET] * 5000)


class EvilDict(dict):
    def items(self):
        return [(SECRET, SECRET)] * 5000


def test_evil_subclass_hooks_never_run_or_ride():
    assert w.clean_label(EvilStr("ok")) is None
    assert w.clean_detail_value(EvilStr("ok")) is None
    assert w.clean_detail_value(EvilInt(3)) is None
    assert w.clean_rc(EvilInt(0)) == 1
    assert w.clean_found(EvilInt(3)) == -1
    assert w.clean_audit_path(EvilStr("/tmp/x.db")) is None
    assert w.clean_detail_value(EvilList()) is None
    assert w.clean_details(EvilDict()) is None
    assert w.clean_argv(EvilList()) is False
    assert w.clean_argv([EvilStr("--x")]) is False
    # exact shapes still work
    assert w.clean_label("ok") == "ok"
    assert w.clean_detail_value([1, "a", {"b": True}]) == [1, "a", {"b": True}]
    assert w.clean_rc(0) == 0 and w.clean_found(3) == 3
    assert w.clean_argv(["--no-local-scheduler"]) == ["--no-local-scheduler"]


def test_secret_shaped_values_and_keys_never_ride_details():
    out = w.clean_details({
        "note": SECRET, "nested": {"x": SECRET}, "lst": [SECRET],
        SECRET: "v", "ok": "fine",
        "authToken": "v1", "privateKey": "v2", "mysecret": "v3",
        "author": "alice",
    })
    assert SECRET not in repr(out)
    assert out["note"] == "[redacted]"
    assert out["nested"] == {"x": "[redacted]"}
    assert out["lst"] == ["[redacted]"]
    assert out["authToken"] == "[redacted]"
    assert out["privateKey"] == "[redacted]"
    assert out["mysecret"] == "[redacted]"
    assert out["author"] == "alice" and out["ok"] == "fine"


def test_detail_text_bidi_surrogate_stripped_and_dag_bounded():
    out = w.clean_detail_value("a\u202eb\ud800c")
    assert "\u202e" not in out and "\ud800" not in out
    x = ["leaf"] * 64
    for _ in range(3):
        x = [x] * 64
    out = w.clean_detail_value(x)

    def count(v):
        if isinstance(v, list):
            return 1 + sum(count(i) for i in v)
        if isinstance(v, dict):
            return 1 + sum(count(i) for i in v.values())
        return 1

    assert count(out) <= 1100
    # big exact containers are sliced, not materialized whole
    assert len(w.clean_detail_value(list(range(100000)))) == 64
    assert len(w.clean_details({f"k{i}": i for i in range(100000)})) == 64


def test_argv_bounded_and_secret_never_echoed(capsys):
    assert w.clean_argv(["x"] * 1000) is False
    assert w.clean_argv(["--api-key", SECRET]) is False
    assert w.clean_argv(["x" * 10000]) is False
    for fn in (runner.main, scheduler.main):
        with pytest.raises(SystemExit) as exc:
            fn(["--api-key", SECRET])
        assert exc.value.code == 2
    assert SECRET not in capsys.readouterr().err


def test_scan_ids_evil_container_and_audit_path_shapes():
    class Row:
        execution_id = "e1"

    assert w.clean_scan_ids(EvilList()) is None
    assert w.clean_scan_ids([Row(), Row()]) == ["e1"]
    assert w.clean_scan_ids(x for x in [Row()]) == ["e1"]
    assert w.clean_audit_path("/tmp/\ud800.db") is None
    assert w.clean_audit_path("/tmp/\u202e.db") is None
    assert w.clean_audit_path("/tmp/audit.db") == "/tmp/audit.db"


def test_install_stop_handlers_evil_loop_neutral():
    class EvilLoop:
        @property
        def call_soon_threadsafe(self):
            raise RuntimeError(SECRET)

    with pytest.raises(ValueError) as exc:
        _support.install_stop_handlers(EvilLoop())
    assert SECRET not in str(exc.value)


def test_host_db_path_property_crash_never_masks(monkeypatch):
    import src.tasks.local_handlers as lh
    import src.tasks.scheduler_host as sh

    released = []

    class Guard:
        def release(self):
            released.append("guard")

    class Local:
        @property
        def db_path(self):
            raise RuntimeError(SECRET)

        async def run(self):
            await asyncio.sleep(0.01)

        def stop(self):
            pass

        def close(self):
            released.append("close")

        def dead_letter_count(self):
            return EvilInt(5)

        def stats(self):
            return {"note": SECRET}

    local = Local()
    monkeypatch.setattr(sh, "claim_local_scheduler_owner", lambda: Guard())
    monkeypatch.setattr(sh, "host_lease_busy_reason", lambda loc: None)
    monkeypatch.setattr(lh, "build_local_scheduler",
                        lambda audit_sink=None: local)
    stop = asyncio.Event()
    stop.set()
    monkeypatch.setattr(_support, "install_stop_handlers", lambda loop: stop)
    calls = []
    monkeypatch.setattr(_support, "log_event",
                        lambda *a, **k: calls.append((a, k)))
    rc = asyncio.run(_support.run_local_scheduler_host(enabled=True))
    assert rc == 0
    assert "guard" in released and "close" in released
    assert SECRET not in repr(calls)
