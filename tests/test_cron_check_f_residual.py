"""cron-check-f: shadow/invisible text, evil keys, fact consistency."""
from __future__ import annotations

from src.common.cron_value import (
    cron_expr_or_none, epoch_or_none, judged_tick_verdict,
    timezone_name_or_none)


class EvilStr(str):
    __hash__ = str.__hash__

    def __eq__(self, other):
        raise RuntimeError("eq hook")


def test_invisible_and_split_secret_text_refused():
    assert cron_expr_or_none("0 0 * * *\ufdd0") is None
    assert cron_expr_or_none("0 0 * * *\ufffe") is None
    assert cron_expr_or_none("0 0 * * *\u0301") is None
    assert cron_expr_or_none("\u0301 0 * * *") is None
    assert cron_expr_or_none("0 0 * * * \u0301") is None
    assert cron_expr_or_none(
        "sk- abcdefghijklmnopqrstuvwxyz0123456789") is None
    assert timezone_name_or_none("Asia/Shanghai") == "Asia/Shanghai"
    assert cron_expr_or_none("0 0 * * MON") == "0 0 * * MON"
    assert cron_expr_or_none("*/5 * * * *") == "*/5 * * * *"


def test_epoch_negative_zero_normalised():
    assert repr(epoch_or_none(-0.0)) == "0.0"
    assert epoch_or_none(0) == 0.0


def test_evil_keys_never_run_hooks():
    assert judged_tick_verdict(
        "interval", {EvilStr("action"): "accept", "interval": 60.0},
        {"value": 60}) is None
    assert judged_tick_verdict(
        "interval", {"action": "accept", "interval": 60.0},
        {EvilStr("value"): 60}) is None
    assert judged_tick_verdict(
        "status", {}, {"jobs": [{EvilStr("id_is_tick"): True}],
                       "interval": 60}) is None


def test_garbage_bool_facts_fail_closed():
    assert judged_tick_verdict(
        "shutdown_plan", {"action": "noop"},
        {"scheduler_present": "yes"}) is None
    assert judged_tick_verdict(
        "shutdown_plan", {"action": "shutdown"},
        {"scheduler_present": True}) == {"action": "shutdown"}
    assert judged_tick_verdict(
        "version_source", {"source": "empty"}, {"truthy": "yes"}) is None
    assert judged_tick_verdict(
        "job_error", {"action": "synthesize"}, {"truthy": 1}) is None
    assert judged_tick_verdict(
        "job_error", {"action": "report"},
        {"truthy": True, "is_cancelled": "yes"}) is None
    assert judged_tick_verdict(
        "running", {"running": False},
        {"scheduler_present": True, "running_truthy": "yes"}) is None
    assert judged_tick_verdict(
        "status", {"engine": "apscheduler", "version_source": "empty",
                   "running": False, "interval_seconds": 60.0,
                   "job_count": 1, "next_run_index": None},
        {"jobs": [{"id_is_tick": "yes", "next_run_present": True}],
         "interval": 60}) is None


def test_error_fact_must_be_type_name():
    assert judged_tick_verdict(
        "interval", {"action": "raise", "source": "float"},
        {"float_error": "sk-abcdefghijklmnopqrstuvwxyz0123456789",
         "value": 1}) is None
    assert judged_tick_verdict(
        "interval", {"action": "raise", "source": "float"},
        {"float_error": "x" * 100000, "value": 1}) is None
    assert judged_tick_verdict(
        "interval", {"action": "raise", "source": "float"},
        {"float_error": "OverflowError", "value": 1}) == {
            "action": "raise", "source": "float"}
