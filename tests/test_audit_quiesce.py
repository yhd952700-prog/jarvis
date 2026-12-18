"""Unit tests for the shared audit-writer quiesce helper.

The helper replaced a lag-fixture-local loop that waited only for
``workflow-*`` threads: it missed writers with other names and also
matched the long-lived ``workflow-scheduler`` daemon, burning its
whole timeout before proceeding unquiesced. These tests pin the
reusable semantics: finite writers are awaited, long-lived daemons
are excluded by name, and actively-appending writers of ANY name are
caught by the write-health quiet window.
"""

from __future__ import annotations

import sys
import threading
import time
import uuid
from pathlib import Path

_TESTS_DIR = Path(__file__).resolve().parent
if str(_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(_TESTS_DIR))

from _audit_quiesce import quiesce_audit_writers  # noqa: E402


def _quiet_health():
    return {"inflight": 0, "attempted": 7}


def _wait_for_preexisting_writers_to_finish():
    """等同进程内既有的有限 writer 线程先静默，再开始本用例。

    这些用例断言的是 helper 对「本用例自己起的 writer」的语义，但
    helper 枚举的是整个进程的线程：同 shard 前置用例起的真
    ``plugin-auto-start``（网关 boot 后台激活，代次守卫只保证过期
    线程尽快停、不保证它已退出）或 ``workflow-*`` 线程泄漏进来时，
    精确名单断言就会多出一项（2026-12-18 CI shard5 实测：
    ``['plugin-auto-start', 'plugin-auto-start']``）。先用 helper
    本身等既有 writer 全部结束（长寿 daemon 按名排除），断言的
    前提才成立；真卡死的 writer 会在这里带名单大声失败，而不是
    污染后面的精确断言。
    """
    result = quiesce_audit_writers(
        timeout=20.0, quiet_seconds=0.05, health_fn=_quiet_health)
    assert result.ok, (
        f"pre-existing audit writers never quiesced: {result.describe()}")


def test_waits_for_finite_writer_thread_to_finish():
    _wait_for_preexisting_writers_to_finish()
    release = threading.Event()
    writer = threading.Thread(
        target=lambda: release.wait(timeout=5),
        name="workflow-run-123-resume",
        daemon=True,
    )
    writer.start()
    timer = threading.Timer(0.3, release.set)
    timer.start()
    try:
        result = quiesce_audit_writers(
            timeout=5.0, quiet_seconds=0.05, health_fn=_quiet_health)
    finally:
        release.set()
        writer.join(timeout=5)
        timer.cancel()
    assert result.ok, result.describe()
    assert result.waited_seconds >= 0.3
    assert result.alive_writer_threads == []


def test_long_lived_scheduler_daemon_does_not_block_quiesce():
    # workflow-scheduler matches the workflow- prefix but never dies;
    # the old fixture waited the full 15s for it. Excluded by name, a
    # quiet write path quiesces immediately.
    _wait_for_preexisting_writers_to_finish()
    release = threading.Event()
    scheduler = threading.Thread(
        target=lambda: release.wait(timeout=5),
        name="workflow-scheduler",
        daemon=True,
    )
    scheduler.start()
    try:
        result = quiesce_audit_writers(
            timeout=5.0, quiet_seconds=0.05, health_fn=_quiet_health)
    finally:
        release.set()
        scheduler.join(timeout=5)
    assert result.ok, result.describe()
    assert result.waited_seconds < 2.0


def test_actively_appending_writer_of_any_name_blocks_quiesce():
    # A writer whose thread name matches no known prefix is still
    # caught: attempted keeps moving, so the quiet window never closes.
    state = {"attempted": 0}

    def busy_health():
        state["attempted"] += 1
        return {"inflight": 0, "attempted": state["attempted"]}

    result = quiesce_audit_writers(
        timeout=0.4, quiet_seconds=0.1, health_fn=busy_health)
    assert not result.ok
    assert result.attempted > 1


def test_inflight_write_blocks_quiesce_and_names_writer():
    _wait_for_preexisting_writers_to_finish()
    # 唯一命名（仍命中 plugin-auto-start 前缀）：失败输出里能分清
    # 名单里的是本用例的 writer 还是泄漏进来的真线程。
    writer_name = f"plugin-auto-start-quiesce-{uuid.uuid4().hex[:8]}"
    release = threading.Event()
    writer = threading.Thread(
        target=lambda: release.wait(timeout=5),
        name=writer_name,
        daemon=True,
    )
    writer.start()
    try:
        result = quiesce_audit_writers(
            timeout=0.4,
            quiet_seconds=0.05,
            health_fn=lambda: {"inflight": 1, "attempted": 3},
        )
    finally:
        release.set()
        writer.join(timeout=5)
    assert not result.ok
    assert result.inflight == 1
    assert result.alive_writer_threads == [writer_name]
    assert writer_name in result.describe()
