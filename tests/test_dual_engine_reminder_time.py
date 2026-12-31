"""Dual-engine reminder time core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 19, 4, 0, 0)  # naive UTC; Shanghai Sat 12:00
SHANGHAI = ZoneInfo("Asia/Shanghai")


def _oneshot():
    from src.dual_engine.reminder_time import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


def test_parse_via_ts_core():
    from src.tasks.reminder_time import parse_reminder

    spec = parse_reminder(
        "明天下午三点提醒我开会", NOW, tz=SHANGHAI, client=_oneshot())
    assert spec.title == "开会"
    assert spec.run_at == datetime(2026, 12, 20, 7, 0)
    assert spec.repeat_kind == "once"
    assert spec.hour == 15
    weekly = parse_reminder(
        "每周一早上九点提醒我周会", NOW, tz=SHANGHAI, client=_oneshot())
    assert weekly.repeat_kind == "weekly"
    assert weekly.weekday == 0
    assert weekly.run_at == datetime(2026, 12, 21, 1, 0)
    lead = parse_reminder(
        "提前10分钟提醒我明天下午三点开会", NOW, tz=SHANGHAI,
        client=_oneshot())
    assert lead.lead_minutes == 10
    assert lead.title == "开会"
    delay = parse_reminder(
        "3天后提醒我开会", NOW, tz=UTC, client=_oneshot())
    assert delay.run_at == datetime(2026, 12, 22, 4, 0)


def test_refusal_keeps_needs_clarification_semantics():
    from src.tasks.reminder_time import NeedsClarification, parse_reminder

    with pytest.raises(NeedsClarification, match="没有说具体几点"):
        parse_reminder("明天提醒我开会", NOW, tz=SHANGHAI, client=_oneshot())
    with pytest.raises(NeedsClarification, match="暂不支持每月重复"):
        parse_reminder(
            "每月5号上午九点提醒我", NOW, tz=SHANGHAI, client=_oneshot())


def test_cross_space_claim_refused():
    from src.dual_engine.reminder_time import ReminderTimeRefusalError

    client = _oneshot()
    with pytest.raises(ReminderTimeRefusalError) as caught:
        client.call(
            "parse_reminder", "space-a",
            {"text": "明天下午三点提醒我开会",
             "now_epoch_us": 0,
             "zone": {"kind": "offset", "offset_minutes": 480},
             "reminder_space_id": "space-b"})
    assert caught.value.reason == "space_mismatch"


def test_core_unavailable_fails_closed_503():
    from src.dual_engine.computer import SidecarUnavailableError
    from src.dual_engine.reminder_time import ReminderTimeClient
    from src.tasks.reminder_time import (
        ReminderTimeUnavailable,
        parse_reminder,
    )

    def dead(request):
        raise SidecarUnavailableError("sidecar down")

    with pytest.raises(ReminderTimeUnavailable) as caught:
        parse_reminder(
            "明天下午三点提醒我开会", NOW, tz=SHANGHAI,
            client=ReminderTimeClient(dead))
    assert caught.value.code == "reminder_time_unavailable"
    assert caught.value.status_code == 503


def test_python_judgement_deleted():
    text = (ROOT / "src/tasks/reminder_time.py").read_text(encoding="utf-8")
    for gone in ("def _parse_reminder_impl", "def _extract_clock",
                 "def _first_run_local", "def _extract_lead",
                 "def _cn_int", "_DELAY_RE", "_CLOCK_RE"):
        assert gone not in text
    assert "reminder-time.ts" in text
