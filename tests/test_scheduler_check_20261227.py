"""scheduler-check 2026-12-27 守卫：排程残留面形状判定。

工作流调度器 / 托管宿主 / 租约预检：垃圾形状不崩、不假开、
不 repr 骑行、不双跑。已覆盖面（cron 例程、workflow store、
LocalScheduler enqueue）不重做。
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import pytest

os.environ.setdefault("JARVIS_WORKFLOW_SCHEDULER", "0")

from src.tasks.scheduler_host import (  # noqa: E402
    HostedLocalScheduler,
    claim_local_scheduler_owner,
    host_lease_busy_reason,
)
from src.workflow.scheduler import WorkflowScheduler  # noqa: E402


class FakeStore:
    def __init__(self, triggers=(), record=None, events=()):
        self._t = list(triggers)
        self._r = record
        self._e = list(events)
        self.marked = []

    def due_triggers(self):
        return self._t

    def event_triggers(self, name):
        return self._e

    def list_triggers(self, kind=None):
        return self._e

    def get_definition(self, def_id):
        return self._r

    def mark_trigger_fired(self, key, retire=False):
        self.marked.append((key, retire))


class FakeRuntime:
    def __init__(self):
        self.started = []

    def expire_overdue(self):
        return 0

    def start_run(self, record, **kw):
        self.started.append(kw)
        return {"run_id": "r1"}


def _sched(store=None, runtime=None, **kw):
    kw.setdefault("autostart", False)
    return WorkflowScheduler(store or FakeStore(), runtime or FakeRuntime(), **kw)


def test_interval_and_autostart_garbage():
    for bad in ({"x": 1}, "abc", float("inf"), float("nan"), True, None, -5):
        s = _sched(interval_seconds=bad)
        assert 1.0 <= s.interval_seconds <= 3600.0
    assert _sched(interval_seconds=0.2).interval_seconds == 1.0
    assert _sched(interval_seconds=30).interval_seconds == 30.0


def test_autostart_false_string_never_starts(monkeypatch):
    monkeypatch.delenv("JARVIS_WORKFLOW_SCHEDULER", raising=False)
    s = WorkflowScheduler(FakeStore(), FakeRuntime(), autostart="false")
    try:
        assert s._thread is None
    finally:
        s.stop()


def test_tick_disabled_string_and_bad_rows():
    trig = {"def_id": "d1", "trigger_key": "k1",
            "trigger_type": "interval", "config": {}}
    rt = FakeRuntime()
    s = _sched(FakeStore([trig], {"def_id": "d1", "enabled": "false"}), rt)
    assert s.tick()["fired"] == []
    assert rt.started == []
    # 缺键/非 dict 坏行只跳过本条，不崩整轮
    rt2 = FakeRuntime()
    good = dict(trig)
    s2 = _sched(
        FakeStore([{"def_id": "d1"}, "junk", good],
                  {"def_id": "d1", "enabled": True,
                   "owner_account_id": {"token": "SECRET"}}), rt2)
    out = s2.tick()
    assert len(out["fired"]) == 1
    assert rt2.started[0]["owner_account_id"] == ""


def test_fire_event_garbage_payload_and_filters():
    ev = {"def_id": "d1", "trigger_key": "k1", "trigger_type": "event",
          "config": {"event": "e", "filters": {"a": {"token": "SECRET"}}}}
    rt = FakeRuntime()
    s = _sched(FakeStore(record={"def_id": "d1", "enabled": True},
                         events=[ev]), rt)
    # repr 冒充过滤值不匹配
    assert s.fire_event("e", {"a": str({"token": "SECRET"})}) == []
    assert s.fire_event("e", ["x"]) == []
    assert s.fire_event({"x": 1}, {}) == []
    assert rt.started == []
    # 真文本过滤照常
    ev2 = {"def_id": "d1", "trigger_key": "k2", "trigger_type": "event",
           "config": {"event": "e", "filters": {"a": "yes"}}}
    rt2 = FakeRuntime()
    s2 = _sched(FakeStore(record={"def_id": "d1", "enabled": 1},
                          events=[ev2]), rt2)
    assert len(s2.fire_event("e", {"a": "yes"})) == 1


def test_host_root_and_stop_timeout_garbage(tmp_path):
    with pytest.raises(ValueError):
        HostedLocalScheduler(root={"x": 1})
    with pytest.raises(ValueError):
        claim_local_scheduler_owner({"x": 1})
    for bad in (float("inf"), float("nan"), "abc", True, -1, {"x": 1}):
        host = HostedLocalScheduler(root=tmp_path, stop_timeout=bad)
        assert 0 < host._stop_timeout <= 3600.0
    host = HostedLocalScheduler(root=tmp_path, stop_timeout=2.5)
    assert host._stop_timeout == 2.5


def test_host_start_garbage_loop_is_failure_not_crash(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_GATEWAY_SCHEDULER", "1")
    host = HostedLocalScheduler(root=tmp_path)
    assert host.start(loop={"x": 1}) is False
    assert host.start_error


def test_lease_busy_reason_garbage():
    future = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()

    class FakeSched:
        def __init__(self, status):
            self._s = status

        def host_lease_status(self):
            return self._s

    # held_by_self='false' 是别人持有：必须让位，不能双跑
    reason = host_lease_busy_reason(FakeSched(
        {"held_by_self": "false", "expires_at": future, "owner": "other"}))
    assert reason and "other" in reason
    assert host_lease_busy_reason(FakeSched(["x"])) is None
    assert host_lease_busy_reason(FakeSched("junk")) is None
    reason = host_lease_busy_reason(FakeSched(
        {"held_by_self": False, "expires_at": future,
         "owner": {"token": "SECRET"}}))
    assert reason and "SECRET" not in reason
    assert host_lease_busy_reason(FakeSched(
        {"held_by_self": True, "expires_at": future, "owner": "me"})) is None
