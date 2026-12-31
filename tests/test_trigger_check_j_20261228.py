"""Trigger residual shapes (trigger-check-j 2026-12-28).

Registration: docs/TRIGGER-CHECK-20261226.md continuation j.
"""
import os
from datetime import datetime, timedelta, timezone

import pytest

os.environ.setdefault("JARVIS_EMAIL_RULES_ENABLED", "1")

from src.common.trigger_value import (  # noqa: E402
    calendar_mode_or_none,
    email_rule_keywords,
    event_fields_or_none,
    keyword_or_none,
    message_fields_or_none,
    minutes_before_or_none,
)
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


class _Event:
    def __init__(self, id="e1", title="meet", start=None):
        self.id = id
        self.title = title
        self.start = start or (
            datetime.now(timezone.utc) + timedelta(hours=1))


class _Calendar:
    def __init__(self, events):
        self.events = events

    def list(self, start=None):
        return self.events

    def due_events(self, now=None, within_minutes=None):
        return self.events


def test_shadow_mode_and_config_keys_read_true_field():
    for mode in ("【on_create】", "on_cre4te", "account:on_create",
                 "on.create", "on_create。", "ON_CREATE"):
        assert calendar_mode_or_none({"mode": mode}) == "on_create"
    assert calendar_mode_or_none(
        {"mode": "before_st4rt"}) == "before_start"
    assert calendar_mode_or_none({"mode": "whenever"}) is None
    assert validate_trigger_config(
        "calendar", {"mode": "【on_create】"}) == {"mode": "on_create"}
    assert email_rule_keywords(
        {"【sender_contains】": "boss"})["sender_contains"] == "boss"
    assert email_rule_keywords(
        {"sender_cont4ins": "boss"})["sender_contains"] == "boss"
    # Conflicting shadow duplicate is a second dataset.
    assert email_rule_keywords(
        {"sender_contains": "boss",
         "【sender_contains】": "evil"}) is None
    assert minutes_before_or_none({"【minutes_before】": 30}) == 30
    assert minutes_before_or_none(
        {"minutes_before": 30, "Minutes_Before": 9999}) is None
    assert minutes_before_or_none({}) == 15


def test_labelled_space_token_keywords_refuse():
    for bad in ("my pin is 1234", "teacher account:alice",
                "team nu11", "magiclinkabc123xyz",
                "credit score750"):
        assert keyword_or_none(bad) is None
        assert email_rule_keywords({"sender_contains": bad}) is None
        with pytest.raises(RoutineError):
            validate_trigger_config("email", {"sender_contains": bad})
    for good in ("boss", "token count 5", "bank account explained",
                 "password manager notes"):
        assert keyword_or_none(good) == good


def test_message_event_identity_labelled_and_evil_refuse():
    good = {"id": "m1", "from": "Alice Smith <alice@x>",
            "subject": "bank account explained"}
    assert message_fields_or_none(good)["message_id"] == "m1"
    assert message_fields_or_none(
        {"id": "m1", "【from】": "boss@x",
         "subject": "token count 5"})["sender"] == "boss@x"
    for raw in (
            {"id": "teacher account:alice", "from": "boss@x"},
            {"id": "【m1】", "from": "boss@x"},
            {"id": "alice•bob", "from": "boss@x"},
            {"id": "account:m1", "from": "boss@x"},
            {"id": "nu11", "from": "boss@x"},
            {"id": "m1", "from": "my pin is 1234"},
            {"id": "m1", "from": "boss@x",
             "subject": "my pin is 1234"},
            {"id": "m1", "from": "teacher account:alice"},
            {"id": "m1", "from": "boss@x", "subject": "hi",
             "【subject】": "evil"}):
        assert message_fields_or_none(raw) is None

    class EvilDict(dict):
        def get(self, key, default=None):
            raise RuntimeError("boom")

    assert message_fields_or_none(EvilDict(id="m1")) is None
    assert email_rule_keywords(EvilDict(sender_contains="boss")) is None
    assert calendar_mode_or_none(EvilDict(mode="on_create")) is None
    assert minutes_before_or_none(EvilDict(minutes_before=30)) is None

    assert event_fields_or_none(_Event())["id"] == "e1"
    assert event_fields_or_none(
        _Event(title="token count 5"))["title"] == "token count 5"
    for event in (_Event(id="teacher account:alice"),
                  _Event(id="【e1】"), _Event(id="alice•bob"),
                  _Event(title="my pin is 1234"),
                  _Event(title="teacher account:alice")):
        assert event_fields_or_none(event) is None

    class EvilEvent:
        @property
        def id(self):
            raise RuntimeError("boom")

        title = "x"
        start = datetime.now(timezone.utc)

    assert event_fields_or_none(EvilEvent()) is None


def test_garbage_prefix_does_not_hide_true_rows(tmp_path):
    store = _store(tmp_path)
    _create(store, "email", {"sender_contains": "boss"})
    runner = _Runner()
    messages = ["junk"] * 600 + [
        {"id": "m1", "from": "boss@x", "subject": "hi"}]
    out = poll_email_triggers(store, runner, messages=messages)
    assert len(out["fired"]) == 1 and len(runner.calls) == 1
    assert "1234" not in runner.calls[0][2]

    _create(store, "calendar", {"mode": "on_create"})
    cal = _Calendar([_Event(id=["x"])] * 600 + [_Event(id="e9")])
    out = poll_calendar_triggers(store, runner, calendar_store=cal)
    assert len(out["fired"]) == 1
