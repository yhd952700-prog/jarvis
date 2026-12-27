"""reminder-check-d guards 20261227.

Settings caller verdict backfill must be judged against staged
facts: a tampered verdict must never read "false" as quiet-on,
store a container/secret quiet flag, wrap unknown indices onto
other keys, write on a bogus outcome, or ride garbage shape
values to the caller. Container inputs must never repr secret
into errors or normalized facts.
"""
from datetime import datetime

import pytest

from src.tasks import reminders as R

SECRET = "sk-SECRET-reminder-d"


class _Store:
    def __init__(self):
        self.raw = {}
        self.saved = None

    def get_settings(self):
        return dict(self.raw)

    def set_settings(self, values, now_iso):
        self.saved = dict(values)
        self.raw.update(
            {k: v for k, v in values.items() if isinstance(v, str)})
        return dict(self.raw)


class _Sched:
    def now(self):
        return datetime(2026, 12, 27, 12, 0)


def _svc():
    svc = object.__new__(R.ReminderService)
    svc.store = _Store()
    svc.scheduler = _Sched()
    svc._audit = lambda *a: None
    return svc


def _fake(monkeypatch, mapping):
    def judge(method, params):
        if method in mapping:
            value = mapping[method]
            return value(params) if callable(value) else value
        raise AssertionError(f"unexpected judge {method}")

    monkeypatch.setattr(R, "_settings_judge_raw", judge, raising=False)


def test_truthy_and_minutes_verdicts_judged(monkeypatch):
    _fake(monkeypatch, {"truthy": {"value": "false"}})
    with pytest.raises(RuntimeError):
        R._truthy("0")
    _fake(monkeypatch, {"setting_minutes": {"value": 99999}})
    with pytest.raises(RuntimeError):
        R._setting_minutes(10, "k")
    _fake(monkeypatch, {
        "setting_minutes": {"action": "raise_range",
                            "value": {"api_key": SECRET}}})
    with pytest.raises(RuntimeError) as exc:
        R._setting_minutes(10, "k")
    assert SECRET not in str(exc.value)
    _fake(monkeypatch, {"hhmm": {"action": "ok",
                                 "text": {"api_key": SECRET}}})
    with pytest.raises(RuntimeError):
        R._hhmm(60)


def test_parse_hhmm_verdict_and_raw_judged(monkeypatch):
    _fake(monkeypatch, {"parse_hhmm": {"action": "ok", "value": 99999}})
    with pytest.raises(RuntimeError):
        R._parse_hhmm("10:00", "k")
    _fake(monkeypatch, {"parse_hhmm": {"action": "raise",
                                       "source": "bogus"}})
    with pytest.raises(RuntimeError):
        R._parse_hhmm("10:00", "k")
    _fake(monkeypatch, {"parse_hhmm": {"action": "raise_format"}})
    with pytest.raises(ValueError) as exc:
        R._parse_hhmm({"api_key": SECRET}, "k")
    assert SECRET not in str(exc.value)
    assert R._normalized({"api_key": SECRET}) == ""


def test_settings_shape_garbage_rejected(monkeypatch):
    _fake(monkeypatch, {
        "settings_plan": {"steps": [
            "quiet_enabled", "quiet_start", "quiet_end",
            "threshold", "snooze", "shape"]},
        "truthy": {"value": True},
        "setting_minutes": lambda p: {
            "action": "ok",
            "value": int(p["fact"]["value"])},
        "shape": {
            "quiet_enabled": "false",
            "quiet_start": {"api_key": SECRET},
            "quiet_end": "99:99", "quiet_start_minutes": 99999,
            "quiet_end_minutes": -1, "missed_threshold_minutes": 0,
            "missed_threshold_hours": float("nan"),
            "snooze_minutes": 99999,
            "quiet_text": {"api_key": SECRET}, "extra": SECRET},
    })
    svc = _svc()
    svc.store.raw = {
        "quiet_enabled": "1", "quiet_start_minutes": "1380",
        "quiet_end_minutes": "420", "missed_threshold_minutes": "360",
        "snooze_minutes": "10"}
    with pytest.raises(RuntimeError) as exc:
        svc.settings()
    assert SECRET not in str(exc.value)


