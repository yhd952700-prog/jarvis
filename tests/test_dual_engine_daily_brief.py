"""Daily brief judgement sole authority is the TS core (160A)."""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from src.dual_engine import daily_brief_judgement as contract
from src.tasks.morning_brief import build_daily_brief

TZ = ZoneInfo("America/Tijuana")
NOW = datetime(2026, 11, 18, 8, 0, tzinfo=TZ)


class _Calendar:
    def list(self, start=None, end=None, account_ids=None):
        return []


class _Routines:
    def list_routines(self, owners=None, limit=100):
        return []

    def list_runs(self, routine_id, limit=5):
        return []


class _Reminders:
    def list(self, user_id, status=None, limit=100):
        return []


def _kwargs(**overrides):
    kwargs = dict(
        now=NOW,
        mailbox_status_fn=lambda: {"connected": False},
        unread_lister=lambda limit: [{"from": "x", "subject": "y"}],
        calendar_store=_Calendar(),
        research_enabled_fn=lambda: False,
        research_search_fn=lambda query, limit=5: None,
        routine_store=_Routines(),
        reminder_store=_Reminders(),
    )
    kwargs.update(overrides)
    return kwargs


def test_daily_brief_judged_by_ts_core():
    brief = build_daily_brief("alice", **_kwargs())
    statuses = {k: v["status"]
                for k, v in brief.sources_status().items()}
    assert statuses == {
        "email": "degraded", "calendar": "ok",
        "hot": "degraded", "todos": "ok",
    }
    assert "邮箱未接通" in brief.text
    assert "今天没有日程。" in brief.text
    assert "热点检索没开" in brief.text


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        build_daily_brief("alice", **_kwargs())
