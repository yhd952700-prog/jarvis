"""close 后重开扫查第二批负测（2026-12-26）。

口径：stop() 置位停止事件后，同实例再 start() 必须真跑（清停止
事件），绝不返回成功却让线程立刻退出（假运行）。第一批修了
lifespan/redis/etcd/ingest；本批是线程类同形面。
"""
from __future__ import annotations

import asyncio
import logging
import threading
import time


def _wait(pred, timeout=3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if pred():
            return True
        time.sleep(0.01)
    return pred()


def test_background_verifier_restart_after_stop_ticks_again():
    from src.reliability.checkpointer import BackgroundVerifier

    class _Store:
        def verify_incremental(self, max_events=None):
            return {"segment_verified": True}

        def verification_coverage(self):
            return {"uncovered_events": 0, "invalid_checkpoint_count": 0,
                    "checkpoint_count": 1, "coverage_ratio": 1.0,
                    "rooted_at_genesis": True}

    v = BackgroundVerifier(lambda: _Store(), incremental_interval_sec=0.02)
    assert v.start() is True
    assert _wait(lambda: v.stats.snapshot()["ticks"] >= 1)
    v.stop(timeout=2)
    ticks = v.stats.snapshot()["ticks"]
    assert v.start() is True
    try:
        assert _wait(lambda: v.stats.snapshot()["ticks"] > ticks), \
            "restart after stop never ticked (stop event not cleared)"
        assert v.running
    finally:
        v.stop(timeout=2)


def test_probe_mixin_restart_after_stop_runs_again():
    from src.common.thread_stop import StoppableThreadMixin

    class Probe(StoppableThreadMixin):
        def __init__(self):
            self._stop = threading.Event()
            self._thread = None
            self.interval_s = 0.01
            self.calls = 0

        def check_once(self):
            self.calls += 1
            return "ok"

    probe = Probe()
    log = logging.getLogger("test-close-reopen2")
    assert probe._start_probe(
        name="t-probe2", failure_message="x", log=log) is True
    assert _wait(lambda: probe.calls >= 1)
    probe.stop()
    calls = probe.calls
    assert probe._start_probe(
        name="t-probe2", failure_message="x", log=log) is True
    try:
        assert _wait(lambda: probe.calls > calls), \
            "probe restart after stop never ran"
    finally:
        probe.stop()


def test_loop_stall_watchdog_restart_after_stop():
    from src.gateway.main import LoopStallWatchdog

    async def scenario():
        wd = LoopStallWatchdog(threshold=60.0)
        wd.start()
        await asyncio.sleep(0.05)
        wd.stop()
        await asyncio.sleep(0.05)
        wd.start()
        try:
            await asyncio.sleep(0.05)
            assert not wd._stop.is_set(), "stop event still set after restart"
            assert wd._thread is not None and wd._thread.is_alive()
            assert wd._task is not None and not wd._task.done()
        finally:
            wd.stop()
            await asyncio.sleep(0.05)

    asyncio.run(scenario())


def test_broker_restart_after_stop_clears_stop(tmp_path):
    from src.gateway.local_proof import _Broker

    broker = _Broker(str(tmp_path / "proof.sock"))
    broker.start()
    assert broker.wait_until_ready(timeout=2)
    broker.stop()
    if broker._thread is not None:
        broker._thread.join(timeout=2)
    broker.start()
    try:
        assert broker.wait_until_ready(timeout=2), \
            "broker restart after stop never became ready"
    finally:
        broker.stop()


def test_dispatch_lease_renewer_restart_after_stop(monkeypatch):
    import src.integrations.paperclip.task_dispatch as td
    from src.gateway.tasks_api import _DispatchLeaseRenewer

    beats = []

    class _Store:
        def heartbeat(self, run_id=None, space_id=None):
            beats.append(run_id)

    monkeypatch.setattr(td, "get_dispatch_store", lambda: _Store())
    renewer = _DispatchLeaseRenewer("run-1", "s1", interval=0.02).start()
    assert _wait(lambda: len(beats) >= 1)
    renewer.stop()
    count = len(beats)
    renewer.start()
    try:
        assert _wait(lambda: len(beats) > count), \
            "renewer restart after stop never heartbeated"
    finally:
        renewer.stop()


def test_dpi_watcher_restart_after_stop_schedules_again(monkeypatch):
    import src.desktop.dpi as dpi

    scheduled = []

    class _Root:
        def after(self, ms, fn):
            scheduled.append(fn)

        def winfo_id(self):
            return 0

    monkeypatch.setattr(dpi, "apply_tk_scaling", lambda root: 96)
    watcher = dpi.DpiWatcher(_Root(), lambda v: None)
    monkeypatch.setattr(watcher, "_read_work_area", lambda: None)
    monkeypatch.setattr(watcher, "_install_wndproc", lambda: None)
    monkeypatch.setattr(watcher, "_restore_wndproc", lambda: None)
    watcher.start()
    assert scheduled
    watcher.stop()
    scheduled.clear()
    watcher.start()
    assert scheduled, "dpi watcher restart after stop never scheduled poll"