def test_update_unknown_wrap_and_secret_key(monkeypatch):
    _fake(monkeypatch, {
        "update_plan": {"steps": ["unknown", "quiet_enabled", "quiet_start", "quiet_end",
                    "quiet_start_minutes", "quiet_end_minutes",
                    "missed_threshold_minutes",
                    "missed_threshold_hours", "snooze_minutes",
                    "outcome"]},
        "unknown": {"action": "error", "unknown": [-1],
                    "allowed_sorted": [-1, 999]}})
    with pytest.raises(RuntimeError):
        _svc().update_settings({"bogus": 1})
    _fake(monkeypatch, {
        "update_plan": {"steps": ["unknown", "quiet_enabled", "quiet_start", "quiet_end",
                    "quiet_start_minutes", "quiet_end_minutes",
                    "missed_threshold_minutes",
                    "missed_threshold_hours", "snooze_minutes",
                    "outcome"]},
        "unknown": {"action": "error", "unknown": [0],
                    "allowed_sorted": [6, 5, 0, 2, 4, 1, 3, 7]}})
    got = _svc().update_settings({f"api_key={SECRET}": 1})
    assert got["status"] == "error"
    assert SECRET not in got["error"]


def test_update_container_quiet_and_bogus_outcome_zero_write(monkeypatch):
    _fake(monkeypatch, {
        "update_plan": {"steps": ["unknown", "quiet_enabled", "quiet_start", "quiet_end",
                    "quiet_start_minutes", "quiet_end_minutes",
                    "missed_threshold_minutes",
                    "missed_threshold_hours", "snooze_minutes",
                    "outcome"]},
        "unknown": {"action": "ok"},
        "quiet_enabled": {"action": "set",
                          "value": {"api_key": SECRET}},
        "outcome": {"action": "bogus"}})
    svc = _svc()
    with pytest.raises(RuntimeError):
        svc.update_settings({"quiet_enabled": True})
    assert svc.store.saved is None
    _fake(monkeypatch, {
        "update_plan": {"steps": ["unknown", "quiet_enabled", "quiet_start", "quiet_end",
                    "quiet_start_minutes", "quiet_end_minutes",
                    "missed_threshold_minutes",
                    "missed_threshold_hours", "snooze_minutes",
                    "outcome"]},
        "unknown": {"action": "ok"},
        "quiet_enabled": {"action": "set", "value": "1"},
        "outcome": {"action": "bogus"}})
    svc = _svc()
    with pytest.raises(RuntimeError):
        svc.update_settings({"quiet_enabled": True})
    assert svc.store.saved is None


def test_update_input_shapes_no_secret_echo(monkeypatch):
    _fake(monkeypatch, {
        "update_plan": {"steps": ["unknown", "quiet_enabled", "quiet_start", "quiet_end",
                    "quiet_start_minutes", "quiet_end_minutes",
                    "missed_threshold_minutes",
                    "missed_threshold_hours", "snooze_minutes",
                    "outcome"]},
        "unknown": {"action": "ok"},
        "quiet_enabled": {"action": "check_truthy"},
        "truthy": {"value": False}})
    got = _svc().update_settings({"quiet_enabled": {"api_key": SECRET}})
    assert got["status"] == "error"
    assert SECRET not in got["error"]
    assert _svc().update_settings(["quiet_enabled"])["status"] == "error"
    _fake(monkeypatch, {
        "update_plan": {"steps": ["unknown", "quiet_enabled", "quiet_start", "quiet_end",
                    "quiet_start_minutes", "quiet_end_minutes",
                    "missed_threshold_minutes",
                    "missed_threshold_hours", "snooze_minutes",
                    "outcome"]},
        "unknown": {"action": "ok"},
        "quiet_enabled": lambda p: {"action": "skip"},
        "missed_hours": {"action": "ok", "value": 999999},
        "outcome": {"action": "updated"}})
    svc = _svc()
    with pytest.raises(RuntimeError):
        svc.update_settings({"missed_threshold_hours": 2})
    assert svc.store.saved is None
