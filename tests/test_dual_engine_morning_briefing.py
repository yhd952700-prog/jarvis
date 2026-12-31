"""Morning briefing judgement sole authority is the TS core (159A)."""
from __future__ import annotations

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from src.dual_engine import morning_briefing_judgement as contract
from src.tasks.briefing import (
    build_morning_briefing,
    list_template_states,
    set_template_enabled,
)

TZ = ZoneInfo("America/Tijuana")
NOW = datetime(2026, 11, 18, 8, 0, tzinfo=TZ)


class _Routines:
    def list_routines(self, owners=None, limit=100):
        if limit == 500:
            return [{
                "routine_id": "r-tpl", "name": "午饭提醒",
                "action_kind": "rest_reminder", "enabled": 1,
            }]
        today = datetime.combine(NOW.date(), time(9, 30), tzinfo=TZ)
        return [{
            "routine_id": "r1", "name": "每日抓取", "enabled": 1,
            "next_run_at": today.timestamp(),
        }]

    def list_runs(self, routine_id, limit=20):
        yesterday = datetime.combine(
            NOW.date() - timedelta(days=1), time(10, 0), tzinfo=TZ)
        return [
            {"status": "success", "started_at": yesterday.timestamp()},
            {"status": "failed", "started_at": yesterday.timestamp(),
             "error": "网络超时"},
            {"status": "failed", "started_at": "bad", "error": "不计"},
        ]


class _Reminders:
    def list(self, user_id, status=None, limit=100):
        return [
            {"title": "吃药", "repeat_kind": "daily", "hour": 9,
             "minute": 0, "weekday": None},
            {"title": "周四事", "repeat_kind": "weekly", "hour": 10,
             "minute": 0, "weekday": 3,
             "run_at": NOW.isoformat()},
        ]


class _Calendar:
    def list(self, start=None, end=None, account_ids=None):
        return []


def test_briefing_judged_by_ts_core():
    text = build_morning_briefing(
        "alice", now=NOW, routine_store=_Routines(),
        reminder_store=_Reminders(), calendar_store=_Calendar(),
        approvals_counter=lambda owner: (2, ["采购合同", "报价单"]),
    )
    assert "昨日例程：跑成 1 个，没跑成 1 个。" in text
    assert "· 没跑成：每日抓取（网络超时）" in text
    assert "今日例程：09:30 每日抓取" in text
    assert "今日提醒：09:00 吃药" in text
    assert "周四事" not in text
    assert "待审批：2 件：采购合同：报价单" in text


def test_template_states_and_set_outcome():
    states = {s["id"]: s["state"]
              for s in list_template_states(_Routines(), "alice")}
    assert states["lunch_rest"] == "enabled"
    assert states["late_night_rest"] == "not_created"
    assert states["morning_briefing"] == "not_created"
    with pytest.raises(ValueError, match="没有这个模板"):
        set_template_enabled(
            _Routines(), "alice", created_by="alice",
            template_id="nope", enabled=True)


def test_core_unavailable_fails_closed(monkeypatch):
    def _down():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", _down)
    with pytest.raises(contract.SidecarUnavailableError):
        build_morning_briefing(
            "alice", now=NOW, routine_store=_Routines(),
            reminder_store=_Reminders(), calendar_store=_Calendar(),
            approvals_counter=lambda owner: (0, []),
        )
