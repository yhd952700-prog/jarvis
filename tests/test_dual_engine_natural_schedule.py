"""Dual-engine natural schedule core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _oneshot():
    from src.dual_engine.natural_schedule import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


def test_parse_via_ts_core():
    from src.tasks.natural_schedule import parse_natural_schedule

    out = parse_natural_schedule("每周一三五 9:30", client=_oneshot())
    assert out == {"cron": "30 9 * * 1,3,5",
                   "description": "每周一、三、五 09:30 执行"}
    # Former Python _fields_cron shapes now judged in TS too.
    assert parse_natural_schedule(
        "周末 10 点", client=_oneshot())["cron"] == "0 10 * * 0,6"
    assert parse_natural_schedule(
        "每月 15 号 9 点", client=_oneshot())["cron"] == "0 9 15 * *"
    assert parse_natural_schedule(
        "every Monday at 9am", client=_oneshot())["cron"] == "0 9 * * 1"


def test_refusal_keeps_value_error_semantics():
    from src.tasks.natural_schedule import parse_natural_schedule

    with pytest.raises(ValueError, match="时间看不懂"):
        parse_natural_schedule("明天 9 点", client=_oneshot())
    with pytest.raises(ValueError, match="工作日几点"):
        parse_natural_schedule("工作日", client=_oneshot())


def test_cross_space_claim_refused():
    from src.dual_engine.natural_schedule import (
        NaturalScheduleRefusalError,
    )

    client = _oneshot()
    with pytest.raises(NaturalScheduleRefusalError) as caught:
        client.call(
            "parse_natural_schedule", "space-a",
            {"text": "周末 10 点", "routine_space_id": "space-b"})
    assert caught.value.reason == "space_mismatch"


def test_core_unavailable_fails_closed_503():
    from src.dual_engine.computer import SidecarUnavailableError
    from src.dual_engine.natural_schedule import NaturalScheduleClient
    from src.tasks.natural_schedule import (
        NaturalScheduleUnavailable,
        parse_natural_schedule,
    )

    def dead(request):
        raise SidecarUnavailableError("sidecar down")

    with pytest.raises(NaturalScheduleUnavailable) as caught:
        parse_natural_schedule(
            "周末 10 点", client=NaturalScheduleClient(dead))
    assert caught.value.code == "natural_schedule_unavailable"
    assert caught.value.status_code == 503


def test_python_judgement_deleted():
    text = (ROOT / "src/tasks/natural_schedule.py").read_text(
        encoding="utf-8")
    for gone in ("def _fields_cron", "def _parse_hhmm",
                 "def _cn_weekday_list", "def _split_time_tail",
                 "def _preset_cron", "cron_from_preset("):
        assert gone not in text
    assert "natural-schedule.ts" in text
