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
from pathlib import Path

_TESTS_DIR = Path(__file__).resolve().parent
if str(_TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(_TESTS_DIR))

from _audit_quiesce import quiesce_audit_writers  # noqa: E402


def _quiet_health():
    return {"inflight": 0, "attempted": 7}


def test_waits_for_finite_writer_thread_to_finish():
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
    release = threading.Event()
    writer = threading.Thread(
        target=lambda: release.wait(timeout=5),
        name="plugin-auto-start",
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
    assert result.alive_writer_threads == ["plugin-auto-start"]
    assert "plugin-auto-start" in result.describe()
