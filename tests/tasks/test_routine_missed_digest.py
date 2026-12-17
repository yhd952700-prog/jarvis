"""R4 F-9061：开机错过例程汇总 —— 恰好一次、不洪水、失败可重试。

与提醒汇总（jarvis.reminder.digest）同形：只通知、不执行；
一次性例程的单次补做、每日/每周的等下一到点，仍由 run_due 的错过规则决定。
"""

from __future__ import annotations

import time

from src.tasks.routines import (
    TRIGGER_SCHEDULE,
    RoutineStore,
    send_missed_routines_digest,
)


def _seed_routine(store, name, *, next_run_at, enabled=True):
    routine = store.create_routine(
        name=name,
        owner_account_id="fixb-test",
        created_by="fixb-test",
        trigger_type=TRIGGER_SCHEDULE,
        schedule="0 9 * * *",
        timezone_name="America/Los_Angeles",
        action_kind="chat_message",
        action_text="test",
        plan_title="",
        plan_goal="",
        plan_steps=[],
    )
    store.update_routine(
        routine["routine_id"], next_run_at=next_run_at, enabled=1 if enabled else 0
    )
    return routine


def test_missed_digest_once_then_duplicate(tmp_path):
    store = RoutineStore(str(tmp_path / "routines.db"))
    now = time.time()
    _seed_routine(store, "每日例程", next_run_at=now - 6 * 86400)
    _seed_routine(store, "每周例程", next_run_at=now - 6 * 86400)
    _seed_routine(store, "未到点例程", next_run_at=now + 3600)

    sent: list[str] = []

    def ok_notify(text):
        sent.append(text)
        return True

    first = send_missed_routines_digest(store, now=now, notify=ok_notify)
    assert first["status"] == "digested"
    assert first["count"] == 2
    assert len(sent) == 1
    assert "2 条错过的例程" in sent[0]
    assert "每日例程" in sent[0] and "每周例程" in sent[0]
    assert "未到点例程" not in sent[0]

    # 同一批重启再调：去重认领在位，不重发。
    second = send_missed_routines_digest(store, now=now, notify=ok_notify)
    assert second["status"] == "skipped"
    assert second["reason"] == "duplicate digest"
    assert len(sent) == 1


def test_no_missed_no_digest(tmp_path):
    store = RoutineStore(str(tmp_path / "routines.db"))
    now = time.time()
    _seed_routine(store, "未到点例程", next_run_at=now + 3600)

    sent: list[str] = []

    def ok_notify(text):
        sent.append(text)
        return True

    result = send_missed_routines_digest(store, now=now, notify=ok_notify)
    assert result["status"] == "skipped"
    assert result["reason"] == "nothing missed"
    assert sent == []


def test_notify_failure_releases_claim(tmp_path):
    store = RoutineStore(str(tmp_path / "routines.db"))
    now = time.time()
    _seed_routine(store, "每日例程", next_run_at=now - 86400)

    attempts: list[str] = []

    def failing_notify(text):
        attempts.append(text)
        return False

    failed = send_missed_routines_digest(store, now=now, notify=failing_notify)
    assert failed["status"] == "failed"
    assert len(attempts) == 1

    # 认领已撤回：通知恢复后重试，同一批仍能发出（不丢汇总）。
    sent: list[str] = []

    def ok_notify(text):
        sent.append(text)
        return True

    retried = send_missed_routines_digest(store, now=now, notify=ok_notify)
    assert retried["status"] == "digested"
    assert retried["count"] == 1
    assert len(sent) == 1


def test_disabled_routine_not_counted(tmp_path):
    store = RoutineStore(str(tmp_path / "routines.db"))
    now = time.time()
    _seed_routine(store, "已停用例程", next_run_at=now - 86400, enabled=False)

    sent: list[str] = []

    def ok_notify(text):
        sent.append(text)
        return True

    result = send_missed_routines_digest(store, now=now, notify=ok_notify)
    assert result["status"] == "skipped"
    assert sent == []
