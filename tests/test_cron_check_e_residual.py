"""cron-check-e: invisible/tz-path/giant-int/evil-facts/alias residual."""
import copy

import pytest

from src.common.cron_value import (
    cron_expr_or_none, judged_tick_verdict, timezone_name_or_none)
from src.dual_engine.routines import (
    RoutinesScheduleClient, routine_space_id, unwrap_response)
from src.dual_engine.computer import ComputerContractError

PLAN = {
    "action": "start",
    "job_defaults": {"max_instances": 1, "coalesce": True,
                     "misfire_grace_time": None},
    "replace_existing": True, "next_run": "now_utc",
    "listener_event": "job_error", "trigger_kind": "interval",
}


class EvilBool:
    def __bool__(self):
        raise RuntimeError("boom")


def test_invisible_shadow_chars_refused():
    for ch in ("\u2028", "\u2029", "\u034f", "\ufe0f", "\ufe00"):
        assert timezone_name_or_none("Asia/Shanghai" + ch) is None
        assert cron_expr_or_none("0 8 * * *" + ch) is None
    assert timezone_name_or_none("Asia/Shanghai") == "Asia/Shanghai"
    assert cron_expr_or_none("0 8 * * *") == "0 8 * * *"


def test_timezone_path_shapes_refused():
    for tz in ("../etc/passwd", "/etc/passwd", "Asia/../Asia/Shanghai",
               "Asia//Shanghai", "Asia/Shanghai/", ".Asia/Shanghai",
               "Asia\\Shanghai", "Asia/Shanghai.", "Asia/.Shanghai"):
        assert timezone_name_or_none(tz) is None, tz
    for tz in ("UTC", "GMT0", "Etc/GMT+8", "America/Port-au-Prince",
               "America/Indiana/Indianapolis", "CST6CDT"):
        assert timezone_name_or_none(tz) == tz


def test_tick_giant_int_never_crashes():
    assert judged_tick_verdict(
        "interval", {"action": "raise_value"},
        {"value": 10 ** 400}) == {"action": "raise_value"}
    assert judged_tick_verdict(
        "interval", {"action": "accept", "interval": 10 ** 400},
        {"value": 1}) is None
    assert judged_tick_verdict(
        "status", {}, {"jobs": [], "interval": 10 ** 400}) is None
    # timedelta-unrepresentable interval is not acceptable either
    assert judged_tick_verdict(
        "interval", {"action": "raise_value"},
        {"value": 1e308}) == {"action": "raise_value"}
    assert judged_tick_verdict(
        "interval", {"action": "accept", "interval": 5.0},
        {"value": 5}) == {"action": "accept", "interval": 5.0}


def test_tick_evil_facts_fail_closed():
    assert judged_tick_verdict(
        "interval", {"action": "raise", "source": "float"},
        {"float_error": EvilBool(), "value": 1}) is None
    assert judged_tick_verdict(
        "status", {}, {"jobs_error": EvilBool(), "jobs": [],
                       "interval": 60}) is None
    assert judged_tick_verdict(
        "interval", {"action": "raise", "source": "float"},
        {"float_error": "OverflowError", "value": 1}) == {
            "action": "raise", "source": "float"}


def test_tick_verdict_is_judged_copy_not_alias():
    verdict = copy.deepcopy(PLAN)
    out = judged_tick_verdict(
        "start_plan", verdict, {"scheduler_present": False})
    verdict["job_defaults"]["max_instances"] = 999
    verdict["action"] = "hacked"
    assert out == PLAN
    assert judged_tick_verdict(
        "start_plan", copy.deepcopy(PLAN),
        {"scheduler_present": False}) == PLAN


def test_dual_client_exact_containers():
    seen = []

    def transport(req):
        seen.append(req)
        return {"ok": True, "result": {"one_shot": False, "mixed_one_shot": False, "uneven": None}}

    client = RoutinesScheduleClient(transport)

    class EvilList(list):
        def __iter__(self):
            return iter(["admin"])

    with pytest.raises(ComputerContractError):
        client.classify_schedule("s1", EvilList(["0 8 * * *"]))
    with pytest.raises(ComputerContractError):
        client.classify_schedule("s1", ["0 8 * * *"] * 1001)
    assert seen == []
    assert client.classify_schedule("s1", ["0 8 * * *"]) == {"one_shot": False, "mixed_one_shot": False, "uneven": None}


def test_dual_evil_mapping_never_crashes():
    from collections.abc import Mapping

    class EvilMap(Mapping):
        def __getitem__(self, key):
            raise RuntimeError("boom")

        def __iter__(self):
            return iter([])

        def __len__(self):
            return 0

    assert routine_space_id(EvilMap()) == "global_legacy"
    assert routine_space_id({"space_id": "s1"}) == "s1"
    with pytest.raises(ComputerContractError):
        unwrap_response(EvilMap())
    assert unwrap_response({"ok": True, "result": 3}) == 3
