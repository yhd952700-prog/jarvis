"""Trigger poll/config shape judgement (trigger-check 20261226).

Registration: docs/TRIGGER-CHECK-20261226.md
"""
import os
from datetime import datetime, timedelta, timezone

import pytest

os.environ.setdefault("JARVIS_EMAIL_RULES_ENABLED", "1")

from src.tasks.routines import (  # noqa: E402
    RoutineError,
    RoutineStore,
    poll_calendar_triggers,
    poll_email_triggers,
    validate_trigger_config,
)


class _Runner:
    def __init__(self):
        self.calls = []

    def run_once(self, routine, trigger, reason):
        self.calls.append((routine["routine_id"], trigger, reason))
        return {"ok": True}


def _store(tmp_path):
    return RoutineStore(str(tmp_path / "routines.db"))


def _create(store, trigger_type, cfg):
    return store.create_routine(
        name="t", owner_account_id="alice", created_by="alice",
        trigger_type=trigger_type, schedule="",
        timezone_name="Asia/Shanghai", action_kind="chat_message",
        action_text="hi", plan_title="", plan_goal="", plan_steps=[],
        trigger_config=cfg)


def _corrupt_cfg(store, rid, raw):
    store._conn.execute(
        "UPDATE routines SET trigger_config_json=? WHERE routine_id=?",
        (raw, rid))
    store._conn.commit()


def test_validate_config_never_str_ifies_keywords():
    for bad in (["boss"], 123, True, "x" * 201, "a\nb"):
        with pytest.raises(RoutineError):
            validate_trigger_config("email", {"sender_contains": bad})
    assert validate_trigger_config(
        "email", {"sender_contains": " boss "})["sender_contains"] == "boss"
    with pytest.raises(RoutineError):
        validate_trigger_config("calendar", {"mode": ["on_create"]})


def test_poll_email_legacy_garbage_never_crashes_or_fires(tmp_path):
    store = _store(tmp_path)
    routine = _create(store, "email", {"sender_contains": "boss"})
    runner = _Runner()
    _corrupt_cfg(store, routine["routine_id"], "[1,2]")
    out = poll_email_triggers(
        store, runner,
        messages=[{"id": "m1", "from": "boss@x", "subject": "s"}])
    assert out["fired"] == [] and runner.calls == []
    _corrupt_cfg(store, routine["routine_id"],
                 '{"sender_contains":["boss"]}')
    out = poll_email_triggers(
        store, runner,
        messages=[{"id": "m2", "from": "['boss']@x", "subject": "s"}])
    assert out["fired"] == [] and runner.calls == []
    _corrupt_cfg(store, routine["routine_id"],
                 '{"sender_contains":"boss"}')
    out = poll_email_triggers(store, runner, messages=[
        "junk", {"id": ["x"], "from": ["boss"]},
        {"id": "m3", "from": "boss@x", "subject": "s"}])
    assert len(out["fired"]) == 1 and len(runner.calls) == 1


class _Event:
    def __init__(self, id="e1", title="meet", start=None):
        self.id = id
        self.title = title
        self.start = start or (
            datetime.now(timezone.utc) + timedelta(hours=1))


class _Calendar:
    def __init__(self, events):
        self.events = events
        self.within = []

    def list(self, start=None):
        return self.events

    def due_events(self, now=None, within_minutes=None):
        self.within.append(within_minutes)
        return self.events


def test_poll_calendar_unknown_mode_and_garbage_minutes(tmp_path):
    store = _store(tmp_path)
    routine = _create(store, "calendar", {"mode": "on_create"})
    runner = _Runner()
    cal = _Calendar([_Event()])
    _corrupt_cfg(store, routine["routine_id"], '{"mode":"whenever"}')
    out = poll_calendar_triggers(store, runner, calendar_store=cal)
    assert out["fired"] == [] and runner.calls == []
    for raw in ('{"mode":"before_start","minutes_before":"abc"}',
                '{"mode":"before_start","minutes_before":99999999}',
                '{"mode":"before_start","minutes_before":true}',
                '{"mode":"before_start","minutes_before":-5}',
                "[1,2]"):
        _corrupt_cfg(store, routine["routine_id"], raw)
        out = poll_calendar_triggers(store, runner, calendar_store=cal)
        assert out["fired"] == [] and runner.calls == []
    _corrupt_cfg(store, routine["routine_id"],
                 '{"mode":"before_start","minutes_before":30}')
    out = poll_calendar_triggers(store, runner, calendar_store=cal)
    assert len(out["fired"]) == 1 and cal.within[-1] == 30


def test_poll_calendar_garbage_events_skipped(tmp_path):
    store = _store(tmp_path)
    _create(store, "calendar", {"mode": "on_create"})
    runner = _Runner()
    cal = _Calendar([
        _Event(id=["x"]), _Event(id="e2", title=["t"]),
        _Event(id="e3", start="tomorrow"), _Event(id="e4")])
    out = poll_calendar_triggers(store, runner, calendar_store=cal)
    assert len(out["fired"]) == 1 and len(runner.calls) == 1
