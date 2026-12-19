"""双引擎分片C：Rakazo routines/schedule TS 核心真移植。

钉住：preset/format/classify/不均匀间隔相位判定只在 TS 核心
（sidecar/src/routines-schedule.ts，Rakazo Apache-2.0 @1cf4ae3）；
Python 适配 fail-closed 无回落；IPC routines.schedule 信封与
params Space 不一致拒、跨 Space 例程拒；自然语言 cron 构造删旧
改调 TS；不均匀间隔推进按相位、核心不可用不推进。
"""

from __future__ import annotations

import shutil
from datetime import UTC, datetime

import pytest

from src.dual_engine.computer import MissingSpaceError
from src.dual_engine.protocol import SidecarError
from src.dual_engine.routines import (
    GLOBAL_SPACE,
    RoutinesScheduleError,
    default_client,
    routine_space_id,
)
from src.dual_engine.supervisor import SidecarSupervisor

pytestmark = pytest.mark.skipif(
    shutil.which("node") is None, reason="node required"
)

ANCHOR_MS = int(
    datetime(2026, 1, 1, tzinfo=UTC).timestamp() * 1000
)


def test_adapter_preset_format_classify():
    client = default_client()
    assert client.cron_from_preset(
        "space-a", {"freq": "Weekdays", "time": "8:00 AM"}
    ) == "0 8 * * 1-5"
    assert client.format_cron("space-a", "0 9 * * 1,3,5") == (
        "Every Monday, Wednesday and Friday at 9:00 AM"
    )
    classified = client.classify_schedule("space-a", ["@once", "0 9 * * *"])
    assert classified["mixed_one_shot"] is True
    assert classified["one_shot"] is False


def test_adapter_uneven_phase_and_even_none():
    client = default_client()
    nxt = client.next_uneven_run_ms(
        GLOBAL_SPACE, "*/45 * * * *", ANCHOR_MS, ANCHOR_MS, "UTC"
    )
    assert nxt == ANCHOR_MS + 45 * 60_000
    # 均匀/日历型返回 None，调用方走 croniter 日历匹配（非回落副本）
    assert client.next_uneven_run_ms(
        GLOBAL_SPACE, "*/15 * * * *", ANCHOR_MS, ANCHOR_MS, "UTC"
    ) is None
    assert client.next_uneven_run_ms(
        GLOBAL_SPACE, "0 9 * * 1-5", ANCHOR_MS, ANCHOR_MS, "UTC"
    ) is None


def test_adapter_cross_space_and_missing_space_refused():
    client = default_client()
    with pytest.raises(RoutinesScheduleError) as excinfo:
        client.next_uneven_run_ms(
            "space-a", "*/45 * * * *", ANCHOR_MS, ANCHOR_MS, "UTC",
            routine_space_id_value="space-b",
        )
    assert excinfo.value.reason == "cross_space"
    with pytest.raises(MissingSpaceError):
        client.format_cron("", "0 9 * * *")
    assert routine_space_id({"space_id": None}) == GLOBAL_SPACE
    assert routine_space_id({"space_id": "space-a"}) == "space-a"


def test_ipc_routines_schedule_envelope_mismatch_refused():
    with SidecarSupervisor() as sup:
        ok = sup.call(
            "routines.schedule",
            {"space_id": "space-a", "op": "format_cron",
             "payload": {"cron": "0 8 * * 1-5"}},
            space_id="space-a",
        )
        assert ok["outcome"]["text"] == "Weekdays at 8:00 AM"
        # 签名信封与 params Space 不一致拒
        with pytest.raises(SidecarError):
            sup.call(
                "routines.schedule",
                {"space_id": "space-a", "op": "format_cron",
                 "payload": {"cron": "0 8 * * 1-5"}},
                space_id="space-b",
            )
        # 缺信封 Space 拒
        with pytest.raises(SidecarError):
            sup.call(
                "routines.schedule",
                {"space_id": "space-a", "op": "format_cron",
                 "payload": {"cron": "0 8 * * 1-5"}},
            )
        # 跨 Space 例程对象拒（TS 核心层）
        with pytest.raises(SidecarError):
            sup.call(
                "routines.schedule",
                {"space_id": "space-a", "op": "next_uneven_run",
                 "payload": {
                     "cron": "*/45 * * * *",
                     "anchor_ms": ANCHOR_MS,
                     "now_ms": ANCHOR_MS,
                     "timezone": "UTC",
                     "routine_space_id": "space-b",
                 }},
                space_id="space-a",
            )


def test_natural_schedule_construction_via_ts_and_fail_closed(monkeypatch):
    from src.tasks.natural_schedule import parse_natural_schedule

    assert parse_natural_schedule("工作日 8:30")["cron"] == "30 8 * * 1-5"
    assert parse_natural_schedule("每分钟")["cron"] == "*/1 * * * *"
    monkeypatch.setenv(
        "JARVIS_DUAL_ENGINE_ROUTINES_TS_CORE", "/nonexistent/core.ts"
    )
    with pytest.raises(RuntimeError, match="fail-closed"):
        parse_natural_schedule("每天早上 8 点")


def _runner_with_routine(tmp_path, schedule, next_run_at, space_id=None):
    from src.tasks.routines import RoutineRunner, RoutineStore

    store = RoutineStore(str(tmp_path / "routines.db"))
    routine = store.create_routine(
        name="t", owner_account_id="owner", created_by="owner",
        trigger_type="schedule", schedule=schedule,
        timezone_name="UTC", action_kind="chat_message",
        action_text="hi", plan_title="", plan_goal="", plan_steps=[],
        space_id=space_id,
    )
    store.update_routine(routine["routine_id"], next_run_at=next_run_at)
    routine = store.get_routine(routine["routine_id"])
    return store, RoutineRunner(store), routine


def test_advance_uneven_interval_keeps_phase(tmp_path):
    anchor = ANCHOR_MS / 1000.0
    store, runner, routine = _runner_with_routine(
        tmp_path, "*/45 * * * *", anchor
    )
    runner._advance_next_run(routine, anchor + 10)
    updated = store.get_routine(routine["routine_id"])
    # 相位推进：anchor+45m，而不是 cron 边界的整点后 45 分
    assert updated["next_run_at"] == anchor + 45 * 60


def test_advance_even_interval_uses_calendar(tmp_path):
    anchor = ANCHOR_MS / 1000.0
    store, runner, routine = _runner_with_routine(
        tmp_path, "*/15 * * * *", anchor
    )
    runner._advance_next_run(routine, anchor + 10)
    updated = store.get_routine(routine["routine_id"])
    assert updated["next_run_at"] == anchor + 15 * 60


def test_advance_fail_closed_when_core_unavailable(tmp_path, monkeypatch):
    anchor = ANCHOR_MS / 1000.0
    store, runner, routine = _runner_with_routine(
        tmp_path, "*/45 * * * *", anchor, space_id="space-a"
    )
    monkeypatch.setenv(
        "JARVIS_DUAL_ENGINE_ROUTINES_TS_CORE", "/nonexistent/core.ts"
    )
    runner._advance_next_run(routine, anchor + 10)
    updated = store.get_routine(routine["routine_id"])
    # fail-closed：不推进、不回落 croniter 算错相位
    assert updated["next_run_at"] == anchor
