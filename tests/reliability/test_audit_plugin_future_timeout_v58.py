"""I/J v58: audit prune future timeout + plugin auto-start reschedule.

Probe-proven faults:
- ``wait_for_background_prune(timeout=None/inf)`` hung forever on an
  outstanding pass; garbage read as instant False; a scheduled pass
  with no published future (submit window) reported done (True).
- ``stop_plugin_auto_start`` timing out only abandoned the join, but
  status became ``stopped`` so a reschedule spawned a second thread
  that re-activated the same plugin concurrently with the hung one;
  repeated stop/schedule cycles accumulated hung threads. Refusing
  the reschedule then lost same-process restarts entirely (shard23),
  so it is now pending: accepted, runs on the hung thread's true
  exit, cancelled by a later stop.
"""
from __future__ import annotations

import concurrent.futures as cf
import copy
import math
import threading
import time
from types import SimpleNamespace

import pytest

import src.kernels.plugin as kp
from src.kernels.audit import AuditStore


@pytest.fixture
def store(tmp_path):
    return AuditStore(db_path=str(tmp_path / "audit.db"))


@pytest.fixture
def plugin_state():
    with kp._auto_start_lock:
        saved_state = copy.deepcopy(kp._auto_start_state)
        saved_thread = kp._auto_start_thread
        saved_generation = kp._auto_start_generation
    yield
    kp.stop_plugin_auto_start(timeout=2.0)
    with kp._auto_start_lock:
        kp._auto_start_state.clear()
        kp._auto_start_state.update(saved_state)
        kp._auto_start_thread = saved_thread
        kp._auto_start_generation = saved_generation


def _completing_future(delay=0.15):
    future = cf.Future()
    timer = threading.Timer(delay, future.set_result, args=(None,))
    timer.daemon = True
    timer.start()
    return future


@pytest.mark.parametrize("bad", [None, math.inf, "5", {"x": 1}, math.nan])
def test_audit_garbage_timeout_waits_bounded_not_forever(store, bad):
    store._prune_future = _completing_future()
    store._prune_scheduled = True
    started = time.monotonic()
    assert store.wait_for_background_prune(timeout=bad) is True
    assert time.monotonic() - started < 5.0


def test_audit_scheduled_without_future_is_not_done(store):
    store._prune_future = None
    store._prune_scheduled = True
    assert store.wait_for_background_prune(timeout=0.1) is False
    store._prune_scheduled = False
    assert store.wait_for_background_prune(timeout=0.1) is True
    done = cf.Future()
    done.set_result(None)
    store._prune_future = done
    store._prune_scheduled = True
    assert store.wait_for_background_prune(timeout=0.1) is False


def test_audit_schedule_publishes_future_atomically(store, monkeypatch):
    release = threading.Event()
    entered = threading.Event()

    def blocking_pass():
        entered.set()
        release.wait(timeout=10)
        with store._prune_guard:
            store._prune_scheduled = False

    monkeypatch.setattr(store, "_run_prune_background", blocking_pass)
    store._schedule_prune_background()
    assert entered.wait(timeout=5)
    # No submit window: the outstanding pass has a published future and
    # a short wait honestly reports it unfinished.
    assert store._prune_future is not None
    assert store.wait_for_background_prune(timeout=0.1) is False
    release.set()
    assert store.wait_for_background_prune(timeout=5.0) is True


class _Registry:
    def __init__(self):
        self.release = threading.Event()
        self.entered = []
        self.block_first = True

    def list_plugins(self):
        return [SimpleNamespace(
            kernel_type="plugin", status=kp.PluginStatus.REGISTERED,
            plugin_id="p1", error=None)]

    def activate_plugin(self, plugin_id):
        self.entered.append(plugin_id)
        if self.block_first:
            self.block_first = False
            self.release.wait(timeout=10)
        return SimpleNamespace(status=kp.PluginStatus.ACTIVE, error=None)


def test_plugin_reschedule_pending_while_stopped_thread_hung(plugin_state):
    # shard23 (CI 53317482584): refusing the reschedule lost the
    # restart entirely -- within one lifespan there is no later call.
    # Accept as pending instead (watchdog v71 shape): no concurrent
    # second activation, and the new generation runs on true exit
    # without needing another schedule call.
    reg = _Registry()
    assert kp._schedule_plugin_auto_start(reg) is True
    deadline = time.monotonic() + 5
    while not reg.entered and time.monotonic() < deadline:
        time.sleep(0.01)
    assert reg.entered == ["p1"]
    # Stop times out (join abandoned); rescheduling must not spawn a
    # second thread re-activating the same plugin concurrently.
    assert kp.stop_plugin_auto_start(timeout=0.2) is False
    assert kp._schedule_plugin_auto_start(reg) is True
    status = kp.plugin_auto_start_status()
    assert status["status"] == "pending" and status["deferred"] is True
    time.sleep(0.2)
    assert reg.entered == ["p1"]
    # Once the hung thread truly exits, the pending generation runs
    # by itself.
    reg.release.set()
    deadline = time.monotonic() + 5
    while kp.plugin_auto_start_status()["status"] != "done" \
            and time.monotonic() < deadline:
        time.sleep(0.01)
    assert kp.plugin_auto_start_status()["status"] == "done"
    assert reg.entered == ["p1", "p1"]


def test_plugin_pending_reschedule_cancelled_by_stop(plugin_state):
    reg = _Registry()
    assert kp._schedule_plugin_auto_start(reg) is True
    deadline = time.monotonic() + 5
    while not reg.entered and time.monotonic() < deadline:
        time.sleep(0.01)
    assert reg.entered == ["p1"]
    assert kp.stop_plugin_auto_start(timeout=0.2) is False
    assert kp._schedule_plugin_auto_start(reg) is True  # pending
    # Shutdown again cancels the pending generation.
    assert kp.stop_plugin_auto_start(timeout=0.2) is False
    reg.release.set()
    deadline = time.monotonic() + 5
    while kp._auto_start_thread.is_alive() and time.monotonic() < deadline:
        time.sleep(0.01)
    assert not kp._auto_start_thread.is_alive()
    time.sleep(0.3)
    assert reg.entered == ["p1"]
    assert kp.plugin_auto_start_status()["status"] == "stopped"


def test_plugin_thread_start_failure_visible_not_pending(
        plugin_state, monkeypatch):
    class BrokenThread:
        def __init__(self, *args, **kwargs):
            pass

        def start(self):
            raise RuntimeError("cannot start thread")

        def is_alive(self):
            return False

    monkeypatch.setattr(kp.threading, "Thread", BrokenThread)
    assert kp._schedule_plugin_auto_start(_Registry()) is False
    status = kp.plugin_auto_start_status()
    assert status["status"] == "failed"
    assert "cannot start thread" in status["failures"][0]["error"]
