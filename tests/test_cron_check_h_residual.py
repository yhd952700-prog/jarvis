"""cron-check-h: facade verdict consistency, stock read face,
invisible/encoded text, tick fact shapes."""
from __future__ import annotations

import pytest

from src.common.cron_value import (
    cron_expr_or_none, judged_tick_verdict, timezone_name_or_none)
from src.dual_engine.computer import ComputerContractError
from src.dual_engine.routines import RoutinesScheduleClient


def _client(result):
    return RoutinesScheduleClient(
        lambda request: {"ok": True, "result": result})


def test_invisible_and_encoded_secret_text_refused():
    for bad in ("\ue000", "\u0378", "\u3164", "\uffa0",
                "\u115f", "\u1160", "\u2800"):
        assert cron_expr_or_none("0 8 * * *" + bad) is None
    for bad in ("s,k-1234567890abcdef * * *",
                "&#115;k-1234567890abcdef * * *",
                "%73k-1234567890abcdef * * *"):
        assert cron_expr_or_none(bad) is None
    assert cron_expr_or_none("0 8 * * *") == "0 8 * * *"
    assert timezone_name_or_none("Asia/Shanghai") == "Asia/Shanghai"


def test_missed_and_window_verdicts_exact():
    for bad in ("garbage", "SKIP", " skip", ""):
        with pytest.raises(ComputerContractError):
            _client({"decision": bad}).missed_run(
                "s", next_run_ms=1, now_ms=2, interval_ms=3)
    assert _client({"decision": "due"}).missed_run(
        "s", next_run_ms=1, now_ms=2, interval_ms=3) == "due"
    for bad in ({"in_window": "false", "reason": "ok"},
                {"in_window": True, "reason": "garbage"},
                {"in_window": False, "reason": "all_day"},
                {"in_window": False, "reason": "invalid_window"},
                {"in_window": True, "reason": "ok", "extra": 1}):
        with pytest.raises(ComputerContractError):
            _client(bad).execution_window(
                "s", window_start="08:00", window_end="18:00",
                timezone_name="UTC", moment_ms=2)
    assert _client(
        {"in_window": False, "reason": "ok"}).execution_window(
            "s", window_start="08:00", window_end="18:00",
            timezone_name="UTC", moment_ms=2) == {
                "in_window": False, "reason": "ok"}


def test_classify_and_preset_verdicts_exact():
    good = {"one_shot": False, "mixed_one_shot": True, "uneven": None}
    assert _client(good).classify_schedule(
        "s", ["@once", "0 9 * * *"]) == good
    for bad, crons in (
            ({"one_shot": True, "mixed_one_shot": True,
              "uneven": None}, ["@once"]),
            ({"one_shot": "false", "mixed_one_shot": False,
              "uneven": None}, ["0 9 * * *"]),
            ({"one_shot": False, "mixed_one_shot": False,
              "uneven": {"freq": "Interval", "n": 7,
                         "unit": "minutes", "time": "9:00 AM",
                         "cron": ""}}, ["0 9 * * *", "0 10 * * *"]),
            ({"x": 1}, ["0 9 * * *"])):
        with pytest.raises(ComputerContractError):
            _client(bad).classify_schedule("s", crons)
    uneven = {"one_shot": False, "mixed_one_shot": False,
              "uneven": {"freq": "Interval", "n": 7,
                         "unit": "minutes", "time": "9:00 AM",
                         "cron": ""}}
    assert _client(uneven).classify_schedule(
        "s", ["*/7 * * * *"]) == uneven
    for bad in ("not a cron at all", "0 0 8 * * *", "0  8 * * *"):
        with pytest.raises(ComputerContractError):
            _client({"cron": bad}).cron_from_preset("s", {})
    assert _client({"cron": "@once"}).cron_from_preset("s", {}) == "@once"
    assert _client({"cron": "0 8 * * 1-5"}).cron_from_preset(
        "s", {}) == "0 8 * * 1-5"


def test_next_uneven_consistency():
    for bad in ({"next_ms": 0, "uneven": True},
                {"next_ms": 2000, "uneven": True},
                {"next_ms": 3000, "uneven": False},
                {"next_ms": None, "uneven": True},
                {"next_ms": 3000}):
        with pytest.raises(Exception):
            _client(bad).next_uneven_run_ms(
                "s", "*/7 * * * *", 1000, 2000, "UTC")
    assert _client({"next_ms": 3000, "uneven": True}).next_uneven_run_ms(
        "s", "*/7 * * * *", 1000, 2000, "UTC") == 3000
    assert _client({"next_ms": None, "uneven": False}).next_uneven_run_ms(
        "s", "*/15 * * * *", 1000, 2000, "UTC") is None


def test_tick_fact_shapes_and_tiny_interval():
    assert judged_tick_verdict(
        "shutdown_plan", {"action": "noop"},
        {"scheduler_present": False,
         "\uff53cheduler_present": True}) is None
    assert judged_tick_verdict(
        "shutdown_plan", {"action": "noop"},
        {"scheduler_present": False, "evil": 1}) is None
    assert judged_tick_verdict(
        "interval", {"action": "raise_value"},
        {"value": 1e-9}) == {"action": "raise_value"}
    assert judged_tick_verdict(
        "interval", {"action": "accept", "interval": 1e-6},
        {"value": 1e-6}) == {"action": "accept", "interval": 1e-6}
    status = {"engine": "apscheduler", "version_source": "empty",
              "running": False, "interval_seconds": 60.0,
              "job_count": 1, "next_run_index": 0}
    assert judged_tick_verdict(
        "status", status,
        {"jobs": [{"id_is_tick": True, "next_run_present": True,
                   "extra": 1}], "interval": 60}) is None


def test_stock_schedule_timezone_window_read_clean():
    from src.tasks.routines import _routine_row_view

    row = {
        "routine_id": "r1", "name": "x", "owner_account_id": "o",
        "created_by": "o", "agent_bot": "", "source": "",
        "action_text": "hi", "plan_goal": "", "plan_title": "",
        "space_id": None, "trigger_type": "schedule",
        "action_kind": "chat_message", "consecutive_failures": 0,
        "cost_limit": None, "last_run_at": None,
        "next_run_at": 1700000000, "created_at": 1700000000,
        "updated_at": 1700000000, "enabled": 1, "auto_paused": 0,
        "first_run_pending": 0, "auto_run": 1,
        "plan_steps_json": "[]", "trigger_config_json": "{}",
        "e6_json": "{}",
        "schedule": "sk-1234567890abcdef " + "x" * 5000,
        "timezone": "../../etc/passwd",
        "window_start": "25:99", "window_end": "garbage",
        "webhook_secret_hash": "abc",
    }
    view = _routine_row_view(row)
    assert view["schedule"] == ""
    assert view["timezone"] == ""
    assert view["window_start"] == ""
    assert view["window_end"] == ""
    row.update(schedule="0\u00a0 8\t*  * *",
               timezone="\u00a0Asia/Shanghai\u00a0",
               window_start="8:00", window_end="18:00")
    view = _routine_row_view(row)
    assert view["schedule"] == "0 8 * * *"
    assert view["timezone"] == "Asia/Shanghai"
    assert view["window_start"] == "08:00"
    assert view["window_end"] == "18:00"
