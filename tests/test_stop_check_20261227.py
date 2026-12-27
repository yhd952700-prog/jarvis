"""Stop-check guards (2026-12-27): garbage stop shapes fail closed."""
from __future__ import annotations

import asyncio
import json
import sys
import threading
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.desktop.stop import _candidate_ports, _still_listening, stop_installed  # noqa: E402


class _Proc:
    def __init__(self, pid, exe, cmdline):
        self.pid = pid
        self.info = {"pid": pid, "name": "x", "exe": exe, "cmdline": cmdline}
        self.alive = True
        self.terminated = False

    def terminate(self):
        self.terminated = True
        self.alive = False

    def kill(self):
        self.alive = False

    def wait(self, timeout=None):
        return 0

    def is_running(self):
        return self.alive

    def status(self):
        return "running" if self.alive else "zombie"


def _fake_psutil(monkeypatch, procs, conns=()):
    fake = types.ModuleType("psutil")
    fake.STATUS_ZOMBIE = "zombie"
    fake.CONN_LISTEN = "LISTEN"
    fake.process_iter = lambda attrs=None: iter(procs)
    fake.net_connections = lambda kind=None: list(conns)
    monkeypatch.setitem(sys.modules, "psutil", fake)
    return fake


def test_stop_installed_garbage_root_timeout(monkeypatch, tmp_path):
    _fake_psutil(monkeypatch, [])
    for bad_root in (["x"], {"secret": 1}, 123, "", "  ", b"/tmp"):
        result = stop_installed(bad_root, timeout=0.1)
        assert result["stopped"] is False
        assert "secret" not in json.dumps(result)
    for bad_timeout in ("x", [1], float("inf"), float("nan"), True, -5, 10**9):
        result = stop_installed(tmp_path, timeout=bad_timeout)
        assert result["stopped"] is True  # judged default, no hang/crash


def test_stop_installed_garbage_proc_rows(monkeypatch, tmp_path):
    good = _Proc(42001, str(tmp_path / "python.exe"),
                 [str(tmp_path / "python.exe"), "-m", "src.gateway"])
    rows = [
        _Proc("42002", str(tmp_path / "python.exe"), ["-m", "src.gateway"]),
        _Proc(True, str(tmp_path / "python.exe"), ["-m", "src.gateway"]),
        _Proc(42003, ["python.exe"], ["-m", "src.gateway"]),
        _Proc(42004, str(tmp_path / "python.exe"), "not-a-list"),
        _Proc(42005, str(tmp_path / "python.exe"), [123, None, {"s": 1}]),
        object(),
        good,
    ]
    _fake_psutil(monkeypatch, rows)
    result = stop_installed(tmp_path, timeout=0.1)
    assert good.terminated is True
    assert [m["pid"] for m in result["matched"]] == [42001]
    assert result["stopped"] is True


def test_candidate_ports_garbage(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    for payload in ('[1,2]', '{"port": true}', '{"port": 99999}',
                    '{"port": "8443"}', '{"port": -1}', 'null'):
        (run / "instance.json").write_text(payload)
        assert _candidate_ports(tmp_path, []) == []
    (run / "instance.json").write_text('{"port": 19052}')
    assert _candidate_ports(tmp_path, [{"cmd": 123}, "x", None,
                                       {"cmd": "x --https"}]) == [8443, 19052]


def test_still_listening_garbage_fails_closed():
    class Conn:
        def __init__(self, status, port):
            self.status = status
            self.laddr = types.SimpleNamespace(port=port) if port else None

    fake = types.SimpleNamespace(CONN_LISTEN="LISTEN")
    fake.net_connections = lambda kind=None: [Conn("ESTABLISHED", 8443)]
    assert _still_listening(fake, [8443]) == []
    fake.net_connections = lambda kind=None: [Conn("LISTEN", 8443)]
    assert _still_listening(fake, [8443]) == [8443]
    for conns in ([object()], [Conn("LISTEN", "8443")], [Conn("LISTEN", None)],
                  "not-a-list", None):
        fake.net_connections = lambda kind=None, c=conns: c
        assert _still_listening(fake, [8443]) == [8443]


def test_team_stop_all_garbage_rows():
    from src.ai.team_service import TeamService

    svc = TeamService.__new__(TeamService)
    svc._ensure_members = lambda: None
    marked, cancelled = [], []
    svc._mark_final = lambda tid: marked.append(tid)
    rows = {
        "running": [{"task_id": "t1"}, {"task_id": ["secret"]},
                    {"nope": 1}, "junk", None, {"task_id": ""}],
        "awaiting_approval": [{"task_id": "t2"}],
    }

    class Store:
        def list_tasks(self, status=None, limit=200):
            return rows[status]

        def cancel_task(self, task_id, reason):
            cancelled.append(task_id)
            return {"task_id": task_id}

    svc._explicit_store = Store()
    import src.ai.team_service as ts
    orig = ts._sync_team_task_to_ledger
    ts._sync_team_task_to_ledger = lambda record, **kw: None
    try:
        result = svc.stop_all(["secret-principal"])
    finally:
        ts._sync_team_task_to_ledger = orig
    assert result["cancelled"] == ["t1", "t2"]
    assert marked == ["t1", "t2"] and cancelled == ["t1", "t2"]
    assert "secret" not in json.dumps(result)


def test_tray_and_resident_stop_tampered():
    # Tray poller stop override must survive tampered _stop/_thread
    # (mixin already judges; override bypassed it).
    from src.desktop.tray_state import TrayStatePoller

    poller = TrayStatePoller.__new__(TrayStatePoller)
    poller._stop = "not-event"
    poller._thread = "not-thread"
    poller.stop()  # no crash
    poller._stop = threading.Event()
    poller._thread = None
    poller.stop()
    assert poller._stop.is_set() is True

    from src.ai.resident_pump import ResidentPump

    pump = ResidentPump.__new__(ResidentPump)
    pump._task = "not-a-task"
    pump.state = {"secret": 1}
    asyncio.run(pump.stop())  # no crash, state judged
    assert pump.state == "idle"
