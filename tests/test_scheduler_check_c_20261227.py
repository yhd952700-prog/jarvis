"""scheduler-check-c 2026-12-27 守卫：exact/evil 形状残留面。

scheduler_value 判定与 workflow scheduler 篡改面：evil 子类
钩子不跑、secret 不骑行、篡改 store/runtime 不崩整轮、
触发表有界。a/b 与 schedule b/c/d 已判定面不重做。
"""
from __future__ import annotations

import os
import threading

os.environ.setdefault("JARVIS_WORKFLOW_SCHEDULER", "0")

from src.common.scheduler_value import (  # noqa: E402
    filter_matches, name_list, queue_dict, stats_dict)
from src.workflow.scheduler import WorkflowScheduler  # noqa: E402

SECRET = "sk-" + "a" * 40


class EvilDict(dict):
    def get(self, k, d=None):
        raise RuntimeError(SECRET)

    def items(self):
        raise RuntimeError(SECRET)


class EvilStr(str):
    def __str__(self):
        return SECRET


class EvilList(list):
    def __iter__(self):
        raise RuntimeError(SECRET)


class EvilInt(int):
    def __lt__(self, other):
        raise RuntimeError(SECRET)


def _scheduler(store, runtime):
    s = WorkflowScheduler.__new__(WorkflowScheduler)
    s.store = store
    s.runtime = runtime
    s.interval_seconds = 5.0
    s._stop = threading.Event()
    s._thread = None
    s._subscribed = set()
    s._subscribe_lock = threading.Lock()
    s._tick_lock = threading.Lock()
    return s


class Runtime:
    def __init__(self):
        self.calls = []

    def expire_overdue(self):
        return {"x": SECRET}

    def start_run(self, record, **kw):
        self.calls.append((record, kw))
        return {"run_id": "r1"}


def test_filter_and_presentation_evil_hooks_never_run():
    assert filter_matches(EvilDict(filters={"a": "1"}), {"a": "1"}) is False
    assert filter_matches({"filters": {"a": "1"}}, EvilDict(a="1")) is False
    assert filter_matches({"filters": {"a": SECRET}}, {"a": EvilStr("x")}) is False
    assert filter_matches({"filters": {"a": SECRET}}, {"a": SECRET}) is False
    assert filter_matches({"filters": {"a": "1"}}, {"a": 1}) is True
    assert stats_dict(EvilDict(a=1)) == {}
    assert stats_dict({"a": EvilInt(3)}) == {"a": 0}
    assert name_list(EvilList(["a"])) == []
    assert queue_dict(EvilDict(active=1)) == {}


def test_tick_tampered_store_does_not_crash_or_ride_secret():
    class Store:
        def due_triggers(self):
            return [
                EvilDict(trigger_key="k", def_id="d"),
                {"trigger_key": "k2", "def_id": "d2",
                 "config": {"api_key": SECRET, "note": SECRET}},
                {"trigger_key": "k3", "def_id": "d3", "config": {}},
            ]

        def get_definition(self, def_id):
            if def_id == "d3":
                raise RuntimeError(SECRET)
            return {"enabled": True, "owner_account_id": SECRET}

        def mark_trigger_fired(self, key, retire=False):
            raise RuntimeError(SECRET)

        def list_triggers(self, kind=None):
            raise RuntimeError(SECRET)

    runtime = Runtime()
    out = _scheduler(Store(), runtime).tick()
    assert SECRET not in repr(out)
    assert out["fired"] == [{"def_id": "d2", "run_id": "r1"}]
    assert SECRET not in repr(runtime.calls)


def test_tick_trigger_table_bounded():
    class Store:
        def due_triggers(self):
            return [{"trigger_key": f"k{i}", "def_id": "d", "config": {}}
                    for i in range(5000)]

        def get_definition(self, def_id):
            return {"enabled": True}

        def mark_trigger_fired(self, key, retire=False):
            pass

        def list_triggers(self, kind=None):
            return []

    runtime = Runtime()
    out = _scheduler(Store(), runtime).tick()
    assert 0 < len(out["fired"]) <= 1000


def test_fire_event_evil_and_secret_payload_cleaned():
    class Store:
        def event_triggers(self, name):
            return [
                {"trigger_key": "k", "def_id": "d", "config": EvilDict()},
                {"trigger_key": "k2", "def_id": "d2",
                 "config": {"api_key": SECRET}},
            ]

        def get_definition(self, def_id):
            return {"enabled": True}

    runtime = Runtime()
    out = _scheduler(Store(), runtime).fire_event(
        "ev", {"api_key": SECRET, "note": SECRET, "ok": "v"})
    assert out == [{"def_id": "d2", "run_id": "r1"}]
    assert SECRET not in repr(runtime.calls)


def test_start_stop_bus_tampered_attrs_do_not_crash():
    class Store:
        def event_triggers(self, name):
            return []

    s = _scheduler(Store(), Runtime())
    s._thread = object()
    s.start()  # tampered thread reads not-running, real thread starts
    s.stop()
    s._stop = object()
    s.stop()  # tampered stop event must not crash

    class Ev:
        @property
        def data(self):
            raise RuntimeError(SECRET)

    s._on_bus_event("ev", Ev())
    s._on_bus_event(EvilStr("ev"), {"a": 1})
