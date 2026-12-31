"""Append sweep: check-then-append / append-vs-rewrite must serialize
cross-process, not just across threads in one process.

Proof shape (same as rmw sweeps): hold the store's ``<path>.lock``
externally -- another process inside its append transaction; the
appender must wait, then re-check on top of the other writer's line.
"""
from __future__ import annotations

import json
import threading

from src.common.atomic_write import exclusive_file_lock


def _run_blocked(fn, lock_path, during=None, wait=0.6):
    done = threading.Event()
    box = {}

    def target():
        try:
            box["result"] = fn()
        except BaseException as exc:  # noqa: BLE001 - surfaced below
            box["error"] = exc
        finally:
            done.set()

    with exclusive_file_lock(lock_path, description="test holder"):
        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        assert not done.wait(wait), "appender did not wait for cross-process lock"
        if during is not None:
            during()
    thread.join(timeout=30)
    assert done.is_set()
    if "error" in box:
        raise box["error"]
    return box.get("result")


def test_sync_conflict_dedup_rechecks_inside_lock(tmp_path, monkeypatch):
    from src.sync import state

    monkeypatch.setattr(state, "sync_dir", lambda: tmp_path)
    record = {"kind": "goal", "id": "g1", "reason": "fork",
              "local_sha256": "a", "remote_sha256": "b"}
    path = tmp_path / "conflicts.jsonl"

    def other_writer():
        # The other process lands the same conflict while we wait.
        path.write_text(json.dumps(record) + "\n", encoding="utf-8")

    result = _run_blocked(lambda: state.log_conflict(dict(record)),
                          f"{path}.lock", during=other_writer)
    assert result is False  # dedup saw the other writer's line
    assert len(path.read_text(encoding="utf-8").splitlines()) == 1


def test_reminder_outbox_idempotency_rechecks_inside_lock(tmp_path):
    from src.tasks.reminder_notify import ConsoleOutboxNotifier

    outbox = tmp_path / "reminders_outbox.jsonl"
    notifier = ConsoleOutboxNotifier(str(outbox))

    def other_writer():
        outbox.write_text(
            json.dumps({"title": "t", "body": "b",
                        "idempotency_key": "k1"}) + "\n", encoding="utf-8")

    result = _run_blocked(
        lambda: notifier.notify("t", "b", idempotency_key="k1"),
        f"{outbox}.lock", during=other_writer)
    assert result[0].ok
    assert "duplicate suppressed" in result[0].detail
    assert len(outbox.read_text(encoding="utf-8").splitlines()) == 1


def test_checkpoint_run_waits_and_skips_done(tmp_path):
    from src.tasks.checkpoint import CheckpointedBatch

    out = tmp_path / "out.jsonl"
    calls = []
    batch = CheckpointedBatch(str(out), interval=10)

    def work(item):
        calls.append(item)
        return {"v": item}

    def other_writer():
        # Another runner completed "a" and checkpointed while we waited.
        out.write_text(json.dumps({"id": "a", "result": {"v": "a"}}) + "\n",
                       encoding="utf-8")
        CheckpointedBatch(str(out), interval=10)._write_checkpoint(
            [{"id": "a", "result": {"v": "a"}}])

    # _write_checkpoint inside other_writer must not need the run lock.
    records = _run_blocked(lambda: batch.run(["a", "b"], work),
                           f"{out}.lock", during=other_writer)
    assert calls == ["b"]  # "a" not redone, no duplicate row
    assert [r["id"] for r in records] == ["a", "b"]


def test_audit_failure_alert_append_waits_for_lock(tmp_path):
    from src.kernels.audit import _write_audit_failure_alerts

    db = str(tmp_path / "audit.db")
    path = tmp_path / "audit.db.failures.log"
    _run_blocked(
        lambda: _write_audit_failure_alerts(
            db, kind="write", error=RuntimeError("boom"),
            callers=[{"event_ids": ["e1"]}]),
        f"{path}.lock")
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["kind"] == "write"


def test_network_history_append_waits_for_lock(tmp_path):
    from src.kernels.network import Message, NetworkBus

    path = tmp_path / "history.jsonl"
    bus = NetworkBus(history_path=str(path))
    message = Message(source="a", destination="b", content="x")
    _run_blocked(lambda: bus._append_history(message), f"{path}.lock")
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert bus._history_errors == []


def test_skill_audit_append_waits_for_lock(tmp_path, monkeypatch):
    from src.gateway import skill_runtime

    monkeypatch.setattr(skill_runtime, "audit_dir", lambda: str(tmp_path))
    from datetime import datetime
    path = tmp_path / f"audit-{datetime.now().strftime('%Y-%m-%d')}.jsonl"
    _run_blocked(lambda: skill_runtime.append_audit({"event": "start"}),
                 f"{path}.lock")
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["event"] == "start"
