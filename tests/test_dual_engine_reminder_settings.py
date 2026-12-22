"""Reminder settings judgement sole authority is TS core (178A)."""
from __future__ import annotations

import pytest

from src.dual_engine import reminder_settings_judgement as contract
from src.tasks.reminders import ReminderService


class _Store:
    def __init__(self, raw=None):
        self.raw = dict(raw or {
            "quiet_enabled": "1",
            "quiet_start_minutes": "1380",
            "quiet_end_minutes": "420",
            "missed_threshold_minutes": "360",
            "snooze_minutes": "10",
        })
        self.set_calls = []

    def get_settings(self):
        return dict(self.raw)

    def set_settings(self, values, now_iso):
        self.set_calls.append((dict(values), now_iso))
        self.raw.update(values)
        return dict(self.raw)


class _Scheduler:
    def now(self):
        from datetime import datetime

        return datetime(2026, 12, 22, 12, 0, 0)


def _service(raw=None):
    svc = object.__new__(ReminderService)
    svc.store = _Store(raw)
    svc.scheduler = _Scheduler()
    svc.audits = []
    svc._audit = lambda *a: svc.audits.append(a)
    return svc


def test_settings_shape():
    got = _service().settings()
    assert got["quiet_start"] == "23:00"
    assert got["quiet_end"] == "07:00"
    assert got["missed_threshold_hours"] == 6.0
    assert got["quiet_text"] == "勿扰 23:00–07:00"


def test_update_settings_order_and_dual_source():
    svc = _service()
    got = svc.update_settings({
        "quiet_start": "22:30",
        "quiet_start_minutes": 60,
        "missed_threshold_hours": 1.5,
        "snooze_minutes": "7",
    })
    assert got["status"] == "updated"
    # minutes source overwrites HH:MM source; hours overwrites minutes
    assert svc.store.set_calls[0][0] == {
        "quiet_start_minutes": "60",
        "missed_threshold_minutes": "90",
        "snooze_minutes": "7",
    }
    assert got["settings"]["quiet_start"] == "01:00"


def test_update_unknown_and_quiet_enabled_error():
    svc = _service()
    got = svc.update_settings({"nope": 1, "also_no": 2})
    assert got["status"] == "error"
    assert "nope, also_no" in got["error"]
    got = svc.update_settings({"quiet_enabled": "maybe"})
    assert got["status"] == "error"
    assert svc.store.set_calls == []


def test_update_noop_and_validation_errors():
    svc = _service()
    assert svc.update_settings({})["status"] == "noop"
    assert svc.update_settings({"quiet_enabled": None})["status"] == "noop"
    with pytest.raises(ValueError, match="不是有效时刻"):
        svc.update_settings({"quiet_start": "25:00"})
    with pytest.raises(ValueError, match="HH:MM"):
        svc.update_settings({"quiet_start": "25"})
    with pytest.raises(ValueError, match="snooze_minutes"):
        svc.update_settings({"snooze_minutes": 0})
    with pytest.raises(ValueError, match="missed_threshold_hours"):
        svc.update_settings({"missed_threshold_hours": 0})


def test_settings_bad_stored_value_raises():
    svc = _service({
        "quiet_enabled": "1", "quiet_start_minutes": "1440",
        "quiet_end_minutes": "420", "missed_threshold_minutes": "360",
        "snooze_minutes": "10",
    })
    with pytest.raises(ValueError, match="quiet_start_minutes"):
        svc.settings()


def test_core_unavailable_fails_closed(monkeypatch):
    def _boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", _boom)
    with pytest.raises(RuntimeError):
        _service().settings()
    with pytest.raises(RuntimeError):
        _service().update_settings({"snooze_minutes": 5})
